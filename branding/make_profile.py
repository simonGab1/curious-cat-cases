"""Channel profile picture: Hex inside a painted blue 'live' ring. Output: profile_800.png (800x800).
usage: python3 make_profile.py HEX_MASTER_PNG SKY_PNG"""
import sys, numpy as np, cv2
from PIL import Image, ImageDraw
HEX, SKY = sys.argv[1], sys.argv[2]
S = 1600; c = S / 2
yy, xx = np.mgrid[0:S, 0:S].astype(np.float32); r = np.hypot(xx - c, yy - c); th = np.arctan2(yy - c, xx - c)
R_OUT, R_RING_IN, R_IMG = 0.495 * S, 0.432 * S, 0.418 * S

def fbm(h, w, octs=6, seed=0):
    g = np.random.default_rng(seed); acc = np.zeros((h, w), np.float32); amp = 1; tot = 0
    for o in range(octs):
        n = 2 ** (o + 2); z = g.random((n, n)).astype(np.float32)
        acc += cv2.resize(z, (w, h), interpolation=cv2.INTER_CUBIC) * amp; tot += amp; amp *= 0.55
    a = acc / tot; return (a - a.min()) / (a.max() - a.min())

# background: painted night sky + warm lamp glow behind Hex
sky = cv2.imread(SKY)[:, :, ::-1]; h, w = sky.shape[:2]
bg = cv2.resize(sky[int(h * 0.05):int(h * 0.05) + w, :w], (S, S), interpolation=cv2.INTER_CUBIC).astype(np.float32) * 0.85
glow = np.exp(-((xx - c) ** 2 + (yy - c * 0.98) ** 2) / (2 * (0.27 * S) ** 2))[..., None]
bg = np.clip(bg + glow * np.array([255, 178, 92], np.float32) * 0.55, 0, 255)

# ring: Hex's hat blue -> royal -> electric 'live' blue, brushed texture, rounded bevel
t = (th + np.pi) / (2 * np.pi)
k = (0.5 + 0.5 * np.cos((t - 0.12) * 2 * np.pi))[..., None]
deep, royal, live = (np.array(v, np.float32) for v in ([30, 46, 122], [47, 84, 190], [88, 168, 255]))
col = np.where(k < 0.5, deep + (royal - deep) * (k / 0.5), royal + (live - royal) * ((k - 0.5) / 0.5))
# seamless brush streaks: sample noise around a circle, stretched across the ring so strokes run along it
N = fbm(1024, 1024, 6, 7); rad = 330 + (r - (R_OUT + R_RING_IN) / 2) * 2.6
streak = cv2.remap(N, (512 + np.cos(th) * rad).astype(np.float32), (512 + np.sin(th) * rad).astype(np.float32), cv2.INTER_LINEAR)
tex = 1 + (streak - 0.5) * 0.42 + (fbm(S, S, 7, 11) - 0.5) * 0.18
mid, half = (R_OUT + R_RING_IN) / 2, (R_OUT - R_RING_IN) / 2
bevel = 1 + 0.22 * np.cos(np.clip((r - mid) / half, -1, 1) * np.pi / 2) - 0.12
ring = np.clip(col * (tex * bevel)[..., None], 0, 255)
wob = (fbm(S, S, 5, 19) - 0.5) * 0.006 * S
ring_a = np.clip((R_OUT + wob - r) / 2.0, 0, 1) * np.clip((r - (R_RING_IN - wob)) / 2.0, 0, 1)
img_a = np.clip((R_IMG - r) / 1.5, 0, 1)
inner = np.clip((R_RING_IN + 2 - r) / 1.5, 0, 1)
rgb = np.array([10, 16, 34], np.float32) * inner[..., None]
alpha = inner.copy()
rgb = rgb * (1 - img_a[..., None]) + bg * img_a[..., None]
rgb = rgb * (1 - ring_a[..., None]) + ring * ring_a[..., None]; alpha = np.maximum(alpha, ring_a)

# Hex: head and chest, big; the hat may break over the ring, the rest stays inside the picture
hexim = Image.open(HEX).convert('RGBA')
sc = 1.3; hw, hh = int(880 * sc), int(1168 * sc); hexim = hexim.resize((hw, hh), Image.LANCZOS)
ox, oy = int(c - hw / 2 + 12), int(S * 0.075)
L = np.zeros((S, S, 4), np.float32)
src = np.array(hexim, np.float32)
y1, x1 = min(S, oy + hh), min(S, ox + hw)
L[oy:y1, max(0, ox):x1] = src[:y1 - oy, max(0, -ox):max(0, -ox) + x1 - max(0, ox)]
clip = np.where(yy < oy + 0.33 * hh, np.clip((R_OUT - 6 - r) / 1.5, 0, 1), img_a)
la = L[..., 3] / 255 * clip
sh = np.roll(np.roll(cv2.GaussianBlur(la, (0, 0), 10), 14, 0), 8, 1)
rgb *= (1 - 0.45 * sh * ring_a)[..., None]
rgb = rgb * (1 - la[..., None]) + L[..., :3] * la[..., None]; alpha = np.maximum(alpha, la)

out = np.dstack([np.clip(rgb, 0, 255), np.clip(alpha * 255, 0, 255)]).astype(np.uint8)
final = Image.fromarray(out, 'RGBA').resize((800, 800), Image.LANCZOS)
final.save('profile_800.png')

def circ(im, s, bgc):
    im = im.resize((s, s), Image.LANCZOS); m = Image.new('L', (s * 4, s * 4), 0)
    ImageDraw.Draw(m).ellipse((0, 0, s * 4 - 1, s * 4 - 1), fill=255); m = m.resize((s, s), Image.LANCZOS)
    a = Image.fromarray(np.minimum(np.array(im.getchannel('A')), np.array(m)))
    b = Image.new('RGB', (s, s), bgc); b.paste(im.convert('RGB'), (0, 0), a); return b
pv = Image.new('RGB', (1160, 800), (15, 15, 15))
pv.paste(circ(final, 800, (15, 15, 15)), (0, 0))
pv.paste(circ(final, 98, (15, 15, 15)), (860, 250))
wbox = Image.new('RGB', (138, 138), (255, 255, 255)); wbox.paste(circ(final, 98, (255, 255, 255)), (20, 20)); pv.paste(wbox, (990, 230))
pv.paste(circ(final, 48, (15, 15, 15)), (880, 450))
pv.save('preview.jpg', quality=90)
print('ok')
