"""Consultation clip (patient a year after a breast lift): the patient's head blurred from the crown to the neck,
a light dark gradient at the bottom, thin Montserrat subtitles bottom centre (same look as reel_liposuction_subs).

usage: python3 tools/reel_consult_faceblur_subs.py SRC.mov OUT.mp4 BLAZE_FACE.tflite [WORDS.json]
BLAZE_FACE.tflite = MediaPipe blaze_face_short_range (storage.googleapis.com/mediapipe-models/face_detector/...)
WORDS.json        = faster-whisper large-v3 word timestamps (tools/consult_words.json)
"""
import json, os, subprocess, sys, tempfile
import cv2, numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
SRC, OUT, MODEL = sys.argv[1], sys.argv[2], sys.argv[3]
WORDS = sys.argv[4] if len(sys.argv) > 4 else os.path.join(HERE, "consult_words.json")
W, H, FPS = 1080, 1920, 30

# ---------------- text: ASR fixes (checked on re-listening passes) ----------------
REPLACE = {(3, 4): "нашу",            # «на вашу» -> «нашу»
           (40, 40): None,            # «не хотите не увеличивать» -> «не хотите увеличивать»
           (134, 134): "не ходить"}   # «переходить до конца дней» -> «не ходить … до конца дней»
DROP = {"ну"}
FIX = {"все": "всё", "объем": "объём"}


def words():
    ws = json.load(open(WORDS)); out = []; i = 0
    while i < len(ws):
        span = next(((a, b) for a, b in REPLACE if a == i), None)
        if span:
            a, b = span; rep = REPLACE[span]
            if rep: out.append([ws[a]["s"], ws[b]["e"], rep, ws[b]["w"].strip()[-1:] in ".,!?"])
            i = b + 1; continue
        raw = ws[i]["w"].strip(); core = raw.lower().strip(".,!?…")
        if core not in DROP: out.append([ws[i]["s"], ws[i]["e"], FIX.get(core, core), raw.endswith((".", ",", "!", "?", "…"))])
        i += 1
    return out


def phrases():
    out, cur = [], []
    for w in words():                                 # 1-3 words per line, <= 22 chars, break after , . ?
        if cur and (len(" ".join(x[2] for x in cur + [w])) > 22 or len(cur) == 3): out.append(cur); cur = []
        cur.append(w)
        if w[3]: out.append(cur); cur = []
    if cur: out.append(cur)
    res = []
    for i, p in enumerate(out):
        a = p[0][0]; nxt = out[i + 1][0][0] if i + 1 < len(out) else 1e9
        b = min(nxt, p[-1][1] + 0.6)                  # do not hang over long silences
        res.append((a, b, " ".join(x[2] for x in p)))
    return res


def ts(t): return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def ass(path):
    with open(path, "w") as f:
        f.write("""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,Montserrat Sub,66,&H00FFFFFF,&H00FFFFFF,&H64000000,&H8C000000,0,0,0,0,100,100,1,0,1,0,0,2,80,80,420,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""")
        for a, b, t in phrases():
            f.write(f"Dialogue: 0,{ts(a)},{ts(b)},Sub,,0,0,0,,{{\\fad(60,40)}}{t}\n")


def font():
    from fontTools.ttLib import TTFont
    from fontTools.varLib.instancer import instantiateVariableFont
    d = tempfile.mkdtemp(); f = instantiateVariableFont(TTFont(os.path.join(ROOT, "fonts/Montserrat-VariableFont_wght.ttf")), {"wght": 300})
    for r in f["name"].names:
        if r.nameID in (1, 4, 16): r.string = "Montserrat Sub"
        elif r.nameID in (2, 17): r.string = "Regular"
        elif r.nameID == 6: r.string = "MontserratSub"
    f["OS/2"].usWeightClass = 400; f.save(os.path.join(d, "MontserratSub.ttf")); return d


# ---------------- frames ----------------
def frames():
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", SRC, "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-"], stdout=subprocess.PIPE)
    n = W * H * 3
    while True:
        b = p.stdout.read(n)
        if len(b) < n: break
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3)
    p.wait()


# ---------------- the patient's face: detect, track, fill gaps, smooth ----------------
def detect_all():
    import mediapipe as mp
    from mediapipe.tasks.python import vision, BaseOptions
    det = vision.FaceDetector.create_from_options(vision.FaceDetectorOptions(
        base_options=BaseOptions(model_asset_path=MODEL), min_detection_confidence=0.6))
    T = 480; allf = []
    for fr in frames():                               # tiles over the top half: faces are ~220 px, the model sees 128 px
        ds = []
        for y0 in range(0, 961 - T + 1, 240):
            for x0 in range(0, W - T + 1, 200):
                tile = np.ascontiguousarray(cv2.cvtColor(fr[y0:y0 + T, x0:x0 + T], cv2.COLOR_BGR2RGB))
                for d in det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=tile)).detections:
                    b = d.bounding_box
                    if 120 < b.width < 420: ds.append((x0 + b.origin_x, y0 + b.origin_y, b.width, b.height, d.categories[0].score))
        ds.sort(key=lambda d: -d[4]); keep = []
        for d in ds:                                  # merge tile duplicates
            if all(abs((d[0] + d[2] / 2) - (k[0] + k[2] / 2)) > 0.5 * k[2] or abs((d[1] + d[3] / 2) - (k[1] + k[3] / 2)) > 0.5 * k[3] for k in keep):
                keep.append(d)
        allf.append(keep)
    return allf


def track(allf):
    n = len(allf); box = [None] * n; prev = None
    for i, ds in enumerate(allf):
        if prev is None:                              # start: the top-most face is the patient (the surgeon stands lower, on the right)
            if ds: prev = min(ds, key=lambda d: d[1])[:4]; box[i] = prev
            continue
        pc = (prev[0] + prev[2] / 2, prev[1] + prev[3] / 2)
        c = [d for d in ds if np.hypot(d[0] + d[2] / 2 - pc[0], d[1] + d[3] / 2 - pc[1]) < 0.7 * prev[2]]
        if c:
            prev = min(c, key=lambda d: np.hypot(d[0] + d[2] / 2 - pc[0], d[1] + d[3] / 2 - pc[1]))[:4]; box[i] = prev
    known = [i for i in range(n) if box[i] is not None]
    arr = np.zeros((n, 4), np.float32)
    for i in range(n):                                # gaps: linear interpolation, hold at the ends
        if box[i] is not None: arr[i] = box[i]; continue
        a = max([k for k in known if k < i], default=None); b = min([k for k in known if k > i], default=None)
        if a is None: arr[i] = box[b]
        elif b is None: arr[i] = box[a]
        else: t = (i - a) / (b - a); arr[i] = (1 - t) * np.float32(box[a]) + t * np.float32(box[b])
    k = 7; pad = np.pad(arr, ((k, k), (0, 0)), mode="edge")
    sm = np.stack([pad[i:i + 2 * k + 1].mean(0) for i in range(n)])
    gaps = n - len(known)
    print(f"face found on {len(known)}/{n} frames, filled {gaps}; longest gap {max_gap(box)} frames")
    return sm


def max_gap(box):
    g = m = 0
    for b in box: g = g + 1 if b is None else 0; m = max(m, g)
    return m


def head_mask(b):
    """ellipse from the crown (incl. hair) to the neck around the face box"""
    x, y, w, h = b; cx = x + w / 2
    top, bot = y - 0.95 * h, y + h + 0.8 * h
    m = np.zeros((H, W), np.uint8)
    cv2.ellipse(m, (int(cx), int((top + bot) / 2)), (int(0.78 * w), int((bot - top) / 2)), 0, 0, 360, 255, -1)
    return cv2.GaussianBlur(m, (0, 0), 14).astype(np.float32)[..., None] / 255


_r = np.clip((np.arange(H) - 1150) / (H - 1150), 0, 1)
SHADE = (1 - 0.55 * _r * _r * (3 - 2 * _r))[:, None, None].astype(np.float32)   # light gradient under the text


if __name__ == "__main__":
    tmp = tempfile.mkdtemp(); sub = os.path.join(tmp, "subs.ass"); ass(sub); fd = font()
    boxes = track(detect_all())
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-i", SRC, "-map", "0:v", "-map", "1:a", "-vf", f"subtitles='{sub}':fontsdir='{fd}'",
                            "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p",
                            "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
    for i, fr in enumerate(frames()):
        m = head_mask(boxes[min(i, len(boxes) - 1)])
        small = cv2.resize(fr, (W // 4, H // 4), interpolation=cv2.INTER_AREA)          # heavy blur: nothing recognisable left
        bl = cv2.resize(cv2.GaussianBlur(small, (0, 0), 9), (W, H), interpolation=cv2.INTER_LINEAR).astype(np.float32)
        f = (fr * (1 - m) + bl * m) * SHADE
        enc.stdin.write(np.clip(f, 0, 255).astype(np.uint8).tobytes())
    enc.stdin.close(); assert enc.wait() == 0
    print(open(sub).read().split("[Events]")[1])
