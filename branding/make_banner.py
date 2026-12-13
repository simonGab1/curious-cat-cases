"""Channel banner 2560x1440: painted panorama, title + tagline + Hex inside YouTube's phone-safe strip.
usage: python3 make_banner.py BG_PNG HEX_MASTER_PNG"""
import sys, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
BG, HEX = sys.argv[1], sys.argv[2]
W, H = 2560, 1440
SAFE = (W // 2 - 773, H // 2 - 211, W // 2 + 773, H // 2 + 211)       # 1546 x 423, visible on every device
bg = Image.open(BG).convert('RGB')
s = max(W / bg.width, H / bg.height); bg = bg.resize((round(bg.width * s), round(bg.height * s)), Image.LANCZOS)
bg = bg.crop(((bg.width - W) // 2, (bg.height - H) // 2, (bg.width - W) // 2 + W, (bg.height - H) // 2 + H))
a = np.array(bg).astype(np.float32)
# soft dark band behind the text so the title reads on any screen
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
band = np.exp(-((yy - H / 2) / 260) ** 2) * np.exp(-((xx - (W / 2 - 160)) / 900) ** 2)
a *= (1 - 0.42 * band)[..., None]
img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGBA')

import os
FONT = os.environ.get('TITLE_FONT', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts', 'MysteryQuest-Regular.ttf'))
OUT = os.environ.get('OUT', 'banner_2560x1440.jpg')
TAG = ImageFont.truetype('/usr/share/fonts/opentype/inter/InterDisplay-Medium.otf', 40)
words = [('CURIOUS ', (243, 234, 215)), ('CAT ', (255, 181, 71)), ('CASES', (243, 234, 215))]
d = ImageDraw.Draw(img)
LINES = [[('CURIOUS ', 0), ('CAT ', 1), ('CASES', 0)]] if os.environ.get('LINES', '1') == '1' else [[('CURIOUS', 0)], [('CAT ', 1), ('CASES', 0)]]
hex_h = int(os.environ.get('HEX_H', 410)); gap = 40
TRACK = float(os.environ.get('TRACK', 0.10))     # extra space between letters, as a fraction of the font size
def tlen(w, f): return sum(d.textlength(ch, font=f) + TRACK * f.size for ch in w) - (TRACK * f.size if w and not w.endswith(' ') else 0)
hex_w = round(Image.open(HEX).width * hex_h / Image.open(HEX).height)
size = 260
while True:   # largest title that, with Hex beside it, fits the 1546 x 423 safe strip
    TITLE = ImageFont.truetype(FONT, size)
    asc, desc = TITLE.getmetrics(); lh = int((asc + desc) * 0.9)
    widths = [sum(tlen(w, TITLE) for w, _ in ln) for ln in LINES]
    tw = max(widths); th = lh * len(LINES)
    if tw + gap + hex_w <= 1510 and th <= 400: break
    size -= 2
hexim = Image.open(HEX).convert('RGBA'); hexim = hexim.resize((hex_w, hex_h), Image.LANCZOS)
block = tw + gap + hex_w
x0 = W // 2 - block // 2
ty0 = H // 2 - th // 2 - int(desc * 0.25)
M = Image.new('L', img.size, 0); md = ImageDraw.Draw(M)
hot = Image.new('L', img.size, 0); hd = ImageDraw.Draw(hot)
for li, ln in enumerate(LINES):
    x = x0 + (tw - widths[li]) / 2; y = ty0 + li * lh
    for w, accent in ln:
        for ch in w:
            md.text((x, y), ch, font=TITLE, fill=255)
            if accent: hd.text((x, y), ch, font=TITLE, fill=255)
            x += d.textlength(ch, font=TITLE) + TRACK * TITLE.size
BOLD = int(os.environ.get('BOLD', 0))     # fatten thin fonts (not an outline: the letters themselves grow)
if BOLD:
    M = M.filter(ImageFilter.MaxFilter(2 * BOLD + 1)); hot = hot.filter(ImageFilter.MaxFilter(2 * BOLD + 1))
mA = np.array(M).astype(np.float32) / 255; hA = np.array(hot).astype(np.float32) / 255
base = np.array(img).astype(np.float32)
ys = np.arange(H)[:, None].astype(np.float32)
# gradient runs top->bottom within each line
k = np.zeros((H, 1), np.float32)
for li in range(len(LINES)):
    top = ty0 + li * lh + 0.2 * (asc + desc); bot = ty0 + li * lh + 0.95 * (asc + desc)
    sel = (ys >= ty0 + li * lh) & (ys < ty0 + (li + 1) * lh + 10)
    k = np.where(sel, np.clip((ys - top) / (bot - top), 0, 1), k)
k = k[:, :, None]
sh = cv2.GaussianBlur(np.roll(np.roll(mA, 14, 0), 9, 1), (0, 0), 11)
base[..., :3] *= (1 - 0.6 * sh)[..., None]
c1, c2, c3 = np.array([255, 236, 178.]), np.array([238, 172, 70.]), np.array([150, 86, 34.])
grad = np.where(k < 0.55, c1 + (c2 - c1) * (k / 0.55), c2 + (c3 - c2) * ((k - 0.55) / 0.45))
grad = np.broadcast_to(grad, (H, W, 3)).copy()
grad += ((cv2.resize(np.random.default_rng(5).random((H // 6, W // 6)).astype(np.float32), (W, H)) - 0.5) * 26)[..., None]
grad += np.clip(mA - np.roll(mA, 3, 0), 0, 1)[..., None] * 60
grad -= np.clip(mA - np.roll(mA, -3, 0), 0, 1)[..., None] * 70
# CAT: a warmer, brighter gold with a faint glow so the accent still reads
grad = grad * (1 - hA[..., None]) + np.clip(grad * np.array([1.0, 0.93, 0.7]) + 18, 0, 255) * hA[..., None]
glow = cv2.GaussianBlur(hA, (0, 0), 22)
base[..., :3] = 255 - (255 - base[..., :3]) * (1 - (glow * 0.45)[..., None] * np.array([1.0, 0.7, 0.3]))
base[..., :3] = base[..., :3] * (1 - mA[..., None]) + np.clip(grad, 0, 255) * mA[..., None]
img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), 'RGBA')
# Hex at the right end of the title, sitting in the safe strip
hx, hy = int(x0 + tw + gap), H // 2 - hex_h // 2 + 6
hs = Image.new('RGBA', img.size, (0, 0, 0, 0)); hs.paste((0, 0, 0, 150), (hx + 14, hy + 18), hexim.getchannel('A'))
img.alpha_composite(hs.filter(ImageFilter.GaussianBlur(14)))
img.alpha_composite(hexim, (hx, hy))
out = img.convert('RGB'); out.save(OUT, quality=93)
# preview with the safe area and the TV/desktop/phone crops outlined
pv = out.copy(); pd = ImageDraw.Draw(pv)
pd.rectangle(SAFE, outline=(255, 60, 60), width=6)
pd.rectangle((0, H // 2 - 211, W, H // 2 + 211), outline=(255, 220, 0), width=4)   # desktop shows the full width of this strip
pv.resize((1280, 720), Image.LANCZOS).save(OUT.replace('.jpg', '_preview.jpg'), quality=88)
print(os.path.basename(FONT), 'size', size, 'block', int(block))
