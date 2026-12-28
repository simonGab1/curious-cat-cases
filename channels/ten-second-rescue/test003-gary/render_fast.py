"""Fast "Save Gary" puzzle: shot list + voice -> 1920x1080 video. Usage: python render_fast.py <style> out.mp4"""
import math, os, re, subprocess, sys, wave
import numpy as np, cv2
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(D))
import render as R, render_long as V
from render import text_img, smooth, ease_out_back, mp3_to_pcm, cairo_layer, NAVY, PANEL, SR
W, H, FPS, SPEED = 1920, 1080, 30, 1.12
GOLD, WHITE = (255, 214, 40), (255, 255, 255)
STYLE = sys.argv[1]; CFG = dict(gain=1.0); rng = np.random.default_rng(5)
# word starts from ElevenLabs (seconds, before the speed-up)
V1 = [("Gary's", .08), ('ship', .48), ('is', .64), ('SINKING!', .84), ('Four', 1.68), ('doors,', 1.92), ('three', 2.4), ('terrible', 2.72), ('ideas.', 3.2), ('Save', 3.92), ('him!', 4.28), ('Ten', 4.64), ('seconds!', 4.88)]
V2 = [("One's", .16), ('smoking!', .48), ("Two's", 1.12), ('leaking!', 1.52), ("Three's", 2.16), ('spotless!', 2.68), ("Four's", 3.76), ('rusty,', 4.32), ('with', 5.04), ('a', 5.28), ('creepy', 5.44), ('green', 5.92), ('glow.', 6.24), ('Five', 7.24), ('seconds!', 7.36), ('Gary,', 8.24), ('put', 8.72), ('the', 8.96), ('minibar', 9.2), ('DOWN!', 9.96)]
V3 = [('One?', .16), ('Fire!', .8), ('Two?', 1.44), ('Ocean!', 1.92), ('Three?', 2.64), ('Elevator', 3.2), ('shaft,', 3.68), ('no', 4.08), ('elevator!', 4.32), ("It's", 5.04), ('FOUR!', 5.28), ('On', 6.0), ('ships,', 6.24), ('low', 6.8), ('glowing', 7.04), ('strips', 7.44), ('lead', 7.76), ('to', 7.96), ('the', 8.04), ('exit.', 8.16), ('Go,', 8.8), ('Gary!', 9.04), ('Wrong', 9.84), ('door?', 10.16), ('Lose', 10.8), ('a', 11.04), ('life.', 11.12), ('Next,', 12.12), ('lifeboats.', 12.64), ("Gary's", 13.76), ('already', 14.2), ('picked', 14.48), ('the', 14.68), ('wrong', 14.84), ('one.', 15.04)]
LEN = [5.64, 10.5, 15.55]
S = lambda t: t / SPEED
A1 = 0.0; TIMER0 = S(5.5); A2 = TIMER0 + 0.05; REVEAL = TIMER0 + 10; A3 = REVEAL + 0.1; END = A3 + S(LEN[2]) + 0.5
sp = lambda ws, a: [(w, a + S(t)) for w, t in ws]
ALL = sp(V1, A1) + sp(V2, A2) + sp(V3, A3)
two, three = (lambda t: A2 + S(t)), (lambda t: A3 + S(t))
D1, D2, D3, D4, STRIP, GARY = (.14, .55), (.38, .52), (.63, .52), (.88, .52), (.80, .70), (.50, .70)
WIDE = (.5, .5, 1.0)
# (start, picture, (x, y, zoom) from, to, move seconds, effect)
SHOTS = [(0, 'scene', WIDE, (.5, .52, 1.10), 3.4, 'shake'), (S(3.86), 'scene', (*GARY, 1.9), (*GARY, 2.1), .9, 'shake'), (S(4.6), 'scene', (.5, .5, 1.08), WIDE, .5, ''),
         (two(.12), 'scene', (*D1, 1.7), (*D1, 1.95), 1, 'whoosh'), (two(1.08), 'scene', (*D2, 1.7), (*D2, 1.95), 1, 'whoosh'), (two(2.12), 'scene', (*D3, 1.7), (*D3, 1.95), 1.5, 'whoosh'),
         (two(3.7), 'scene', (*D4, 1.6), (*D4, 1.8), 1.5, 'whoosh'), (two(5.4), 'scene', (*STRIP, 2.2), (*STRIP, 2.45), 1.3, 'whoosh'), (two(7.0), 'scene', (.5, .5, 1.06), WIDE, .4, 'whoosh'),
         (three(.05), 'scene', (*D1, 1.5), (*D1, 2.2), .55, ''), (three(.76), 'fire', (.5, .5, 1.25), (.5, .5, 1.02), .7, 'boom'),
         (three(1.40), 'scene', (*D2, 1.5), (*D2, 2.2), .45, ''), (three(1.88), 'ocean', (.5, .5, 1.25), (.5, .5, 1.02), .7, 'splash'),
         (three(2.60), 'scene', (*D3, 1.5), (*D3, 2.2), .5, ''), (three(3.16), 'shaft', (.5, .5, 1.02), (.5, .5, 1.22), 1.8, 'fall'),
         (three(5.0), 'scene', (*D4, 1.3), (*D4, 1.6), .5, 'ding'), (three(5.95), 'scene', (*STRIP, 2.0), (*STRIP, 2.5), 2.4, ''),
         (three(8.76), 'stairs', (.5, .5, 1.25), (.5, .5, 1.03), .8, 'win'), (three(12.05), 'next', (.5, .5, 1.0), (.5, .5, 1.12), 3.2, 'whoosh')]


def load(name):
    p = f'{D}/raw/{STYLE}_{name}'; p = p + '.png' if os.path.exists(p + '.png') else p + '.jpg'
    im = cv2.cvtColor(cv2.imread(p), cv2.COLOR_BGR2RGB); hh = int(im.shape[1] * 9 / 16); y = max(0, (im.shape[0] - hh) // 2)
    return cv2.resize(im[y:y + hh], (2720, 1530), interpolation=cv2.INTER_AREA)


PIC = {n: load(n) for n in {s[1] for s in SHOTS}}
if STYLE in ('toon3d', 'film'):                                       # door 1 is in shadow in this one: lift the left side
    m = np.clip(1.9 - np.linspace(0, 4.2, 2720), 1, 1.9)[None, :, None]; PIC['scene'] = np.clip(PIC['scene'].astype(np.float32) * m, 0, 255).astype(np.uint8)
BAD = [V.badge(i + 1, PANEL[i]) for i in range(4)]; LIT = V.badge(4, PANEL[3], True)
BPOS = CFG.get('badges') or [(.14, .40), (.38, .36), (.63, .42), (.88, .40)]
X = V.text_img('✗', 10) if False else None
HEART = V.heart(46); TOAST = text_img('WRONG DOOR?  LOSE A LIFE', 62, fill=GOLD, sw=12); BIGH = V.heart(66)
KEY = {'SINKING!', 'terrible', 'smoking!', 'leaking!', 'spotless!', 'rusty,', 'creepy', 'Fire!', 'Ocean!', 'shaft,', 'FOUR!', 'glowing', 'strips', 'life.', 'wrong', 'DOWN!', 'lifeboats.'}
# captions: 1-3 words at a time
GROUPS, cur = [], []
for i, (w, t) in enumerate(ALL):
    cur.append((w, t)); nxt = ALL[i + 1][1] if i + 1 < len(ALL) else END - .3
    if len(cur) == 3 or w[-1] in '.!?,' or nxt - t > .7: GROUPS.append((cur, nxt)); cur = []


def cap_img(ws):
    ims = [text_img(w.upper(), 96, fill=GOLD if w in KEY else WHITE, sw=14) for w, _ in ws]; g = 10
    h = max(i.shape[0] for i in ims); out = np.zeros((h, sum(i.shape[1] for i in ims) + g * (len(ims) - 1), 4), np.uint8); x = 0
    for i in ims: out[h - i.shape[0]:h, x:x + i.shape[1]] = np.maximum(out[h - i.shape[0]:h, x:x + i.shape[1]], i); x += i.shape[1] + g
    return out


CAPS = [(cap_img(g), g[0][1], e) for g, e in GROUPS]
N = round(END * FPS); P = rng.random((90, 5))


def frame(i):
    t = i / FPS; k = max(j for j, s in enumerate(SHOTS) if s[0] <= t + 1e-6); t0, pic, a, b, mv, fx = SHOTS[k]; u = t - t0
    e = 1 - (1 - min(1, u / mv)) ** 3 if mv < 1 else min(1, u / mv); c = [p + (q - p) * e for p, q in zip(a, b)]
    amp = {'boom': 26, 'splash': 20, 'fall': 12}.get(fx, 0) * math.exp(-u * 5) + (3 if fx == 'shake' or TIMER0 + 7 < t < REVEAL else 0) + (3 if fx == 'fall' else 0)
    M = V.cam_matrix(c[0], c[1], c[2] * (1 + amp / 900), math.radians(amp * .05) * math.sin(t * 41)); M[0, 2] += amp * math.sin(t * 57) * .5; M[1, 2] += amp * math.cos(t * 49) * .5
    f = cv2.warpAffine(PIC[pic], M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    if pic == 'fire':
        for x, y, s, v, q in P: cv2.circle(f, (int(x * W + 40 * math.sin(t * 3 + q * 9)), int((y - u * (.5 + v)) % 1 * H)), int(3 + s * 6), (255, 170 + int(q * 70), 60), -1, cv2.LINE_AA)
    elif pic == 'ocean':
        for x, y, s, v, q in P: cv2.circle(f, (int((x + u * (.3 + v * .5)) % 1 * W), int((y + u * u * .4) % 1 * H)), int(3 + s * 9), (205, 240, 255), -1, cv2.LINE_AA)
    if fx in ('boom', 'splash', 'win') and u < .14: f = cv2.addWeighted(f, u / .14, np.full_like(f, 255), 1 - u / .14, 0)
    rem = REVEAL - t
    if 0 < rem <= 3: q = .16 * (.5 + .5 * math.sin(rem * 4 * math.pi)); f = cv2.addWeighted(f, 1 - q, np.full_like(f, (255, 30, 20)), q, 0)
    if pic == 'scene':
        for j, (x, y) in enumerate(BPOS):
            if max(a[2], b[2]) > 1.45 and abs(x - b[0]) > .05: continue          # zoomed in: only the door we are looking at keeps its number
            px, py = V.project(M, x, y); won = t >= three(5.0) and j == 3; z = c[2] ** .6 * (1.25 if won else 1)
            V.center(f, LIT if won else BAD[j], px, py, 1, z * (1 + .04 * math.sin(t * 6 + j)))
    for j in range(5): V.blit(f, HEART, 34 + j * 58, 32)
    if TIMER0 - .3 < t < REVEAL + .25:
        fr, hot = min(1, max(0, rem / 10)), rem <= 3
        def dr(cc):
            m = 118; cc.arc(m, m, 112, 0, 6.3); cc.set_source_rgb(*[v / 255 for v in NAVY]); cc.fill(); cc.set_line_width(20); cc.arc(m, m, 94, 0, 6.3); cc.set_source_rgba(1, 1, 1, .18); cc.stroke()
            cc.set_source_rgb(*((1, .25, .2) if hot else (1, .55, .05)))
            if fr > 0: cc.arc(m, m, 94, -math.pi / 2, -math.pi / 2 + 2 * math.pi * fr); cc.stroke()
        pu = 1 + .12 * max(0, 1 - ((t - TIMER0) % 1) * 4) if t > TIMER0 else 1
        V.center(f, cairo_layer(236, 236, dr), 1786, 138, 1, pu); V.center(f, text_img(str(max(0, min(10, math.ceil(rem)))), 110, sw=8), 1786, 138)
    for im, s0, s1 in CAPS:
        if s0 - .03 <= t < s1 - .03: V.center(f, im, W / 2, 950, 1, .8 + .2 * ease_out_back((t - s0 + .03) / .16))
    u2 = t - three(9.8)
    if 0 < u2 and t < three(12.0): V.center(f, TOAST, W / 2 + 40, 62, 1, ease_out_back(u2 / .25)); V.center(f, BIGH, W / 2 + TOAST.shape[1] / 2 + 90, 62, 1, ease_out_back(u2 / .25) * (1 + .15 * math.sin(t * 14)))
    return f


# ---------- sound ----------
def audio():
    n = int(END * SR); x = np.zeros(n, np.float32)
    def put(s, a, g=1.0):
        i = int(a * SR); k = min(s.size, n - i)
        if k > 0 and i >= 0: x[i:i + k] += s[:k] * g
    beat = 60 / 132; tt = np.arange(int(.28 * SR)) / SR; kick = (np.sin(2 * np.pi * (45 * tt + 60 * (1 - np.exp(-tt * 28)) / 28 * 1.6)) * np.exp(-tt * 13)).astype(np.float32)
    hat = (rng.normal(0, 1, 1800) * np.exp(-np.arange(1800) / 260)).astype(np.float32); hat -= np.convolve(hat, np.ones(6) / 6, 'same')
    for b in range(int(END / beat)):
        put(kick, b * beat, .22); put(hat, (b + .5) * beat, .05)
        for h in (0, .5, .75): put(R.tone([[55, 55, 65.4, 49][b // 4 % 4] * 2, [55, 55, 65.4, 49][b // 4 % 4] * 4], .22, 14, .10), (b + h) * beat)
    for i, l in enumerate((A1, A2, A3)):
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{D}/out/v{i + 1}.mp3', '-af', f'atempo={SPEED}', '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
        put(np.frombuffer(raw, np.int16).astype(np.float32) / 32768, l, 1.15)
    for k in range(10): put(R.sfx_tick(loud=k >= 7), TIMER0 + k, .7)
    m = int(.9 * SR); q = np.arange(m) / SR; nz = rng.normal(0, 1, m).astype(np.float32); low = np.convolve(nz, np.ones(60) / 60, 'same') * 6
    for s in SHOTS:
        if s[5] == 'boom': put((low * np.exp(-q * 5) * .35).astype(np.float32) + (np.sin(2 * np.pi * 55 * q) * np.exp(-q * 6) * .5).astype(np.float32), s[0])
        elif s[5] == 'splash': put((np.convolve(nz, np.ones(8) / 8, 'same') * np.exp(-q * 4.5) * .55).astype(np.float32), s[0])
        elif s[5] == 'fall': f_ = 900 * np.exp(-q * 1.6); put((np.sin(2 * np.pi * np.cumsum(f_) / SR) * np.exp(-q * 1.2) * .14).astype(np.float32), s[0])
        elif s[5] == 'ding': put(R.tone([1047, 1568], .7, 6, .3), s[0])
        elif s[5] == 'win': put(R.sfx_win(), s[0])
        elif s[5] == 'whoosh': put(V.whoosh(), s[0] - .12, .7)
    return x / max(1, np.abs(x).max() / .97)


if __name__ == '__main__':
    out = sys.argv[2]
    if out.endswith('.jpg'):
        ts = [.3, S(4.2), two(.7), two(3.0), two(6.2), two(8.5), three(.95), three(2.1), three(3.9), three(5.5), three(7.2), three(10.6)]; fr = [cv2.resize(frame(int(t * FPS)), (800, 450), interpolation=cv2.INTER_AREA) for t in ts]
        cv2.imwrite(out, cv2.cvtColor(np.vstack([np.hstack(fr[i:i + 3]) for i in range(0, 12, 3)]), cv2.COLOR_RGB2BGR), [1, 86]); print(f'{END:.1f}s first answer at {three(.8):.1f}s, {len(SHOTS)} shots'); sys.exit()
    wav = f'/tmp/{STYLE}.wav'; w = wave.open(wav, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((audio() * 32767).astype(np.int16).tobytes()); w.close()
    ln = subprocess.run(['ffmpeg', '-hide_banner', '-i', wav, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr; g = -14 - float(re.findall(r'I:\s+(-?[\d.]+) LUFS', ln)[-1])
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', wav, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '21', '-pix_fmt', 'yuv420p',
                           '-af', f'volume={g:.2f}dB,alimiter=limit=0.84:level=0', '-ar', '48000', '-ac', '2', '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for i in range(N): ff.stdin.write(frame(i).tobytes())
    ff.stdin.close(); ff.wait(); print('wrote', out, f'{END:.1f}s', f'{os.path.getsize(out) / 1e6:.0f} MB')
