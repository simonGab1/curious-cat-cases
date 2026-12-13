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

TITLE = ImageFont.truetype('/home/claude/curious-cat-cases/renderer/fonts/ArchivoBlack-Regular.ttf', 100)
TAG = ImageFont.truetype('/usr/share/fonts/opentype/inter/InterDisplay-Medium.otf', 40)
words = [('CURIOUS ', (243, 234, 215)), ('CAT ', (255, 181, 71)), ('CASES', (243, 234, 215))]
d = ImageDraw.Draw(img)
tw = sum(d.textlength(w, font=TITLE) for w, _ in words)
tag = 'Strange cases, solved by a cat in a hat'
gw = d.textlength(tag, font=TAG)
hex_h = 400
hexim = Image.open(HEX).convert('RGBA'); hexim = hexim.resize((round(hexim.width * hex_h / hexim.height), hex_h), Image.LANCZOS)
gap = 34
block = tw + gap + hexim.width
x0 = W // 2 - block // 2
ty = H // 2 - 92
# title with a painted-poster shadow and outline
shadow = Image.new('RGBA', img.size, (0, 0, 0, 0)); sd = ImageDraw.Draw(shadow)
x = x0
for w, col in words:
    sd.text((x + 8, ty + 10), w, font=TITLE, fill=(4, 10, 22, 200)); x += d.textlength(w, font=TITLE)
img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(10)))
d = ImageDraw.Draw(img)
x = x0
for w, col in words:
    d.text((x, ty), w, font=TITLE, fill=col, stroke_width=6, stroke_fill=(10, 22, 40)); x += d.textlength(w, font=TITLE)
# warm glow under CAT
glow = Image.new('RGBA', img.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
cx = x0 + d.textlength('CURIOUS ', font=TITLE)
gd.text((cx, ty), 'CAT', font=TITLE, fill=(255, 170, 60, 150))
img = Image.alpha_composite(glow.filter(ImageFilter.GaussianBlur(18)), img)
d = ImageDraw.Draw(img)
d.text((x0 + (tw - gw) / 2, ty + 138), tag, font=TAG, fill=(207, 230, 223), stroke_width=3, stroke_fill=(10, 22, 40))
# Hex at the right end of the title, sitting in the safe strip
hx, hy = int(x0 + tw + gap), H // 2 - hex_h // 2 + 6
hs = Image.new('RGBA', img.size, (0, 0, 0, 0)); hs.paste((0, 0, 0, 150), (hx + 14, hy + 18), hexim.getchannel('A'))
img.alpha_composite(hs.filter(ImageFilter.GaussianBlur(14)))
img.alpha_composite(hexim, (hx, hy))
out = img.convert('RGB'); out.save('banner_2560x1440.jpg', quality=93)
# preview with the safe area and the TV/desktop/phone crops outlined
pv = out.copy(); pd = ImageDraw.Draw(pv)
pd.rectangle(SAFE, outline=(255, 60, 60), width=6)
pd.rectangle((0, H // 2 - 211, W, H // 2 + 211), outline=(255, 220, 0), width=4)   # desktop shows the full width of this strip
pv.resize((1280, 720), Image.LANCZOS).save('banner_preview.jpg', quality=88)
print('block', int(block), 'safe w 1546; title', int(tw), 'hex', hexim.size)
