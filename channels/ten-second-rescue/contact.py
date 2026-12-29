"""One small picture per shot of a finished video, with its time. python contact.py video.mp4 out_prefix [puzzle ...]"""
import cv2, json, sys, numpy as np
v = sys.argv[1]; T = json.load(open(v + '.timing.json')); want = [int(x) for x in sys.argv[3:]]; cap = cv2.VideoCapture(v)
for s in T['segments']:
    if want and s['n'] not in want: continue
    ts = [(a[0] + (T2 - a[0]) * .6) for a, T2 in zip(s['shots'], [b[0] for b in s['shots'][1:]] + [s['length']])] if s['kind'] == 'p' else list(np.arange(.8, s['length'], 1.6))
    out = []
    for t in ts:
        cap.set(cv2.CAP_PROP_POS_MSEC, (s['start'] + t) * 1000); ok, f = cap.read(); f = cv2.resize(f, (560, 315), interpolation=cv2.INTER_AREA) if ok else np.zeros((315, 560, 3), np.uint8)
        cv2.putText(f, f'{t:.1f}', (6, 306), 0, .7, (0, 255, 255), 2); out.append(f)
    while len(out) % 4: out.append(np.zeros_like(out[0]))
    cv2.imwrite(f"{sys.argv[2]}_{s['kind']}{s['n']:02d}.jpg", np.vstack([np.hstack(out[i:i + 4]) for i in range(0, len(out), 4)]), [1, 82])
