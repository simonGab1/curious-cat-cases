"""Automatic checks for a choices video ("Save Gary"). Mistakes found by people go in QA_LIST.md, and get a check here where possible.

Usage: python qa_choices.py <dir> [video.mp4]
Without a video: words, answers, timing, pictures, and whether things overlap on screen.
With a video: also length, sound level, voice against music, black or frozen picture.
Writes <dir>/qa/report.json and blind-test pictures (<dir>/qa/blind_NN.jpg: question only, no answer).
"""
import json, os, re, subprocess, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_choices as C, render_long as V
W, H = C.W, C.H
hit = lambda a, b: min(a[2], b[2]) > max(a[0], b[0]) and min(a[3], b[3]) > max(a[1], b[1])


def main(d, video=None):
    S, L = json.load(open(f'{d}/script.json')), json.load(open(f'{d}/layout.json')); q = f'{d}/qa'; os.makedirs(q, exist_ok=True); rep = []
    def ck(ok, n, what, detail=''): rep.append(dict(ok=bool(ok), puzzle=n, check=what, detail=str(detail)))
    ans = [p['answer'] for p in S['puzzles']]; n_ = {a: ans.count(a) for a in set(ans)}
    ck(all(len(set(ans[i:i + 3])) > 1 for i in range(len(ans) - 2)), 0, 'no answer three times in a row', ans); ck(max(n_.values()) <= 7, 0, 'answers spread over the numbers', n_)
    for p in S['puzzles']:
        n = p['n']; B = C.build(d, ('p', n)); T, Q = B.T, L['puzzles'][str(n)]; sh = T['shots']; nc = len(p['choices'])       # building also checks that every recorded word is in the script
        ck(1 <= p['answer'] <= nc, n, 'answer is one of the choices')
        ck(T['secs'] == p['timer_seconds'] and abs(T['tr'] - T['t0'] - T['secs']) < 1e-6, n, 'timer has the right length', T['secs'])
        ck(max(e for w, s, e in T['words'] if s < T['tr']) < T['tr'], n, 'Emma stops before the answer')
        ck(T['end'] <= 30, n, 'puzzle is at most 30 s', f"{T['end']:.1f} s")
        if n == 1:
            first = next(x[0] for x in sh if x[1].isdigit()); ck(first <= 16.5, n, 'first answer within about 16 s', f'{first:.1f} s')
        ln = [b[0] - a[0] for a, b in zip(sh, sh[1:] + [(T['end'],)])]; ck(max(ln) <= 3.45, n, 'no shot longer than 3.4 s', f'{max(ln):.2f}'); ck(min(ln) >= .28, n, 'no shot too short to see', f'{min(ln):.2f}')
        rev = [(x, l) for x, l in zip(sh, ln) if x[0] >= T['tr'] and x[0] < T['bridge']]
        for k in range(1, nc + 1):
            t = sum(l for x, l in rev if x[1] == str(k)); ck(t >= .6, n, f'choice {k} shows what happens', f'{t:.1f} s')
        order = [k for c, k in Q['rev']]; ck(order[-1] == p['answer'] and sorted(order) == list(range(1, nc + 1)), n, 'wrong choices first, right one last, none missing', order)
        ck(all(x[5] in (None, 0) for x in sh if x[0] < T['tr']), n, 'no answer label before the timer ends')
        ck(not any(x[1].isdigit() for x in sh if x[0] < T['tr']), n, 'no outcome picture before the timer ends')
        named = [k for t, k in T['focus'] if k]; ck(named == list(range(1, nc + 1)), n, 'every choice is named in order during the timer', named)
        # the last wide view, when people decide
        t = T['tr'] - 1; i = int(t * C.FPS); x = [s for s in sh if s[0] <= t][-1]; ck(x[1] == 'scene' and max(x[2][2], x[2][5]) <= 1.7 and (T['secs'] == 5 or x[4] == 'hold'), n, 'all choices on screen in the last seconds')
        tm = (C.TIMER_C[0] - 118, C.TIMER_C[1] - 118, C.TIMER_C[0] + 118, C.TIMER_C[1] + 118); hud = (30, 28, 330, 170); cy = C.CAP_Y_BAR if B.bar else C.CAP_Y; cap = (200, cy - 62, W - 200, cy + 62)
        if Q.get('badge'):
            M = V.cam_matrix(.5, .5, 1.0); bx = [(px - 60, py - 60, px + 60, py + 60) for px, py in (V.project(M, *b) for b in Q['badge'])]
            ck(len(bx) == nc, n, 'one number for each choice'); ck(all(b[0] > 0 and b[1] > 0 and b[2] < W and b[3] < H for b in bx), n, 'numbers fully on screen')
            for nm, z in (('timer', tm), ('hearts', hud), ('captions', cap)): bad = [j + 1 for j, b in enumerate(bx) if hit(b, z)]; ck(not bad, n, f'numbers clear of the {nm}', bad)
            ck(not any(hit(a, b) for j, a in enumerate(bx) for b in bx[:j]), n, 'numbers do not touch')
        else:
            ck(B.bar and B.bx[0] - B.bar[0][0].shape[1] * B.bs / 2 >= 8 and B.bx[-1] + B.bar[-1][0].shape[1] * B.bs / 2 <= W - 8, n, 'choice bar fits'); ck(B.bs >= .8, n, 'choice bar big enough for a phone', f'{B.bs:.2f}')
        ck(all(im.shape[1] <= (W - 160) * 1.12 for im, *_ in B.caps), n, 'captions fit', max(im.shape[1] for im, *_ in B.caps))
        ck(max(im.shape[1] for im in B.res) < W - 460, n, 'answer label clear of the hearts')
        cv2.imwrite(f'{q}/blind_{n:02d}.jpg', cv2.cvtColor(cv2.resize(B.frame(i), (1280, 720), interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2BGR), [1, 88])
    if video:
        J = json.load(open(video + '.timing.json')); seg = J['segments']; tot = J['total']
        ck([s['n'] for s in seg if s['kind'] == 'p'] == list(range(1, len(ans) + 1)) and seg[-1]['kind'] == 'outro', 0, 'every puzzle and the ending are in'); ck([str(s['n']) for s in seg if s['kind'] == 'card'] == list(L['cards']), 0, 'lives cards are in')
        info = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,duration,width,height,r_frame_rate', '-of', 'json', video], capture_output=True).stdout)['streams']; dur = {s['codec_type']: float(s['duration']) for s in info}; v = next(s for s in info if s['codec_type'] == 'video')
        ck((v['width'], v['height'], v['r_frame_rate']) == (1920, 1080, '30/1'), 0, '1920x1080 at 30 fps'); ck(abs(dur['video'] - dur['audio']) < .2 and abs(dur['video'] - tot) < .2, 0, 'sound and picture end together', dur)
        ck(485 <= dur['video'] <= 600, 0, 'length 8:05 to 10:00 (mid-roll ads need 8:00)', f"{int(dur['video'] // 60)}:{dur['video'] % 60:04.1f}")
        out = subprocess.run(['ffmpeg', '-hide_banner', '-i', video, '-vf', 'scale=480:-2,blackdetect=d=0.2:pix_th=0.06,freezedetect=n=-55dB:d=2.6', '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
        I = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', out)[-1]); pk = float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS', out)[-1]); ck(-16 <= I <= -12.5, 0, 'loudness right for YouTube', f'{I} LUFS'); ck(pk <= -.5, 0, 'no clipping', f'{pk} dBFS')
        ck('black_start' not in out, 0, 'no black picture', re.findall(r'black_start:[\d.]+', out)); talk = seg[-1]['start'] + seg[-1]['talk']; fz = [float(x) for x in re.findall(r'freeze_start: ([\d.]+)', out)]; ck(not [x for x in fz if x < talk - .5], 0, 'picture never freezes', fz)
        marks = []; [marks.append((s['start'], m)) for s in seg for m in [L['puzzles'][str(s['n'])]['mood'] if s['n'] else 'home'] if not marks or marks[-1][1] != m]
        mu = C.music(tot, marks); worst = []
        for s in seg:                                     # is Emma well above the beat? (the beat is also turned down 35% while she talks)
            if s['kind'] != 'p': continue
            f = [g for g in os.listdir(f'{d}/work') if g == f"p{s['n']:02d}_{C.key(d, ('p', s['n']))}.npy"]; x = np.load(f'{d}/work/{f[0]}'); w = [(a, b) for _, a, b in s['words']]
            rms = lambda y: np.sqrt(np.mean(y ** 2) + 1e-12); vo = rms(np.concatenate([x[int(a * C.SR):int(b * C.SR)] for a, b in w])); m = rms(np.concatenate([mu[int((s['start'] + a) * C.SR):int((s['start'] + b) * C.SR)] for a, b in w])) * .65; worst.append((round(20 * np.log10(vo / m), 1), s['n']))
        lev = {}                                          # is any line much quieter than the rest? (she fades towards the end of a recording)
        for p in S['puzzles']:
            for k, (a, w) in C.parts(d, p).items(): lev[f"{p['n']} {k}"] = 20 * np.log10(np.sqrt(np.mean(np.concatenate([a[int(s * C.SR):int(e * C.SR)] for _, s, e in w]) ** 2)))
        mid = np.median(list(lev.values())); off = {k: round(float(v - mid), 1) for k, v in lev.items() if abs(v - mid) > 4}; ck(not off, 0, 'every line is about equally loud', off)
        ck(min(worst)[0] >= 9, 0, 'Emma is clearly louder than the music', f'lowest: {min(worst)[0]} dB in puzzle {min(worst)[1]}')
    json.dump(rep, open(f'{q}/report.json', 'w'), indent=1); bad = [r for r in rep if not r['ok']]; print(f'{len(rep) - len(bad)} of {len(rep)} checks passed')
    for r in bad: print('  FAIL', 'puzzle', r['puzzle'], '-', r['check'], r['detail'])
    if video: [print('  ', r['check'], '|', r['detail']) for r in rep if r['puzzle'] == 0]
    return not bad


if __name__ == '__main__': sys.exit(0 if main(sys.argv[1].rstrip('/'), *sys.argv[2:3]) else 1)
