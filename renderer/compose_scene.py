"""Compose a scene from separately painted bank elements (sky / far / ground / near).

usage: python3 compose_scene.py SCENE_JSON OUTDIR
  SCENE_JSON: {"sky": id, "far": id|null, "ground": id|null, "near": id|null}  (ids from bank/index.json "elements")

Writes OUTDIR/layers.json in the same format split_auto.py makes, so the episode renderer treats
an element stack exactly like a split painting, plus:
  layer{i}.png   the element itself (complete, nothing to fill in)
  depth{i}.png   depth for that element, estimated on the composite and extended under nearer layers
  depth_full.png depth of the composite (used to stand cast and props on surfaces)
"""
import cv2, json, numpy as np, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_auto import depth_map, seat

HERE = os.path.dirname(os.path.abspath(__file__))
BANK = os.path.join(HERE, '..', 'bank')
ORDER = ['sky', 'far', 'ground', 'near']


def enc16(d, size):
    q = (np.clip(d, 0, 1) * 65535).astype(np.uint32)
    return cv2.resize(np.dstack([np.zeros_like(q), q & 255, q >> 8]).astype(np.uint8), size, interpolation=cv2.INTER_NEAREST)


def spread(dep, keep, todo):
    """Fill `todo` pixels of dep from the `keep` pixels around them (multi-scale normalized blur)."""
    out = dep.copy(); src = np.where(keep, dep, 0).astype(np.float32); w = keep.astype(np.float32)
    done = keep.copy()
    for k in (9, 31, 91, 271, 811):
        bw = cv2.blur(w, (k, k)); bd = cv2.blur(src, (k, k))
        ok = todo & ~done & (bw > 1e-3)
        out[ok] = bd[ok] / bw[ok]; done |= ok
    out[todo & ~done] = np.median(dep[keep]) if keep.any() else 0.5
    return out


def main():
    spec, out = json.load(open(sys.argv[1])), sys.argv[2]
    os.makedirs(out, exist_ok=True)
    idx = json.load(open(os.path.join(BANK, 'index.json')))['elements']
    els = [(k, spec[k]) for k in ORDER if spec.get(k)]
    imgs = []
    for kind, eid in els:
        im = cv2.imread(os.path.join(BANK, idx[eid]['file']), cv2.IMREAD_UNCHANGED)
        if im.shape[2] == 3: im = np.dstack([im, np.full(im.shape[:2], 255, np.uint8)])
        imgs.append(im)
    H, W = imgs[0].shape[:2]
    imgs = [cv2.resize(i, (W, H), interpolation=cv2.INTER_AREA) if i.shape[:2] != (H, W) else i for i in imgs]
    # composite, back to front
    comp = np.zeros((H, W, 3), np.float32)
    for im in imgs:
        a = im[:, :, 3:4].astype(np.float32) / 255
        comp = comp * (1 - a) + im[:, :, :3].astype(np.float32) * a
    comp = comp.astype(np.uint8)
    cv2.imwrite(os.path.join(out, 'composite.jpg'), comp, [cv2.IMWRITE_JPEG_QUALITY, 92])
    d = depth_map(comp[:, :, ::-1].copy())
    alphas = [im[:, :, 3].astype(np.float32) / 255 for im in imgs]
    # which element is visible at each pixel
    vis = np.zeros((H, W), np.int32)
    for i, a in enumerate(alphas): vis[a > 0.5] = i
    layers, prev_hi = [], 0.0
    for i, ((kind, eid), im) in enumerate(zip(els, imgs)):
        own = (vis == i)
        covered = (alphas[i] > 0.02) & ~own            # parts hidden behind nearer elements
        if kind == 'sky':
            dep = np.zeros((H, W), np.float32); rng = [0.0, 0.05]
        else:
            # depth near an element's outline is blended with whatever is behind it (the estimator blurs edges),
            # so take depth only from well inside the element and spread it out to the outline
            kk = max(7, W // 60) | 1
            core = cv2.erode(own.astype(np.uint8), np.ones((kk, kk), np.uint8)) > 0
            if core.sum() < 200: core = cv2.erode(own.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
            if core.sum() < 50: core = own
            dep = spread(d, core, ~core)
            lo, hi = np.percentile(d[core], [5, 95]) if core.any() else (0.3, 0.6)
            lo = max(lo, prev_hi * 0.6, 0.06); hi = max(hi, lo + 0.05)
            dep = np.clip(dep, lo, hi); rng = [float(lo), float(hi)]; prev_hi = hi
        dep = cv2.GaussianBlur(dep.astype(np.float32), (0, 0), 2.0)
        cv2.imwrite(os.path.join(out, f'layer{i}.png'), im)
        cv2.imwrite(os.path.join(out, f'depth{i}.png'), enc16(dep, (W // 2, H // 2)))
        layers.append({'file': f'layer{i}.png', 'depth': f'depth{i}.png', 'range': rng, 'kind': kind, 'element': eid,
                       'water': bool(idx[eid].get('water')), 'area': float(own.mean())})
    cv2.imwrite(os.path.join(out, 'depth_full.png'), enc16(d, (W // 2, H // 2)))
    hz = float(np.median([idx[e]['horizon'] for _, e in els if idx[e].get('horizon')] or [0.5]))
    # Hex sits only on a layer painted to be sat on (a near frame marked seat:true, or failing that a near
    # frame). Without one there is no seat and the renderer stands him on the ground: taking the ground's top
    # edge as a seat put him on the horizon, a giant head over the mountains (QA C10, eps 006, 009).
    seat_layer = next((i for i in range(len(els) - 1, -1, -1) if idx[els[i][1]].get('seat')), None)
    if seat_layer is None:
        seat_layer = next((i for i in range(len(els) - 1, -1, -1) if els[i][0] == 'near'), 0)
    meta = {'w': W, 'h': H, 'stack': True, 'layers': layers, 'horizon': int(hz * H), 'sky_d': 0.0,
            'water': any(l['water'] for l in layers),
            'seat': seat(alphas[seat_layer], H, W) if seat_layer > 0 else None}
    json.dump(meta, open(os.path.join(out, 'layers.json'), 'w'), indent=1)
    print(json.dumps({'layers': [(l['kind'], [round(r, 3) for r in l['range']]) for l in layers], 'seat': meta['seat']}))


if __name__ == '__main__':
    main()
