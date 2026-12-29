"""Ten Second Rescue: render a fast "Save Gary" choices video (1920x1080, 30 fps) from an episode folder.

Inputs:  <dir>/script.json   the approved words
         <dir>/layout.json   where the choices are in each picture, and which word brings in which picture
         <dir>/raw/          pNN_scene.jpg, pNN_1..4.jpg (what happens after each choice), other pictures
         <dir>/voice/        pNN.mp3 + pNN.json ([word, start, end], before the speed-up)
Each puzzle: question -> timer with Emma still talking -> every wrong choice gets its picture -> right one -> bridge.
Every puzzle is rendered to its own file in <dir>/work and kept, so a stopped render carries on where it was.
Usage: python render_choices.py <dir> out.mp4 [--only 1,2] [--jobs 4]
"""
import ast, hashlib, json, math, os, re, subprocess, sys, wave
from multiprocessing import Pool
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render as R, render_long as V
from render import text_img, cairo_layer, rounded, ease_out_back, NAVY, PANEL, SR

ease_out_back = lambda x, _f=ease_out_back: max(.05, _f(x))     # a pop never starts at size zero
W, H, FPS, SPEED = 1920, 1080, 30, 1.12
GOLD, WHITE, GREEN, RED = (255, 214, 40), (255, 255, 255), (38, 176, 88), (226, 52, 52)
TIMER_C, CAP_Y, CAP_Y_BAR, BAR_Y, TOP_Y = (1786, 138), 950, 862, 1006, 62
MAX_SHOT, END_HOLD, MUSIC = 2.7, 11.0, .85
cv2.setNumThreads(1)


# ---------- words and voice ----------
def pcm(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-af', f'atempo={SPEED}', '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768


def level(x, target=.115):
    """Even out Emma's voice: she fades towards the end of a recording. Slow gain that follows the speech, never the pauses."""
    k = int(.5 * SR); p = np.convolve(x ** 2, np.ones(480) / 480, 'same'); on = (p > .0045 ** 2).astype(np.float32); c = np.ones(k) / k
    from scipy.signal import fftconvolve as F
    env = np.sqrt(np.maximum(F(p * on, c, 'same'), 0) / np.maximum(F(on, c, 'same'), .05)); g = np.clip(target / np.maximum(env, 1e-4), .6, 7); g[F(on, c, 'same') < .06] = 1
    g = F(np.pad(g, k, 'edge'), np.hanning(k) / np.hanning(k).sum(), 'same')[k:-k]; y = x * g
    return (np.tanh(y / .8) * .8).astype(np.float32)


def take(x, ws, lim0, lim1):
    """Cut the words ws out of a recording. Returns (sound, [(word, start, end)]) with times from the start of the cut."""
    a, b = max(lim0, ws[0][1] / SPEED - 0.06), min(lim1, ws[-1][2] / SPEED + 0.14)
    s = level(x)[int(a * SR):int(b * SR)].copy(); k = min(240, s.size // 4); s[:k] *= np.linspace(0, 1, k); s[-k:] *= np.linspace(1, 0, k)
    return s, [(w, p / SPEED - a, q / SPEED - a) for w, p, q in ws]


def parts(d, p):
    n = p['n']; x = pcm(f'{d}/voice/p{n:02d}.mp3'); ws = json.load(open(f'{d}/voice/p{n:02d}.json')); out = {}
    keys = [k for k in ('setup', 'timer', 'reveal', 'bridge') if p[k]]
    if n == 1:                                             # the first question and timer line come from the approved test
        t = f'{os.path.dirname(os.path.abspath(d))}/test003-gary'; src = open(f'{t}/render_fast.py').read()
        for k, v, L in (('setup', 'V1', 5.64), ('timer', 'V2', 10.5)):
            w = ast.literal_eval(re.search(rf'^{v} = (\[.*\])$', src, re.M)[1]); w = [(a, s, w[i + 1][1] - .04 if i + 1 < len(w) else L - .1) for i, (a, s) in enumerate(w)]
            out[k] = take(pcm(f'{t}/out/{v.lower()}.mp3'), w, 0, L / SPEED)
        keys = ['reveal', 'bridge']
    i = 0
    for k in keys:
        m = len(p[k].split()); seg = ws[i:i + m]
        lo = (ws[i - 1][2] + seg[0][1]) / 2 / SPEED if i else 0; hi = (seg[-1][2] + ws[i + m][1]) / 2 / SPEED if i + m < len(ws) else x.size / SR
        out[k] = take(x, seg, lo, hi); i += m
    for k, m in p.get('voice_from', {}).items():           # a line that came out silent: use the same words from another puzzle
        o = next(z for z in json.load(open(f'{d}/script.json'))['puzzles'] if z['n'] == m); assert o[k] == p[k]; out[k] = parts(d, o)[k]
    assert i == len(ws), f'puzzle {n}: the voice has {len(ws)} words, the script {i}'
    return out


norm = lambda w: re.sub(r"[^\w']", '', w).lower()


def cue(ws, c):
    """Time of a cue word. 'word' or 'word#2' for the second time it is said."""
    c, _, k = c.partition('#'); hit = [s for w, s, e in ws if norm(w) == norm(c)]
    if len(hit) < int(k or 1): raise ValueError(f'cue not found: {c} in {" ".join(w for w, *_ in ws)}')
    return hit[int(k or 1) - 1]


# ---------- timeline of one puzzle ----------
def frames_for(L, pic):
    """Two ways to frame a picture, so a long shot can be cut in two."""
    x, y = L.get('foc', {}).get(pic, (.5, .42)); return [(.5, .5, 1.0, .5, .5, 1.09), (x, y, 1.5, x, y, 1.66)]


def plan(d, p, L):
    P = parts(d, p); n, secs, right = p['n'], p['timer_seconds'], p['answer']; T = {}
    T['ta'] = .06; T['t0'] = T['ta'] + P['setup'][0].size / SR + .10; T['tr'] = T['t0'] + secs
    at = dict(setup=T['ta'], timer=T['t0'] + .05, reveal=T['tr'] + .10); T['bridge'] = at['reveal'] + P['reveal'][0].size / SR + .10
    at['bridge'] = T['bridge']; end = T['bridge'] + (P['bridge'][0].size / SR if 'bridge' in P else 0) + L.get('tail', .22)
    T['end'] = math.ceil(end * FPS) / FPS
    ws = {k: [(w, s + at[k], e + at[k]) for w, s, e in v[1]] for k, v in P.items()}
    assert ws['timer'][-1][2] < T['tr'], f'puzzle {n}: Emma is still talking when the timer ends'
    obj = L.get('obj') or [None] * 4; S = []; focus = []        # S: (time, picture, framing, move seconds, effect, label)
    S.append((0, 'scene', (.5, .5, 1.0, .5, .52, 1.10), 3.2, L.get('open', 'whoosh' if n > 1 else 'shake'), None))
    for c, pic, fr in L.get('setup', []): S.append((cue(ws['setup'], c), pic, fr, 1.6, '', None))
    if S[-1][0] < T['t0'] - 1.1: S.append((T['t0'] - .35, 'scene', (.5, .5, 1.07, .5, .5, 1.0), .5, '', None))
    for c, pic, fr in L.get('pre', []): S.append((cue(ws['timer'], c), pic, fr, 2.2, 'whoosh', None))
    for i, c in enumerate(L['timer']):
        t = cue(ws['timer'], c); focus.append((t, i + 1)); o = obj[i]
        fr = (o[0], o[1], o[2], o[0], o[1], o[2] * 1.14) if o else L['alt'][i % len(L['alt'])] if L.get('alt') else frames_for(L, 'scene')[(i + 1) % 2]
        S.append((t, 'scene', fr, 1.2, 'whoosh' if o else 'pop', None))
    for c, pic, fr in L.get('late', []): t = cue(ws['timer'], c); focus.append((t, 0)); S.append((t, pic, fr, 1.3, 'whoosh', None))
    tw = max(T['tr'] - (2.45 if secs == 10 else 1.15), S[-1][0] + (.9 if secs == 10 else .6)); S.append((tw, 'scene', (.5, .5, 1.06, .5, .5, 1.0), .4, 'hold', None)); focus.append((tw, 0))
    rv = ws['reveal']; T['ding'] = None
    for c, k in L['rev']:
        t = cue(rv, c); nx = min([s for w, s, e in rv if s > t + .28] or [t + .5]); fx = L.get('fx', {}).get(str(k), 'win' if k == right else 'pop'); o = obj[k - 1]
        if k == right: T['ding'] = t
        if o and L.get('look', True): S.append((t, 'scene', (o[0], o[1], o[2] * .9, o[0], o[1], o[2] * 1.25), .5, 'ding' if k == right else '', k)); t = min(nx, t + .75)
        S.append((t, str(k), (.5, .5, 1.25, .5, .5, 1.02), .7, fx, k))
    for c, pic, fr in L.get('after', []): S.append((cue(rv, c), pic, fr, 1.6, 'pop', right))
    if 'bridge' in P:
        b = L.get('bridge')
        if b: S += [(cue(ws['bridge'], c) if c else T['bridge'], pic, fr, 2.0, 'pop', 0) for c, pic, fr in b]
        else: S.append((T['bridge'], str(right), frames_for(L, str(right))[1], 2.0, 'pop', 0))
    S.sort(key=lambda s: s[0]); out = []
    for i, s in enumerate(S):                              # cut anything that stays longer than MAX_SHOT
        t1 = S[i + 1][0] if i + 1 < len(S) else T['end']; dur = t1 - s[0]
        if dur < .12 and i: continue
        k = 1 if s[4] == 'hold' and dur < 3.4 else math.ceil(dur / MAX_SHOT - 1e-6); out.append(s); fr = frames_for(L, s[1])
        for j in range(1, k):
            last = out[-1][2]; f = fr[1] if max(last[2], last[5]) < 1.4 else fr[0]
            out.append((s[0] + dur * j / k, s[1], f, 2.4, 'cut', s[5]))
    T['shots'] = out; T['focus'] = sorted(focus); T['words'] = [w for k in ('setup', 'timer', 'reveal', 'bridge') for w in ws.get(k, [])]
    T['voice'] = [(P[k][0], at[k]) for k in P]; T['secs'] = secs
    return T


# ---------- drawing ----------
STOP = set('a an the is it its it\'s that that\'s of on in at to for and or his he he\'s they you your you\'ve got one was what who which how does from this these with by as but not no none just only gary gary\'s him'.split())


def cap_groups(ws, end, commas=False):
    G, cur = [], []
    for i, (w, s, e) in enumerate(ws):
        cur.append((w, s)); nx = ws[i + 1][1] if i + 1 < len(ws) else e + .25
        lone = i + 1 < len(ws) and len(cur) == 3 and w[-1] not in '.!?,' and ws[i + 1][0][-1] in '.!?'
        if (len(cur) >= 3 and not lone) or w[-1] in '.!?' or (w[-1] == ',' and (len(cur) > 1 or commas)) or nx - s > .8:
            G.append((cur, min(nx, e + .9))); cur = []
    return G


def cap_img(ws, size=96):
    """1-4 words; the most important one in gold."""
    c = [w for w, _ in ws]; best = max(range(len(c)), key=lambda i: (norm(c[i]) not in STOP, c[i].isupper() and len(norm(c[i])) > 1, len(norm(c[i]))))
    ims = [text_img(w.upper(), size, fill=GOLD if i == best and norm(w) not in STOP else WHITE, sw=14) for i, w in enumerate(c)]; g = 8
    h = max(i.shape[0] for i in ims); out = np.zeros((h, sum(i.shape[1] for i in ims) + g * (len(ims) - 1), 4), np.uint8); x = 0
    for i in ims: out[:i.shape[0], x:x + i.shape[1]] = np.maximum(out[:i.shape[0], x:x + i.shape[1]], i); x += i.shape[1] + g
    return out


def choice_pill(k, txt, mode, size=46):
    """Number + words. mode: plain, on (being named), bad, good."""
    t = text_img(txt.upper(), size, sw=0, maxw=1500); mark = mode in ('bad', 'good'); h = 92; w = 92 + t.shape[1] + 34 + (74 if mark else 0)
    bg = dict(plain=NAVY, on=(255, 120, 10), bad=RED, good=GREEN)[mode]
    def dr(c):
        c.translate(5, 5); rounded(c, 0, 0, w, h, h / 2); c.set_source_rgb(*[v / 255 for v in bg]); c.fill_preserve(); c.set_line_width(7); c.set_source_rgb(1, 1, 1); c.stroke()
        c.arc(h / 2, h / 2, 33, 0, 6.3); c.set_source_rgb(*[v / 255 for v in PANEL[k - 1]]); c.fill_preserve(); c.set_line_width(5); c.set_source_rgb(1, 1, 1); c.stroke()
        if mark:
            m = w - 56; c.set_line_width(13); c.set_line_cap(1); c.set_line_join(1); c.set_source_rgb(1, 1, 1)
            if mode == 'bad': c.move_to(m - 18, h / 2 - 18); c.line_to(m + 18, h / 2 + 18); c.move_to(m + 18, h / 2 - 18); c.line_to(m - 18, h / 2 + 18)
            else: c.move_to(m - 22, h / 2 + 2); c.line_to(m - 6, h / 2 + 18); c.line_to(m + 22, h / 2 - 18)
            c.stroke()
    im = cairo_layer(w + 10, h + 10, dr); a = im[..., 3].copy(); rgb = im[..., :3].copy(); num = text_img(str(k), 50, sw=0)
    V.blit(rgb, num, 5 + h / 2 - num.shape[1] / 2, 5 + h / 2 - num.shape[0] / 2); V.blit(rgb, t, 5 + 92, 5 + h / 2 - t.shape[0] / 2); im[..., :3] = rgb; im[..., 3] = a
    return im


def glow(P, x, y, col, r):
    yy, xx = np.mgrid[0:P.shape[0], 0:P.shape[1]].astype(np.float32); q = np.hypot(xx - x * 2720, yy - y * 1530)
    a = (np.exp(-(q / r) ** 2) + .45 * np.exp(-(q / (r * 3.2)) ** 2))[..., None]; core = np.exp(-(q / (r * .4)) ** 2)[..., None]
    P[:] = np.clip(P + np.array(col, np.float32) * a + 90 * core, 0, 255).astype(np.uint8)


def picture(d, L, name):
    if name in L.get('files', {}): path = f"{d}/{L['files'][name]}"
    elif name == 'scene' or name.isdigit(): path = f"{d}/raw/p{L['n']:02d}_{name}.jpg"
    else: path = f'{d}/raw/{name}.jpg'
    im = cv2.imread(path); assert im is not None, path
    im = cv2.cvtColor(im, cv2.COLOR_BGR2RGB); hh = int(im.shape[1] * 9 / 16); y = max(0, (im.shape[0] - hh) // 2)
    P = cv2.resize(im[y:y + hh], (2720, 1530), interpolation=cv2.INTER_AREA)
    if name in L.get('flip', []): P = P[:, ::-1].copy()
    g = L.get('grade', {}).get(name)
    if g == 'left': P = np.clip(P * np.clip(1.9 - np.linspace(0, 4.2, 2720), 1, 1.9)[None, :, None], 0, 255).astype(np.uint8)
    elif g: P = np.clip((P / 255.0) ** (g[3] if len(g) > 3 else 1) * 255 * np.array(g[:3], np.float32), 0, 255).astype(np.uint8)
    for x, y, c, r in L.get('lights', {}).get(name, []): glow(P, x, y, c, r)
    return P


class Puzzle:
    def __init__(s, d, script, layout, n):
        p = script['puzzles'][n - 1]; L = dict(layout['puzzles'][str(n)], n=n); s.p, s.L = p, L; s.T = plan(d, p, L); s.right = p['answer']
        s.pic = {k: picture(d, L, k) for k in {x[1] for x in s.T['shots']}}; s.N = round(s.T['end'] * FPS); s.rng = np.random.default_rng(n); s.pt = s.rng.random((90, 5))
        s.badges = [V.badge(i + 1, PANEL[i]) for i in range(len(p['choices']))]; s.lit = V.badge(s.right, PANEL[s.right - 1], True)
        s.caps = [(cap_img(g), g[0][1], e) for g, e in cap_groups(s.T['words'], s.T['end'], L['mood'] == 'speed')]
        s.bar = None
        if L.get('bar'):
            s.bar = [[choice_pill(i + 1, c, m) for c, m in ((c, 'plain'), (c, 'on'))] for i, c in enumerate(L.get('labels') or p['choices'])]
            tot = sum(b[0].shape[1] for b in s.bar) + 18 * (len(s.bar) - 1); s.bs = min(1.25, 1800 / tot); x = W / 2 - tot * s.bs / 2; s.bx = []
            for b in s.bar: s.bx.append(x + b[0].shape[1] * s.bs / 2); x += (b[0].shape[1] + 18) * s.bs
        s.res = [choice_pill(i + 1, c, 'good' if i + 1 == s.right else 'bad', 58) for i, c in enumerate(L.get('labels') or p['choices'])]
        s.heart, s.bigh = V.heart(46), V.heart(66); s.toast = text_img('WRONG?  LOSE A LIFE' if n > 1 else 'WRONG DOOR?  LOSE A LIFE', 62, fill=GOLD, sw=12)
        s.count = V.pill(f"{n} / {len(script['puzzles'])}", 40, NAVY, pad=20); s.speed = text_img(L['splash'], 190, fill=GOLD, sw=26) if L.get('splash') else None

    def frame(s, i):
        t = i / FPS; T, L = s.T, s.L; k = max(j for j, x in enumerate(T['shots']) if x[0] <= t + 1e-6); t0, pic, fr, mv, fx, lab = T['shots'][k]; u = t - t0
        e = 1 - (1 - min(1, u / mv)) ** 3 if mv < 1 else min(1, u / mv); c = [a + (b - a) * e for a, b in zip(fr[:3], fr[3:])]
        amp = {'boom': 26, 'splash': 20, 'fall': 12, 'bonk': 24}.get(fx, 0) * math.exp(-u * 5) + (3 if fx == 'shake' or T['tr'] - 3 < t < T['tr'] else 0) + (3 if fx == 'fall' else 0)
        sway = L.get('sway', 0) * math.sin(t * 1.7); M = V.cam_matrix(c[0], c[1], c[2] * (1 + amp / 900 + abs(L.get('sway', 0)) * .02), math.radians(amp * .05 * math.sin(t * 41) + sway))
        M[0, 2] += amp * math.sin(t * 57) * .5; M[1, 2] += amp * math.cos(t * 49) * .5
        f = cv2.warpAffine(s.pic[pic], M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        if fx == 'boom':
            for x, y, z, v, q in s.pt: cv2.circle(f, (int(x * W + 40 * math.sin(t * 3 + q * 9)), int((y - u * (.5 + v)) % 1 * H)), int(3 + z * 6), (255, 170 + int(q * 70), 60), -1, cv2.LINE_AA)
        elif fx == 'splash' and u < 1.4:
            for x, y, z, v, q in s.pt[:int(90 * (1 - u / 1.4))]: cv2.circle(f, (int((x + u * (.3 + v * .5)) % 1 * W), int((y + u * u * .4) % 1 * H)), int(3 + z * 9), (205, 240, 255), -1, cv2.LINE_AA)
        if pic in L.get('rain', []):
            g = f.copy()
            for x, y, z, v, q in s.pt:
                px, py = (x - t * .25) % 1 * W, (y + t * (1.6 + v)) % 1 * H; cv2.line(g, (int(px), int(py)), (int(px - 12), int(py + 46 + 30 * z)), (215, 230, 245), 2, cv2.LINE_AA)
            f = cv2.addWeighted(g, .55, f, .45, 0)
        if fx in ('boom', 'splash', 'win', 'flash') and u < .14: f = cv2.addWeighted(f, u / .14, np.full_like(f, 255), 1 - u / .14, 0)
        rem = T['tr'] - t
        if 0 < rem <= 3: q = .16 * (.5 + .5 * math.sin(rem * 4 * math.pi)); f = cv2.addWeighted(f, 1 - q, np.full_like(f, (255, 30, 20)), q, 0)
        foc = 0
        for a, b in T['focus']:
            if a <= t < T['tr']: foc = b
        if pic == 'scene' and L.get('badge') and t < T['bridge']:
            for j, (x, y) in enumerate(L['badge']):
                near = max(fr[2], fr[5]) > 1.45; who = lab or foc
                if near and who != j + 1: continue           # zoomed in: only the choice we are looking at keeps its number
                px, py = V.project(M, x, y); won = lab == s.right and j + 1 == s.right; z = c[2] ** .6 * (1.25 if won else 1); m = 62 * z
                px, py = min(max(px, m + 10), W - m - 10), min(max(py, 180 if px < 420 or px > 1600 else m + 10), H - m - 10)
                if lab: py = max(py, m + (175 if px + m > W - 70 - s.res[lab - 1].shape[1] else 30 if px > 420 else 160))     # keep clear of the answer label
                elif near: py = max(py, 190)
                py = min(py, (CAP_Y_BAR if s.bar else CAP_Y) - 60 - 66 * z)     # and of the captions
                V.center(f, s.lit if won else s.badges[j], px, py, 1, z * (1 + .04 * math.sin(t * 6 + j)))
        for j in range(5): V.blit(f, s.heart, 34 + j * 58, 32)
        V.blit(f, s.count, 34, 100)
        if s.bar and t < T['tr'] + .1:
            for j, b in sorted(enumerate(s.bar), key=lambda q: q[0] == foc - 1):
                a = (t - max(0, T['t0'] - .55) - .07 * j) / .28
                if a <= 0: continue
                on = foc == j + 1; V.center(f, b[1 if on else 0], s.bx[j], BAR_Y - (8 if on else 0), 1, s.bs * ease_out_back(a) * (1.10 if on else 1))
        if lab and lab > 0 and t >= T['tr']:
            t1 = min(x[0] for x in T['shots'] if x[5] == lab and x[0] >= T['tr']); im = s.res[lab - 1]; V.center(f, im, W - 44 - im.shape[1] / 2, 78, 1, ease_out_back((t - t1) / .22))
        if T['t0'] - .25 < t < T['tr'] + .2:
            fr_, hot = min(1, max(0, rem / T['secs'])), rem <= 3
            def dr(cc):
                m = 118; cc.arc(m, m, 112, 0, 6.3); cc.set_source_rgb(*[v / 255 for v in NAVY]); cc.fill(); cc.set_line_width(20); cc.arc(m, m, 94, 0, 6.3); cc.set_source_rgba(1, 1, 1, .18); cc.stroke()
                cc.set_source_rgb(*((1, .25, .2) if hot else (1, .55, .05)))
                if fr_ > 0: cc.arc(m, m, 94, -math.pi / 2, -math.pi / 2 + 2 * math.pi * fr_); cc.stroke()
            pu = 1 + .12 * max(0, 1 - ((t - T['t0']) % 1) * 4) if t > T['t0'] else 1
            V.center(f, cairo_layer(236, 236, dr), *TIMER_C, 1, pu); V.center(f, text_img(str(max(0, min(T['secs'], math.ceil(rem)))), 110, sw=8), *TIMER_C)
        cy = CAP_Y_BAR if s.bar and T['t0'] - .55 < t < T['tr'] + .1 else CAP_Y
        for im, s0, s1 in s.caps:
            if s0 - .03 <= t < s1 - .03: V.center(f, im, W / 2, cy, 1, min(1, (W - 160) / im.shape[1]) * (.8 + .2 * ease_out_back((t - s0 + .03) / .16)))
        if s.speed is not None and t < 1.5: V.center(f, s.speed, W / 2, 470, min(1, (1.5 - t) / .2), ease_out_back(t / .3))
        u2 = t - T['bridge'] + .1
        if L.get('toast', True) and 0 < u2 < 2.0: V.center(f, s.toast, W / 2 + 10, TOP_Y + 12, 1, ease_out_back(u2 / .25)); V.center(f, s.bigh, W / 2 + s.toast.shape[1] / 2 + 60, TOP_Y + 12, 1, ease_out_back(u2 / .25) * (1 + .15 * math.sin(t * 14)))
        if s.p['n'] > 1 and t < .32: V.wipe(f, t / .32, PANEL[s.p['n'] % 4])
        return f

    def audio(s):
        n = int(round(s.N / FPS * SR)); x = np.zeros(n, np.float32); T = s.T; rng = s.rng
        def put(a, at, g=1.0):
            i = max(0, int(at * SR)); k = min(a.size, n - i)
            if k > 0: x[i:i + k] += (a[:k] * g).astype(np.float32)
        for a, at in T['voice']: put(a, at, 1.15)
        for k in range(T['secs']): put(R.sfx_tick(loud=k >= T['secs'] - 3), T['t0'] + k, .7)
        if s.p['n'] > 1: put(V.whoosh(), 0, .8)
        m = int(.9 * SR); q = np.arange(m) / SR; nz = rng.normal(0, 1, m).astype(np.float32); low = np.convolve(nz, np.ones(60) / 60, 'same') * 6
        for t0, pic, fr, mv, fx, lab in T['shots']:
            if fx == 'boom': put(low * np.exp(-q * 5) * .35 + np.sin(2 * np.pi * 55 * q) * np.exp(-q * 6) * .5, t0)
            elif fx == 'splash': put(np.convolve(nz, np.ones(8) / 8, 'same') * np.exp(-q * 4.5) * .55, t0)
            elif fx == 'bonk': put(np.sin(2 * np.pi * np.cumsum(170 * np.exp(-q * 9) + 60) / SR) * np.exp(-q * 9) * .6 + low * np.exp(-q * 14) * .3, t0)
            elif fx == 'fall': put(np.sin(2 * np.pi * np.cumsum(900 * np.exp(-q * 1.6)) / SR) * np.exp(-q * 1.2) * .14, t0)
            elif fx == 'boing': put(np.sin(2 * np.pi * np.cumsum(260 + 130 * np.sin(q * 38) * np.exp(-q * 3)) / SR) * np.exp(-q * 4) * .2, t0)
            elif fx == 'sad': put(np.concatenate([R.tone([f, f * 2], .24 if j < 2 else .7, 5, .16) for j, f in enumerate((311, 294, 262))]), t0)
            elif fx == 'ding': put(R.tone([1047, 1568], .7, 6, .3), t0)
            elif fx == 'win': put(R.sfx_win(), t0)
            elif fx == 'whoosh': put(V.whoosh(), t0 - .12, .7)
            elif fx == 'pop': put(R.sfx_pop(), t0, .9)
        if s.L.get('alarm'):                               # the real signal: seven short, one long
            seq = np.concatenate([np.concatenate([np.ones(int(.17 * SR)), np.zeros(int(.09 * SR))]) for _ in range(7)] + [np.ones(int(1.0 * SR))]); seq = np.convolve(seq, np.ones(200) / 200, 'same')
            z = np.arange(seq.size) / SR; horn = np.sign(np.sin(2 * np.pi * 392 * z)) * .4 + np.sin(2 * np.pi * 466 * z) * .6
            put(horn * seq * .07, T['ta'] + 1.2); put(horn * seq * .16, T['tr'] - 2.9)
        return x


class Card:
    """Lives check, and the ending with room for YouTube's end-screen videos."""
    def __init__(s, d, script, layout, kind, n):
        s.kind = kind; s.voice = None; s.heart = V.heart(120)
        if kind == 'card':
            c = layout['cards'][str(n)]; L = dict(layout['puzzles'][str(n)], n=n); s.end = 2.3; s.lines = [text_img(c[0], 130, fill=GOLD, sw=18), text_img(c[1], 64, sw=12)]
            bg = cv2.resize(picture(d, L, c[2]), (W, H), interpolation=cv2.INTER_AREA); s.bg = (cv2.GaussianBlur(bg, (0, 0), 12) * .42).astype(np.uint8)
        else:
            x = pcm(f'{d}/voice/outro.mp3'); ws = json.load(open(f'{d}/voice/outro.json')); s.voice, w = take(x, ws, 0, x.size / SR); s.at = .25
            w = [(a, b + s.at, c + s.at) for a, b, c in w]; O = layout['outro']; L = dict(O, n=0); s.talk = w[-1][2] + .35; s.end = s.talk + END_HOLD
            s.shots = [(cue(w, c) if c else 0, p, fr) for c, p, fr in O['shots']]; s.pic = {p: picture(d, L, p) for _, p, _ in s.shots}
            s.caps = [(cap_img(g), g[0][1], e) for g, e in cap_groups(w, s.talk)]
            bg = cv2.resize(picture(d, L, O['end_picture']), (W, H), interpolation=cv2.INTER_AREA); s.bg = (bg * .55).astype(np.uint8); s.lines = [text_img(t, 92 if i == 0 else 60, fill=GOLD if i == 0 else WHITE, sw=14, maxw=900) for i, t in enumerate(O['end_lines'])]
        s.N = round(s.end * FPS)

    def frame(s, i):
        t = i / FPS
        if s.kind == 'card':
            f = s.bg.copy()
            for j in range(5):
                a = (t - .10 - .09 * j) / .25
                if a > 0: V.center(f, s.heart, W / 2 + (j - 2) * 165, 400, 1, ease_out_back(a) * (1 + .06 * math.sin(t * 9 + j)))
            for k, l in enumerate(s.lines):
                a = (t - .25 - .3 * k) / .25
                if a > 0: V.center(f, l, W / 2, 600 + k * 130, 1, ease_out_back(a))
        elif t < s.talk:
            k = max(j for j, x in enumerate(s.shots) if x[0] <= t + 1e-6); t0, p, fr = s.shots[k]; e = min(1, (t - t0) / 2.6); c = [a + (b - a) * e for a, b in zip(fr[:3], fr[3:])]
            f = cv2.warpAffine(s.pic[p], V.cam_matrix(*c), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            for im, a, b in s.caps:
                if a - .03 <= t < b - .03: V.center(f, im, W / 2, CAP_Y, 1, min(1, (W - 160) / im.shape[1]) * (.8 + .2 * ease_out_back((t - a + .03) / .16)))
        else:
            u = t - s.talk; f = cv2.convertScaleAbs(s.bg); hh = [l.shape[0] + 30 for l in s.lines]; y = 540 - sum(hh) / 2
            for k, l in enumerate(s.lines):
                a = (u - .1 - .3 * k) / .3
                if a > 0: V.center(f, l, 500, y + hh[k] / 2, 1, ease_out_back(a) * (1 + .015 * math.sin(u * 4 + k)))
                y += hh[k]
        if t < .32: V.wipe(f, t / .32, PANEL[1])
        return f

    def audio(s):
        n = int(round(s.N / FPS * SR)); x = np.zeros(n, np.float32)
        def put(a, at, g=1.0): i = int(at * SR); k = min(a.size, n - i); x[i:i + k] += a[:k] * g
        put(V.whoosh(), 0, .8)
        if s.kind == 'card':
            for j in range(5): put(R.sfx_pop(), .10 + .09 * j, .7)
        else:
            put(s.voice, s.at, 1.15)
            for t0, *_ in s.shots[1:]: put(R.sfx_pop(), t0, .5)
            put(R.sfx_win(), s.talk, .8)
        return x


# ---------- segments ----------
def key(d, seg):
    h = hashlib.sha256(open(os.path.abspath(__file__), 'rb').read()); L = json.load(open(f'{d}/layout.json')); S = json.load(open(f'{d}/script.json')); kind, n = seg
    h.update(json.dumps([S['puzzles'][n - 1] if n else S['outro'], L['puzzles'].get(str(n)), L['cards'].get(str(n)) if kind == 'card' else 0, L['outro'] if kind == 'outro' else 0]).encode())
    fs = [f'{d}/raw/{f}' for f in sorted(os.listdir(f'{d}/raw')) if f.startswith(f'p{n:02d}_') or (kind == 'outro' and f[0] != 'p')] + [f'{d}/voice/' + (f'p{n:02d}' if n else 'outro') + e for e in ('.mp3', '.json')]
    for f in fs: h.update(open(f, 'rb').read())
    return h.hexdigest()[:12]


def build(d, seg):
    S, L = json.load(open(f'{d}/script.json')), json.load(open(f'{d}/layout.json'))
    return Puzzle(d, S, L, seg[1]) if seg[0] == 'p' else Card(d, S, L, *seg)


def render_seg(a):
    d, seg = a; os.makedirs(f'{d}/work', exist_ok=True); name = f'{d}/work/{seg[0]}{seg[1]:02d}_{key(d, seg)}'
    if all(os.path.exists(name + e) for e in ('.mp4', '.npy', '.json')): return name
    B = build(d, seg)
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '21', '-maxrate', '9M', '-bufsize', '18M',
                           '-pix_fmt', 'yuv420p', '-g', '60', '-threads', '1', '-f', 'mp4', name + '.tmp'], stdin=subprocess.PIPE)
    for i in range(B.N): ff.stdin.write(B.frame(i).tobytes())
    ff.stdin.close()
    if ff.wait(): raise RuntimeError(f'encoding failed: {seg}')
    x = B.audio(); k = round(B.N / FPS * SR); y = np.zeros(k, np.float32); m = min(k, x.size); y[:m] = x[:m]; np.save(name + '.npy', y)
    info = dict(length=B.N / FPS, **({k: B.T[k] for k in ('t0', 'tr', 'ding', 'bridge', 'end', 'shots', 'words', 'secs')} if seg[0] == 'p' else dict(talk=getattr(B, 'talk', 0))))
    json.dump(info, open(name + '.json', 'w')); os.replace(name + '.tmp', name + '.mp4'); print('made', seg, f'{B.N / FPS:.1f}s', flush=True)
    return name


def music(total, marks):
    """Synthetic beat over the whole video. marks: [(start second, mood)]; every mood has its own notes and speed."""
    n = int(total * SR); x = np.zeros(n, np.float32); rng = np.random.default_rng(1)
    def put(s, a, g=1.0): i = int(a * SR); k = min(s.size, n - i); x[i:i + k] += s[:max(0, k)] * g if k > 0 else 0
    tt = np.arange(int(.28 * SR)) / SR; kick = (np.sin(2 * np.pi * (45 * tt + 60 * (1 - np.exp(-tt * 28)) / 28 * 1.6)) * np.exp(-tt * 13)).astype(np.float32)
    hat = (rng.normal(0, 1, 1800) * np.exp(-np.arange(1800) / 260)).astype(np.float32); hat -= np.convolve(hat, np.ones(6) / 6, 'same')
    MOOD = dict(ship=(132, [55, 55, 65.4, 49]), deck=(126, [65.4, 73.4, 87.3, 73.4]), speed=(160, [55, 58.3, 55, 49]), sea=(120, [49, 58.3, 65.4, 43.7]), storm=(144, [49, 46.2, 49, 41.2]), home=(116, [65.4, 98, 110, 87.3]))
    for (a, mood), (b, _) in zip(marks, marks[1:] + [(total, '')]):
        bpm, bass = MOOD[mood]; beat = 60 / bpm; t, i = a, 0
        while t < b - .05:
            f = bass[i // 4 % 4]; put(kick, t, .22); put(hat, t + beat / 2, .05)
            for h in (0, .5, .75): put(R.tone([f * 2, f * 4], .22, 14, .10), t + h * beat)
            if i % 8 in (2, 5) and mood != 'ship': put(R.tone([f * 6, f * 8], .3, 10, .03), t)
            t += beat; i += 1
    return x


def main(d, out, only=None, jobs=None):
    S, L = json.load(open(f'{d}/script.json')), json.load(open(f'{d}/layout.json')); nums = only or [p['n'] for p in S['puzzles']]; segs = []
    for n in nums:
        segs.append(('p', n))
        if not only and str(n) in L['cards']: segs.append(('card', n))
    if not only: segs.append(('outro', 0))
    with Pool(jobs or os.cpu_count()) as pool: names = pool.map(render_seg, [(d, s) for s in segs], chunksize=1)
    lst = f'{d}/work/list.txt'; open(lst, 'w').write(''.join(f"file '{os.path.abspath(n)}.mp4'\n" for n in names))
    ps = [np.load(n + '.npy') for n in names]; t, rows, marks = 0.0, [], []
    for s, n, a in zip(segs, names, ps):
        rows.append(dict(kind=s[0], n=s[1], start=round(t, 4), **json.load(open(n + '.json')))); mood = L['puzzles'][str(s[1])]['mood'] if s[1] else 'home'
        if not marks or marks[-1][1] != mood: marks.append((t, mood))
        t += a.size / SR
    x = np.concatenate(ps); m = music(t, marks); env = np.convolve(np.abs(x), np.ones(2400) / 2400, 'same'); m = m[:x.size] * MUSIC * (1 - .35 * np.clip(env / .08, 0, 1)); x[:m.size] += m   # music dips under the voice
    x /= max(1, np.abs(x).max() / .97); wav = f'{d}/work/mix.wav'
    with wave.open(wav, 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype(np.int16).tobytes())
    ln = subprocess.run(['ffmpeg', '-hide_banner', '-i', wav, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr; g = -13.6 - float(re.findall(r'I:\s+(-?[\d.]+) LUFS', ln)[-1])
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-af', f'volume={g:.2f}dB,alimiter=limit=0.84:level=0', '-ar', '48000', '-ac', '2',
                    '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', out], check=True)
    json.dump(dict(total=t, segments=rows), open(out + '.timing.json', 'w'), indent=1); print('wrote', out, f'{int(t // 60)}:{t % 60:04.1f}', f'{os.path.getsize(out) / 1e6:.0f} MB')


if __name__ == '__main__':
    a = sys.argv[1:]; opt = lambda k: a[a.index(k) + 1] if k in a else None
    main(a[0].rstrip('/'), a[1], [int(v) for v in opt('--only').split(',')] if opt('--only') else None, int(opt('--jobs') or 0) or None)
