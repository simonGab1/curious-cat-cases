"""Ten Second Rescue: render a long widescreen riddle video (1920x1080, 30 fps) from an episode folder.

Inputs:  <dir>/script.json   the approved words (questions, choices, answers)
         <dir>/layout.json   where things are in each picture (all positions are fractions 0-1 of the picture)
         <dir>/out/          pNN_scene.jpg, clue layers (transparent PNG), pNN_ask / pNN_reveal / outro .mp3 + .json
Each puzzle: question -> 10 s timer -> answer lights up -> zoom to the clue, held in silence -> back out.
Every puzzle is rendered to its own file and kept, so a stopped render carries on where it was.
Usage: python render_long.py <dir> out.mp4 [--only 1,2] [--jobs 2]
"""
import hashlib, json, math, os, re, subprocess, sys, wave
from multiprocessing import Pool
import numpy as np, cv2, cairocffi as cairo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render as R
from render import text_img, cairo_layer, rounded, smooth, ease_out_back, load_rgba, fit, mp3_to_pcm, words, NAVY, PANEL, SR, HERE

W, H, FPS = 1920, 1080, 30
TIMER, HOLD, WIPE, CARD = 10.0, 2.0, 0.4, 3.0
GOLD = (255, 214, 40)
TIMER_C, TIMER_R = (1786, 128), 82                         # countdown ring, top right
BANNER_Y, CAP_Y, BADGE, TOAST_Y = 64, 985, 104, 78
cv2.setNumThreads(1)


# ---------- small helpers ----------
def blit(dst, src, x, y, alpha=1.0):
    """Alpha-composite an RGBA uint8 image on an RGB uint8 frame, in place."""
    x, y = int(round(x)), int(round(y)); h, w = src.shape[:2]
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, dst.shape[1]), min(y + h, dst.shape[0])
    if x1 <= x0 or y1 <= y0 or alpha <= 0: return
    s = src[y0 - y:y1 - y, x0 - x:x1 - x]
    a = s[..., 3].astype(np.uint16) * int(alpha * 256) >> 8
    a = a[..., None]
    d = dst[y0:y1, x0:x1]
    d[:] = ((d.astype(np.uint16) * (255 - a) + s[..., :3].astype(np.uint16) * a) // 255).astype(np.uint8)


def center(dst, src, cx, cy, alpha=1.0, scale=1.0):
    if abs(scale - 1) > 0.004:
        src = cv2.resize(src, None, fx=scale, fy=scale, interpolation=cv2.INTER_LINEAR)
    blit(dst, src, cx - src.shape[1] / 2, cy - src.shape[0] / 2, alpha)


def pill(txt, size, bg, fg=(255, 255, 255), pad=26, border=(255, 255, 255)):
    t = text_img(txt, size, fill=fg, sw=0); h, w = t.shape[0] + pad, t.shape[1] + pad * 2
    def dr(c):
        rounded(c, 4, 4, w, h, h / 2.4); c.set_source_rgb(*[v / 255 for v in bg]); c.fill_preserve()
        c.set_line_width(6); c.set_source_rgb(*[v / 255 for v in border]); c.stroke()
    im = cairo_layer(w + 8, h + 8, dr); y, x = (h + 8 - t.shape[0]) // 2, (w + 8 - t.shape[1]) // 2
    reg = im[y:y + t.shape[0], x:x + t.shape[1]].astype(np.float32); a = t[..., 3:4] / 255
    reg[..., :3] = reg[..., :3] * (1 - a) + t[..., :3] * a
    im[y:y + t.shape[0], x:x + t.shape[1]] = reg.astype(np.uint8)
    return im


def heart(size, fill=(255, 77, 77)):
    def dr(c):
        c.translate(4, 4); c.scale(size / 100, size / 100)
        c.move_to(50, 90); c.curve_to(-20, 40, 10, -8, 50, 22); c.curve_to(90, -8, 120, 40, 50, 90); c.close_path()
        c.set_source_rgb(*[v / 255 for v in fill]); c.fill_preserve(); c.set_line_width(9); c.set_source_rgb(1, 1, 1); c.stroke()
    return cairo_layer(size + 8, size + 8, dr)


def badge(n, color, glow=False):
    s = BADGE + 60
    def dr(c):
        m = s / 2
        if glow:
            for k in range(14, 0, -1):
                c.arc(m, m, BADGE / 2 + k * 2, 0, 6.3); c.set_source_rgba(1, 0.86, 0.2, 0.07); c.fill()
        c.arc(m, m, BADGE / 2, 0, 6.3); c.set_source_rgb(*[v / 255 for v in color]); c.fill_preserve()
        c.set_line_width(8); c.set_source_rgb(*((1, 1, 1) if glow else [v / 255 for v in NAVY])); c.stroke()
    im = cairo_layer(s, s, dr); t = text_img(str(n), 74, sw=7)
    tmp = im[..., :3].copy(); blit(tmp, t, s / 2 - t.shape[1] / 2, s / 2 - t.shape[0] / 2)
    im[..., :3] = tmp; return im


# ---------- the picture ----------
def load_plate(d, n, L, clues=True, late=False):
    """The painted scene with its layers on top, as one RGB picture. late=True adds the layers that wait for the answer."""
    o = os.path.join(d, 'out')
    if L.get('panels'):                                    # separate pictures side by side instead of one scene
        P = np.zeros((1530, 2720, 3), np.uint8); P[:] = L.get('panel_bg', NAVY)
        for p in L['panels']:
            im = cv2.cvtColor(cv2.imread(os.path.join(o, p['file'])), cv2.COLOR_BGR2RGB)
            x, y, w, h = [int(round(v * s)) for v, s in zip(p['box'], (2720, 1530, 2720, 1530))]
            s = max(w / im.shape[1], h / im.shape[0]); im = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
            ox, oy = (im.shape[1] - w) // 2, (im.shape[0] - h) // 2
            P[y:y + h, x:x + w] = im[oy:oy + h, ox:ox + w]; cv2.rectangle(P, (x, y), (x + w, y + h), (255, 255, 255), 10)
    else:
        im = cv2.cvtColor(cv2.imread(os.path.join(o, f'p{n:02d}_scene.jpg')), cv2.COLOR_BGR2RGB)
        hh = int(im.shape[1] * 9 / 16)
        if hh <= im.shape[0]: y = (im.shape[0] - hh) // 2; im = im[y:y + hh]
        else: ww = int(im.shape[0] * 16 / 9); x = (im.shape[1] - ww) // 2; im = im[:, x:x + ww]
        P = cv2.resize(im, (2720, 1530), interpolation=cv2.INTER_AREA)
    if L.get('grade'): P = np.clip(P.astype(np.float32) * np.array(L['grade'], np.float32), 0, 255).astype(np.uint8)
    for y in L.get('layers', []):
        if y.get('role') == 'clue' and not clues: continue
        if y.get('when') == 'reveal' and not late: continue
        im = load_rgba(os.path.join(o, y['file'])); x0, y0, w, h = [v * s for v, s in zip(y['box'], (2720, 1530, 2720, 1530))]
        im = cv2.resize(im, (max(1, round(w)), max(1, round(h))), interpolation=cv2.INTER_AREA)
        blit(P, im, x0, y0, y.get('alpha', 1.0))
    return P


def cam_matrix(cx, cy, z, rot=0.0):
    """Plate -> frame. (cx, cy) = point of the picture in the middle, z = zoom. Never shows the picture's edge."""
    base = W / 2720 * 1.012 * z
    c, s = math.cos(rot) * base, math.sin(rot) * base
    hw, hh = (W / 2 * abs(math.cos(rot)) + H / 2 * abs(math.sin(rot))) / base, (H / 2 * abs(math.cos(rot)) + W / 2 * abs(math.sin(rot))) / base
    X = min(max(cx * 2720, hw), 2720 - hw) if hw * 2 < 2720 else 1360
    Y = min(max(cy * 1530, hh), 1530 - hh) if hh * 2 < 1530 else 765
    return np.array([[c, -s, W / 2 - c * X + s * Y], [s, c, H / 2 - s * X - c * Y]])


def project(M, x, y):
    p = M @ np.array([x * 2720, y * 1530, 1.0]); return p[0], p[1]


# ---------- timing of one puzzle ----------
def cue_time(ws, cue, nth=1):
    k = 0
    for w, s, e in ws:
        if w.lower().strip(".,!?'") == cue.lower():
            k += 1
            if k == nth: return s
    raise ValueError(f'cue word not found: {cue}')


def plan_puzzle(d, p, L):
    o = os.path.join(d, 'out'); n = p['n']
    ld = lambda k: (mp3_to_pcm(f'{o}/p{n:02d}_{k}.mp3'), json.load(open(f'{o}/p{n:02d}_{k}.json')))
    ask, aa = ld('ask'); rev, ra = ld('reveal')
    ta = 0.0 if n == 1 else WIPE * 0.6
    t0 = ta + ask.size / SR + 0.1                          # timer starts as the question ends
    tr = t0 + TIMER; tv = tr + 0.35
    rw = words(ra, 0)
    shots = [dict(s, t=cue_time(rw, s['cue'], s.get('nth', 1))) for s in L['shots']]
    back = next((s for s in shots if s.get('wide')), None)
    if back:                                               # pause Emma just before the wide shot, so the clue is held in silence
        prev = max([e for w, s, e in rw if s < back['t'] - 0.01] or [back['t']])
        cut = min((prev + back['t']) / 2, back['t'] - 0.04)
        i = int(cut * SR); rev = np.concatenate([rev[:i], np.zeros(int(HOLD * SR), np.float32), rev[i:]])
        rw = [(w, s, e) if s < cut else (w, s + HOLD, e + HOLD) for w, s, e in rw]
        for s in shots:
            if s['t'] >= cut: s['t'] += HOLD
        tail = 0.6
    else: tail = HOLD
    end = tv + rev.size / SR + tail
    for s in shots: s['t'] = tv + s['t'] - 0.25
    cap = [(w, s + ta, e + ta) for w, s, e in words(aa, 0)], [(w, s + tv, e + tv) for w, s, e in rw]
    return dict(n=n, ask=ask, rev=rev, ta=ta, t0=t0, tr=tr, tv=tv, end=math.ceil(end * FPS) / FPS, shots=shots, cap=cap)


def chunks(ws):
    """Caption groups: up to 5 words, broken at punctuation."""
    out, cur = [], []
    for i, w in enumerate(ws):
        cur.append(w); nx = ws[i + 1][0] if i + 1 < len(ws) else ''
        lone = nx and nx[-1] in '.!?,' and w[0][-1] not in '.!?,'   # never leave one last word on its own
        if w[0][-1] in '.!?' or (w[0][-1] == ',' and len(cur) >= 2) or (len(cur) >= 5 and not lone) or len(cur) == 6: out.append(cur); cur = []
    if cur: out.append(cur)
    return [(' '.join(w for w, *_ in c), c[0][1], out[i + 1][0][1] if i + 1 < len(out) else c[-1][2] + 0.4) for i, c in enumerate(out)]


# ---------- sound ----------
def bed(kind, dur, seed):
    """Very quiet background: plucked notes for the riddle mix, a low hum with a heartbeat for the ship."""
    rng = np.random.default_rng(seed); x = np.zeros(int(dur * SR), np.float32); t = np.arange(x.size) / SR
    def add(s, a):
        i = int(a * SR); k = min(s.size, x.size - i)
        if k > 0: x[i:i + k] += s[:k]
    if kind == 'mystery':
        step, notes = 0.3, [110, 0, 164.8, 0, 130.8, 0, 155.6, 164.8, 110, 0, 196, 0, 174.6, 0, 164.8, 0]
        for i in range(int(dur / step)):
            f = notes[i % 16]
            if f: add(R.tone([f, f * 2, f * 3], 0.5, 9, 0.075), i * step)
            if i % 4 == 2: add((rng.normal(0, 1, 1200) * np.exp(-np.arange(1200) / 180) * 0.012).astype(np.float32), i * step)
    else:
        x += (np.sin(2 * np.pi * 55 * t) * 0.045 + np.sin(2 * np.pi * 82.5 * t + np.sin(t * 0.7)) * 0.025 * (1 + 0.5 * np.sin(t * 0.9))).astype(np.float32)
        for i in range(int(dur / 1.1)):
            for dly in (0, 0.22): add(R.tone([48, 60], 0.3, 14, 0.10), i * 1.1 + dly)
    f = int(0.4 * SR); x[:f] *= np.linspace(0, 1, f); x[-f:] *= np.linspace(1, 0, f)
    return x


def whoosh():
    n = int(0.45 * SR); x = np.random.default_rng(3).normal(0, 1, n); x = np.convolve(x, np.ones(18) / 18, 'same')
    return (x * np.sin(np.linspace(0, np.pi, n)) ** 2 * 0.35).astype(np.float32)


def puzzle_audio(T, L, cfg, dur):
    x = bed(cfg['bed'], dur, T['n'])
    def put(s, a, g=1.0):
        i = max(0, int(a * SR)); k = min(s.size, x.size - i)
        if k > 0: x[i:i + k] += s[:k] * g
    put(T['ask'], T['ta']); put(T['rev'], T['tv'])
    for k in range(10): put(R.sfx_tick(loud=k >= 7), T['t0'] + k, 0.8)
    put(R.sfx_win(), T['tr'], 0.9)
    if T['n'] > 1: put(whoosh(), 0)
    for s in T['shots']: put(whoosh(), s['t'], 0.5)
    return x


# ---------- drawing ----------
class Puzzle:
    def __init__(s, d, script, layout, p, clues=True):
        s.L = layout['puzzles'][str(p['n'])]; s.cfg = layout; s.p = p; s.T = plan_puzzle(d, p, s.L)
        s.plate = load_plate(d, p['n'], s.L, clues); s.late = load_plate(d, p['n'], s.L, clues, True) if any(y.get('when') == 'reveal' for y in s.L.get('layers', [])) else s.plate
        nb = len(p['choices']); s.right = [a - 1 for a in p['answer']]
        s.badges = [badge(i + 1, PANEL[i]) for i in range(nb)]; s.lit = [badge(i + 1, PANEL[i], True) for i in range(nb)]
        s.banner = pill(s.L['banner'].upper(), 58, NAVY)
        s.count = pill(f"{p['n']} / {len(script['puzzles'])}", 40, NAVY, pad=20)
        s.logo = fit(load_rgba(os.path.join(HERE, 'brand', 'ring.png')), 84, 84)
        s.caps = [chunks(c) for c in s.T['cap']]; s.cache = {}
        s.labels = [pill(x, 34, NAVY, pad=16) for x in p['choices']] if s.L.get('labels') else None
        h = heart(46); s.h = heart(70)
        s.hud = np.zeros((h.shape[0], 58 * 5, 4), np.uint8)
        for i in range(5): s.hud[:, i * 58:i * 58 + h.shape[1]] = np.maximum(s.hud[:, i * 58:i * 58 + h.shape[1]], h)
        s.toast = text_img('+1 IF YOU GOT IT' if layout['counter'] == 'score' else 'WRONG?  LOSE A LIFE', 66, fill=GOLD, sw=10)
        w = s.L.get('water')
        if w: s.wy = int(w * 1530); hh = 1530 - s.wy; s.gx, s.gy = np.meshgrid(np.arange(2720, dtype=np.float32), np.arange(hh, dtype=np.float32))
        s.N = round(s.T['end'] * FPS)

    def camera(s, t):
        T = s.T; push = 1 + 0.045 * smooth(t / T['tr'])
        cur = (0.5, 0.5, push)
        for sh in T['shots']:
            if t < sh['t']: break
            if sh.get('wide'): tgt = (0.5, 0.5, 1.02)
            else:
                x, y, w, h = sh['box']; tgt = (x + w / 2, y + h / 2, min(sh.get('zoom', 9), 2.6, max(1.25, min(0.42 / w, 0.5 / h))))
            k = smooth((t - sh['t']) / 0.6)
            cur = tuple(a + (b - a) * k for a, b in zip(cur, tgt))
        rot = math.radians(s.L.get('sway', 0)) * math.sin(t * 0.9)
        return cam_matrix(*cur, rot), cur[2]

    def text(s, x, size=66):
        if x not in s.cache: s.cache[x] = text_img(x, size, sw=11, maxw=W - 300)
        return s.cache[x]

    def frame(s, i):
        t = i / FPS; T = s.T; plate = s.late if t >= T['tr'] else s.plate
        if s.L.get('water'):                                # gentle ripple below the water line
            sub = plate[s.wy:]; dx = (4 + s.gy * 0.02) * np.sin(s.gy * 0.05 + t * 2.2) ; ramp = np.minimum(s.gy / 40, 1)
            plate = plate.copy(); plate[s.wy:] = cv2.remap(sub, s.gx + (dx * ramp).astype(np.float32), s.gy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        M, z = s.camera(t)
        f = cv2.warpAffine(plate, M, (W, H), flags=cv2.INTER_LINEAR if z > 0.95 else cv2.INTER_AREA, borderMode=cv2.BORDER_REFLECT)
        if s.L.get('alarm'):                                # slow red emergency light
            k = 0.10 * (0.5 + 0.5 * math.sin(t * 2.6)); f = cv2.addWeighted(f, 1, np.full_like(f, (120, 10, 10)), k, 0)
        rem = T['t0'] + TIMER - t
        if 0 < rem <= 3: k = 0.10 * (0.5 + 0.5 * math.sin(rem * 4 * math.pi)); f = cv2.addWeighted(f, 1 - k, np.full_like(f, (255, 40, 20)), k, 0)
        # clue ring
        act = [sh for sh in T['shots'] if t >= sh['t']]
        if act and not act[-1].get('wide'):
            sh = act[-1]; k = smooth((t - sh['t'] - 0.45) / 0.5)
            if k > 0:
                x, y, w, h = sh['box']; cx, cy = project(M, x + w / 2, y + h / 2); q = np.linalg.norm(M[:, 0])
                ax = (int(w * 2720 * q * 0.62 + 16), int(h * 1530 * q * 0.62 + 16)); c = (int(cx), int(cy))
                cv2.ellipse(f, c, ax, 0, -90, -90 + 360 * k, NAVY, 18, cv2.LINE_AA); cv2.ellipse(f, c, ax, 0, -90, -90 + 360 * k, GOLD, 10, cv2.LINE_AA)
        # number badges
        for j, (bx, by) in enumerate(s.L['badges']):
            x, y = project(M, bx, by); right = j in s.right; k = smooth((t - T['tr']) / 0.35)
            pop = 1 if T['n'] == 1 else ease_out_back((t - T['ta'] - 0.15 * j) / 0.35)
            if pop <= 0.02: continue
            sc = pop * (1 + 0.03 * math.sin(t * 3 + j)) * (1 + 0.28 * k * right - 0.12 * k * (not right)) * min(1.35, max(1, z ** 0.5))
            center(f, s.lit[j] if right and k > 0 else s.badges[j], x, y, 1 if right else 1 - 0.55 * k, sc)
            if s.labels and z < 1.2: center(f, s.labels[j], x, y + BADGE / 2 + 44, 1 if right else 1 - 0.6 * k)
        # question banner, counter, lives, logo
        if t < T['tr'] + 0.2: center(f, s.banner, W / 2, BANNER_Y + 8, smooth((T['tr'] + 0.2 - t) / 0.2))
        blit(f, s.count, 28, 26)
        if s.cfg['counter'] == 'lives': blit(f, s.hud, 34, 112)
        blit(f, s.logo, W - 110, H - 110, 0.95)
        # timer
        a = smooth((t - T['t0'] + 0.5) / 0.3) * (1 - smooth((t - T['tr']) / 0.3))
        if a > 0:
            fr, hot = min(1, max(0, rem / TIMER)), rem <= 3
            def dr(c):
                m = TIMER_R + 24; c.arc(m, m, TIMER_R + 16, 0, 6.3); c.set_source_rgb(*[v / 255 for v in NAVY]); c.fill()
                c.set_line_width(16); c.arc(m, m, TIMER_R, 0, 6.3); c.set_source_rgba(1, 1, 1, 0.18); c.stroke()
                c.set_source_rgb(*((1, 0.25, 0.2) if hot else (1, 0.55, 0.05)))
                if fr > 0: c.arc(m, m, TIMER_R, -math.pi / 2, -math.pi / 2 + 2 * math.pi * fr); c.stroke()
            pulse = 1 + 0.08 * max(0, 1 - ((t - T['t0']) % 1) * 4) if t >= T['t0'] else 1
            center(f, cairo_layer(2 * TIMER_R + 48, 2 * TIMER_R + 48, dr), *TIMER_C, a, pulse)
            center(f, s.text(str(max(0, min(10, math.ceil(rem)))), 92), TIMER_C[0], TIMER_C[1], a)
        # captions
        for cs in s.caps:
            for txt, a0, a1 in cs:
                if a0 - 0.04 <= t < a1 - 0.04: im = s.text(txt); center(f, im, W / 2, CAP_Y, 1, 1 + 0.06 * (1 - smooth((t - a0) / 0.12)))
        # +1 / lose a life
        wide = [sh for sh in T['shots'] if sh.get('wide')]
        if wide and 0 < t - wide[0]['t'] - 0.4 < 2.2:
            u = t - wide[0]['t'] - 0.4; k = min(1, u / 0.2, (2.2 - u) / 0.3); y = TOAST_Y
            center(f, s.toast, W / 2, y, k, ease_out_back(u / 0.3))
            if s.cfg['counter'] == 'lives': center(f, s.h, W / 2 + s.toast.shape[1] / 2 + 56, y, k, ease_out_back(u / 0.3))
        if T['n'] > 1 and t < WIPE: wipe(f, t / WIPE, PANEL[T['n'] % 4])
        return f


def wipe(f, k, color):
    """Slanted colour bar that sweeps off to the right and uncovers the new picture."""
    x = int(-500 + (W + 1000) * smooth(k))
    pts = lambda a, b: np.array([[a + 160, 0], [b + 160, 0], [b - 160, H], [a - 160, H]], np.int32)
    cv2.fillPoly(f, [pts(x, W + 800)], NAVY); cv2.fillPoly(f, [pts(x - 60, x + 160)], color)


class Card:
    """Text on the darkened last picture: the score check after puzzles 4 and 8, and the ending."""
    def __init__(s, d, layout, c, bg, audio=None, ws=None):
        s.T = dict(end=audio.size / SR + 1.6 if audio is not None else CARD); s.c, s.audio, s.cfg = c, audio, layout
        s.bg = (cv2.GaussianBlur(cv2.resize(bg, (W, H), interpolation=cv2.INTER_AREA), (0, 0), 14) * 0.45).astype(np.uint8)
        s.lines = [text_img(x, z, fill=tuple(col), sw=10, maxw=W - 240) for x, z, col in c['lines']]
        s.caps = chunks(ws) if ws else []; s.cache = {}; s.N = round(s.T['end'] * FPS)
    def frame(s, i):
        t = i / FPS; f = s.bg.copy(); hh = [l.shape[0] + 34 for l in s.lines]; y = (H - sum(hh)) / 2 - (50 if s.caps else 0)
        for k, l in enumerate(s.lines):
            a = (t - 0.15 - 0.18 * k) / 0.3
            if a > 0: center(f, l, W / 2, y + hh[k] / 2, min(1, a), ease_out_back(a))
            y += hh[k]
        for txt, a0, a1 in s.caps:
            if a0 - 0.04 <= t < a1 - 0.04:
                if txt not in s.cache: s.cache[txt] = text_img(txt, 66, sw=11, maxw=W - 300)
                center(f, s.cache[txt], W / 2, CAP_Y)
        if t < WIPE: wipe(f, t / WIPE, PANEL[1])
        return f


# ---------- segments ----------
def build(d, seg, clues=True):
    script, layout = json.load(open(f'{d}/script.json')), json.load(open(f'{d}/layout.json'))
    kind, n = seg
    if kind == 'p':
        S = Puzzle(d, script, layout, script['puzzles'][n - 1], clues); return S, puzzle_audio(S.T, S.L, layout, S.N / FPS)
    bg = load_plate(d, n, layout['puzzles'][str(n)], True, True)
    if kind == 'card':
        S = Card(d, layout, layout['cards'][str(n)], bg); x = bed(layout['bed'], S.N / FPS, 90 + n); w = whoosh(); x[:w.size] += w; return S, x
    a = mp3_to_pcm(f'{d}/out/outro.mp3'); S = Card(d, layout, layout['outro'], bg, a, words(json.load(open(f'{d}/out/outro.json')), 0.3))
    x = bed(layout['bed'], S.N / FPS, 99); i = int(0.3 * SR); k = min(a.size, x.size - i); x[i:i + k] += a[:k]; return S, x


def seg_key(d, seg):
    h = hashlib.sha256(open(__file__, 'rb').read() + open(f'{d}/script.json', 'rb').read())
    L = json.load(open(f'{d}/layout.json')); kind, n = seg
    h.update(json.dumps([L['puzzles'][str(n)], L['counter'], L['bed'], L.get('cards') if kind == 'card' else L.get('outro') if kind == 'outro' else 0]).encode())
    for f in sorted(os.listdir(f'{d}/out')):
        if f.startswith(f'p{n:02d}_') or (kind == 'outro' and f.startswith('outro')): h.update(open(f'{d}/out/{f}', 'rb').read())
    return h.hexdigest()[:12]


def render_seg(a):
    d, seg = a; work = f'{d}/work'; os.makedirs(work, exist_ok=True); name = f'{work}/{seg[0]}{seg[1]:02d}_{seg_key(d, seg)}'
    if os.path.exists(name + '.mp4') and os.path.exists(name + '.npy'): return name
    S, x = build(d, seg)
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264',
                           '-preset', 'veryfast', '-crf', '23', '-maxrate', '8M', '-bufsize', '16M', '-pix_fmt', 'yuv420p', '-g', '60', '-threads', '1', '-f', 'mp4', name + '.tmp'], stdin=subprocess.PIPE)
    for i in range(S.N): ff.stdin.write(S.frame(i).tobytes())
    ff.stdin.close()
    if ff.wait(): raise RuntimeError(f'encoding failed: {seg}')
    k = round(S.N / FPS * SR); y = np.zeros(k, np.float32); m = min(k, x.size); y[:m] = x[:m]; np.save(name + '.npy', y)
    if seg[0] == 'p': json.dump({k: v for k, v in S.T.items() if k not in ('ask', 'rev')}, open(name + '.json', 'w'))
    os.replace(name + '.tmp', name + '.mp4'); print('made', seg, f'{S.N / FPS:.1f}s', flush=True)
    return name


def main(d, out, only=None, jobs=2):
    script, layout = json.load(open(f'{d}/script.json')), json.load(open(f'{d}/layout.json'))
    nums = only or [p['n'] for p in script['puzzles']]; segs = []
    for n in nums:
        segs.append(('p', n))
        if not only and str(n) in layout.get('cards', {}): segs.append(('card', n))
    if not only: segs.append(('outro', nums[-1]))
    with Pool(jobs) as pool: names = pool.map(render_seg, [(d, s) for s in segs], chunksize=1)
    lst = f'{d}/work/list.txt'; open(lst, 'w').write(''.join(f"file '{os.path.abspath(n)}.mp4'\n" for n in names))
    parts = [np.load(n + '.npy') for n in names]; x = np.concatenate(parts); x = x / max(1, np.abs(x).max() / 0.97); wav = f'{d}/work/mix.wav'
    with wave.open(wav, 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype(np.int16).tobytes())
    ln = subprocess.run(['ffmpeg', '-hide_banner', '-i', wav, '-af', 'acompressor=threshold=-18dB:ratio=2.5:attack=8:release=120,ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    gain = -14 - float(re.findall(r'I:\s+(-?[\d.]+) LUFS', ln)[-1])        # bring the whole mix to YouTube's level, then catch the peaks
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
                    '-af', f'acompressor=threshold=-18dB:ratio=2.5:attack=8:release=120,volume={gain:.2f}dB,alimiter=limit=0.84:level=0', '-ar', '48000', '-ac', '2', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', out], check=True)
    t, rows = 0.0, []
    for s, n, a in zip(segs, names, parts):
        rows.append(dict(kind=s[0], n=s[1], start=round(t, 3), length=a.size / SR, **({'T': json.load(open(n + '.json'))} if s[0] == 'p' else {}))); t += a.size / SR
    json.dump(dict(total=t, segments=rows), open(out + '.timing.json', 'w'), indent=1)
    print('wrote', out, f'{int(t // 60)}:{int(t % 60):02d}', f'{os.path.getsize(out) / 1e6:.0f} MB')


if __name__ == '__main__':
    a = sys.argv[1:]; opt = lambda k: a[a.index(k) + 1] if k in a else None
    main(a[0].rstrip('/'), a[1], [int(v) for v in opt('--only').split(',')] if opt('--only') else None, int(opt('--jobs') or 2))
