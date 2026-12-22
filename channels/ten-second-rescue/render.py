"""Ten Second Rescue: render one puzzle Short (1080x1920, 30 fps) from an episode folder.

Inputs in <dir>/out/ (from make_assets.py): room.png, puppy.png (hero cutout), item1-4.png, <line>.mp3/.json.
Layout (fixed for every video): danger scene on top, four numbered panels below, countdown ring on the seam.
Timeline: hook -> 10 s countdown (items named, tease, "three, two, one") -> reveal -> win line.
Usage: python channels/ten-second-rescue/render.py channels/ten-second-rescue/test001 out.mp4
"""
import json, math, os, subprocess, sys, wave
import numpy as np, cv2, cairocffi as cairo
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
SEAM = 960
NAVY = (27, 35, 64); PANEL = [(255, 107, 91), (255, 201, 60), (63, 169, 245), (61, 217, 164)]
HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, 'brand', 'LilitaOne.ttf')
SR = 44100
rng = np.random.default_rng(7)


# ---------- audio ----------
def mp3_to_pcm(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768


def words(align, offset):
    """Group ElevenLabs character timings into (word, start, end)."""
    ch, st, en = align['characters'], align['character_start_times_seconds'], align['character_end_times_seconds']
    out, cur, s = [], '', None
    for c, a, b in zip(ch, st, en):
        if c.isspace():
            if cur: out.append((cur, s + offset, e + offset)); cur = ''
            continue
        if not cur: s = a
        cur += c; e = b
    if cur: out.append((cur, s + offset, e + offset))
    return out


def tone(freqs, dur, decay, vol):
    t = np.arange(int(SR * dur)) / SR
    x = sum(np.sin(2 * np.pi * f * t) for f in freqs) / len(freqs)
    return (x * np.exp(-t * decay) * vol).astype(np.float32)


def sfx_tick(loud=False):
    t = np.arange(int(SR * 0.06)) / SR
    x = np.sin(2 * np.pi * (2400 if loud else 1800) * t) * np.exp(-t * 90)
    x += rng.normal(0, 0.3, t.size) * np.exp(-t * 300)
    return (x * (0.55 if loud else 0.32)).astype(np.float32)


def sfx_pop():
    t = np.arange(int(SR * 0.18)) / SR
    f = 500 + 900 * t / 0.18
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 22) * 0.25).astype(np.float32)


def sfx_win():
    out = np.zeros(int(SR * 1.4), np.float32)
    for i, f in enumerate([523, 659, 784, 1047]):
        n = tone([f, f * 2], 0.9, 4, 0.22); o = int(i * 0.09 * SR); out[o:o + n.size] += n
    return out


def sfx_buzz_in():
    t = np.arange(int(SR * 0.5)) / SR
    return (np.sin(2 * np.pi * 220 * t) * 0.0 + rng.normal(0, 1, t.size) * np.exp(-t * 8) * 0.08).astype(np.float32)


def crackle(dur):
    n = int(SR * dur)
    b = rng.normal(0, 1, n).astype(np.float32)
    b = np.convolve(b, np.ones(40) / 40, mode='same') * 0.6          # low rumble
    pops = np.zeros(n, np.float32)
    for p in rng.integers(0, n - 800, int(dur * 9)):
        pops[p:p + 400] += rng.normal(0, 1, 400) * np.exp(-np.arange(400) / 60) * rng.uniform(0.2, 0.7)
    return (b * 0.05 + pops * 0.06)


# ---------- drawing helpers ----------
def load_rgba(path):
    return cv2.cvtColor(cv2.imread(path, cv2.IMREAD_UNCHANGED), cv2.COLOR_BGRA2RGBA)


def trim(im):
    a = im[..., 3] > 10
    ys, xs = np.nonzero(a)
    return im[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def fit(im, w, h):
    s = min(w / im.shape[1], h / im.shape[0])
    return cv2.resize(im, (max(1, int(im.shape[1] * s)), max(1, int(im.shape[0] * s))), interpolation=cv2.INTER_AREA)


def over(dst, src, x, y, alpha=1.0):
    """Alpha-composite RGBA src onto RGB float dst at top-left (x, y)."""
    h, w = src.shape[:2]
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, dst.shape[1]), min(y + h, dst.shape[0])
    if x1 <= x0 or y1 <= y0: return
    s = src[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float32)
    a = s[..., 3:4] / 255 * alpha
    dst[y0:y1, x0:x1] = dst[y0:y1, x0:x1] * (1 - a) + s[..., :3] * a


def transform(im, scale, angle):
    h, w = im.shape[:2]
    M = cv2.getRotationMatrix2D((w / 2, h / 2), angle, scale)
    nw, nh = int(w * scale * 1.15) + 4, int(h * scale * 1.15) + 4
    M[0, 2] += nw / 2 - w / 2; M[1, 2] += nh / 2 - h / 2
    return cv2.warpAffine(im, M, (nw, nh), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))


def cairo_layer(w, h, draw):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    ctx = cairo.Context(surf); draw(ctx)
    a = np.ndarray((h, w, 4), np.uint8, surf.get_data()).copy()
    rgba = a[..., [2, 1, 0, 3]].astype(np.float32)
    al = rgba[..., 3:4] / 255
    rgba[..., :3] = np.where(al > 0, rgba[..., :3] / np.maximum(al, 1e-6), 0)   # un-premultiply
    return np.clip(rgba, 0, 255).astype(np.uint8)


def rounded(ctx, x, y, w, h, r):
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0); ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi); ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


def text_img(txt, size, fill=(255, 255, 255), stroke=NAVY, sw=10, maxw=None):
    f = ImageFont.truetype(FONT, size)
    while maxw and f.getbbox(txt, stroke_width=sw)[2] > maxw and size > 30:
        size -= 4; f = ImageFont.truetype(FONT, size)
    b = f.getbbox(txt, stroke_width=sw)
    im = Image.new('RGBA', (b[2] - b[0] + 8, b[3] - b[1] + 8), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((4 - b[0], 4 - b[1]), txt, font=f, fill=fill + (255,), stroke_width=sw, stroke_fill=stroke + (255,))
    return np.array(im)


def ease_out_back(t):
    t = min(max(t, 0), 1); c = 1.7
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2


def smooth(t): t = min(max(t, 0), 1); return t * t * (3 - 2 * t)


# ---------- main ----------
# plan keys used here: answer, item_words (4 words Emma says, to time each panel's highlight),
# fx (danger effect: fire | heat | snow | space | wind | flop | sink | none), lines (hook, items, tease, count, reveal, win).
def main(d, out_mp4):
    plan = json.load(open(os.path.join(d, 'plan.json')))
    o = os.path.join(d, 'out')
    answer = plan['answer']
    fx = plan.get('fx', 'fire')

    # --- voice timeline: the countdown starts at once; the hook plays over its first second ---
    clips = {ln['id']: mp3_to_pcm(os.path.join(o, ln['id'] + '.mp3')) for ln in plan['lines']}
    aligns = {ln['id']: json.load(open(os.path.join(o, ln['id'] + '.json'))) for ln in plan['lines']}
    dur = {k: v.size / SR for k, v in clips.items()}
    C0 = 0.15
    T = {'hook': 0.1}
    T['items'] = T['hook'] + dur['hook'] + 0.15
    T['count'] = C0 + 10 - dur['count'] + 0.05          # "three, two, one" ends as the ring empties
    if 'tease' in dur:
        gap = T['count'] - (T['items'] + dur['items'])
        if gap > dur['tease'] + 0.4:
            T['tease'] = T['items'] + dur['items'] + (gap - dur['tease']) / 2
    if T['items'] + dur['items'] > T['count'] - 0.15:   # a long item list wins over "three, two, one" (the ticks stay)
        T.pop('count')
    REVEAL = C0 + 10
    T['reveal'] = REVEAL + 0.35
    T['win'] = T['reveal'] + dur['reveal'] + 0.2
    END = T['win'] + dur['win'] + 0.75
    LOOP = 0.35                                          # last frames blend back into frame 0, so the Short loops
    N = int(END * FPS)

    cap = []
    for k, t in T.items():
        cap += [(w, s, e, k) for w, s, e in words(aligns[k], t)]
    keys = [w.lower() for w in plan.get('item_words', [])]
    hl = []                                              # when each item is named
    iw = [w for w in cap if w[3] == 'items']
    for j in range(4):
        m = [s for w, s, e, _ in iw if j < len(keys) and w.lower().strip('.,?!') == keys[j]]
        hl.append(m[0] - 0.1 if m else T['items'] + 0.3 + j * 1.1)

    # --- audio mix ---
    mix = np.zeros(int((END + 1) * SR), np.float32)
    def put(x, t, g=1.0):
        i = int(t * SR); mix[i:i + x.size] += x[:max(0, mix.size - i)] * g
    for k, t in T.items(): put(clips[k], t, 1.0)
    if fx == 'fire':
        bed = crackle(REVEAL + 0.5); bed[-int(0.5 * SR):] *= np.linspace(1, 0, int(0.5 * SR)); put(bed, 0)
    elif fx in ('wind', 'space', 'heat', 'snow'):
        n = int((REVEAL + 0.5) * SR); b = rng.normal(0, 1, n).astype(np.float32)
        b = np.convolve(b, np.ones(120) / 120, mode='same') * (0.5 if fx in ('wind', 'snow') else 0.25)
        b[-int(0.5 * SR):] *= np.linspace(1, 0, int(0.5 * SR)); put(b, 0)
    for s_ in range(10):
        put(sfx_tick(loud=s_ >= 7), C0 + s_, 1.0)
    for t in hl: put(sfx_pop() * 0.8, t)
    put(sfx_win(), REVEAL)
    mix = mix[:int(END * SR)]
    fade = int(0.25 * SR); mix[-fade:] *= np.linspace(1, 0, fade)
    mix = mix / max(1.0, np.abs(mix).max() / 0.95)
    wav = out_mp4 + '.wav'
    with wave.open(wav, 'wb') as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes((mix * 32767).astype(np.int16).tobytes())

    # --- static layers ---
    room = cv2.cvtColor(cv2.imread(os.path.join(o, 'room.png')), cv2.COLOR_BGR2RGB)
    sc0 = max(W * 1.06 / room.shape[1], SEAM * 1.06 / room.shape[0])
    room = cv2.resize(room, (int(room.shape[1] * sc0), int(room.shape[0] * sc0)), interpolation=cv2.INTER_AREA).astype(np.float32)
    out_room = room
    if fx == 'fire':                                     # put the painted flames out after the reveal
        hsv = cv2.cvtColor(np.clip(room, 0, 255).astype(np.uint8), cv2.COLOR_RGB2HSV)
        fm = ((hsv[..., 0] <= 30) & (hsv[..., 1] > 130) & (hsv[..., 2] > 215)).astype(np.float32)
        fm = cv2.GaussianBlur(cv2.dilate(fm, np.ones((9, 9), np.uint8)), (0, 0), 6)[..., None]
        lum = room.mean(axis=2, keepdims=True)
        out_room = (room * (1 - fm) + (lum * 0.25 + np.array([38, 36, 40])) * fm) * np.array([0.78, 0.84, 0.95])
    hsz = plan.get('hero_size', 560)
    hero = fit(trim(load_rgba(os.path.join(o, 'puppy.png'))), hsz, hsz)
    happy_p = os.path.join(o, 'puppy_happy.png')
    happy = fit(trim(load_rgba(happy_p)), hsz, hsz) if os.path.exists(happy_p) else hero
    items = [fit(trim(load_rgba(os.path.join(o, f'item{i}.png'))), 360, 330) for i in range(1, 5)]
    ring = fit(load_rgba(os.path.join(HERE, 'brand', 'ring.png')), 120, 120)
    steam = [(rng.uniform(80, W - 80), rng.uniform(SEAM * 0.25, SEAM * 0.9), rng.uniform(40, 110), rng.uniform(0, 0.6)) for _ in range(26)]

    M, G = 34, 22
    PY = SEAM + 66
    pw, ph = (W - 2 * M - G) // 2, (H - PY - M - G - 52) // 2
    boxes = [(M + (i % 2) * (pw + G), PY + (i // 2) * (ph + G)) for i in range(4)]
    def panel_img(i, glow=False, lit=False):
        def dr(ctx):
            pad = 30
            if glow:
                for k in range(14, 0, -1):
                    rounded(ctx, pad - k * 2, pad - k * 2, pw + k * 4, ph + k * 4, 46 + k * 2)
                    ctx.set_source_rgba(1, 0.95, 0.5, 0.05); ctx.fill()
            rounded(ctx, pad, pad, pw, ph, 44)
            r, g, b = [c / 255 for c in PANEL[i]]
            grad = cairo.LinearGradient(0, pad, 0, pad + ph)
            grad.add_color_stop_rgb(0, min(1, r * 1.12), min(1, g * 1.12), min(1, b * 1.12)); grad.add_color_stop_rgb(1, r * 0.86, g * 0.86, b * 0.86)
            ctx.set_source(grad); ctx.fill_preserve()
            ctx.set_line_width(12 if (glow or lit) else 8); ctx.set_source_rgb(*((1, 1, 1) if (glow or lit) else [c / 255 for c in NAVY])); ctx.stroke()
        return cairo_layer(pw + 60, ph + 60, dr)
    panels = [panel_img(i) for i in range(4)]
    lit_panels = [panel_img(i, lit=True) for i in range(4)]
    glow_panel = panel_img(answer - 1, glow=True)
    nums = [text_img(str(i + 1), 92, sw=12) for i in range(4)]
    follow = text_img('FOLLOW FOR TOMORROW\'S RESCUE', 44, fill=(255, 214, 40), sw=7, maxw=W - 80)
    bottom = np.zeros((H - SEAM, W, 3), np.float32) + np.array(NAVY, np.float32)
    yy = np.linspace(0, 1, H - SEAM)[:, None, None]
    bottom = bottom * (1.15 - 0.35 * yy)

    E = 70
    ex, ey, ev, er_, eph = rng.uniform(0, W, E), rng.uniform(0, SEAM, E), rng.uniform(60, 160, E), rng.uniform(2, 5, E), rng.uniform(0, 6.3, E)
    R = 160
    rx, ry, rv = rng.uniform(0, W, R), rng.uniform(-SEAM, SEAM, R), rng.uniform(1300, 1900, R)
    SP = 40
    sang, sdist, ssz = rng.uniform(0, 6.3, SP), rng.uniform(120, 420, SP), rng.uniform(6, 16, SP)

    cap_cache = {}
    def caption(t):
        cur = [c for c in cap if c[1] - 0.05 <= t <= c[2] + 0.35]
        if not cur and t < T['items']: cur = [c for c in cap if c[3] == 'hook'][:1]   # hook text from frame 0
        if not cur: return None
        k = cur[-1][3]
        line = [c for c in cap if c[3] == k]
        j = line.index(cur[-1])
        a = (j // 3) * 3
        chunk = ' '.join(w for w, *_ in line[a:a + 3]).upper().strip()
        if chunk not in cap_cache: cap_cache[chunk] = text_img(chunk, 104, sw=12, maxw=W - 80)
        return cap_cache[chunk]

    def draw(t):
        rv_t = smooth((t - REVEAL) / 0.6)
        prog = smooth((t - C0) / 10)
        frame = np.zeros((H, W, 3), np.float32)
        # --- top scene ---
        zoom = 1.0 + 0.03 * smooth(t / END)
        src = room if rv_t <= 0 or out_room is room else (room * (1 - rv_t) + out_room * rv_t)
        rz = cv2.resize(src, None, fx=zoom, fy=zoom, interpolation=cv2.INTER_LINEAR)
        ox = (rz.shape[1] - W) // 2; oy = (rz.shape[0] - SEAM) // 2
        top = rz[oy:oy + SEAM, ox:ox + W].copy()
        danger = 1 - rv_t
        if fx == 'fire':
            flick = 1 + (0.07 * math.sin(t * 13) + 0.05 * math.sin(t * 29 + 1) + 0.04 * math.sin(t * 7.3)) * danger
            top = top * flick * (np.array([1.0, 0.92, 0.85]) * danger + rv_t)
        elif fx == 'heat':
            p = 1 + 0.05 * math.sin(t * 2.4) * danger
            top = top * p * (np.array([1.06, 0.98, 0.88]) * danger + np.array([0.96, 1.0, 1.06]) * rv_t)
        if C0 + 7 <= t < REVEAL:                          # urgency: red pulse in the last 3 seconds
            p = 0.5 + 0.5 * math.sin((t - C0 - 7) * 2 * math.pi * 2)
            top = top * (1 - 0.12 * p) + np.array([255, 40, 20]) * 0.12 * p
        if fx == 'fire' and rv_t > 0:
            sl = np.zeros((SEAM, W), np.float32)
            for (sx, sy, sr, sd) in steam:
                a = t - REVEAL - sd
                if a <= 0 or a > 2.6: continue
                cv2.circle(sl, (int(sx), int(sy - 70 * a)), int(sr * (0.6 + 0.5 * a)), float(0.4 * math.sin(a / 2.6 * math.pi)), -1, cv2.LINE_AA)
            sl = cv2.GaussianBlur(sl, (0, 0), 18)[..., None]
            top = top * (1 - sl) + 235 * sl
        # hero: tremble and the scene's own danger motion, then happy after the reveal
        trem = danger * (1 + 1.5 * prog)
        ang = trem * 1.8 * math.sin(t * 38) + (danger * 6 * math.sin(t * 3.1) if fx == 'wind' else 0)
        sc = 1 + 0.015 * math.sin(t * 3.2) + 0.04 * rv_t * math.sin(min(max(t - REVEAL, 0), 0.6) / 0.6 * math.pi)
        dx = dy = 0.0
        if fx == 'space':
            sc *= 1 - 0.28 * prog * danger; dx = -230 * prog * danger; dy = -40 * prog * danger + 10 * math.sin(t * 1.3)
        elif fx == 'sink':
            dy = 190 * prog * danger
        elif fx == 'flop':
            dy = -40 * abs(math.sin(t * 5.5)) * danger
        pose = happy if t >= REVEAL + 0.25 else hero
        hp = transform(pose, sc, ang)
        hx = W // 2 - hp.shape[1] // 2 + int(dx + trem * 3 * math.sin(t * 51))
        hy = SEAM - hp.shape[0] - 10 + int(dy - 18 * rv_t * abs(math.sin(min(max(t - REVEAL - 0.6, 0), 1.2) * 2 * math.pi)))
        if fx == 'space': hy -= 120
        over(top, hp, hx, hy)
        # scene particles
        if danger > 0.01:
            if fx == 'fire':
                for i in range(E):
                    y = (ey[i] - ev[i] * t) % SEAM; x = ex[i] + 14 * math.sin(t * 2 + eph[i])
                    cv2.circle(top, (int(x), int(y)), int(er_[i]), (255, 190 - 60 * (i % 3 == 0), 60), -1, cv2.LINE_AA)
            elif fx == 'wind':
                for i in range(E):
                    x = (ex[i] + ev[i] * 6 * t) % (W + 100) - 50; y = (ey[i] + 40 * math.sin(t * 3 + eph[i])) % SEAM
                    cv2.line(top, (int(x), int(y)), (int(x - 26), int(y - 6)), (120, 105, 90), int(er_[i]), cv2.LINE_AA)
            elif fx == 'space':
                for i in range(E // 2):
                    a = 0.5 + 0.5 * math.sin(t * 3 + eph[i])
                    cv2.circle(top, (int(ex[i]), int(ey[i])), 2, (255 * a, 255 * a, 255 * a), -1, cv2.LINE_AA)
            elif fx == 'snow':
                for i in range(E):
                    y = (ey[i] + ev[i] * 0.9 * t) % SEAM; x = (ex[i] + 30 * math.sin(t * 1.2 + eph[i]) - 40 * t) % W
                    cv2.circle(top, (int(x), int(y)), int(er_[i]), (245, 248, 255), -1, cv2.LINE_AA)
            elif fx == 'heat':
                for i in range(E // 2):
                    y = (ey[i] - ev[i] * 0.5 * t) % SEAM; x = ex[i] + 20 * math.sin(t * 1.5 + eph[i])
                    cv2.circle(top, (int(x), int(y)), 2, (255, 230, 170), -1, cv2.LINE_AA)
        if fx == 'fire' and t >= REVEAL - 0.1:
            k = smooth((t - REVEAL + 0.1) / 0.4)
            for i in range(R):
                y = (ry[i] + rv[i] * (t - REVEAL)) % (SEAM + 60) - 60; x = rx[i] - 0.18 * y
                cv2.line(top, (int(x), int(y)), (int(x - 6), int(y + 34)), (200, 225, 255), 2, cv2.LINE_AA)
            top = top * (1 - 0.1 * k) + np.array([120, 150, 200]) * 0.1 * k
        # reveal: sparkle burst around the hero
        a = t - REVEAL - 0.2
        if 0 < a < 1.1:
            cx_, cy_ = W // 2, int(SEAM * 0.55)
            for i in range(SP):
                r_ = sdist[i] * smooth(a / 0.8); al = 1 - a / 1.1
                x = int(cx_ + r_ * math.cos(sang[i])); y = int(cy_ + r_ * math.sin(sang[i]) * 0.8)
                s_ = int(ssz[i] * al) + 1
                cv2.line(top, (x - s_, y), (x + s_, y), (255, 245, 180), 3, cv2.LINE_AA)
                cv2.line(top, (x, y - s_), (x, y + s_), (255, 245, 180), 3, cv2.LINE_AA)
        frame[:SEAM] = top
        # --- bottom panels (on screen from frame 0) ---
        frame[SEAM:] = bottom
        for i, (bx, by) in enumerate(boxes):
            right = (i == answer - 1)
            dim = rv_t if not right else 0
            k_in = 1.0                                                   # panels sit in place from frame 0
            named = max(0.0, 1 - abs(t - hl[i] - 0.15) / 0.35) if t < REVEAL else 0.0
            grow = (1 + 0.07 * rv_t * (1 if right else -0.6)) * (1 + 0.07 * named)
            s_ = max(0.6, k_in) * grow
            pimg = glow_panel if (right and rv_t > 0) else (lit_panels[i] if named > 0.3 else panels[i])
            P = transform(pimg, s_, 0) if abs(s_ - 1) > 1e-3 else pimg
            cx, cy = bx + pw // 2, by + ph // 2
            over(frame, P, cx - P.shape[1] // 2, cy - P.shape[0] // 2, alpha=1 - 0.55 * dim)
            if right and REVEAL <= t < REVEAL + 0.6:
                # the right item flies up into the scene
                f_ = smooth((t - REVEAL) / 0.5)
                it = transform(items[i], 1 + 0.4 * f_, 0)
                tx, ty = cx + (W // 2 - cx) * f_, cy + (SEAM * 0.6 - cy) * f_
                over(frame, it, int(tx - it.shape[1] // 2), int(ty - it.shape[0] // 2), alpha=1 - smooth((t - REVEAL - 0.3) / 0.3))
            else:
                bob = 8 * math.sin(t * 2.6 + i * 1.3)
                it = items[i] if abs(s_ - 1) < 1e-3 else transform(items[i], s_, 0)
                over(frame, it, cx - it.shape[1] // 2, cy - it.shape[0] // 2 + 18 + int(bob * (1 - dim)), alpha=1 - 0.6 * dim)
            over(frame, nums[i], bx + 22, by + 10, alpha=1 - 0.5 * dim)
            if dim > 0:
                reg = frame[by:by + ph, bx:bx + pw]
                g = reg.mean(axis=2, keepdims=True)
                frame[by:by + ph, bx:bx + pw] = reg * (1 - 0.5 * dim) + g * 0.35 * dim
        # --- countdown ring on the seam ---
        rem = 10 - (t - C0)
        def ring_draw(ctx):
            c = 105; R_ = 86
            ctx.arc(c, c, R_ + 14, 0, 2 * math.pi); ctx.set_source_rgb(*[v / 255 for v in NAVY]); ctx.fill()
            ctx.set_line_width(16)
            ctx.arc(c, c, R_, 0, 2 * math.pi); ctx.set_source_rgba(1, 1, 1, 0.18); ctx.stroke()
            frac = 1 if t < C0 else max(0, min(1, rem / 10))
            hot = rem <= 3 and t >= C0
            ctx.set_source_rgb(*((1, 0.25, 0.2) if hot else (1, 0.48, 0)))
            if frac > 0:
                ctx.arc(c, c, R_, -math.pi / 2, -math.pi / 2 + 2 * math.pi * frac); ctx.stroke()
        if t < REVEAL + 0.4:
            rl = cairo_layer(210, 210, ring_draw)
            pulse = 1 + (0.08 * max(0, 1 - ((t - C0) % 1) * 4) if t >= C0 else 0)
            fd = 1 - smooth((t - REVEAL) / 0.4)
            n = 10 if t < C0 else max(0, math.ceil(rem))
            num = text_img(str(n), 96, fill=(255, 255, 255), sw=0)
            rl2 = transform(rl, pulse, 0)
            over(frame, rl2, W // 2 - rl2.shape[1] // 2, SEAM - rl2.shape[0] // 2, alpha=fd)
            over(frame, num, W // 2 - num.shape[1] // 2, SEAM - num.shape[0] // 2 - 4, alpha=fd)
        # --- logo bug, caption, follow prompt ---
        over(frame, ring, W - ring.shape[1] - 26, 26, alpha=0.95)
        ci = caption(t)
        if ci is not None:
            over(frame, ci, W // 2 - ci.shape[1] // 2, 150)
        if t >= T['win']:
            over(frame, follow, W // 2 - follow.shape[1] // 2, H - follow.shape[0] - 8, alpha=smooth((t - T['win']) / 0.3))
        return frame

    first = draw(0.0)
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-i', wav, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p',
                           '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out_mp4], stdin=subprocess.PIPE)
    for f in range(N):
        t = f / FPS
        frame = first if f == 0 else draw(t)
        if t > END - LOOP:
            k = smooth((t - (END - LOOP)) / LOOP)
            frame = frame * (1 - k) + first * k
        ff.stdin.write(np.clip(frame, 0, 255).astype(np.uint8).tobytes())
    ff.stdin.close(); ff.wait()
    os.remove(wav)
    json.dump({'C0': C0, 'REVEAL': REVEAL, 'END': END, 'T': T, 'highlights': hl}, open(out_mp4 + '.timing.json', 'w'), indent=1)
    print('wrote', out_mp4, f'{END:.1f}s')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
