"""Stories «Адамович» (Drive folder 1qPZkKSzJBiQBFqKjoVeM0fsq4kAwHqI9): anonymisation, face to the neck only (the shoulders stay open)
and the small tattoo under her collarbone.
- head: the bright silhouette (black backdrop) in the top rows gives the head/hair width and centre in every frame; an ellipse from
  the top edge down to the base of the neck (R, frame px of 1080x1920, set per clip/photo from frame sheets), 45 px wider than
  the head, smoothed in time;
- tattoo: dark low-saturation strokes on skin above y 420 (ink.py logic: darker than the local skin median, inside the eroded skin
  silhouette), found offline in every frame of a clip; the component nearest the track, jumps rejected, gaps up to 3 s
  interpolated and each run held 1 s before and after (no lag, the place stays blurred through the turns and side-on); the box
  + 60 px blurred as a soft ellipse; hand keys where it is lost on the fast turns; on the photos measured boxes as well.
Her nipples carry the clinic's stickers; the briefs are opaque.

usage: python3 anon_ad.py NORM_DIR PNG_DIR OUT_DIR [video numbers only]
"""
import os, sys, subprocess
import numpy as np, cv2
from PIL import Image, ImageFilter

W, H, FPS = 1080, 1920, 30
VIDEO = {"4306": 160, "4845": 70, "4846": 120}
PHOTO = {"4294": 175, "4833": 165, "4298": 165, "4836": 165, "4829": 190}          # the chin + 30 px: the slider shows the neck down
TAT_PHOTO = {"4294": (455, 275, 545, 335), "4833": (490, 195, 585, 255), "4836": (585, 245, 635, 285)}   # measured on 1080x1920
# hand keys where the detector loses the tattoo on the fast turns (motion blur, at the frame edge): [t, x0, y0, x1, y1], interpolated
# inside each run of keys
KEYS = {"4846": [[[5.05, 60, 160, 300, 330], [5.2, 40, 160, 230, 330], [5.4, 0, 160, 150, 330], [5.7, 0, 160, 90, 330]],
                 # the turn to the right profile and back (the tracker loses the ink there), the tattoo centre every 0.2–0.4 s
                 [[6.6, 222, 202, 382, 302], [7.0, 300, 189, 460, 289], [7.4, 491, 189, 651, 289], [7.8, 637, 189, 797, 289], [8.0, 720, 189, 880, 289], [8.2, 791, 214, 951, 314], [8.4, 912, 202, 1072, 302], [8.6, 982, 214, 1142, 314], [8.8, 995, 210, 1155, 310], [9.0, 934, 214, 1094, 314], [9.15, 839, 202, 999, 302], [9.3, 773, 189, 933, 289], [9.5, 652, 189, 812, 289], [9.7, 560, 195, 720, 295]],
                 [[11.1, 345, 205, 505, 305], [11.2, 325, 205, 485, 305], [11.4, 275, 195, 435, 295], [11.5, 240, 189, 400, 289], [11.6, 230, 189, 390, 289], [11.8, 270, 202, 430, 302], [11.97, 247, 214, 407, 314]]]}
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)


def blur(fr):
    im = Image.fromarray(fr).resize((W // 4, H // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(16))
    return np.asarray(im.resize((W, H), Image.BICUBIC)).astype(np.float32)


def head_x(fr):
    g = fr[:14].mean(2).mean(0); xs = np.nonzero(np.convolve(g > 60, np.ones(9) / 9, "same") > 0.5)[0]
    return (xs.min(), xs.max()) if len(xs) > 20 else None


def ell(cx, cy, ax, ay, soft=0.25):
    out = np.zeros((H, W), np.float32); k = 1 + soft
    x0, x1 = int(max(0, cx - ax * k)), int(min(W, cx + ax * k + 1)); y0, y1 = int(max(0, cy - ay * k)), int(min(H, cy + ay * k + 1))
    if x1 <= x0 or y1 <= y0: return out
    d = np.sqrt(((XX[y0:y1, x0:x1] - cx) / ax) ** 2 + ((YY[y0:y1, x0:x1] - cy) / ay) ** 2)
    out[y0:y1, x0:x1] = np.clip((k - d) / soft, 0, 1); return out


def ink(fr):
    fr = fr[:480]; g = cv2.cvtColor(fr, cv2.COLOR_RGB2GRAY)
    skin = cv2.morphologyEx((g > 110).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
    core = cv2.erode(skin, np.ones((41, 41), np.uint8))
    loc = cv2.medianBlur(g, 41).astype(np.float32)
    sat = fr.max(2).astype(np.int16) - fr.min(2).astype(np.int16)
    m = (g < loc * 0.78) & (core > 0) & (sat < 70) & (loc > 120); m[420:] = False
    m = cv2.dilate(m.astype(np.uint8), np.ones((15, 15), np.uint8))
    n, _, st, _ = cv2.connectedComponentsWithStats(m)
    return [st[i, :4].astype(float) for i in range(1, n) if st[i, 4] > 900]


class Anon:
    def __init__(self, R): self.R, self.h, self.t, self.hold = R, None, None, 0

    def __call__(self, fr, still=False, keys=None, track=False, photo=None):
        m = np.zeros((H, W), np.float32)
        if keys is not None:
            x0, y0, x1, y1 = keys; m = np.maximum(m, ell((x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2 + 60, (y1 - y0) / 2 + 55))
        if photo is not None:
            x0, y0, x1, y1 = photo; m = np.maximum(m, ell((x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2 + 40, (y1 - y0) / 2 + 40))
        hx = head_x(fr)
        if hx is not None:
            c = np.array([(hx[0] + hx[1]) / 2, (hx[1] - hx[0]) / 2 + 45])
            self.h = c if self.h is None or still else self.h * 0.6 + c * 0.4
        if self.h is not None and hx is not None:
            m = np.maximum(m, ell(self.h[0], 0, self.h[1], self.R))
        boxes = [] if track else ink(fr)
        if boxes:
            if self.t is not None:
                pc = self.t[:2] + self.t[2:] / 2; boxes.sort(key=lambda b: np.hypot(*(b[:2] + b[2:] / 2 - pc)))
            b = boxes[0]; self.t = b if self.t is None or still else self.t * 0.5 + b * 0.5; self.hold = int(1.5 * FPS)
            for o in boxes[1:]: m = np.maximum(m, ell(o[0] + o[2] / 2, o[1] + o[3] / 2, o[2] / 2 + 40, o[3] / 2 + 40))
        elif self.hold > 0: self.hold -= 1
        else: self.t = None
        if self.t is not None:
            x, y, w, h = self.t; m = np.maximum(m, ell(x + w / 2, y + h / 2, w / 2 + 45, h / 2 + 45))
        m = m[..., None]
        return (fr.astype(np.float32) * (1 - m) + blur(fr) * m).clip(0, 255).astype(np.uint8)


def key_at(runs, t):
    for run in runs:
        k = np.array(run, float)
        if k[0, 0] <= t <= k[-1, 0]: return [np.interp(t, k[:, 0], k[:, j]) for j in range(1, 5)]


def track(src):
    """the tattoo box in every frame: detected offline, the component nearest the track, jumps rejected, gaps up to 3 s
    interpolated, held 1 s before and after a run (the turns: the place stays blurred before the ink shows)"""
    r = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    cands = []
    while True:
        buf = r.stdout.read(W * H * 3)
        if len(buf) < W * H * 3: break
        cands.append(ink(np.frombuffer(buf, np.uint8).reshape(H, W, 3)))
    n = len(cands); box = [None] * n; last, lt = None, -99
    for i, cs in enumerate(cands):
        cs = [c for c in cs if c[2] * c[3] > 1500 or len(cs) == 1]
        if not cs: continue
        if last is None or i - lt > 30: c = max(cs, key=lambda b: b[2] * b[3])
        else:
            pc = last[:2] + last[2:] / 2; c = min(cs, key=lambda b: np.hypot(*(b[:2] + b[2:] / 2 - pc)))
            if np.hypot(*(c[:2] + c[2:] / 2 - pc)) > 60 + 12 * (i - lt): continue
        box[i] = c; last, lt = c, i
    idx = [i for i in range(n) if box[i] is not None]; out = [None] * n
    for k, i in enumerate(idx):
        out[i] = box[i]
        if k + 1 < len(idx) and idx[k + 1] - i <= 90:
            j = idx[k + 1]
            for t in range(i + 1, j): f = (t - i) / (j - i); out[t] = box[i] * (1 - f) + box[j] * f
    for k, i in enumerate(idx):                                         # hold 1 s around each run
        if k == 0 or i - idx[k - 1] > 90:
            for t in range(max(0, i - 30), i): out[t] = out[t] if out[t] is not None else box[i]
        if k == len(idx) - 1 or idx[k + 1] - i > 90:
            for t in range(i + 1, min(n, i + 31)): out[t] = out[t] if out[t] is not None else box[i]
    print(src, n, "frames, tattoo detected in", len(idx), "covered", sum(o is not None for o in out))
    return out


def video(src, out, R, runs=()):
    tr = track(src); a = Anon(R); i = 0
    r = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    w = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", src, "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-crf", "14", "-preset", "fast", "-pix_fmt", "yuv420p",
                          "-c:a", "aac", "-shortest", out], stdin=subprocess.PIPE)
    while True:
        buf = r.stdout.read(W * H * 3)
        if len(buf) < W * H * 3: break
        t = tr[i] if i < len(tr) else None
        k = key_at(runs, i / FPS) or (None if t is None else [t[0], t[1], t[0] + t[2], t[1] + t[3]])
        w.stdin.write(a(np.frombuffer(buf, np.uint8).reshape(H, W, 3), keys=k, track=True).tobytes()); i += 1
    w.stdin.close(); w.wait(); print("done", out)


if __name__ == "__main__":
    nd, pd, od = sys.argv[1:4]; os.makedirs(od, exist_ok=True)
    only = set(sys.argv[4:])
    for n, R in PHOTO.items():
        if only: continue
        im = np.asarray(Image.open(os.path.join(pd, f"IMG_{n}.png")).convert("RGB").resize((W, H), Image.LANCZOS))
        Image.fromarray(Anon(R)(im, still=True, track=True, photo=TAT_PHOTO.get(n))).save(os.path.join(od, f"IMG_{n}.png")); print("done", n)
    for n, R in VIDEO.items():
        if only and n not in only: continue
        out = os.path.join(od, f"IMG_{n}.MP4")
        if os.path.realpath(out) == os.path.realpath(os.path.join(nd, f"IMG_{n}.MP4")): sys.exit("out is the source")
        video(os.path.join(nd, f"IMG_{n}.MP4"), out, R, KEYS.get(n, ()))
