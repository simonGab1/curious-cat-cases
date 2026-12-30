"""Ten Second Rescue: turn one puzzle of a choices video into a vertical Short (1080x1920, 30 fps), with tall pictures and Emma's existing recording.

Inputs:  <dir>/shorts/shorts.json   per Short: puzzle, skip (first words left out), pictures, where the choices are, which word shows what
         <dir>/shorts/raw/          <name>_scene.jpg and <name>_1..4.jpg, painted 9:16
         <dir>/script.json, <dir>/voice/   of the long video
Safe area: nothing important in the top 120 px, the bottom 480 px or the right 130 px of the lower half (YouTube's buttons and title).
Usage: python render_short.py <dir> <name> out.mp4 [--still 1.0,5.2 out.png]"""
import json, math, os, re, subprocess, sys, wave
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render as R, render_long as V, render_choices as C
from render import text_img, cairo_layer, NAVY, PANEL, SR
W, H, FPS, PW, PH = 1080, 1920, 30, 1440, 2560
GOLD, eob = C.GOLD, C.ease_out_back
TIMER, PILL_Y, CAP_Y = (540, 262), 452, 1370


def cam(cx, cy, z, dx=0, dy=0):
    b = W / PW * 1.012 * z; hw, hh = W / 2 / b, H / 2 / b; X = min(max(cx * PW, hw), PW - hw); Y = min(max(cy * PH, hh), PH - hh)
    return np.array([[b, 0, W / 2 - b * X + dx], [0, b, H / 2 - b * Y + dy]])


class Short:
    def __init__(s, d, name):
        s.c = c = json.load(open(f'{d}/shorts/shorts.json'))[name]; p = s.p = next(q for q in json.load(open(f'{d}/script.json'))['puzzles'] if q['n'] == c['puzzle']); s.right = p['answer']; P = C.parts(d, p)
        if c.get('skip'):
            a, w = P['setup']; t = w[c['skip']][1] - .05; P['setup'] = (a[int(t * SR):].copy(), [(x, y - t, z - t) for x, y, z in w[c['skip']:]]); P['setup'][0][:200] *= np.linspace(0, 1, 200)
        if not c.get('bridge', True): P.pop('bridge', None)
        t0 = .04 + P['setup'][0].size / SR + .08; s.t0, s.tr = t0, t0 + 10; at = dict(setup=.04, timer=t0 + .05, reveal=t0 + 10.08); at['bridge'] = at['reveal'] + P['reveal'][0].size / SR + .08
        last = 'bridge' if 'bridge' in P else 'reveal'; s.end = math.ceil((at[last] + P[last][0].size / SR + c.get('tail', .5)) * FPS) / FPS; s.N = round(s.end * FPS)
        s.voice = [(P[k][0], at[k]) for k in P]; ws = {k: [(w, a + at[k], b + at[k]) for w, a, b in P[k][1]] for k in P}; s.words = [w for k in ('setup', 'timer', 'reveal', 'bridge') for w in ws.get(k, [])]
        assert ws['timer'][-1][2] < s.tr, 'Emma is still talking when the timer ends'
        cue = lambda k, w: C.cue(ws[k], w); S = [(0, 'scene', c['open'], '', 0)]; s.focus = []
        for w, pic, fr in c.get('setup', []): S.append((cue('setup', w), pic, fr, 'pop', 0))
        for i, w in enumerate(c['timer']):
            t = cue('timer', w); o = c['obj'][i]; s.focus.append((t, i + 1)); S.append((t, 'scene', [o[0], o[1], o[2], o[0], o[1], o[2] * 1.12, o[3] if len(o) > 3 else CAP_Y], 'whoosh', 0))
        for w, fr in c.get('late', []): t = cue('timer', w); s.focus.append((t, 0)); S.append((t, 'scene', fr, 'whoosh', 0))
        t = max(s.tr - 2.4, S[-1][0] + .9); s.focus.append((t, 0)); S.append((t, 'grid', [.5, .5, 1.0, .5, .5, 1.0], 'pop', 0))
        for w, k in c['rev']: S.append((cue('reveal', w), str(k), c['pic'].get(str(k), [.5, .5, 1.2, .5, .5, 1.02]), c.get('fx', {}).get(str(k), 'win' if k == s.right else 'pop'), k))
        for w, pic, fr in c.get('after', []): S.append((cue('reveal', w), pic, fr, 'pop', s.right))
        if 'bridge' in P:
            for w, pic, fr in c.get('bridge_shots', []): S.append((cue('bridge', w) if w else at['bridge'], pic, fr, 'pop', 0))
        S.sort(key=lambda x: x[0]); s.S = S; s.bridge = at['bridge']; s.cta = max(cue(last, c['cta_at']) if c.get('cta_at') else 0, s.end - 2.9)
        s.pic = {}
        for k in {x[1] for x in S} - {'grid'}:
            im = cv2.imread(f'{d}/shorts/raw/{name}_{k}.jpg'); assert im is not None, k; h = int(im.shape[1] * 16 / 9); y = max(0, (im.shape[0] - h) // 2); s.pic[k] = cv2.cvtColor(cv2.resize(im[y:y + h], (PW, PH), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB)
        g = np.empty((H, W, 3), np.uint8); g[:] = cv2.GaussianBlur(cv2.resize(s.pic['scene'], (W, H)), (0, 0), 30) * .5; s.tiles = []; tw, th = 500, 452
        for i, o in enumerate(c.get('grid', c['obj'])):       # the four choices next to each other, inside the safe area
            w = PW / o[2]; h = w * th / tw; x = min(max(o[0] * PW - w / 2, 0), PW - w); y = min(max(o[1] * PH - h / 2, 0), PH - h); im = cv2.resize(s.pic['scene'][int(y):int(y + h), int(x):int(x + w)], (tw, th), interpolation=cv2.INTER_AREA)
            X, Y = 30 + (i % 2) * 520, 400 + (i // 2) * 472; cv2.rectangle(g, (X - 7, Y - 7), (X + tw + 6, Y + th + 6), PANEL[i], -1); g[Y:Y + th, X:X + tw] = im; s.tiles.append((X + 78, Y + 78))
        s.gridpic = g; lab = c['labels']; s.badges = [V.badge(i + 1, PANEL[i]) for i in range(4)]; fit = lambda im: im if im.shape[1] <= 980 else cv2.resize(im, None, fx=980 / im.shape[1], fy=980 / im.shape[1], interpolation=cv2.INTER_AREA)
        s.on = [fit(C.choice_pill(i + 1, x, 'on', 62)) for i, x in enumerate(lab)]; s.res = [fit(C.choice_pill(i + 1, x, 'good' if i + 1 == s.right else 'bad', 62)) for i, x in enumerate(lab)]
        s.caps = [(C.cap_img(g, 100), g[0][1], e) for g, e in C.cap_groups(s.words, s.end)]; s.title = [text_img(x, 104 if i == 0 else 84, fill=GOLD if i == 0 else (255, 255, 255), sw=16, maxw=980) for i, x in enumerate(c['title'])]
        s.ctas = [text_img('18 CHOICES. 5 LIVES.', 92, fill=GOLD, sw=16, maxw=980), text_img('FULL VIDEO: TAP THE LINK', 66, sw=13, maxw=980)]; s.pt = np.random.default_rng(c['puzzle']).random((90, 5))

    def frame(s, i):
        t = i / FPS; k = max(j for j, x in enumerate(s.S) if x[0] <= t + 1e-6); t0, pic, fr, fx, lab = s.S[k]; t1 = s.S[k + 1][0] if k + 1 < len(s.S) else s.end; u = t - t0
        e = min(1, u / max(.7, t1 - t0)); e = 1 - (1 - e) ** 2; c = [a + (b - a) * e for a, b in zip(fr[:3], fr[3:6])]
        amp = {'boom': 24, 'splash': 18, 'fall': 10}.get(fx, 0) * math.exp(-u * 5) + (3 if s.tr - 3 < t < s.tr else 0); M = cam(*c[:2], c[2] * (1 + amp / 500), amp * math.sin(t * 57) * .5, amp * math.cos(t * 49) * .5)
        if pic == 'grid': f = s.gridpic.copy()
        else: f = cv2.warpAffine(s.pic[pic], M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        if fx == 'boom':
            for x, y, z, v, q in s.pt[:60]: cv2.circle(f, (int(x * W + 30 * math.sin(t * 3 + q * 9)), int((y - u * (.4 + v)) % 1 * H)), int(3 + z * 6), (255, 170 + int(q * 70), 60), -1, cv2.LINE_AA)
        if fx in ('boom', 'splash', 'win') and u < .13: f = cv2.addWeighted(f, u / .13, np.full_like(f, 255), 1 - u / .13, 0)
        rem = s.tr - t; foc = 0
        if 0 < rem <= 3: q = .15 * (.5 + .5 * math.sin(rem * 4 * math.pi)); f = cv2.addWeighted(f, 1 - q, np.full_like(f, (255, 30, 20)), q, 0)
        for a, b in s.focus:
            if a <= t < s.tr: foc = b
        if pic == 'scene' and t < s.tr + .05 and t > s.c.get('badges_from', .5):
            near = max(fr[2], fr[5]) > 1.3
            for j, (x, y) in enumerate(s.c['badge']):
                if near: continue                      # zoomed in: the label already carries the number
                q = M @ np.array([x * PW, y * PH, 1]); z = 1.0 if near else .92; V.center(f, s.badges[j], min(max(q[0], 90), W - 90), min(max(q[1], 560), 1270), 1, z * (1 + .04 * math.sin(t * 6 + j)))
        if pic == 'grid':
            for j, (x, y) in enumerate(s.tiles): V.center(f, s.badges[j], x, y, 1, 1 + .06 * math.sin(t * 9 + j * 1.5))
        if t < min(s.t0 - .3, 2.6):
            y = 250
            for j, l in enumerate(s.title): V.center(f, l, W / 2, y + l.shape[0] / 2, 1, eob((t + .22 - .08 * j) / .22)); y += l.shape[0] + 4
        if foc and t < s.tr: tt = max(a for a, b in s.focus if a <= t); V.center(f, s.on[foc - 1], W / 2, PILL_Y, 1, eob((t - tt) / .2))
        if lab and t >= s.tr: ta = min(x[0] for x in s.S if x[4] == lab); V.center(f, s.res[lab - 1], W / 2, 330, 1, eob((t - ta) / .2)) if t < s.cta or not s.c.get('cta', True) else 0
        if s.t0 - .2 < t < s.tr + .1:
            fr_, hot = min(1, max(0, rem / 10)), rem <= 3
            def dr(cc):
                m = 118; cc.arc(m, m, 112, 0, 6.3); cc.set_source_rgb(*[v / 255 for v in NAVY]); cc.fill(); cc.set_line_width(20); cc.arc(m, m, 94, 0, 6.3); cc.set_source_rgba(1, 1, 1, .18); cc.stroke(); cc.set_source_rgb(*((1, .25, .2) if hot else (1, .55, .05)))
                if fr_ > 0: cc.arc(m, m, 94, -math.pi / 2, -math.pi / 2 + 2 * math.pi * fr_); cc.stroke()
            V.center(f, cairo_layer(236, 236, dr), *TIMER, 1, 1 + .1 * max(0, 1 - ((t - s.t0) % 1) * 4) if t > s.t0 else 1); V.center(f, text_img(str(max(0, min(10, math.ceil(rem)))), 110, sw=8), *TIMER)
        for im, a, b in s.caps:
            if a - .03 <= t < b - .03: V.center(f, im, W / 2 - 10, fr[6] if len(fr) > 6 else CAP_Y, 1, min(1, 960 / im.shape[1]) * (.8 + .2 * eob((t - a + .03) / .16)))
        if s.c.get('cta', True) and t >= s.cta:
            for j, l in enumerate(s.ctas): V.center(f, l, W / 2, 270 + 125 * j, 1, eob((t - s.cta - .12 * j + .02) / .22) if t - s.cta > .12 * j else .05)
        return f

    def audio(s):
        n = int(round(s.N / FPS * SR)); x = np.zeros(n, np.float32); rng = np.random.default_rng(3)
        def put(a, at, g=1.0): i = max(0, int(at * SR)); k = min(a.size, n - i); x[i:i + k] += (a[:k] * g).astype(np.float32) if k > 0 else 0
        for a, at in s.voice: put(a, at, 1.15)
        for k in range(10): put(R.sfx_tick(loud=k >= 7), s.t0 + k, .7)
        m = int(.9 * SR); q = np.arange(m) / SR; nz = rng.normal(0, 1, m).astype(np.float32); low = np.convolve(nz, np.ones(60) / 60, 'same') * 6
        for t0, pic, fr, fx, lab in s.S:
            if fx == 'boom': put(low * np.exp(-q * 5) * .35 + np.sin(2 * np.pi * 55 * q) * np.exp(-q * 6) * .5, t0)
            elif fx == 'splash': put(np.convolve(nz, np.ones(8) / 8, 'same') * np.exp(-q * 4.5) * .55, t0)
            elif fx == 'fall': put(np.sin(2 * np.pi * np.cumsum(900 * np.exp(-q * 1.6)) / SR) * np.exp(-q * 1.2) * .14, t0)
            elif fx == 'sad': put(np.concatenate([R.tone([f, f * 2], .24 if j < 2 else .7, 5, .16) for j, f in enumerate((311, 294, 262))]), t0)
            elif fx == 'win': put(R.sfx_win(), t0)
            elif fx == 'whoosh': put(V.whoosh(), t0 - .12, .7)
            elif fx == 'pop': put(R.sfx_pop(), t0, .9)
        m = C.music(s.end, [(0, s.c.get('mood', 'ship'))])[:n]; env = np.convolve(np.abs(x), np.ones(2400) / 2400, 'same'); x[:m.size] += m * C.MUSIC * (1 - .35 * np.clip(env[:m.size] / .08, 0, 1))
        return x / max(1, np.abs(x).max() / .97)


def main(d, name, out):
    s = Short(d, name); tmp = out + '.video.mp4'; ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '30', '-i', '-', '-c:v', 'libx264', '-preset', 'fast', '-crf', '19', '-pix_fmt', 'yuv420p', '-g', '60', tmp], stdin=subprocess.PIPE)
    for i in range(s.N): ff.stdin.write(s.frame(i).tobytes())
    ff.stdin.close(); assert not ff.wait(); wav = out + '.wav'
    with wave.open(wav, 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((s.audio() * 32767).astype(np.int16).tobytes())
    ln = subprocess.run(['ffmpeg', '-hide_banner', '-i', wav, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr; g = -13.6 - float(re.findall(r'I:\s+(-?[\d.]+) LUFS', ln)[-1])
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', tmp, '-i', wav, '-c:v', 'copy', '-af', f'volume={g:.2f}dB,alimiter=limit=0.84:level=0', '-ar', '48000', '-ac', '2', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', '-shortest', out], check=True)
    os.remove(tmp); os.remove(wav); print(out, f'{s.end:.1f}s', 'first timer', round(s.t0, 1), 'answer', round(s.tr, 1), f'{os.path.getsize(out) / 1e6:.0f} MB')


if __name__ == '__main__':
    a = sys.argv[1:]
    if '--still' in a:
        s = Short(a[0], a[1]); ts = [float(x) for x in a[a.index('--still') + 1].split(',')]; cv2.imwrite(a[a.index('--still') + 2], cv2.cvtColor(np.hstack([cv2.resize(s.frame(int(x * 30)), (360, 640), interpolation=cv2.INTER_AREA) for x in ts]), cv2.COLOR_RGB2BGR))
    else: main(*a[:3])
