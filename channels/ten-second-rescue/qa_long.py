"""Automatic checks for a long riddle video. Every mistake found so far has a check here or a line in QA_LIST.md.

Usage: python qa_long.py <dir> [video.mp4]     before rendering: words, files, clue size and position
                                               with a video: also length, timer, sound and "is the clue still visible"
Writes <dir>/qa/report.json, contact sheets, and blind-test pictures (question only, no answer) for a person to try.
"""
import json, os, re, subprocess, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_long as V
W, H = V.W, V.H


def overlap(a, b): return min(a[2], b[2]) - max(a[0], b[0]) > 0 and min(a[3], b[3]) - max(a[1], b[1]) > 0


def main(d, video=None):
    script, layout = json.load(open(f'{d}/script.json')), json.load(open(f'{d}/layout.json')); q = f'{d}/qa'; os.makedirs(q, exist_ok=True)
    rep, timing = [], json.load(open(video + '.timing.json')) if video else None
    def ck(ok, n, what, detail=''): rep.append(dict(ok=bool(ok), puzzle=n, check=what, detail=str(detail)))
    ans = [p['answer'] for p in script['puzzles']]
    ck(all(ans[i:i + 3].count(ans[i]) < 3 for i in range(len(ans) - 2)), 0, 'no answer three times in a row', ans)
    first = {a: sum(a in x for x in ans) for a in range(1, 5)}; ck(max(first.values()) <= 5, 0, 'answers spread over the numbers', first)
    done = {int(n) for n in layout['puzzles']}
    if not timing or any(s['kind'] == 'outro' for s in timing['segments']): ck(len(done) == len(script['puzzles']), 0, 'every puzzle has a layout', sorted(done))
    use = [s['n'] for s in timing['segments'] if s['kind'] == 'p'] if timing else sorted(done)
    cap = cv2.VideoCapture(video) if video else None; sheet = []
    def grab(t): cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000); ok, f = cap.read(); return cv2.cvtColor(f, cv2.COLOR_BGR2RGB)
    for n in use:
        p, L = script['puzzles'][n - 1], layout['puzzles'][str(n)]; S, _ = V.build(d, ('p', n)); T = S.T; t = T['t0'] + 5; M, _z = S.camera(t)
        ck(3 <= len(p['choices']) <= 4 and all(1 <= a <= len(p['choices']) for a in p['answer']), n, 'answer is one of the choices')
        ck(len(L['badges']) == len(p['choices']), n, 'one number for each choice')
        nums = [x for x in re.findall(r'\b(one|two|three|four)\b', p['reveal'].lower())][:4]; names = ['one', 'two', 'three', 'four']
        ck(all(names[a - 1] in nums for a in p['answer']) or p['type'] == 'What would you do?', n, 'Emma says the right number', nums)
        ck(abs(T['tr'] - T['t0'] - 10) < 1e-6 and T['ta'] + T['ask'].size / V.SR <= T['t0'], n, 'timer is 10 s and starts after the question')
        # things that sit on top of the picture while the timer runs
        r = V.BADGE / 2 + 10; tm = V.TIMER_R + 18
        bad = [(x - r, y - r, x + r, y + r) for x, y in (V.project(M, *b) for b in L['badges'])]
        bw = S.banner.shape[1] / 2
        hud = {'timer': (V.TIMER_C[0] - tm, V.TIMER_C[1] - tm, V.TIMER_C[0] + tm, V.TIMER_C[1] + tm), 'question': (W / 2 - bw, 30, W / 2 + bw, 112),
               'counter': (28, 26, 200, 100), 'logo': (W - 110, H - 110, W - 26, H - 26)}
        if layout['counter'] == 'lives': hud['lives'] = (34, 112, 320, 170)
        for nm, b in hud.items():
            hit = [i + 1 for i, x in enumerate(bad) if overlap(x, b)]; ck(not hit, n, f'numbers clear of the {nm}', hit)
        ck(all(0 < x[0] and x[2] < W and 0 < x[1] and x[3] < H for x in bad), n, 'numbers fully on screen')
        if L.get('labels'):
            lab = [(x - l.shape[1] / 2, x + l.shape[1] / 2) for (x, _), l in zip((V.project(M, *b) for b in L['badges']), S.labels)]
            ys = [round(b[1], 1) for b in L['badges']]; bads = [i + 1 for i in range(len(lab)) for j in range(i) if ys[i] == ys[j] and lab[i][0] < lab[j][1] + 8 and lab[j][0] < lab[i][1] + 8]
            ck(not bads and all(a > 0 and b < W for a, b in lab), n, 'labels fit and do not touch', bads)
        clues = [y for y in L.get('layers', []) if y.get('role') == 'clue']
        ck(clues or p['type'] == 'What would you do?' or L.get('clue_painted'), n, 'the clue is its own layer (or marked as painted)')
        for y in clues:
            im = V.load_rgba(f"{d}/out/{y['file']}"); x0, y0 = V.project(M, y['box'][0], y['box'][1]); x1, y1 = V.project(M, y['box'][0] + y['box'][2], y['box'][1] + y['box'][3])
            side, area = min(x1 - x0, y1 - y0), (im[..., 3] > 60).mean() * (x1 - x0) * (y1 - y0) / (W * H)
            ck(side >= 28 and area >= 0.0006, n, 'clue big enough for a phone', f'{side:.0f}px, {area * 100:.2f}% of screen')
            ck(area <= 0.03, n, 'clue not too big', f'{area * 100:.2f}%')
            cov = [nm for nm, b in hud.items() if overlap((x0, y0, x1, y1), b)] if not y.get('wide_ok') else []
            mask = np.zeros((H, W), bool); a = cv2.resize(im[..., 3], (max(1, int(x1 - x0)), max(1, int(y1 - y0)))) > 60; X, Y = int(x0), int(y0)
            ax0, ay0 = max(0, X), max(0, Y); ax1, ay1 = min(W, X + a.shape[1]), min(H, Y + a.shape[0]); mask[ay0:ay1, ax0:ax1] = a[ay0 - Y:ay1 - Y, ax0 - X:ax1 - X]
            cov = [f'number {i + 1}' for i, b in enumerate(bad) if mask[max(0, int(b[1])):int(b[3]), max(0, int(b[0])):int(b[2])].any()] + [nm for nm in cov if mask[int(hud[nm][1]):int(hud[nm][3]), int(hud[nm][0]):int(hud[nm][2])].any()]
            ck(not cov, n, 'nothing covers the clue', cov); ck(ay1 > ay0 and ax1 > ax0 and a.sum() * 0.98 <= mask.sum(), n, 'clue fully on screen')
            if video:
                st = next(s['start'] for s in timing['segments'] if s['kind'] == 'p' and s['n'] == n)
                fi = round(t * V.FPS); real = grab(st + fi / V.FPS).astype(np.float32); B, _ = V.build(d, ('p', n), clues=False); base = B.frame(fi).astype(np.float32)
                df = np.abs(real - base).mean(2)[mask].mean(); ck(df >= 14, n, 'clue still visible after compression', f'{df:.0f} (needs 14)')
        hard = [sh for sh in T['shots'] if not sh.get('wide')]; ck(hard, n, 'the answer shows its clue up close')
        for txt, a0, a1 in S.caps[0] + S.caps[1]:
            if len(txt.split()) == 1 and txt[-1] not in '!?.': ck(False, n, 'no lone word in captions', txt)
            if S.text(txt).shape[1] > W - 260: ck(False, n, 'caption fits', txt)
        cv2.imwrite(f'{q}/blind_{n:02d}.jpg', cv2.cvtColor(cv2.resize(S.frame(round(t * V.FPS)), (854, 480), interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2BGR), [1, 85])
        sheet.append(np.hstack([cv2.resize(S.frame(round(x * V.FPS)), (640, 360), interpolation=cv2.INTER_AREA) for x in (0.6 + T['ta'], t, hard[0]['t'] + 1.6 if hard else T['tv'] + 1)]))
    for i in range(0, len(sheet), 6): cv2.imwrite(f'{q}/sheet_{i // 6 + 1}.jpg', cv2.cvtColor(np.vstack(sheet[i:i + 6]), cv2.COLOR_RGB2BGR), [1, 85])
    if video:
        full = any(s['kind'] == 'outro' for s in timing['segments']); mb = os.path.getsize(video) / 1e6
        info = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,duration,width,height', '-of', 'json', video], capture_output=True).stdout)['streams']; dur = {s['codec_type']: float(s['duration']) for s in info}
        ck(abs(dur['video'] - dur['audio']) < 0.2, 0, 'sound and picture end together', dur); ck(abs(dur['video'] - timing['total']) < 0.2, 0, 'no missing parts')
        if full: ck(490 <= dur['video'] <= 600, 0, 'length 8:10 to 10:00', f"{dur['video'] / 60:.2f} min")
        out = subprocess.run(['ffmpeg', '-hide_banner', '-i', video, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
        lufs = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', out)[-1]); ck(-16 <= lufs <= -12.5, 0, 'loudness right for YouTube', f'{lufs} LUFS'); print(f'{mb:.0f} MB')
    json.dump(rep, open(f'{q}/report.json', 'w'), indent=1); fails = [r for r in rep if not r['ok']]
    print(f'{len(rep) - len(fails)} of {len(rep)} checks passed')
    for r in fails: print('  FAIL', 'puzzle', r['puzzle'], '-', r['check'], r['detail'])
    return not fails


if __name__ == '__main__': sys.exit(0 if main(sys.argv[1].rstrip('/'), *(sys.argv[2:3])) else 1)
