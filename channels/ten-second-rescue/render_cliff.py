"""Ten Second Rescue: the cliffhanger Short. Four quick disasters, one last choice, and it stops before the answer.
Inputs: <dir>/shorts/cliff.mp3 + cliff.json (Emma, one take), <dir>/shorts/raw/ (tall pictures).
Usage: python render_cliff.py <dir> out.mp4 [--still 1.0,5.2 out.png]"""
import json, math, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render as R, render_long as V, render_choices as C, render_short as S
from render import text_img, cairo_layer, NAVY, PANEL, SR
W, H, FPS, PW, PH, GOLD, CAP_Y, eob = S.W, S.H, S.FPS, S.PW, S.PH, S.GOLD, S.CAP_Y, S.eob
RED, GRN = (255, 50, 40), (40, 255, 110)
L = json.load(open(os.path.join(sys.argv[1], 'shorts', 'cliff_layout.json')))
SHIPS = L['ships']                              # [x, y] of each ship in the picture, 0..1


class Cliff(S.Short):
    def __init__(s, d):
        ws = json.load(open(f'{d}/shorts/cliff.json')); x = C.pcm(f'{d}/shorts/cliff.mp3'); w = lambda t: next(i for i, a in enumerate(ws) if C.norm(a[0]) == t)
        iL, iO, iK = w('last'), [i for i, a in enumerate(ws) if C.norm(a[0]) == 'one'][2], w('locked')
        cut = lambda i, j: C.take(x, ws[i:j], (ws[i - 1][2] + ws[i][1]) / 2 / C.SPEED if i else 0, (ws[j - 1][2] + ws[j][1]) / 2 / C.SPEED if j < len(ws) else x.size / SR)
        P = [cut(0, iL), cut(iL, iO), cut(iO, iK), cut(iK, len(ws))]; t, s.voice, s.words, at = .04, [], [], []
        for k, (a, q) in enumerate(P):
            at.append(t); s.voice.append((a, t)); s.words += [(z, m + t, n + t) for z, m, n in q]; t += a.size / SR + .04
            if k == 1: s.t0 = t; t += .03
            if k == 2: s.tr = s.t0 + 5; assert t < s.tr, t; t = s.tr + .12
        s.end = math.ceil((t + .7) * FPS) / FPS; s.N = round(s.end * FPS); s.cut = at[3]
        cue = lambda c: C.cue(s.words, c); wr = [cue('Wrong'), cue('Wrong#2'), cue('Wrong#3'), cue('And')]; F = L['frames']; s.hit = [a + .12 for a in wr]
        s.S = [(0, 'a', F['hook'], '', 0)] + [(a, k, F[k], fx, 0) for a, k, fx in zip(wr, ('fire', 'bucket', 'boat', 'bear'), ('boom', 'boom', 'splash', 'boom'))]
        s.S += [(cue('Last'), 'sea', F['last'], 'pop', 0), (cue('One'), 'flare', F['flare'], 'pop', 0), (cue('Three'), 'sea', F['wide'], 'whoosh', 0)]
        s.shipt = [(s.words[i][1], k) for k, i in enumerate([j for j, a in enumerate(s.words) if a[1] > s.t0 - .01 and C.norm(a[0]) in ('one', 'two', 'three') and C.norm(s.words[min(j + 1, len(s.words) - 1)][0]) == 'shows'])]; assert len(s.shipt) == 3
        s.S += [(a, 'sea', [SHIPS[k][0], SHIPS[k][1] + .03, 2.1, SHIPS[k][0], SHIPS[k][1] + .03, 2.3], 'whoosh', 0) for a, k in s.shipt] + [(cue('Which'), 'sea', F['wide'], 'pop', 0), (s.tr + .05, 'end', F['end'], 'pop', 0)]
        s.S.sort(key=lambda z: z[0]); s.c = {'mood': 'sea'}; s.pic = {}
        for k in {z[1] for z in s.S}:
            im = cv2.imread(f"{d}/shorts/raw/{L['files'][k]}.jpg"); h = int(im.shape[1] * 16 / 9); y = max(0, (im.shape[0] - h) // 2); s.pic[k] = cv2.cvtColor(cv2.resize(im[y:y + h], (PW, PH), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB)
        s.caps = [(C.cap_img(g, 100), g[0][1], e) for g, e in C.cap_groups(s.words, s.end)]; s.pt = np.random.default_rng(4).random((90, 5)); s.heart = V.heart(96)
        g = cv2.cvtColor(s.heart[..., :3].astype(np.uint8), cv2.COLOR_RGB2GRAY); s.dead = s.heart.copy(); s.dead[..., :3] = (g[..., None] * .35).astype(s.heart.dtype)
        s.title = [text_img('5 LIVES.', 128, fill=GOLD, sw=18), text_img('CAN YOU SAVE GARY?', 84, sw=15, maxw=980)]; s.badges = [V.badge(i + 1, PANEL[i]) for i in range(3)]
        s.end1 = [text_img('CHOICE 17', 150, fill=GOLD, sw=20, maxw=960), text_img('ANSWER IN THE FULL VIDEO', 72, sw=14, maxw=960)]; s.last = text_img('LAST LIFE!', 120, fill=GOLD, sw=18)
        def ar(cc):
            cc.move_to(90, 20); cc.line_to(170, 20); cc.line_to(170, 150); cc.line_to(230, 150); cc.line_to(130, 270); cc.line_to(30, 150); cc.line_to(90, 150); cc.close_path(); cc.set_line_join(1); cc.set_line_width(26); cc.set_source_rgb(*[v / 255 for v in NAVY]); cc.stroke_preserve(); cc.set_source_rgb(1, .84, .16); cc.fill()
        s.arrow = cairo_layer(260, 290, ar)

    def frame(s, i):
        t = i / FPS; k = max(j for j, z in enumerate(s.S) if z[0] <= t + 1e-6); t0, pic, fr, fx, _ = s.S[k]; t1 = s.S[k + 1][0] if k + 1 < len(s.S) else s.end; u = t - t0
        e = min(1, u / max(.7, t1 - t0)); e = 1 - (1 - e) ** 2; c = [a + (b - a) * e for a, b in zip(fr[:3], fr[3:6])]; amp = {'boom': 26, 'splash': 20}.get(fx, 0) * math.exp(-u * 5) + (3 if s.t0 + 2 < t < s.tr else 0)
        M = S.cam(*c[:2], c[2] * (1 + amp / 500), amp * math.sin(t * 57) * .5, amp * math.cos(t * 49) * .5); f = cv2.warpAffine(s.pic[pic], M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        if fx in ('boom', 'splash') and u < .13: f = cv2.addWeighted(f, u / .13, np.full_like(f, 255), 1 - u / .13, 0)
        if pic == 'sea':                         # side lights, drawn so their colours and sides are always right (seen from the front: green on the viewer's left)
            f = cv2.convertScaleAbs(f, alpha=1.15, beta=6); g = np.zeros((H // 4, W // 4, 3), np.float32); pts = []
            for j, (x, y) in enumerate(SHIPS):
                z = max(1.75, M[0, 0] / .75); o = L['spread'] * PW * (1.35 if M[0, 0] < 1.2 else 1)
                for dx, col in ([(0, RED)], [(-o, GRN), (o, RED)], [(0, GRN)])[j]: q = M @ np.array([x * PW + dx, y * PH + L['light_dy'] * PH, 1]); pts.append((q, col, 9 * z)); cv2.circle(g, (int(q[0] / 4), int(q[1] / 4)), int(8 * z), col, -1, cv2.LINE_AA)
            g = cv2.GaussianBlur(g, (0, 0), 10) * (1.5 + .15 * math.sin(t * 5)); f = np.clip(f + cv2.resize(g, (W, H)), 0, 255).astype(np.uint8)
            for q, col, r in pts: cv2.circle(f, (int(q[0]), int(q[1])), int(r), col, -1, cv2.LINE_AA); cv2.circle(f, (int(q[0]), int(q[1])), max(2, int(r * .45)), tuple(int(v + (255 - v) * .75) for v in col), -1, cv2.LINE_AA)
            if t > s.words[0][1]:
                for j, (x, y) in enumerate(SHIPS):
                    q = M @ np.array([x * PW, (y - L['badge_up']) * PH, 1])
                    if -40 < q[0] < W + 40 and t >= s.S[7][0]: V.center(f, s.badges[j], min(max(q[0], 80), W - 80), max(q[1], 560), 1, 1.15 * (1 + .05 * math.sin(t * 7 + j)))
        lives = 5 - sum(t >= a for a in s.hit)
        if t < s.tr + .05:
            for j in range(5):                    # lives counter: hearts go grey one by one
                a = next((t - h for n, h in enumerate(s.hit) if n == 4 - j), -1); on = j < lives; V.center(f, s.heart if on else s.dead, W / 2 + (j - 2) * 128, 190, 1, (1 + .8 * math.exp(-a * 9)) if a >= 0 else 1 + (.12 * math.sin(t * 10) if lives == 1 and on else 0))
        if t < s.S[1][0]:
            y = 290
            for j, l in enumerate(s.title): V.center(f, l, W / 2, y + l.shape[0] / 2, 1, eob((t + .22 - .08 * j) / .22)); y += l.shape[0] + 4
        if s.S[5][0] <= t < s.S[6][0]: V.center(f, s.last, W / 2, 360, 1, eob((t - s.S[5][0]) / .2))
        if s.t0 - .1 < t < s.tr + .05:
            rem = max(0, s.tr - t); fr_ = min(1, rem / 5)
            def dr(cc):
                m = 118; cc.arc(m, m, 112, 0, 6.3); cc.set_source_rgb(*[v / 255 for v in NAVY]); cc.fill(); cc.set_line_width(20); cc.arc(m, m, 94, 0, 6.3); cc.set_source_rgba(1, 1, 1, .18); cc.stroke(); cc.set_source_rgb(*((1, .25, .2) if rem <= 2 else (1, .55, .05)))
                if fr_ > 0: cc.arc(m, m, 94, -math.pi / 2, -math.pi / 2 + 2 * math.pi * fr_); cc.stroke()
            V.center(f, cairo_layer(236, 236, dr), W / 2, 390); V.center(f, text_img(str(min(5, math.ceil(rem))), 110, sw=8), W / 2, 390)
        cap_y = L['end_cap_y'] if pic == 'end' else CAP_Y
        for im, a, b in s.caps:
            if a - .03 <= t < b - .03: V.center(f, im, W / 2 - 10, cap_y, 1, min(1, 960 / im.shape[1]) * (.8 + .2 * eob((t - a + .03) / .16)))
        if pic == 'end':
            for j, l in enumerate(s.end1): V.center(f, l, W / 2, 205 + 128 * j, 1, eob((u - .12 * j + .02) / .22) if u > .12 * j else .05)
            V.center(f, s.arrow, 250, 1300 + 20 * math.sin(t * 8), 1, eob((u - .2) / .25) if u > .2 else .05)
        return f

    def audio(s):
        t0, s.t0 = s.t0, s.t0; keep = R.sfx_tick; n = [0]
        def tick(loud=False): n[0] += 1; return keep(loud=n[0] in (4, 5)) if n[0] <= 5 else np.zeros(10, np.float32)      # five ticks, not ten
        R.sfx_tick = tick
        try: return super().audio()
        finally: R.sfx_tick = keep


if __name__ == '__main__':
    a = sys.argv[1:]; s = Cliff(a[0])
    if '--still' in a:
        ts = [float(x) for x in a[a.index('--still') + 1].split(',')]; cv2.imwrite(a[a.index('--still') + 2], cv2.cvtColor(np.hstack([cv2.resize(s.frame(int(x * 30)), (360, 640), interpolation=cv2.INTER_AREA) for x in ts]), cv2.COLOR_RGB2BGR)); print(s.t0, s.tr, s.end, [(round(z[0], 2), z[1]) for z in s.S])
    else: S.Short = lambda d, n: s; S.main(a[0], 'cliff', a[1])
