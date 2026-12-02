"""Align each ПОСЛЕ slider image to its ДО pair by the shoulders (scale + shift), so the slider wipe has no jump at the shoulders.

usage: python3 tools/align_shoulders.py <dir with sl_do_<n>.png / sl_po_<n>.png> [n ...]  ->  sl_po_<n>_sh.png
The silhouettes (non-black) are matched over the shoulder band (neck .. armpits): the best IoU over scale 0.85-1.15 and a shift.
"""
import sys, os, cv2, numpy as np
D = sys.argv[1]; NAMES = sys.argv[2:] or ["front", "34", "side"]
BAND = {"front": (230, 470), "34": (220, 460), "side": (200, 430)}
def mask(im): return (im.max(2) > 25).astype(np.float32)
def warp(im, s, dx, dy, cx=540, cy=330):
    M = np.float32([[s, 0, (1 - s) * cx + dx], [0, s, (1 - s) * cy + dy]]); return cv2.warpAffine(im, M, (im.shape[1], im.shape[0]), flags=cv2.INTER_LINEAR, borderValue=0)
for n in NAMES:
    a = cv2.imread(os.path.join(D, f"sl_do_{n}.png")); b = cv2.imread(os.path.join(D, f"sl_po_{n}.png")); y0, y1 = BAND[n]
    ma = cv2.resize(mask(a), (270, 480)); mb = cv2.resize(mask(b), (270, 480)); r0, r1 = y0 // 4, y1 // 4; best = (-1,)
    for s in np.arange(0.85, 1.151, 0.01):
        wb = warp(mb, s, 0, 0, 135, 82)
        for dy in range(-25, 26):
            sh = np.roll(wb, dy, 0)
            for dx in range(-25, 26, 1):
                w_ = np.roll(sh, dx, 1)[r0:r1]; A = ma[r0:r1]; iou = (np.minimum(A, w_).sum()) / (np.maximum(A, w_).sum() + 1e-6)
                if iou > best[0]: best = (iou, s, dx, dy)
    iou, s, dx, dy = best; print(n, f"iou {iou:.3f} scale {s:.2f} dx {dx * 4} dy {dy * 4}")
    cv2.imwrite(os.path.join(D, f"sl_po_{n}_sh.png"), warp(b, s, dx * 4, dy * 4))
