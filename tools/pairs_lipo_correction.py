#!/usr/bin/env python3
"""ДО/ПОСЛЕ pairs for the liposuction-correction reel: both photos WHOLE on the screen, in the same scale and position.

ДО is a 2160x3840 frame (col/do_<ang>.png), ПОСЛЕ a 1536x2730 photo (col/po_<ang>.png); _work/align.npy (tools/align_lipo_correction.py)
maps ПОСЛЕ into ДО pixels: do = k * po + (ox, oy). The ПОСЛЕ photo (9:16) fills the screen whole; ДО is placed in the same scale and
position over it. The head is blurred above the shoulders (no dark patch).
Writes _work/p_{do,po}_<ang>.png and _work/pairs.json: per angle the screen map of ДО pixels (g, tx, ty) and the shoulder row on screen.

usage: python3 tools/pairs_lipo_correction.py <dir>
"""
import cv2, numpy as np, sys, json
D = sys.argv[1]; W, H = 1080, 1920; A = np.load(f"{D}/_work/align.npy", allow_pickle=True).item(); out = {}
def blur_head(fr, y_cut, span=90):
    """strong blur above y_cut (face and hair unreadable), feathered into the sharp picture below"""
    sm = cv2.resize(fr, None, fx=0.04, fy=0.04, interpolation=cv2.INTER_AREA); bl = cv2.GaussianBlur(cv2.resize(sm, (W, H), interpolation=cv2.INTER_LINEAR), (0, 0), 25)
    m = np.clip((y_cut - np.arange(H, dtype=np.float32)) / span, 0, 1)[:, None, None]; return fr * (1 - m) + bl * m
for ang, (k, ox, oy, ysh, y1) in A.items():
    a = cv2.imread(f"{D}/col/do_{ang}.png").astype(np.float32); b = cv2.imread(f"{D}/col/po_{ang}.png").astype(np.float32)
    g = W / b.shape[1]                                              # ПОСЛЕ (9:16) fills the screen exactly, nothing cropped
    Mb = np.float32([[g, 0, 0], [0, g, 0]]); M = np.float32([[g / k, 0, -g * ox / k], [0, g / k, -g * oy / k]])   # ДО in the same scale and place
    y_cut = g * (ysh - 150 - oy) / k                                # a little above the shoulder line: the neck stays, the face goes
    for nm, im, MM in (("do", a, M), ("po", b, Mb)):
        fr = cv2.warpAffine(im, MM, (W, H), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)
        cv2.imwrite(f"{D}/_work/p_{nm}_{ang}.png", blur_head(fr, y_cut).clip(0, 255).astype(np.uint8))
    out[ang] = dict(g=float(g / k), tx=float(-g * ox / k), ty=float(-g * oy / k), y_cut=float(y_cut))
json.dump(out, open(f"{D}/_work/pairs.json", "w"), indent=1); print(out)
