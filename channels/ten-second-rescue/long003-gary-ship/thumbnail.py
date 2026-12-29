"""Thumbnail 1280x720: python thumbnail.py out.jpg"""
import os, sys, cv2, numpy as np
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(D))
from render import text_img, PANEL
import render_long as V
im = cv2.cvtColor(cv2.imread(f'{D}/raw/thumb2.jpg'), cv2.COLOR_BGR2RGB); h = int(im.shape[1] * 9 / 16); y = (im.shape[0] - h) // 2
P = cv2.resize(im[y:y + h], (1920, 1080), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
P = np.clip(P ** .72 * 1.06, 0, 1); g = P.mean(2, keepdims=True); P = (np.clip(g + (P - g) * 1.18, 0, 1) * 255).astype(np.uint8)
t = text_img('WHICH DOOR?', 215, fill=(255, 222, 30), sw=30); s = min(1.0, 1130 / t.shape[1]); V.center(P, t, 60 + t.shape[1] * s / 2, 200, 1, s)
for i, (x, yy) in enumerate(((278, 640), (628, 640), (968, 640), (1660, 640))): V.center(P, V.badge(i + 1, PANEL[i]), x, yy, 1, 1.75)
cv2.imwrite(sys.argv[1], cv2.cvtColor(cv2.resize(P, (1280, 720), interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2BGR), [1, 92])
