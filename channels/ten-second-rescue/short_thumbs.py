"""Tall 2160x3840 thumbnails for the Gary Shorts: python short_thumbs.py  -> long003-gary-ship/shorts/thumbs/ and /home/claude/outputs"""
import os
from PIL import Image, ImageDraw, ImageFont, ImageEnhance
D = 'long003-gary-ship/shorts'; W, H = 2160, 3840; Y, WH, N = (255, 214, 40), (255, 255, 255), (18, 24, 60)
# name: picture, crop centre x, y, zoom, [(line, colour, y centre, max width)]
T = {'four-doors': ('doors_1', .56, .55, 1.2, [('WHICH', WH, 480, 1450), ('DOOR?', Y, 920, 1700)]),
     'kitchen-fire': ('kitchen_scene', .58, .40, 1.35, [('BACON', WH, 2960, 1330), ('FIRE!', Y, 3340, 1180)]),
     'thirsty': ('raft_scene', .34, .47, 1.75, [('SO', WH, 470, 640), ('THIRSTY!', Y, 940, 1900)]),
     'cliffhanger': ('cliff_bear', .5, .5, 1.03, [('LAST', WH, 1440, 1050), ('LIFE!', Y, 1840, 1080)])}
os.makedirs(D + '/thumbs', exist_ok=True)
for k, (p, cx, cy, z, lines) in T.items():
    im = Image.open(f'{D}/raw/{p}.jpg').convert('RGB'); w, h = im.size; cw = w / z; ch = cw * H / W
    x = min(max(cx * w - cw / 2, 0), w - cw); y = min(max(cy * h - ch / 2, 0), h - ch)
    im = im.resize((W, H), Image.LANCZOS, box=(x, y, x + cw, y + ch)); im = ImageEnhance.Color(ImageEnhance.Brightness(im).enhance(1.08)).enhance(1.15); d = ImageDraw.Draw(im)
    L = []
    for t, c, cyy, mw in lines:
        z2 = 560
        while ImageFont.truetype('brand/LilitaOne.ttf', z2).getlength(t) > mw: z2 -= 10
        L.append((t, c, cyy, ImageFont.truetype('brand/LilitaOne.ttf', z2)))
    for t, c, q, f in L: d.text((W / 2, q + 20), t, font=f, fill=N, anchor='mm', stroke_width=50, stroke_fill=N)   # every outline first, so no line cuts into another
    for t, c, q, f in L: d.text((W / 2, q), t, font=f, fill=c, anchor='mm')
    im.save(f'{D}/thumbs/{k}.jpg', quality=90); im.save(f'/home/claude/outputs/gary-short-{k}-thumbnail.jpg', quality=90)
s = Image.new('RGB', (2740, 1280))
for i, k in enumerate(T):
    a = Image.open(f'{D}/thumbs/{k}.jpg'); s.paste(a.resize((620, 1102)), (i * 640, 0)); s.paste(a.resize((90, 160)), (2580, i * 180))
s.save('/tmp/t.jpg')
