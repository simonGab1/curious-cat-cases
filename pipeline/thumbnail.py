"""Thumbnail for an episode: one 1080x1920 (9:16) image that works on YouTube Shorts, TikTok and Instagram Reels.

Built from the episode's own painted layers (no new art, no cost): the hook scene (sky, far, ground, near), the
shot's prop or cast member, Hex, and a short title. Laid out for every crop the three platforms apply:

  full 9:16    YouTube Shorts feed, TikTok, Reels player               1080 x 1920
  3:4 band     Instagram profile grid (y 240-1680), TikTok profile grid 1080 x 1440
  4:5 band     Instagram feed (y 285-1635)                              1080 x 1350
  centre 1:1   the title sits inside it (y 420-1500), so no crop cuts it

episode.json may set "thumbnail": {"text": "ROCKS THAT WALK?", "gold": ["WALK"], "shot": 2}. Without it the text
comes from the title and the shot is the first one showing a prop or cast member.

  python pipeline/thumbnail.py <episode dir> [out.jpg]
"""
import json, os, re, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANK = os.path.join(ROOT, 'bank')
W, H = 1080, 1920
GRID = (240, 1680)          # 3:4 crop (Instagram and TikTok profile grids)
TITLE_ZONE = (420, 1500)    # centre square: survives every crop
GOLD = (245, 196, 82)
FONT = os.path.join(ROOT, 'renderer', 'fonts', 'ArchivoBlack-Regular.ttf')
HEX = os.path.join(ROOT, 'renderer', 'assets', 'hexp')


def _index():
    return json.load(open(os.path.join(BANK, 'index.json')))


def _find(idx, eid):
    for sec in idx.values():
        if eid in sec: return os.path.join(BANK, sec[eid]['file'])
    return None


def _full(path):
    im = Image.open(path).convert('RGBA')
    s = max(W / im.width, H / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x, y = (im.width - W) // 2, (im.height - H) // 2
    return im.crop((x, y, x + W, y + H))


def pick_shot(E):
    t = E.get('thumbnail') or {}
    shots = E.get('shots', [])
    if isinstance(t.get('shot'), int) and 0 <= t['shot'] < len(shots): return shots[t['shot']]
    def els(s):
        v = [s.get('prop'), *(s.get('cast') if isinstance(s.get('cast'), list) else [s.get('cast')])]
        return [e for e in v if isinstance(e, dict)]
    cands = [s for s in shots if els(s) and not s.get('hex')]
    low = [s for s in cands if all(e.get('y', 0.8) >= 0.5 for e in els(s))]   # subject below the title area
    return (low or cands or shots)[0]


def title_text(E):
    t = (E.get('thumbnail') or {}).get('text')
    if t: return t.upper()
    # the whole title (the font shrinks to fit 3 lines): cutting it mid-phrase reads badly
    return re.sub(r'#\w+', '', E.get('title', '')).strip().rstrip('.').upper()


def gold_words(E, text):
    g = (E.get('thumbnail') or {}).get('gold')
    if g: return {w.upper().strip('?!.,') for w in g}
    keys = {k.upper() for k in E.get('keywords', [])}
    hits = [w for w in text.split() if w.strip('?!.,') in keys]
    return {hits[0].strip('?!.,')} if hits else {max(text.split(), key=len).strip('?!.,')}


def background(E, shot, idx):
    sc = E['scenes'][shot['scene'].replace('insert:', '')]
    if isinstance(sc, str): sc = {'backdrop': sc}
    canvas = Image.new('RGBA', (W, H), (20, 30, 45, 255))
    for kind in ('backdrop', 'sky', 'far', 'ground', 'near'):
        if sc.get(kind) and _find(idx, sc[kind]):
            canvas.alpha_composite(_full(_find(idx, sc[kind])))
    # the shot's prop or cast member, where the shot puts it (x centre, y foot, h height, as fractions)
    els = []
    for key in ('prop', 'cast'):
        v = shot.get(key)
        els += v if isinstance(v, list) else ([v] if v else [])
    for el in els[:3]:
        p = _find(idx, el['id'])
        if not p: continue
        im = Image.open(p).convert('RGBA')
        h = int(H * min(0.42, max(0.18, el.get('h', 0.25) * 1.25)))   # a little bigger than in the video
        im = im.resize((max(1, int(im.width * h / im.height)), h), Image.LANCZOS)
        cx = el.get('x', 0.5) if len(els) > 1 else min(max(el.get('x', 0.5), 0.28), 0.42)   # left of Hex
        x = int(W * cx - im.width / 2)
        y = int(H * min(el.get('y', 0.8), 0.86) - h)
        y = max(GRID[0] + 40, min(y, GRID[1] - h - 40))               # keep it inside the 3:4 grid crop
        x = max(-im.width // 4, min(x, W - im.width * 3 // 4))
        canvas.alpha_composite(im, (x, y))
    return canvas


def grade(im):
    im = ImageEnhance.Contrast(ImageEnhance.Color(im.convert('RGB')).enhance(1.15)).enhance(1.08)
    # vignette: darker edges pull the eye to the centre
    m = Image.new('L', (W // 8, H // 8), 0)
    ImageDraw.Draw(m).ellipse((-W // 16, -H // 32, W // 8 + W // 16, H // 8 + H // 32), fill=255)
    m = m.filter(ImageFilter.GaussianBlur(18)).resize((W, H), Image.BILINEAR)
    dark = Image.new('RGB', (W, H), (8, 12, 22))
    return Image.composite(im, Image.blend(dark, im, 0.45), m).convert('RGBA')


def hex_cat(height, face='wide'):
    parts = ['shadow', 'body', 'head', 'tip', face if os.path.exists(os.path.join(HEX, face + '.png')) else 'mouth1']
    base = Image.open(os.path.join(HEX, 'body.png')).convert('RGBA')
    cat = Image.new('RGBA', base.size, (0, 0, 0, 0))
    for p in parts:
        f = os.path.join(HEX, p + '.png')
        if os.path.exists(f): cat.alpha_composite(Image.open(f).convert('RGBA'))
    box = cat.getchannel('A').point(lambda v: 255 if v > 20 else 0).getbbox()
    cat = cat.crop(box)
    return cat.resize((int(cat.width * height / cat.height), height), Image.LANCZOS)


def _lines(text, font, maxw, draw):
    words, lines, cur = text.split(), [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if draw.textlength(t, font=font) <= maxw or not cur: cur = t
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines


def draw_title(im, text, gold, top):
    d = ImageDraw.Draw(im)
    maxw = W - 2 * 90                     # side margins: TikTok and Reels put buttons on the right edge
    size = 150
    while True:
        font = ImageFont.truetype(FONT, size)
        lines = _lines(text, font, maxw, d)
        lh = int(size * 1.08)
        if (len(lines) <= 3 and all(d.textlength(l, font=font) <= maxw for l in lines)) or size <= 80: break
        size -= 6
    y = top
    boxes = []
    for line in lines:
        x = (W - d.textlength(line, font=font)) / 2
        for w in line.split(' '):
            col = GOLD if w.strip('?!.,') in gold else (255, 255, 255)
            d.text((x, y), w, font=font, fill=col, stroke_width=max(6, size // 14), stroke_fill=(10, 12, 20))
            x += d.textlength(w + ' ', font=font)
        boxes.append((int((W - d.textlength(line, font=font)) / 2), y, int((W + d.textlength(line, font=font)) / 2), y + lh))
        y += lh
    return (min(b[0] for b in boxes), boxes[0][1], max(b[2] for b in boxes), boxes[-1][3])


def make(ep_dir, out=None):
    E = json.load(open(os.path.join(ep_dir, 'episode.json')))
    idx = _index()
    shot = pick_shot(E)
    im = grade(background(E, shot, idx))
    # a dark band behind the title, so it reads on any painting
    band = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(band).rectangle((0, TITLE_ZONE[0] - 30, W, TITLE_ZONE[0] + 470), fill=(8, 12, 24, 120))
    im.alpha_composite(band.filter(ImageFilter.GaussianBlur(40)))
    text = title_text(E)
    box = draw_title(im, text, gold_words(E, text), TITLE_ZONE[0])
    # Hex, bottom right, inside the 3:4 grid crop, peeking up at the mystery
    cat = hex_cat(560)
    im.alpha_composite(cat, (W - cat.width + 40, GRID[1] - cat.height - 10))
    out = out or os.path.join(ep_dir, 'thumbnail.jpg')
    q = 90
    while True:                           # YouTube takes at most 2 MB
        im.convert('RGB').save(out, quality=q)
        if os.path.getsize(out) < 1_900_000 or q <= 60: break
        q -= 8
    return out, check(box)


def check(box):
    """QA T3: the title must sit inside the centre square, which no platform crops."""
    x0, y0, x1, y1 = box
    ok = y0 >= TITLE_ZONE[0] and y1 <= TITLE_ZONE[1] and x0 >= 40 and x1 <= W - 40
    return {'id': 'T3', 'ok': ok, 'detail': f'title box y {y0}-{y1}, x {x0}-{x1}' + ('' if ok else ': outside the centre square')}


if __name__ == '__main__':
    out, res = make(sys.argv[1].rstrip('/'), sys.argv[2] if len(sys.argv) > 2 else None)
    print(out, res)
