"""Thumbnails B (fire or water) and C (raft), 1280x720: python thumbnail_bc.py out_folder"""
import os, sys, cv2, numpy as np
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(D))
from render import text_img, PANEL
import render_long as V
def base(n, gam):
    im = cv2.cvtColor(cv2.imread(f'{D}/raw/{n}.jpg'), cv2.COLOR_BGR2RGB); h = int(im.shape[1] * 9 / 16); y = (im.shape[0] - h) // 2
    P = np.clip((cv2.resize(im[y:y + h], (1920, 1080), interpolation=cv2.INTER_AREA) / 255.) ** gam, 0, 1); g = P.mean(2, keepdims=True)
    return (np.clip(g + (P - g) * 1.15, 0, 1) * 255).astype(np.uint8).copy()
def zoom(P, cx, cy, z): return cv2.warpAffine(P, V.cam_matrix(cx, cy, z), (1920, 1080), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT) if 0 else cv2.resize(P[int((cy - .5 / z) * 1080):int((cy + .5 / z) * 1080), int((cx - .5 / z) * 1920):int((cx + .5 / z) * 1920)], (1920, 1080), interpolation=cv2.INTER_CUBIC)
def save(P, f): cv2.imwrite(f, cv2.cvtColor(cv2.resize(P, (1280, 720), interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2BGR), [1, 92])
Y = (255, 222, 30); o = sys.argv[1]
P = base('thumb_b', .85)
t = text_img('FIRE OR WATER?', 215, fill=Y, sw=30); s = min(1., 1500 / t.shape[1]); V.center(P, t, 960, 925, 1, s)
V.center(P, V.badge(1, PANEL[0]), 380, 430, 1, 2.6); V.center(P, V.badge(2, PANEL[2]), 1545, 430, 1, 2.6); save(P, f'{o}/save-gary-thumbnail-b.jpg')
P = base('thumb_c', .85)
t = text_img('SAVE GARY!', 240, fill=Y, sw=32); s = min(1., 1010 / t.shape[1]); V.center(P, t, 45 + t.shape[1] * s / 2, 950, 1, s); save(P, f'{o}/save-gary-thumbnail-c.jpg')
