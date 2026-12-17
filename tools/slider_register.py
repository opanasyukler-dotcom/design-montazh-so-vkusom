#!/usr/bin/env python3
"""Registers the after photo onto the before photo for a before/after slider: MediaPipe pose (shoulders 11/12, hips 23/24),
a similarity transform (scale + shift, no rotation) that puts the after shoulders and hips on the before ones; the edges the
shift uncovers are filled with the photo's own edge pixels (the backdrop), nothing is cut from the body.

usage: python3 tools/slider_register.py <pose_landmarker.task> <before.jpg> <after.jpg> <out.jpg>"""
import sys, numpy as np, cv2, mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision
POSE, BEF, AFT, OUT = sys.argv[1:5]
pose = vision.PoseLandmarker.create_from_options(vision.PoseLandmarkerOptions(base_options=BaseOptions(model_asset_path=POSE)))
def pts(path):
    bgr = cv2.imread(path); im = mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
    lm = pose.detect(im).pose_landmarks[0]
    return bgr, np.array([[lm[i].x * bgr.shape[1], lm[i].y * bgr.shape[0]] for i in (11, 12, 23, 24)])
b, pb = pts(BEF); a, pa = pts(AFT)
cb, ca = pb.mean(0), pa.mean(0)
k = np.sqrt(((pb - cb) ** 2).sum() / ((pa - ca) ** 2).sum())
M = np.float32([[k, 0, cb[0] - k * ca[0]], [0, k, cb[1] - k * ca[1]]])
out = cv2.warpAffine(a, M, (b.shape[1], b.shape[0]), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
cv2.imwrite(OUT, out, [cv2.IMWRITE_JPEG_QUALITY, 93])
print("scale", round(k, 3), "shift", (M[:, 2]).round(1))
