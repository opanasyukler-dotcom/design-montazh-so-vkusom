#!/usr/bin/env python3
"""Full-screen ДО/ПОСЛЕ pairs for a slider: each photo scaled so the shoulder→hip span (LM rows, per photo) matches ДО at K, centred on the torso, the head faded out.

usage: python3 tools/align_pairs_full.py <dir with col/{do,po}_{front,34,side}.jpg>   →  <dir>/_work/p_{do,po}_{ang}.png
"""
import cv2, numpy as np, sys
D = sys.argv[1]
LM = {          # (shoulder row, hip row) per photo
      "do_front": (120, 955), "po_front": (115, 1005), "do_34": (135, 900), "po_34": (135, 1020), "do_side": (90, 630), "po_side": (135, 735)}
W, H = 1080, 1920; TOP = 300; K = 1.25
def center(im, y):
    m = im[int(y)].max(1) > 45; xs = np.where(m)[0]; return (xs[0] + xs[-1]) / 2
out = {}
for ang in ("front", "34", "side"):
    a0, a1 = LM["do_" + ang]
    for k in ("do", "po"):
        im = cv2.imread(f"{D}/col/{k}_{ang}.jpg"); y0, y1 = LM[f"{k}_{ang}"]; s = K * (a1 - a0) / (y1 - y0)
        cx = center(im, y0 + (0.8 if ang == "side" else 0.35) * (y1 - y0))
        M = np.float32([[s, 0, W / 2 - cx * s], [0, s, TOP - y0 * s]])
        fr = cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_CUBIC, borderValue=(0, 0, 0)).astype(np.float32)
        fade = np.clip((np.arange(H) - (TOP - 70)) / 60, 0, 1)[:, None, None]; fr *= fade          # the head above the shoulders stays hidden
        cv2.imwrite(f"{D}/_work/p_{k}_{ang}.png", fr.clip(0, 255).astype(np.uint8))
