"""Automatic 2.5D split of a painted 9:16 plate.

usage: python3 split_auto.py IMAGE OUTDIR [--water] [--hex]

Writes to OUTDIR:
  layer{i}.png    color + alpha for each depth layer (0 = farthest), occluded parts filled
  depth{i}.png    16-bit-in-RG disparity for that layer (R = high byte, G = low byte)
  layers.json     layer list, light sources, Hex seat, water flag
  preview.jpg     quick look: plate | depth | layer cuts
"""
import cv2, json, numpy as np, os, sys
import onnxruntime as ort

MODEL = os.environ.get('DEPTH_MODEL', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'models', 'depth_anything_v2_vits.onnx'))
SESS = None


def run_depth(rgb):
    global SESS
    if SESS is None:
        SESS = ort.InferenceSession(MODEL, providers=['CPUExecutionProvider'])
    x = cv2.resize(rgb, (518, 518), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    x = ((x - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]).transpose(2, 0, 1)[None].astype(np.float32)
    return SESS.run(None, {SESS.get_inputs()[0].name: x})[0].squeeze()


def depth_map(rgb):
    """Disparity (bigger = nearer), full res. A whole-image pass sets the global
    scale; square tiles add edge detail and are fitted back to it."""
    H, W = rgb.shape[:2]
    glob = cv2.resize(run_depth(rgb), (W, H), interpolation=cv2.INTER_CUBIC)
    acc = np.zeros((H, W), np.float32); wsum = np.zeros((H, W), np.float32)
    n = int(np.ceil(H / W)) + 1
    for k in range(n):
        y0 = int(round(k * (H - W) / (n - 1)))
        tile = cv2.resize(run_depth(rgb[y0:y0 + W]), (W, W), interpolation=cv2.INTER_CUBIC)
        g = glob[y0:y0 + W]
        A = np.stack([tile.ravel(), np.ones(tile.size)], 1)
        s, b = np.linalg.lstsq(A, g.ravel(), rcond=None)[0]
        wy = np.sin(np.linspace(0, np.pi, W))[:, None] ** 2 + 1e-3
        acc[y0:y0 + W] += (tile * s + b) * wy; wsum[y0:y0 + W] += wy
    d = acc / wsum
    lo, hi = np.percentile(d, 1), np.percentile(d, 99.7)
    return np.clip((d - lo) / (hi - lo), 0, 1).astype(np.float32)


def find_cuts(d, max_cuts=2):
    """Depth thresholds at real discontinuities: sparse valleys in the histogram
    with enough mass on both sides."""
    hist, edges = np.histogram(d, 120, (0, 1))
    hs = np.convolve(hist, np.ones(5) / 5, 'same')
    mean = hs[hs > 0].mean()
    cands = []
    for i in range(4, 116):
        if hs[i] < 0.12 * mean and hs[i] == hs[max(0, i - 3):i + 4].min():
            lo, hi = hist[:i].sum() / d.size, hist[i:].sum() / d.size
            if lo > 0.03 and hi > 0.03:
                cands.append((hs[i] / mean, edges[i]))
    cuts = []
    for _, t in sorted(cands):
        if all(abs(t - c) > 0.08 for c in cuts):
            cuts.append(float(t))
        if len(cuts) == max_cuts: break
    return sorted(cuts)


def edge_cut(d):
    """No histogram valley: pick the threshold whose outline follows real depth edges."""
    sm = cv2.GaussianBlur(d, (0, 0), 1.5)
    g = np.hypot(cv2.Sobel(sm, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(sm, cv2.CV_32F, 0, 1, ksize=3))
    disc = g > np.percentile(g, 92)
    best = None
    for t in np.arange(0.25, 0.86, 0.02):
        m = (d >= t).astype(np.uint8)
        a = m.mean()
        if not (0.06 < a < 0.6): continue
        edge = (cv2.dilate(m, np.ones((3, 3), np.uint8)) - cv2.erode(m, np.ones((3, 3), np.uint8))) > 0
        sc = disc[edge].mean()
        if best is None or sc > best[0]: best = (sc, float(t))
    return [best[1]] if best and best[0] > 0.35 else []


def inpaint(img, mask, r=9):
    H, W = mask.shape
    sm = cv2.resize(img, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
    ms = cv2.resize(mask, (W // 2, H // 2), interpolation=cv2.INTER_NEAREST)
    f = cv2.inpaint(sm, ms, r, cv2.INPAINT_TELEA)
    f = cv2.resize(cv2.GaussianBlur(f, (5, 5), 0), (W, H), interpolation=cv2.INTER_CUBIC)
    a = cv2.GaussianBlur(mask, (9, 9), 0).astype(np.float32) / 255
    if img.ndim == 3: a = a[..., None]
    return (img * (1 - a) + f * a).astype(img.dtype)


def texture_fill(img, mask, step, min_row=0):
    """Fill a hole by copying texture from `step` rows above (good for water, floors, walls)."""
    out = img.copy(); todo = mask > 0
    for _ in range(10):
        src = np.zeros_like(todo); src[step:] = ~todo[:-step]; src[:min_row + step] = False
        take = todo & src
        if not take.any(): break
        ys, xs = np.nonzero(take); out[ys, xs] = out[ys - step, xs]; todo[take] = False
    a = cv2.GaussianBlur(mask, (15, 15), 0).astype(np.float32)[..., None] / 255
    return (img * (1 - a) + out * a).astype(np.uint8), todo


def lights(img):
    """Bright warm light sources: lamps, windows, candles."""
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    v = hsv[:, :, 2].astype(np.float32); s = hsv[:, :, 1]; hch = hsv[:, :, 0]
    local = v - cv2.blur(v, (61, 61))
    m = (((v > 235) & (s < 200) | (v > 225) & (hch < 35) & (s > 60)) & (local > 70)).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lab, st, cen = cv2.connectedComponentsWithStats(m)
    out = []
    for i in range(1, n):
        area = st[i, cv2.CC_STAT_AREA]
        if area < 12: continue
        out.append({'x': float(cen[i][0]), 'y': float(cen[i][1]), 'r': float(np.sqrt(area / np.pi)), 'area': int(area)})
    out.sort(key=lambda o: -o['area'])
    return out[:4]


def seat(alpha_near, H, W, frac_w=0.34):
    """Where Hex can sit: a flat top edge of the nearest layer, as central as possible. A tall near layer
    (a city wall) has its top higher up: look there only if nothing fits lower (QA C7, ep 005)."""
    return _seat(alpha_near, H, W, frac_w, 0.52, 0.88) or _seat(alpha_near, H, W, frac_w, 0.30, 0.52)


def _seat(alpha_near, H, W, frac_w, lo, hi):
    op = alpha_near > 0.5
    top = np.where(op.any(0), op.argmax(0), H)
    hw = int(W * frac_w / 2)
    best = None
    for c in range(hw, W - hw, 4):
        seg = top[c - hw // 2:c + hw // 2].astype(np.float32)
        r = np.median(seg)
        if not (lo * H < r < hi * H): continue
        xs = np.arange(len(seg)); k, b0 = np.polyfit(xs, seg, 1)
        if abs(k) > 0.22: continue
        r = k * (len(seg) / 2) + b0
        flat = np.percentile(np.abs(seg - (k * xs + b0)), 80)
        score = flat + abs(c - W * 0.45) / W * 40
        if best is None or score < best[0]: best = (score, c, r, flat)
    if best is None or best[3] > 0.02 * H: return None
    return {'x': float(best[1]), 'y': float(best[2])}


def main():
    src, out = sys.argv[1], sys.argv[2]
    water = '--water' in sys.argv
    os.makedirs(out, exist_ok=True)
    img = cv2.imread(src)
    H, W = img.shape[:2]
    d = depth_map(img[:, :, ::-1].copy())
    cuts = find_cuts(d) or edge_cut(d)
    # a big sky gets its own back layer, so the mesh never stretches from sky to nearer things
    if (d < 0.04).mean() > 0.08 and all(abs(c - 0.07) > 0.06 for c in cuts):
        cuts = sorted(cuts + [0.07])
    # drop cuts that would make a sliver layer (<4% of the frame)
    while True:
        b = [0.0] + cuts + [1.01]
        areas = [((d >= b[i]) & (d < b[i + 1])).mean() for i in range(len(b) - 1)]
        if len(cuts) == 0 or min(areas) >= 0.04: break
        i = int(np.argmin(areas))
        cuts.pop(min(i, len(cuts) - 1) if i < len(cuts) else len(cuts) - 1)
    sky_d = float(np.percentile(d[: H // 4], 50))
    rowd = np.median(d, 1)
    hz = int(np.argmax(rowd > sky_d + 0.06)) if (rowd > sky_d + 0.06).any() else H // 2
    bounds = [0.0] + cuts + [1.01]
    L = len(bounds) - 1
    layers = []
    for i in range(L):
        own = ((d >= bounds[i]) & (d < bounds[i + 1])).astype(np.uint8) * 255
        nearer = (d >= bounds[i + 1]).astype(np.uint8) * 255
        hole = cv2.dilate(nearer, np.ones((11, 11), np.uint8)) if i < L - 1 else np.zeros_like(nearer)
        col = img.copy(); dep = d.copy()
        if hole.any():
            # color behind nearer layers: smooth inpaint, then real texture copied from above
            col = inpaint(col, hole)
            if water: col, _ = texture_fill(col, hole, max(40, H // 10), hz + 15)
            # depth behind: spread this layer's own depth into the hole (multi-scale)
            keep = (own > 0) & (hole == 0)
            ownd = np.where(keep, d, 0).astype(np.float32); wm = keep.astype(np.float32)
            filled = np.zeros((H, W), bool)
            for k in (9, 31, 91, 271, 811):
                bw = cv2.blur(wm, (k, k)); bd = cv2.blur(ownd, (k, k))
                ok = (hole > 0) & ~filled & (bw > 1e-3)
                dep[ok] = bd[ok] / bw[ok]; filled |= ok
        if i > 0:
            core = cv2.erode(own, np.ones((9, 9), np.uint8)) > 0
            cd = np.where(core, dep, 0).astype(np.float32); cw = core.astype(np.float32)
            done = core.copy()
            for k in (5, 15, 45, 135, 405):
                bw = cv2.blur(cw, (k, k)); bd = cv2.blur(cd, (k, k))
                ok = ~done & (bw > 1e-3)
                dep[ok] = bd[ok] / bw[ok]; done |= ok
        alpha = np.maximum(own, hole) if i > 0 else np.full_like(own, 255)
        alpha = cv2.GaussianBlur(alpha, (3, 3), 0)
        dep = np.clip(dep, bounds[i], bounds[i + 1] - 1e-3) if i < L - 1 else np.clip(dep, bounds[i], 1)
        dep = cv2.GaussianBlur(dep.astype(np.float32), (0, 0), 2.0)
        SC = 2 if W < 1000 else 1
        if SC > 1:
            up = cv2.resize(col, (W * SC, H * SC), interpolation=cv2.INTER_LANCZOS4)
            up = cv2.addWeighted(up, 1.35, cv2.GaussianBlur(up, (0, 0), 1.6), -0.35, 0)
            aup = cv2.resize(alpha, (W * SC, H * SC), interpolation=cv2.INTER_LINEAR)
        else:
            up, aup = col, alpha
        cv2.imwrite(f'{out}/layer{i}.png', np.dstack([up, aup]))
        q = (np.clip(dep, 0, 1) * 65535).astype(np.uint32)
        enc = np.dstack([np.zeros_like(q), q & 255, q >> 8]).astype(np.uint8)  # BGR -> R=high, G=low
        cv2.imwrite(f'{out}/depth{i}.png', cv2.resize(enc, (W // 2, H // 2), interpolation=cv2.INTER_NEAREST))
        layers.append({'file': f'layer{i}.png', 'depth': f'depth{i}.png', 'range': [bounds[i], min(1, bounds[i + 1])],
                       'area': float((own > 0).mean())})
    a_near = cv2.GaussianBlur(((d >= bounds[-2]).astype(np.uint8) * 255), (3, 3), 0).astype(np.float32) / 255 if L > 1 else np.zeros((H, W), np.float32)
    q = (np.clip(d, 0, 1) * 65535).astype(np.uint32)
    cv2.imwrite(f'{out}/depth_full.png', cv2.resize(np.dstack([np.zeros_like(q), q & 255, q >> 8]).astype(np.uint8), (W // 2, H // 2), interpolation=cv2.INTER_NEAREST))
    meta = {'w': W, 'h': H, 'cuts': cuts, 'layers': layers, 'water': water,
            'seat': seat(a_near, H, W) if L > 1 else None, 'sky_d': sky_d}
    meta['horizon'] = hz
    json.dump(meta, open(f'{out}/layers.json', 'w'), indent=1)
    # preview
    cm = cv2.applyColorMap((d * 255).astype(np.uint8), cv2.COLORMAP_TURBO)
    cut = np.zeros_like(img)
    pal = [(90, 40, 30), (40, 140, 60), (30, 120, 230), (200, 200, 60)]
    for i in range(L): cut[(d >= bounds[i]) & (d < bounds[i + 1])] = pal[i % 4]
    pv = img.copy()
    if meta['seat']: cv2.drawMarker(pv, (int(meta['seat']['x']), int(meta['seat']['y'])), (255, 0, 255), cv2.MARKER_TRIANGLE_UP, 40, 3)
    cv2.imwrite(f'{out}/preview.jpg', cv2.resize(np.hstack([pv, cm, cut]), (W * 3 // 2, H // 2)))
    print(json.dumps({k: meta[k] for k in ('cuts', 'seat', 'sky_d')}))


if __name__ == '__main__':
    main()
