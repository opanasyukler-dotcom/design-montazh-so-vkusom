#!/usr/bin/env python3
"""Put a retouched photo onto its original's pixel grid (SIFT + similarity), so the landmarks measured on the original stay valid.
Outside the retouched crop: the original's person only, the backdrop black.  usage: register_retouched.py <original> <retouched> <out.png> <selfie_multiclass.tflite>"""
import cv2, numpy as np, sys
o_fn, r_fn, out = sys.argv[1:4]
O = cv2.imread(o_fn); R = cv2.imread(r_fn)
k = 1500 / O.shape[0]; Os = cv2.resize(O, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
kr = 1500 / R.shape[0]; Rs = cv2.resize(R, None, fx=kr, fy=kr, interpolation=cv2.INTER_AREA)
sift = cv2.SIFT_create(6000)
ka, da = sift.detectAndCompute(cv2.cvtColor(Rs, cv2.COLOR_BGR2GRAY), None); kb, db = sift.detectAndCompute(cv2.cvtColor(Os, cv2.COLOR_BGR2GRAY), None)
m = cv2.BFMatcher().knnMatch(da, db, k=2); g = [a for a, b in m if a.distance < 0.75 * b.distance]
A, inl = cv2.estimateAffinePartial2D(np.float32([ka[x.queryIdx].pt for x in g]), np.float32([kb[x.trainIdx].pt for x in g]), method=cv2.RANSAC, ransacReprojThreshold=3)
print(len(g), int(inl.sum()), A.round(4).tolist())
# full-res: R px -> O px
S_ = np.float32([[kr, 0, 0], [0, kr, 0], [0, 0, 1]]); B = np.vstack([A, [0, 0, 1]]); Ki = np.float32([[1 / k, 0, 0], [0, 1 / k, 0], [0, 0, 1]])
M = (Ki @ B @ S_)[:2]
h, w = O.shape[:2]
Rw = cv2.warpAffine(R, M, (w, h), flags=cv2.INTER_CUBIC)
msk = cv2.warpAffine(np.ones(R.shape[:2], np.float32), M, (w, h)); msk = cv2.erode(msk, np.ones((5, 5), np.uint8))
f = 60; msk = cv2.GaussianBlur(cv2.erode(msk, np.ones((f, f), np.uint8)), (0, 0), f / 2)[..., None]
res = (Rw * msk + O * (1 - msk)).astype(np.uint8); cv2.imwrite(out, res)
# the original outside the retouched crop: only the person, the backdrop made black like the retouched one
import mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(base_options=BaseOptions(model_asset_path=sys.argv[4]), output_category_mask=True))
sm = cv2.resize(O, (768, 1024), interpolation=cv2.INTER_AREA)
cm = seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(sm[..., ::-1]))).category_mask.numpy_view()
pm = cv2.GaussianBlur(cv2.resize((cm > 0).astype(np.float32), (w, h)), (0, 0), 12)[..., None]
O2 = O * pm
res = (Rw * msk + O2 * (1 - msk)).astype(np.uint8); cv2.imwrite(out, res)
