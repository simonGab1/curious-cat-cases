"""python get.py name=hf_..._<job id> ...  -> raw/<name>.jpg (2720x1536) and refs/jobs.json; also /tmp/t/look.jpg with all of them side by side"""
import sys, json, subprocess, cv2, numpy as np, os
B = "https://d8j0ntlcm91z4.cloudfront.net/user_30mEjed6zHiDEekIloEQqveHven/"; J = json.load(open("refs/jobs.json")); T = []
for a in sys.argv[1:]:
    n, f = a.split("="); subprocess.run(["curl", "-sSf", "-m", "90", "-o", "/tmp/t/x.png", B + f + ".png"], check=True)
    im = cv2.imread("/tmp/t/x.png"); im = cv2.resize(im, (2720, 1536), interpolation=cv2.INTER_AREA) if im.shape[1] != 2720 else im
    cv2.imwrite(f"raw/{n}.jpg", im, [1, 94]); J[n] = f.split("_")[-1]; t = cv2.resize(im, (1000, 565), interpolation=cv2.INTER_AREA); cv2.putText(t, n, (8, 555), 0, .9, (0, 255, 255), 2); T.append(t)
json.dump(J, open("refs/jobs.json", "w"), indent=1)
if len(T) % 2: T.append(np.zeros_like(T[0]))
if T: cv2.imwrite("/tmp/t/look.jpg", np.vstack([np.hstack(T[i:i + 2]) for i in range(0, len(T), 2)]), [1, 88])
