"""Anonymise a clip of the patient: blur the face, cover the nipples with the brand sticker, blur the groin.

Objects are given on the first frame (source pixels: centre x, centre y, width, height) and followed frame by
frame with OpenCV's CSRT tracker; when the tracker loses an object its last box is kept (never left uncovered).
For a seated talking-head shot, kind 'face_auto' uses the Haar face detector on every frame (smoothed).

usage (from python): clean(src, start, end, objects, out, sticker_png)
objects: list of (kind, cx, cy, w, h) with kind in face | face_auto | face_keys | face_keys_vis | head_keys_vis | face_static | nipple | nipple_keys | nipple_blue | blue_all | groin
(nipple_blue follows the dark-blue stickers the patient already wears, found by colour on every frame)
"""
import subprocess
import numpy as np, cv2
from PIL import Image


def sticker_rgba(path, d):
    im = Image.open(path).convert("RGB").resize((d * 4, d * 4), Image.LANCZOS)
    m = Image.new("L", im.size, 0)
    from PIL import ImageDraw
    ImageDraw.Draw(m).ellipse((6, 6, d * 4 - 7, d * 4 - 7), fill=255)
    im.putalpha(m)
    return np.asarray(im.resize((d, d), Image.LANCZOS)).astype(np.float32) / 255


def put_sticker(fr, cx, cy, d, cache, path):
    d = int(max(24, d)) // 2 * 2
    if d not in cache: cache[d] = sticker_rgba(path, d)
    st = cache[d]; h, w = fr.shape[:2]
    x0, y0 = int(cx - d / 2), int(cy - d / 2)
    sx0, sy0 = max(0, -x0), max(0, -y0); x0c, y0c = max(0, x0), max(0, y0)
    x1c, y1c = min(w, x0 + d), min(h, y0 + d)
    if x1c <= x0c or y1c <= y0c: return
    s = st[sy0:sy0 + (y1c - y0c), sx0:sx0 + (x1c - x0c)]
    a = s[..., 3:]; rgb = s[..., :3][..., ::-1] * 255          # BGR
    roi = fr[y0c:y1c, x0c:x1c].astype(np.float32)
    fr[y0c:y1c, x0c:x1c] = (roi * (1 - a) + rgb * a).astype(np.uint8)


def blur_head(fr, cx, cy, rx, ry):
    """whole head down to the neck: very strong mosaic+blur, wide feathered edge (no visible border)"""
    h, w = fr.shape[:2]
    small = cv2.resize(fr, (max(1, w // 45), max(1, h // 45)), interpolation=cv2.INTER_AREA)
    b = cv2.GaussianBlur(cv2.resize(small, (w, h), interpolation=cv2.INTER_LINEAR), (0, 0), 22)
    m = np.zeros((h, w), np.float32)
    cv2.ellipse(m, (int(cx), int(cy)), (int(rx), int(ry)), 0, 0, 360, 1.0, -1)
    m = np.clip(cv2.GaussianBlur(m, (0, 0), max(10, rx * 0.22)) * 1.7, 0, 1)[..., None]
    fr[:] = (fr * (1 - m) + b * m).astype(np.uint8)


def blur_ellipse(fr, cx, cy, rx, ry, k=0.08, pixel=False):
    h, w = fr.shape[:2]
    if pixel:  # strong mosaic + blur: a face is unrecognisable
        small = cv2.resize(fr, (max(1, w // 28), max(1, h // 28)), interpolation=cv2.INTER_AREA)
        b = cv2.GaussianBlur(cv2.resize(small, (w, h), interpolation=cv2.INTER_LINEAR), (0, 0), 6)
    else:
        b = cv2.GaussianBlur(fr, (0, 0), max(8, int(min(w, h) * k)))
    m = np.zeros((h, w), np.float32)
    cv2.ellipse(m, (int(cx), int(cy)), (int(rx), int(ry)), 0, 0, 360, 1.0, -1)
    m = cv2.GaussianBlur(m, (0, 0), 6)[..., None]
    fr[:] = (fr * (1 - m) + b * m).astype(np.uint8)


def clean(src, a, b, objects, out, sticker):
    # frame-accurate read through ffmpeg (OpenCV's seek can land a few frames late on long-GOP files)
    pr = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate",
                         "-of", "csv=p=0", src], capture_output=True, text=True).stdout.strip().split("\n")[0].split(",")
    w, h = int(pr[0]), int(pr[1]); num, den = pr[2].split("/"); fps = float(num) / float(den)
    rd = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{a}", "-i", src, "-t", f"{b - a}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                          stdout=subprocess.PIPE)

    def read():
        buf = rd.stdout.read(w * h * 3)
        if len(buf) < w * h * 3: return False, None
        return True, np.frombuffer(buf, np.uint8).reshape(h, w, 3).copy()
    ok, fr = read()
    wr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", f"{fps}",
                           "-i", "-", "-ss", f"{a}", "-t", f"{b - a}", "-i", src, "-map", "0:v", "-map", "1:a?",
                           "-c:v", "libx264", "-crf", "14", "-preset", "fast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", out],
                          stdin=subprocess.PIPE)
    haar = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    prof = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_profileface.xml")

    def blue_stickers(img):
        """the patient already wears dark-blue nipple stickers: find them by colour every frame"""
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        m = cv2.inRange(hsv, (100, 60, 20), (135, 255, 230))   # dark navy stickers (the studio backdrop is cut off by area)
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        n_, lab, st, cen = cv2.connectedComponentsWithStats(m)
        c = [(st[i, 4], cen[i], st[i]) for i in range(1, n_) if 80 < st[i, 4] < 6000 and st[i, 2] < 3 * st[i, 3] and st[i, 3] < 3 * st[i, 2]]
        return sorted(c, key=lambda v: -v[0])[:3]
    trackers, boxes = [], []
    for kind, cx, cy, bw, bh in objects:
        if kind in ("face_keys", "face_keys_vis", "head_keys_vis"):   # cx = hand-marked face centres (t, x, y), bw x bh = oval size; _vis: only within the keys
            boxes.append([0, 0, int(bw), int(bh)]); trackers.append(None); continue
        if kind == "nipple_keys":   # cx = list of (t from clip start, x, y) keyframes marked by hand, bw = sticker size
            boxes.append([0, 0, int(bw), int(bw)]); trackers.append(None); continue
        box = (int(cx - bw / 2), int(cy - bh / 2), int(bw), int(bh)); boxes.append(list(box))
        if kind == "blue_all": boxes[-1] = []; trackers.append(None); continue
        if kind in ("face_auto", "nipple_blue", "face_static"): trackers.append(None); continue
        t = cv2.TrackerCSRT_create(); t.init(fr, box); trackers.append(t)
    cache = {}; n = 0; lost = [0] * len(objects)
    while ok and n < int((b - a) * fps):
        for i, (kind, *_s) in enumerate(objects):
            if kind == "face_static": continue           # fixed safety zone over the area the head moves in
            if kind in ("face_keys", "face_keys_vis", "head_keys_vis"):
                keys = objects[i][1]; t = n / fps; fw, fh = objects[i][3], objects[i][4]
                x_ = np.interp(t, [k[0] for k in keys], [k[1] for k in keys]); y_ = np.interp(t, [k[0] for k in keys], [k[2] for k in keys])
                boxes[i] = [int(x_ - fw / 2), int(y_ - fh / 2), fw, fh]
                if kind in ("face_keys_vis", "head_keys_vis") and not (keys[0][0] - 0.1 <= t <= keys[-1][0] + 0.1): boxes[i] = None
                continue
            if kind == "nipple_keys":
                keys = objects[i][1]; t = n / fps
                x_ = np.interp(t, [k[0] for k in keys], [k[1] for k in keys]); y_ = np.interp(t, [k[0] for k in keys], [k[2] for k in keys])
                d_ = objects[i][3]
                vis = keys[0][0] - 0.05 <= t <= keys[-1][0] + 0.05      # only while that nipple is in the shot
                boxes[i] = [int(x_ - d_ / 2), int(y_ - d_ / 2), d_, d_] if vis else None
                continue
            if kind == "blue_all":       # every dark-blue patient sticker inside the region gets the brand sticker
                x0r, y0r, x1r, y1r = objects[i][1:5]
                found = [c for c in blue_stickers(fr) if x0r < c[1][0] < x1r and y0r < c[1][1] < y1r]
                if found: boxes[i] = [(c[1][0], c[1][1], max(c[2][2], c[2][3])) for c in found]
                continue
            if kind == "nipple_blue":
                px, py, pw, ph = boxes[i]; pc = (px + pw / 2, py + ph / 2)
                near = [c for c in blue_stickers(fr) if np.hypot(c[1][0] - pc[0], c[1][1] - pc[1]) < 110]
                if near:
                    _, (cx_, cy_), st_ = min(near, key=lambda c: np.hypot(c[1][0] - pc[0], c[1][1] - pc[1]))
                    d_ = max(st_[2], st_[3], 40); boxes[i] = [int(cx_ - d_ / 2), int(cy_ - d_ / 2), int(d_), int(d_)]
                continue
            if kind == "face":
                good, bb = trackers[i].update(fr)
                if good: boxes[i] = [int(v) for v in bb]
                px, py, pw, ph = boxes[i]; g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
                x0_, y0_ = max(0, px - pw), max(0, py - ph)
                roi = g[y0_:py + 2 * ph, x0_:px + 2 * pw]
                fs = list(haar.detectMultiScale(roi, 1.1, 5, minSize=(50, 50))) + list(prof.detectMultiScale(roi, 1.1, 5, minSize=(50, 50))) \
                    + [(roi.shape[1] - x - ww, y, ww, hh) for x, y, ww, hh in prof.detectMultiScale(cv2.flip(roi, 1), 1.1, 5, minSize=(50, 50))]
                if fs:  # re-anchor on a detected face near the tracked box
                    x, y, ww, hh = max(fs, key=lambda r: r[2] * r[3]); x += x0_; y += y0_
                    boxes[i] = [int(0.5 * px + 0.5 * x), int(0.5 * py + 0.5 * y), max(pw, int(ww * 1.2)), max(ph, int(hh * 1.35))]
                continue
            if kind == "face_auto":
                fs = haar.detectMultiScale(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY), 1.1, 6, minSize=(60, 60))
                if len(fs):
                    x, y, ww, hh = max(fs, key=lambda r: r[2] * r[3]); px, py, pw, ph = boxes[i]
                    boxes[i] = [int(0.6 * px + 0.4 * x), int(0.6 * py + 0.4 * y), int(0.6 * pw + 0.4 * ww), int(0.6 * ph + 0.4 * hh)]
            else:
                good, bb = trackers[i].update(fr)
                if good: boxes[i] = [int(v) for v in bb]
                else: lost[i] += 1
        for i, (kind, *_s) in enumerate(objects):
            if kind == "blue_all":
                for cx, cy, d_ in boxes[i]: put_sticker(fr, cx, cy, max(d_, 30) * 1.45, cache, sticker)
                continue
            if boxes[i] is None: continue
            x, y, ww, hh = boxes[i]; cx, cy = x + ww / 2, y + hh / 2
            if kind == "head_keys_vis":
                blur_head(fr, cx, cy, ww / 2, hh / 2)
            elif kind in ("face_keys", "face_keys_vis"):
                blur_ellipse(fr, cx, cy, ww / 2, hh / 2, pixel=True)
            elif kind == "face_static":
                blur_ellipse(fr, cx, cy, ww / 2, hh / 2, pixel=True)
            elif kind in ("face", "face_auto"):
                blur_ellipse(fr, cx, cy - hh * 0.05, ww * 0.95, hh * 0.95, pixel=True)
            elif kind == "groin":
                blur_ellipse(fr, cx, cy, ww * 0.62, hh * 0.62, k=0.05)
            elif kind in ("nipple", "nipple_blue", "nipple_keys"):
                put_sticker(fr, cx, cy, max(ww, hh) * 1.25, cache, sticker)
        wr.stdin.write(fr.tobytes()); n += 1
        ok, fr = read()
    wr.stdin.close(); wr.wait(); rd.stdout.close(); rd.wait()
    return lost
