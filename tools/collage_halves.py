"""Before/after collage halves as we always make them: the patient cut out on black, from the neck to the knees,
strictly centred and strictly aligned by the shoulders (the shoulder line at the same height, the same body scale in
both photos of a pair).

usage: python3 tools/collage_halves.py <pose_landmarker.task> <selfie_multiclass.tflite> <pub dir> <view> [<view> ...]
  reads  <pub>/ph_<view>_before.jpg, <pub>/ph_<view>_after.jpg (1080x1920, face already blurred)
  writes <pub>/hb_<view>_before.jpg, <pub>/hb_<view>_after.jpg (1080x960)
Landmarks: MediaPipe pose (shoulders 11/12, hips 23/24, knees 25/26); the cut-out: MediaPipe selfie multiclass.
Where the pose model fails (profiles with the head out of frame): env HALVES_LM='{"side_before": [shoulder_y, hip_y, knee_y, centre_x], ...}'
in the 1080x1920 photo's pixels. Photos already cut out on black: env HALVES_BLACK="front_before,q_before" (the cut-out is then
the non-black pixels, the segmentation model is not used for them)."""
import sys, os, json, numpy as np, cv2, mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
POSE, SEG, PUB = sys.argv[1:4]; VIEWS = sys.argv[4:]
pose = vision.PoseLandmarker.create_from_options(vision.PoseLandmarkerOptions(base_options=BaseOptions(model_asset_path=POSE)))
seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(base_options=BaseOptions(model_asset_path=SEG), output_category_mask=True))
W, HH = 1080, 960
SH_Y, KNEE_Y = 95, 905                                             # the shoulder line and the lowest knee in each half

LMO = json.loads(os.environ.get("HALVES_LM", "{}"))
BLACK = set(filter(None, os.environ.get("HALVES_BLACK", "").split(",")))
def measure(path, key=None):
    bgr = cv2.imread(path); rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB); im = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
    if key in BLACK:
        class _S:   # the cut-out: everything that is not the black background
            @staticmethod
            def segment(_):
                m = (cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY) > 14).astype(np.uint8)
                return type("R", (), {"category_mask": type("M", (), {"numpy_view": staticmethod(lambda: m)})()})()
        seg_ = _S
    else: seg_ = seg
    if key in LMO:
        shy, hy, ky, cx = LMO[key]; m = (seg_.segment(im).category_mask.numpy_view() != 0).astype(np.float32)
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        return bgr, m, np.array([cx, shy]), np.array([cx, hy]), ky, cx
    lm = pose.detect(im).pose_landmarks[0]; P = lambda i: np.array([lm[i].x * bgr.shape[1], lm[i].y * bgr.shape[0]])
    sh = (P(11) + P(12)) / 2; hip = (P(23) + P(24)) / 2; knee = max(P(25)[1], P(26)[1])
    cat = seg_.segment(im).category_mask.numpy_view()
    m = (cat != 0).astype(np.float32)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    # the body's centre: the middle of the cut-out across the torso rows
    rows = m[int(sh[1]):int(hip[1])]; cols = np.where(rows.sum(0) > rows.shape[0] * 0.5)[0]
    cx = (cols.min() + cols.max()) / 2 if len(cols) else sh[0]
    return bgr, m, sh, hip, knee, cx

for v in VIEWS:
    data = {k: measure(os.path.join(PUB, f"ph_{v}_{k}.jpg"), f"{v}_{k}") for k in ("before", "after")}
    # one scale for the pair: the torso (shoulders to hips) the same length; the lower knee must still fit
    torso = {k: d[3][1] - d[2][1] for k, d in data.items()}
    T = min((KNEE_Y - SH_Y) / ((d[4] - d[2][1]) / torso[k]) for k, d in data.items())
    for k, (bgr, m, sh, hip, knee, cx) in data.items():
        s = T / torso[k]
        M = np.float32([[s, 0, 540 - s * cx], [0, s, SH_Y - s * sh[1]]])
        img = cv2.warpAffine(bgr.astype(np.float32), M, (W, HH), flags=cv2.INTER_AREA, borderValue=(0, 0, 0))
        mm = cv2.warpAffine(m, M, (W, HH), flags=cv2.INTER_LINEAR, borderValue=0)
        mm = cv2.GaussianBlur(np.clip((mm - 0.3) / 0.4, 0, 1), (0, 0), 1.5)
        y = np.arange(HH, dtype=np.float32)[:, None]
        neck = SH_Y - 0.12 * T; kn = SH_Y + s * (knee - sh[1]) + 0.03 * T    # from the neck to just under the knees, soft edges
        cut = np.clip((y - neck) / 26 + 0.5, 0, 1) * np.clip((kn - y) / 26 + 0.5, 0, 1)
        out = img * (mm * cut)[..., None]
        cv2.imwrite(os.path.join(PUB, f"hb_{v}_{k}.jpg"), np.clip(out, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 94])
    print("ok", v, round(T))
