#!/usr/bin/env python3
"""Full-screen ДО / ПОСЛЕ pairs for a slider transition: the same two landmarks (lm.json: shoulder top, crotch) land on the same
screen rows in both photos, the body stood upright and centred, the background removed to black.

usage: COLLAGE_DIR=<dir with {po,do}_{front,34,side}.jpg, m_*.png, lm.json> python3 tools/slider_pairs_full.py <out dir> [ya yb]
"""
import os, sys, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import collage_after_before as C
out = sys.argv[1]; ya, yb = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (330, 1420); W, H = 1080, 1920
for ang in ("front", "34", "side"):
    for k in ("do", "po"):
        n = f"{k}_{ang}"; im, a = C.mask(n); y0, y1 = C.LM[n]; kx, b = C.axis(a, max(0, y0), y1)
        ang_ = np.degrees(np.arctan(kx)); ym = (y0 + y1) / 2; xm = kx * ym + b
        R = cv2.getRotationMatrix2D((float(xm), float(ym)), -ang_, 1.0); s = (yb - ya) / (y1 - y0)
        Sm = np.float32([[s, 0, W / 2 - xm * s], [0, s, (ya + yb) / 2 - ym * s]]); M = (np.vstack([Sm, [0, 0, 1]]) @ np.vstack([R, [0, 0, 1]]))[:2].astype(np.float32)
        fg = cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_AREA); al = cv2.warpAffine(a, M, (W, H), flags=cv2.INTER_AREA)[..., None]
        cv2.imwrite(os.path.join(out, f"sl_{k}_{ang}.png"), (np.clip(fg * al, 0, 1)[..., ::-1] * 255).astype(np.uint8))
