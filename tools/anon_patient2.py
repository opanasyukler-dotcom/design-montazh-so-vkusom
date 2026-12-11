"""Anonymise every full video of a patient (no cuts): blur the whole head (crown to neck), blur tattoos, blur the
groin where needed and cover the nipples + areolas with the brand sticker.

Objects are hand-keyed tracks (see anon_patient2_keys.py): a list of (t, x, y) in 1080x1920 proxy pixels; between
keys the point follows Lucas-Kanade optical flow (forward from one key, backward from the next, blended), so it
sticks to the body during pans and turns. A track is active from its first to its last key.
kind 'head'   -> blur_head ellipse (rx, ry)        kind 'blur' -> strong mosaic+blur ellipse (rx, ry)
kind 'sticker'-> brand sticker of diameter d        kind 'face_auto' -> Haar face detector every frame (talking head)

usage: python3 anon_patient2.py SRC_DIR OUT_DIR [ids...] [--fast]
       photos: SRC_DIR/jpg/<name>.jpg -> OUT_DIR/<name>_anon.jpg
       SRC_DIR/px/IMG_<id>.mp4 (1080x1920 30 fps proxy with audio) -> OUT_DIR/IMG_<id>_anon.mp4
"""
import os, sys, subprocess, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from anonymize_clip import put_sticker                            # noqa: E402
from anon_patient2_keys import VIDEOS, PHOTOS                      # noqa: E402

W, H, FPS = 1080, 1920, 30
STICKER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "brand_sticker.png")
LK = dict(winSize=(31, 31), maxLevel=3, criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 30, 0.01))


def _roi_blend(fr, cx, cy, rx, ry, feather, gain, make_blur):
    """blend make_blur(roi) into fr inside a feathered ellipse; works on the ellipse's bounding box only (fast)"""
    h, w = fr.shape[:2]; m = int(3 * feather) + 4
    x0, y0 = max(0, int(cx - rx - m)), max(0, int(cy - ry - m)); x1, y1 = min(w, int(cx + rx + m)), min(h, int(cy + ry + m))
    if x1 - x0 < 4 or y1 - y0 < 4: return
    roi = fr[y0:y1, x0:x1]
    mk = np.zeros(roi.shape[:2], np.float32)
    cv2.ellipse(mk, (int(cx - x0), int(cy - y0)), (int(rx), int(ry)), 0, 0, 360, 1.0, -1)
    mk = np.clip(cv2.GaussianBlur(mk, (0, 0), feather) * gain, 0, 1)[..., None]
    roi[:] = (roi * (1 - mk) + make_blur(roi) * mk).astype(np.uint8)


def head_blur(fr, cx, cy, rx, ry, k=1.0):
    """same look as anonymize_clip.blur_head (mosaic 1/45 of the frame + gaussian 22, wide feather), ROI only.
    k: frame width / 1080 (photos)"""
    def mb(roi):
        hh, ww = roi.shape[:2]; c = 1080 * k / 45
        small = cv2.resize(roi, (max(1, int(ww / c)), max(1, int(hh / c))), interpolation=cv2.INTER_AREA)
        return cv2.GaussianBlur(cv2.resize(small, (ww, hh), interpolation=cv2.INTER_LINEAR), (0, 0), 22 * k)
    _roi_blend(fr, cx, cy, rx, ry, max(10 * k, rx * 0.22), 1.7, mb)


def pix_blur(fr, cx, cy, rx, ry, k=1.0):
    def mb(roi):
        hh, ww = roi.shape[:2]; c = 1080 * k / 28
        small = cv2.resize(roi, (max(1, int(ww / c)), max(1, int(hh / c))), interpolation=cv2.INTER_AREA)
        return cv2.GaussianBlur(cv2.resize(small, (ww, hh), interpolation=cv2.INTER_LINEAR), (0, 0), 6 * k)
    _roi_blend(fr, cx, cy, rx, ry, 6 * k, 1.0, mb)


def photo(src, out, ops):
    """ops: list of (kind, x, y, rx, ry) in per-mille of width (x, rx) and height (y, ry); kind head|blur"""
    fr = cv2.imread(src); h, w = fr.shape[:2]; k = w / 1080
    for kind, x, y, rx, ry in ops:
        a = (x * w / 1000, y * h / 1000, rx * w / 1000, ry * h / 1000)
        if kind == "head":
            for _ in range(3): head_blur(fr, *a, k=k)
        else:
            for _ in range(2): pix_blur(fr, *a, k=k)
    cv2.imwrite(out, fr, [cv2.IMWRITE_JPEG_QUALITY, 95])


def lin(keys, f):
    fs = [k[0] * FPS for k in keys]
    if f <= fs[0]: return keys[0][1:3]
    for (a, *pa), (b, *pb), fa, fb in zip(keys, keys[1:], fs, fs[1:]):
        if fa <= f <= fb:
            w = (f - fa) / max(1e-6, fb - fa)
            return tuple(pa[i] + (pb[i] - pa[i]) * w for i in range(len(pa)))
    return keys[-1][1:3]


def flow_track(gray, keys, max_dis=60):
    """frame -> (x, y); between consecutive keys: forward/backward LK blended; straight line where they disagree"""
    P = {}
    fk = [(min(int(round(k[0] * FPS)), len(gray) - 1), k[1], k[2]) for k in keys]
    for (f0, x0, y0), (f1, x1, y1) in zip(fk, fk[1:]):
        n = f1 - f0
        if n <= 0: continue
        fw = [np.array([x0, y0], np.float32) / 2]
        for f in range(f0, f1):
            p, st, _ = cv2.calcOpticalFlowPyrLK(gray[f], gray[f + 1], fw[-1].reshape(1, 1, 2), None, **LK)
            fw.append(p.reshape(2) if st[0][0] else fw[-1])
        bw = [np.array([x1, y1], np.float32) / 2]
        for f in range(f1, f0, -1):
            p, st, _ = cv2.calcOpticalFlowPyrLK(gray[f], gray[f - 1], bw[-1].reshape(1, 1, 2), None, **LK)
            bw.append(p.reshape(2) if st[0][0] else bw[-1])
        bw = bw[::-1]
        for i in range(n + 1):
            w = i / n; q = (1 - w) * fw[i] + w * bw[i]
            if np.hypot(*(fw[i] - bw[i])) > max_dis / 2:
                q = np.array([x0 + (x1 - x0) * w, y0 + (y1 - y0) * w], np.float32) / 2
            P[f0 + i] = (float(q[0]) * 2, float(q[1]) * 2)
    if len(fk) == 1: P[fk[0][0]] = (fk[0][1], fk[0][2])
    return P


def read_gray(src):
    r = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-vf", f"scale={W // 2}:{H // 2},fps={FPS}", "-f", "rawvideo",
                          "-pix_fmt", "gray", "-"], stdout=subprocess.PIPE)
    g = []
    while True:
        b = r.stdout.read(W * H // 4)
        if len(b) < W * H // 4: break
        g.append(np.frombuffer(b, np.uint8).reshape(H // 2, W // 2))
    r.wait()
    return g


def paths_for(cfg, src):
    tracks = cfg["tracks"]
    need = bool(tracks) and any(tr.get("flow", True) and len(tr["keys"]) > 1 for tr in tracks)
    gray = read_gray(src) if need else None
    out = []
    for tr in tracks:
        ks = sorted(tr["keys"])
        if tr.get("flow", True) and len(ks) > 1:
            P = flow_track(gray, ks)
        else:
            P = {f: lin(ks, f) for f in range(int(round(ks[0][0] * FPS)), int(round(ks[-1][0] * FPS)) + 1)}
        out.append(P)
    return out


class FaceAuto:
    """Haar frontal+profile face, smoothed; keeps the last position when nothing is found"""
    def __init__(self, cfg):
        d = cv2.data.haarcascades
        self.c = [cv2.CascadeClassifier(d + "haarcascade_frontalface_default.xml"), cv2.CascadeClassifier(d + "haarcascade_profileface.xml")]
        self.s = None; self.cfg = cfg

    def __call__(self, fr):
        g = cv2.cvtColor(cv2.resize(fr, (W // 3, H // 3)), cv2.COLOR_BGR2GRAY)
        found = []
        for c in self.c:
            for (x, y, w, h) in c.detectMultiScale(g, 1.1, 5, minSize=(40, 40)):
                found.append((3 * (x + w / 2), 3 * (y + h / 2), 3 * w))
        if found:
            if self.s is not None:
                found.sort(key=lambda z: np.hypot(z[0] - self.s[0], z[1] - self.s[1]))
            x, y, w = found[0]
            if self.s is None or np.hypot(x - self.s[0], y - self.s[1]) < 250:
                a = 0.35 if self.s is not None else 1
                self.s = (x, y, w) if self.s is None else tuple(self.s[i] * (1 - a) + v * a for i, v in enumerate((x, y, w)))
        if self.s is None: self.s = self.cfg["start"]
        return self.s


def snap_areola(fr, x, y, r):
    """centre of the areola-coloured blob nearest to (x, y) within radius r, or None.
    areola: R-G high and B ~ G (skin has B well below G; walls are grey)"""
    h, w = fr.shape[:2]
    x0, y0, x1, y1 = max(0, int(x - r)), max(0, int(y - r)), min(w, int(x + r)), min(h, int(y + r))
    if x1 - x0 < 10 or y1 - y0 < 10: return None
    roi = cv2.GaussianBlur(fr[y0:y1, x0:x1].astype(np.float32), (0, 0), 2)
    b, g, rr = roi[..., 0], roi[..., 1], roi[..., 2]
    m = (((rr - g) + 1.5 * (b - g)) > 28) & (rr > 70) & (rr < 235)
    n, lab, st, cen = cv2.connectedComponentsWithStats(m.astype(np.uint8), 8)
    best = None
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] < 120: continue
        cx, cy = cen[i][0] + x0, cen[i][1] + y0
        d = np.hypot(cx - x, cy - y)
        if d <= r and (best is None or d < best[0]): best = (d, cx, cy)
    return None if best is None else (best[1], best[2])


def anonymise(fr, n, cfg, paths, cache, fa, state):
    tr_all = cfg["tracks"]
    snapped = {}
    for i, tr in enumerate(tr_all):        # find the areolas on the untouched frame first
        if tr["kind"] == "sticker" and tr.get("snap") and n in paths[i]:
            px, py = paths[i][n]
            s = snap_areola(fr, px, py, tr["snap"])
            prev = state.get(i)
            if s is None: s = prev if prev is not None and np.hypot(prev[0] - px, prev[1] - py) < tr["snap"] else (px, py)
            elif prev is not None and n - state.get(("n", i), -9) == 1: s = (0.5 * s[0] + 0.5 * prev[0], 0.5 * s[1] + 0.5 * prev[1])
            state[i] = s; state[("n", i)] = n; snapped[i] = s
    order = sorted(range(len(tr_all)), key=lambda i: {"blur": 0, "head": 1, "sticker": 2}[tr_all[i]["kind"]])
    for i in order:
        tr, P = tr_all[i], paths[i]
        if n not in P: continue
        x, y = P[n]
        if tr["kind"] == "head":
            head_blur(fr, x, y, *tr["r"])
            if tr.get("twice"): head_blur(fr, x, y, *tr["r"])
        elif tr["kind"] == "blur":
            pix_blur(fr, x, y + tr.get("oy", 0), *tr["r"])
        else:
            if i in snapped: x, y = snapped[i]
            t = n / FPS
            if not any(a <= t <= b for a, b in tr.get("frontal", ())): x += tr.get("dx", 0)
            put_sticker(fr, x, y, tr["d"], cache, STICKER)
    if fa is not None:
        x, y, w = fa(fr)
        a = cfg["face_auto"]
        for _ in range(2): head_blur(fr, x + a["dx"] * w, y + a["dy"] * w, w * a["kx"], w * a["ky"])


def render(v, src, out, preset="medium"):
    cfg = VIDEOS[v]
    paths = paths_for(cfg, src); print(v, "paths ready", flush=True)
    fa = FaceAuto(cfg["face_auto"]) if "face_auto" in cfg else None
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", src, "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-crf", "18", "-preset", preset, "-pix_fmt", "yuv420p",
                          "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    r = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-vf", f"scale={W}:{H},fps={FPS}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                         stdout=subprocess.PIPE)
    cache = {}; state = {}; n = 0
    while True:
        buf = r.stdout.read(W * H * 3)
        if len(buf) < W * H * 3: break
        fr = np.frombuffer(buf, np.uint8).reshape(H, W, 3).copy()
        anonymise(fr, n, cfg, paths, cache, fa, state)
        p.stdin.write(fr.tobytes()); n += 1
        if n % 600 == 0: print(v, f"{n / FPS:.0f}s", flush=True)
    r.stdout.close(); r.wait(); p.stdin.close(); p.wait()
    print("done", out, flush=True)


if __name__ == "__main__":
    SRC, OUT = sys.argv[1], sys.argv[2]
    ids = [x for x in sys.argv[3:] if not x.startswith("--")] or list(VIDEOS) + list(PHOTOS)
    os.makedirs(OUT, exist_ok=True)
    for v in [i for i in ids if i in PHOTOS]:     # SRC_DIR/jpg/<name>.jpg -> OUT_DIR/<name>_anon.jpg
        photo(os.path.join(SRC, "jpg", v + ".jpg"), os.path.join(OUT, v + "_anon.jpg"), PHOTOS[v]); print("done", v)
    for v in [i for i in ids if i in VIDEOS]:
        render(v, os.path.join(SRC, "px", f"IMG_{v}.mp4"), os.path.join(OUT, f"IMG_{v}_anon.mp4"),
               "veryfast" if "--fast" in sys.argv else "medium")
