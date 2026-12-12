"""Cut the painted Hex into a paper-cutout rig.

Every output is a full-size RGBA canvas (same size as the padded master), so
layers line up exactly in the renderer. Coordinates are in master pixels.
Outputs (assets/hex/rig/):
  shadow.png   full silhouette (for the drop shadow)
  body.png     chest down, with paper border on its outer edge
  head.png     hat + head + ears + whiskers (minus the hat tip), paper border
  tip.png      the floppy hat tip, paper border
  blink.png    overlay: eyes closed
  wide.png     overlay: eyes 15% bigger
  mouth1.png   overlay: mouth half open
  mouth2.png   overlay: mouth open
  rig.json     size, pivots
"""
import cv2, json, numpy as np, os

SRC = '/home/claude/ccc/assets/hex/hex_master.png'
OUT = os.environ.get('OUT', '/home/claude/ccc/assets/hex/rig')
os.makedirs(OUT, exist_ok=True)
PAD = 24
BORDER = int(os.environ.get('BORDER', 13))
PAPER = (215, 234, 243)  # BGR of #f3ead7

m = cv2.imread(SRC, cv2.IMREAD_UNCHANGED)
m = cv2.copyMakeBorder(m, PAD, PAD, PAD, PAD, cv2.BORDER_CONSTANT, value=(0, 0, 0, 0))
H, W = m.shape[:2]
P = lambda x, y: (x + PAD, y + PAD)
alpha = m[:, :, 3].astype(np.float32) / 255
yy, xx = np.mgrid[0:H, 0:W]

# ---------- region masks (soft) ----------
neck_x0, neck_x1 = P(270, 0)[0], P(610, 0)[0]
in_neck = (xx > neck_x0) & (xx < neck_x1)
y_seam0, y_seam1 = P(0, 700)[1], P(0, 742)[1]
head_w = np.ones((H, W), np.float32)
ramp = np.clip((y_seam1 - yy) / (y_seam1 - y_seam0), 0, 1)
head_w = np.where(in_neck, ramp, (yy < P(0, 722)[1]).astype(np.float32))
body_w = np.where(in_neck, (yy >= P(0, 694)[1]).astype(np.float32), (yy >= P(0, 722)[1]).astype(np.float32))

# hat tip: hat pixels left of the cone, above the brim
tip_poly = np.array([P(0, 0), P(246, 0), P(262, 70), P(238, 150), P(196, 215), P(150, 300), P(120, 345), P(0, 345)], np.int32)
tip_mask = np.zeros((H, W), np.uint8); cv2.fillPoly(tip_mask, [tip_poly], 255)
tip_soft = cv2.GaussianBlur(tip_mask, (0, 0), 5).astype(np.float32) / 255
head_w = head_w * (1 - tip_soft)
tip_w = tip_soft


def layer(weight, border=True, seam_cut=None):
    a = (alpha * weight)
    rgba = m.copy()
    out = np.zeros((H, W, 4), np.uint8)
    if border:
        hard = (a > 0.5).astype(np.uint8) * 255
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (BORDER * 2 + 1, BORDER * 2 + 1))
        dil = cv2.dilate(hard, k)
        dil = cv2.GaussianBlur(dil, (0, 0), 1.2)
        if seam_cut is not None:
            dil = (dil.astype(np.float32) * (1 - seam_cut)).astype(np.uint8)
        out[:, :, :3] = PAPER
        out[:, :, 3] = dil
    # composite art over the border
    fa = a[..., None]
    out_rgb = out[:, :, :3].astype(np.float32) * (out[:, :, 3:4] / 255) * (1 - fa) + rgba[:, :, :3].astype(np.float32) * fa
    out_a = np.maximum(out[:, :, 3] / 255 * (1 - a) + a, 0)
    res = np.zeros((H, W, 4), np.uint8)
    nz = out_a > 1e-4
    res[:, :, :3] = np.where(nz[..., None], out_rgb / np.maximum(out_a, 1e-4)[..., None], 0).clip(0, 255)
    res[:, :, 3] = (out_a * 255).clip(0, 255)
    return res

# seams: no paper border where layers meet
seam_head = ((in_neck) & (yy > P(0, 690)[1])).astype(np.float32)
seam_body = ((in_neck) & (yy < P(0, 750)[1])).astype(np.float32)
tip_joint = cv2.GaussianBlur(((xx > P(205, 0)[0]) & (yy < P(0, 260)[1])).astype(np.uint8) * 255, (0, 0), 6).astype(np.float32) / 255
cv2.imwrite(f'{OUT}/body.png', layer(body_w, seam_cut=seam_body))
cv2.imwrite(f'{OUT}/head.png', layer(head_w, seam_cut=seam_head))
cv2.imwrite(f'{OUT}/tip.png', layer(tip_w, seam_cut=tip_joint * (1 - (xx < P(150, 0)[0]))))
sh = np.zeros((H, W, 4), np.uint8); sh[:, :, 3] = cv2.dilate((alpha > 0.5).astype(np.uint8) * 255, np.ones((max(1, BORDER * 2), max(1, BORDER * 2)), np.uint8))
cv2.imwrite(f'{OUT}/shadow.png', sh)

# ---------- face overlays ----------
b, g, r = [m[:, :, i].astype(int) for i in range(3)]
yellow = ((r > 170) & (g > 100) & (b < 110) & (r - b > 100) & (alpha > 0.8)).astype(np.uint8)
eyes = []
for (x0, y0, x1, y1) in [(245, 470, 415, 600), (485, 440, 640, 572)]:
    X0, Y0 = P(x0, y0); X1, Y1 = P(x1, y1)
    sub = yellow[Y0:Y1, X0:X1]
    pts = cv2.findNonZero(sub)
    hull = cv2.convexHull(pts) + np.array([X0, Y0])
    mask = np.zeros((H, W), np.uint8); cv2.fillPoly(mask, [hull], 255)
    mask = cv2.dilate(mask, np.ones((7, 7), np.uint8))
    eyes.append((hull, mask))

def overlay_from(img_bgr, mask_soft):
    o = np.zeros((H, W, 4), np.uint8)
    o[:, :, :3] = img_bgr
    o[:, :, 3] = (mask_soft * 255).clip(0, 255).astype(np.uint8)
    return o

# blink: cover each eye with real fur (tiled from the forehead), then a closed-lid crease
base = m[:, :, :3].copy()
fx0, fy0 = P(408, 478); fx1, fy1 = P(478, 545)
fur_src = base[fy0:fy1, fx0:fx1]
def fur_patch(h, w):
    tile = np.block([[fur_src, fur_src[:, ::-1]], [fur_src[::-1], fur_src[::-1, ::-1]]]) if False else None
    t = np.concatenate([fur_src, fur_src[:, ::-1]], 1); t = np.concatenate([t, t[::-1]], 0)
    reps = (h // t.shape[0] + 1, w // t.shape[1] + 1, 1)
    return np.tile(t, reps)[:h, :w]
inp = base.copy(); eye_soft = np.zeros((H, W), np.float32)
for hull, mask in eyes:
    (ecx, ecy), (ew, eh), ang = cv2.fitEllipse(hull)
    em = np.zeros((H, W), np.uint8)
    cv2.ellipse(em, ((ecx, ecy - eh * 0.06), (ew * 1.3, eh * 1.45), ang), 255, -1, cv2.LINE_AA)
    x, y, w, h = cv2.boundingRect(em)
    ring = cv2.dilate(em, np.ones((15, 15), np.uint8)) - em
    ring_mean = np.array([np.median(base[:, :, c][ring > 0]) for c in range(3)])
    p = fur_patch(h, w).astype(np.float32)
    p = p - p.reshape(-1, 3).mean(0) + ring_mean * 0.82
    region = inp[y:y + h, x:x + w].astype(np.float32)
    k = cv2.GaussianBlur(em, (0, 0), 2.5)[y:y + h, x:x + w, None].astype(np.float32) / 255
    inp[y:y + h, x:x + w] = (p * k + region * (1 - k)).clip(0, 255).astype(np.uint8)
    eye_soft = np.maximum(eye_soft, cv2.GaussianBlur(em, (0, 0), 2.5).astype(np.float32) / 255)
    # closed lid: a soft dark crease curving down, with a faint highlight above and two little lashes
    pts = np.array([(int(ecx + (t - 0.5) * ew * 0.95), int(ecy + eh * 0.08 + (0.25 - (t - 0.5) ** 2) * eh * 0.42)) for t in np.linspace(0, 1, 30)], np.int32)
    cv2.polylines(inp, [pts], False, (16, 12, 14), max(5, int(eh * 0.075)), cv2.LINE_AA)
    cv2.polylines(inp, [pts - np.array([0, int(eh * 0.07)])], False, (78, 70, 76), 2, cv2.LINE_AA)
    for t, d in ((0.12, -1), (0.88, 1)):
        px_, py_ = pts[int(t * 29)]
        cv2.line(inp, (int(px_), int(py_)), (int(px_ + d * ew * 0.07), int(py_ - eh * 0.1)), (16, 12, 14), 3, cv2.LINE_AA)
cv2.imwrite(f'{OUT}/blink.png', overlay_from(inp, eye_soft))

# wide: scale each eye region 1.15 about its centre
wide = base.copy(); wide_mask = np.zeros((H, W), np.float32)
for hull, mask in eyes:
    x, y, w, h = cv2.boundingRect(hull)
    cx, cy = x + w / 2, y + h / 2
    M = cv2.getRotationMatrix2D((cx, cy), 0, 1.15)
    warped = cv2.warpAffine(base, M, (W, H), flags=cv2.INTER_CUBIC)
    wmask = cv2.warpAffine(mask, M, (W, H))
    wsoft = cv2.GaussianBlur(wmask, (0, 0), 3).astype(np.float32) / 255
    wide = (warped * wsoft[..., None] + wide * (1 - wsoft[..., None])).astype(np.uint8)
    wide_mask = np.maximum(wide_mask, wsoft)
cv2.imwrite(f'{OUT}/wide.png', overlay_from(wide, wide_mask))

# mouths: open the area between the :3 curves; keep the original curves and fangs on top
fangs = np.zeros((H, W), np.uint8)
for (x0, y0, x1, y1) in ((417, 609, 434, 630), (497, 601, 514, 622)):
    X0, Y0 = P(x0, y0); X1, Y1 = P(x1, y1)
    sub = base[Y0:Y1, X0:X1].astype(int)
    fangs[Y0:Y1, X0:X1] = ((sub.sum(2) > 420)).astype(np.uint8) * 255
fangs = cv2.dilate(fangs, np.ones((2, 2), np.uint8))
for lvl, hh in ((1, 13), (2, 26)):
    img = base.copy(); msk = np.zeros((H, W), np.uint8)
    cx, top = P(465, 603)
    poly = np.array([(cx - 40, top), (cx + 40, top - 4), (cx + 30, top + hh * 0.75), (cx, top + hh), (cx - 30, top + hh * 0.8)], np.int32)
    cv2.fillPoly(msk, [poly], 255, cv2.LINE_AA)
    msk = cv2.GaussianBlur(msk, (0, 0), 1.5)
    hard = (msk > 100).astype(np.uint8)
    img[hard > 0] = (40, 22, 48)
    inner = cv2.erode(hard, np.ones((4, 4), np.uint8))
    img[inner > 0] = (62, 34, 98)
    tongue = np.zeros((H, W), np.uint8)
    cv2.ellipse(tongue, (cx + 2, top + int(hh * 0.95)), (24, max(4, hh // 3)), 0, 180, 360, 255, -1, cv2.LINE_AA)
    img[(tongue > 0) & (inner > 0)] = (122, 104, 214)
    img[fangs > 0] = base[fangs > 0]
    # redraw the :3 lip line over the top edge
    lip = (base.sum(2) < 110) & (yy > top - 12) & (yy < top + 4) & (xx > cx - 70) & (xx < cx + 70)
    img[lip] = base[lip]
    soft = np.maximum(msk.astype(np.float32) / 255, (fangs > 0).astype(np.float32))
    soft = np.maximum(soft, lip.astype(np.float32) * (msk > 0))
    cv2.imwrite(f'{OUT}/mouth{lvl}.png', overlay_from(img, soft))

json.dump({'w': W, 'h': H, 'pad': PAD, 'neck': list(P(440, 712)), 'tip': list(P(244, 110))}, open(f'{OUT}/rig.json', 'w'))
print('rig ->', OUT, W, H)
