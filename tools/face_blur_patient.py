"""Blur the patient's face (and its reflection in a mirror) in a clip where the surgeon is also in frame and stays unblurred.

usage: python3 face_blur_patient.py yunet.onnx SRC OUT [keys.json]
Every frame: YuNet faces; a face is the surgeon's when the area under it (neck, chest) is mostly her black scrubs, otherwise it is
the patient (bare skin under the face) and is blurred. A face keeps its blur a few frames after the detector loses it (head turns).
keys.json (optional): {"t0-t1": [[x, y, w, h], ...]} extra boxes in source pixels for stretches the detector misses (a profile, a
blurry turn); applied on top of the detected ones. NODETECT=1: the keys only (a lying patient, where the detector takes her chest for a face).
The audio is copied.
"""
import sys, os, json, subprocess
import numpy as np, cv2

MODEL, SRC, OUT = sys.argv[1:4]
KEYS = json.load(open(sys.argv[4])) if len(sys.argv) > 4 else {}
KEYS = [(*map(float, k.split("-")), v) for k, v in KEYS.items()]
r = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate",
                               "-of", "json", SRC], capture_output=True, text=True).stdout)["streams"][0]
W, H = r["width"], r["height"]; n_, d_ = map(int, r["r_frame_rate"].split("/")); FPS = n_ / d_
det = cv2.FaceDetectorYN.create(MODEL, "", (W, H), 0.55, 0.3, 50)

def is_surgeon(fr, x, y, w, h):
    """the black scrubs under the face (her V-neck shows a little skin, so the band is taken a bit lower and wider)"""
    x0, x1 = int(max(0, x - 0.3 * w)), int(min(W, x + 1.3 * w)); y0, y1 = int(min(H, y + 1.45 * h)), int(min(H, y + 2.6 * h))
    if y1 - y0 < 6 or x1 - x0 < 6: return False
    hsv = cv2.cvtColor(fr[y0:y1, x0:x1], cv2.COLOR_BGR2HSV)
    return (hsv[..., 2] < 70).mean() > 0.42

tmp = OUT + ".v.mp4"
dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", SRC, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", f"{FPS}", "-i", "-",
                        "-c:v", "libx264", "-crf", "14", "-preset", "fast", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
tracks = []   # [cx, cy, w, h, ttl]
HOLD = int(0.4 * FPS); k = 0; log = []
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
while True:
    buf = dec.stdout.read(W * H * 3)
    if len(buf) < W * H * 3: break
    fr = np.frombuffer(buf, np.uint8).reshape(H, W, 3).copy(); t = k / FPS; k += 1
    faces = None if os.environ.get('NODETECT') == '1' else det.detect(fr)[1]
    pats = []
    for f in ([] if faces is None else faces):
        x, y, w, h = map(float, f[:4])
        if not is_surgeon(fr, x, y, w, h): pats.append([x + w / 2, y + h / 2, w, h])
    for tr in tracks: tr[4] -= 1
    for p in pats:                                       # match to a track (the nearest centre) or start one
        best = min(tracks, key=lambda tr: (tr[0] - p[0]) ** 2 + (tr[1] - p[1]) ** 2, default=None)
        if best is not None and np.hypot(best[0] - p[0], best[1] - p[1]) < 1.2 * max(p[2], best[2]): best[:4] = p; best[4] = HOLD
        else: tracks.append(p + [HOLD])
    tracks = [tr for tr in tracks if tr[4] > 0]
    boxes = [(cx - w / 2, cy - h / 2, w, h) for cx, cy, w, h, _ in tracks]
    for t0, t1, bb in KEYS:
        if t0 <= t <= t1: boxes += [tuple(b) for b in bb]
    log.append([round(t, 2), [[round(v) for v in b] for b in boxes]])
    if boxes:
        m = np.zeros((H, W), np.float32)
        for x, y, w, h in boxes:                         # the head: an ellipse a little larger than the face box, crown to chin
            cx, cy, ax, ay = x + w / 2, y + h * 0.42, w * 0.85, h * 1.0
            m = np.maximum(m, (((xx - cx) / ax) ** 2 + ((yy - cy) / ay) ** 2 <= 1).astype(np.float32))
        m = cv2.GaussianBlur(m, (0, 0), 6)[..., None]
        bl = cv2.GaussianBlur(cv2.resize(cv2.resize(fr, (W // 24, H // 24), interpolation=cv2.INTER_AREA), (W, H)), (0, 0), 5)
        fr = (fr * (1 - m) + bl * m).astype(np.uint8)
    enc.stdin.write(fr.tobytes())
enc.stdin.close(); enc.wait()
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-i", SRC, "-map", "0:v", "-map", "1:a?", "-c", "copy", OUT], check=True); os.remove(tmp)
json.dump(log, open(OUT + ".boxes.json", "w"))
print("ok", k, "frames")
