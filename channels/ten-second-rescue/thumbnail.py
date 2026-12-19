"""Ten Second Rescue: vertical Shorts thumbnail (1080x1920) for an episode folder.

Key content sits inside the central 4:5 area that YouTube's home feed crops to.
Uses the scene (room.png), the scared hero (puppy.png) and the four items from <dir>/out/.
Usage: python channels/ten-second-rescue/thumbnail.py <dir> [<out.jpg>]   (run from the repository root)
"""
import json, math, os, sys
import numpy as np, cv2, cairocffi as cairo
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render as R

W, H = 1080, 1920


def make(d, out_path=None):
    o = os.path.join(d, 'out')
    plan = json.load(open(os.path.join(d, 'plan.json')))
    head = plan.get('thumb', ['ONLY 1', 'SAVES HIM?'])
    room = cv2.cvtColor(cv2.imread(os.path.join(o, 'room.png')), cv2.COLOR_BGR2RGB).astype(np.float32)
    s = max(W / room.shape[1], H / room.shape[0])
    room = cv2.resize(room, (int(room.shape[1] * s) + 1, int(room.shape[0] * s) + 1), interpolation=cv2.INTER_AREA)
    x0 = (room.shape[1] - W) // 2
    f = room[:H, x0:x0 + W].copy() * 1.06
    yy = np.linspace(0, 1, H)[:, None, None]; xx = np.linspace(-1, 1, W)[None, :, None]
    f = f * (1 - 0.35 * xx ** 2) * (1 - 0.55 * np.clip((yy - 0.52) / 0.3, 0, 1)) * (1 - 0.4 * np.clip((0.12 - yy) / 0.12, 0, 1))
    hero = R.fit(R.trim(R.load_rgba(os.path.join(o, 'puppy.png'))), 640, 530)
    gl = np.zeros((H, W), np.float32); cv2.circle(gl, (W // 2, 860), 340, 1, -1); gl = cv2.GaussianBlur(gl, (0, 0), 90)[..., None]
    f = f * (1 - 0.3 * gl) + np.array([255, 190, 90]) * 0.3 * gl
    R.over(f, hero, W // 2 - hero.shape[1] // 2, 1085 - hero.shape[0])
    ts, gap, ty = 236, 14, 1105
    tx0 = (W - (4 * ts + 3 * gap)) // 2
    for i in range(4):
        def dr(ctx, i=i):
            R.rounded(ctx, 6, 6, ts, ts, 34)
            ctx.set_source_rgb(*[c / 255 for c in R.PANEL[i]]); ctx.fill_preserve()
            ctx.set_line_width(8); ctx.set_source_rgb(*[c / 255 for c in R.NAVY]); ctx.stroke()
        x = tx0 + i * (ts + gap)
        R.over(f, R.cairo_layer(ts + 12, ts + 12, dr), x - 6, ty - 6)
        it = R.fit(R.trim(R.load_rgba(os.path.join(o, f'item{i + 1}.png'))), ts - 50, ts - 60)
        R.over(f, it, x + ts // 2 - it.shape[1] // 2, ty + ts // 2 - it.shape[0] // 2 + 14)
        R.over(f, R.text_img(str(i + 1), 70, sw=10), x + 8, ty - 4)
    t1 = R.text_img(head[0], 190, fill=(255, 214, 40), sw=16, maxw=W - 60)
    t2 = R.text_img(head[1], 128, fill=(255, 255, 255), sw=14, maxw=W - 60)
    R.over(f, t1, W // 2 - t1.shape[1] // 2, 285)
    R.over(f, t2, W // 2 - t2.shape[1] // 2, 285 + t1.shape[0] - 10)
    def ring(ctx):
        c = 110; ctx.arc(c, c, 100, 0, 2 * math.pi); ctx.set_source_rgb(*[v / 255 for v in R.NAVY]); ctx.fill()
        ctx.set_line_width(20); ctx.set_source_rgb(1, 0.25, 0.2); ctx.arc(c, c, 78, -math.pi / 2, -math.pi / 2 + 2 * math.pi * 0.8); ctx.stroke()
    R.over(f, R.cairo_layer(220, 220, ring), W - 255, 700)
    num = R.text_img('10', 110, sw=0); R.over(f, num, W - 145 - num.shape[1] // 2, 810 - num.shape[0] // 2 - 4)
    t3 = R.text_img('YOU HAVE 10 SECONDS', 72, fill=(255, 255, 255), sw=10, maxw=W - 80)
    R.over(f, t3, W // 2 - t3.shape[1] // 2, ty + ts + 30)
    logo = R.fit(R.load_rgba(os.path.join(R.HERE, 'brand', 'ring.png')), 130, 130); R.over(f, logo, W - 160, 150)
    out_path = out_path or os.path.join(d, 'thumbnail.jpg')
    Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)).save(out_path, quality=88)
    return out_path


if __name__ == '__main__':
    print(make(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None))
