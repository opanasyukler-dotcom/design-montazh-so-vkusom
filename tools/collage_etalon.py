"""Before/after collages the clinic's way (the reference collage, IMG_2787): two halves stacked with no line between them,
ПОСЛЕ on top and ДО below, each half filled by the body from the chin (the top edge) to the knees (the bottom edge), strictly
centred and aligned by the shoulders (the shoulder line at the same height, one body scale for the pair), on black.

usage: python3 tools/collage_etalon.py <pose_landmarker.task> <selfie_multiclass.tflite> <pub dir> <out prefix> <view> [<view> ...]
  reads  <pub>/ph_<view>_before.jpg, <pub>/ph_<view>_after.jpg (face already blurred)
  writes <out prefix>_<view>.png (1080x1920)
Landmarks: MediaPipe pose (shoulders 11/12, hips 23/24, knees 25/26); the backdrop, floor and baseboard go black with the
MediaPipe selfie multiclass cut-out (a crisp edge, no fade at the top or bottom: the frame itself crops the body)."""
import sys, os, numpy as np, cv2, mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
POSE, SEG, PUB, OUT = sys.argv[1:5]; VIEWS = sys.argv[5:]
pose = vision.PoseLandmarker.create_from_options(vision.PoseLandmarkerOptions(base_options=BaseOptions(model_asset_path=POSE)))
seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(base_options=BaseOptions(model_asset_path=SEG), output_category_mask=True))
W, HH = 1080, 960
SH_Y, KNEE_Y = 108, 958          # in each half: the shoulder line (the chin just at the top edge) and the knees (the bottom edge)

def measure(path):
    bgr = cv2.imread(path); rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB); im = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
    lm = pose.detect(im).pose_landmarks[0]; P = lambda i: np.array([lm[i].x * bgr.shape[1], lm[i].y * bgr.shape[0]])
    sh = (P(11) + P(12)) / 2; hip = (P(23) + P(24)) / 2; knee = (P(25)[1] + P(26)[1]) / 2
    m = (seg.segment(im).category_mask.numpy_view() != 0).astype(np.float32)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    rows = m[int(sh[1]):int(hip[1])]; cols = np.where(rows.sum(0) > rows.shape[0] * 0.5)[0]
    cx = (cols.min() + cols.max()) / 2 if len(cols) else sh[0]           # the body's centre across the torso
    return bgr, m, sh, hip, knee, cx

for v in VIEWS:
    data = {k: measure(os.path.join(PUB, f"ph_{v}_{k}.jpg")) for k in ("after", "before")}
    torso = {k: d[3][1] - d[2][1] for k, d in data.items()}
    # one scale for the pair (the torso the same length): the knees of the longer-legged photo land on the bottom edge
    T = min((KNEE_Y - SH_Y) / ((d[4] - d[2][1]) / torso[k]) for k, d in data.items())
    halves = []
    for k, (bgr, m, sh, hip, knee, cx) in data.items():
        s = T / torso[k]
        M = np.float32([[s, 0, 540 - s * cx], [0, s, SH_Y - s * sh[1]]])
        img = cv2.warpAffine(bgr.astype(np.float32), M, (W, HH), flags=cv2.INTER_AREA, borderValue=(0, 0, 0))
        mm = cv2.warpAffine(m, M, (W, HH), flags=cv2.INTER_LINEAR, borderValue=0)
        mm = cv2.GaussianBlur(np.clip((mm - 0.35) / 0.3, 0, 1), (0, 0), 1.0)
        halves.append(img * mm[..., None])
    cv2.imwrite(f"{OUT}_{v}.png", np.clip(np.vstack(halves), 0, 255).astype(np.uint8))
    print("ok", v, round(T))
