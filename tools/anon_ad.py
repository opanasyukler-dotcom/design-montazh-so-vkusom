"""Stories «Адамович» (Drive folder 1qPZkKSzJBiQBFqKjoVeM0fsq4kAwHqI9): anonymisation, face to the neck only (the shoulders stay open)
and the small tattoo under her collarbone.
- head: the bright silhouette (black backdrop) in the top rows gives the head/hair width and centre in every frame; an ellipse from
  the top edge down to the base of the neck (R, frame px of 1080x1920, set per clip/photo from frame sheets), 45 px wider than
  the head, smoothed in time;
- tattoo: dark low-saturation strokes on skin above y 420 (ink.py logic: darker than the local skin median, inside the eroded skin
  silhouette), the component nearest the last one, its box + 45 px blurred as a soft ellipse; when it is not found the last box
  is held 1.5 s (the turns), a fixed box per photo.
Her nipples carry the clinic's stickers; the briefs are opaque.

usage: python3 anon_ad.py NORM_DIR PNG_DIR OUT_DIR [video numbers only]
"""
import os, sys, subprocess
import numpy as np, cv2
from PIL import Image, ImageFilter

W, H, FPS = 1080, 1920, 30
VIDEO = {"4306": 160, "4845": 70, "4846": 120}
PHOTO = {"4294": 330, "4833": 340, "4298": 280, "4836": 330, "4829": 350}
# hand keys where the detector loses the tattoo on the fast turns (motion blur, at the frame edge): [t, x0, y0, x1, y1], interpolated
# inside each run of keys
KEYS = {"4846": [[[5.05, 60, 160, 300, 330], [5.2, 40, 160, 230, 330], [5.4, 0, 160, 150, 330], [5.7, 0, 160, 90, 330]],
                 [[11.1, 330, 170, 520, 340], [11.2, 310, 170, 500, 340], [11.4, 260, 160, 450, 330], [11.6, 240, 160, 430, 330]]]}
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)


def blur(fr):
    im = Image.fromarray(fr).resize((W // 4, H // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(16))
    return np.asarray(im.resize((W, H), Image.BICUBIC)).astype(np.float32)


def head_x(fr):
    g = fr[:14].mean(2).mean(0); xs = np.nonzero(np.convolve(g > 60, np.ones(9) / 9, "same") > 0.5)[0]
    return (xs.min(), xs.max()) if len(xs) > 20 else None


def ell(cx, cy, ax, ay, soft=0.25):
    d = np.sqrt(((XX - cx) / ax) ** 2 + ((YY - cy) / ay) ** 2); return np.clip((1 + soft - d) / soft, 0, 1)


def ink(fr):
    g = cv2.cvtColor(fr, cv2.COLOR_RGB2GRAY)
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

    def __call__(self, fr, still=False, keys=None):
        m = np.zeros((H, W), np.float32)
        if keys is not None:
            x0, y0, x1, y1 = keys; m = np.maximum(m, ell((x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2 + 30, (y1 - y0) / 2 + 30))
        hx = head_x(fr)
        if hx is not None:
            c = np.array([(hx[0] + hx[1]) / 2, (hx[1] - hx[0]) / 2 + 45])
            self.h = c if self.h is None or still else self.h * 0.6 + c * 0.4
        if self.h is not None and hx is not None:
            m = np.maximum(m, ell(self.h[0], 0, self.h[1], self.R))
        boxes = ink(fr)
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


def video(src, out, R, runs=()):
    a = Anon(R); i = 0
    r = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    w = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", src, "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-crf", "14", "-preset", "fast", "-pix_fmt", "yuv420p",
                          "-c:a", "aac", "-shortest", out], stdin=subprocess.PIPE)
    while True:
        buf = r.stdout.read(W * H * 3)
        if len(buf) < W * H * 3: break
        w.stdin.write(a(np.frombuffer(buf, np.uint8).reshape(H, W, 3), keys=key_at(runs, i / FPS)).tobytes()); i += 1
    w.stdin.close(); w.wait(); print("done", out)


if __name__ == "__main__":
    nd, pd, od = sys.argv[1:4]; os.makedirs(od, exist_ok=True)
    only = set(sys.argv[4:])
    for n, R in PHOTO.items():
        if only: continue
        im = np.asarray(Image.open(os.path.join(pd, f"IMG_{n}.png")).convert("RGB").resize((W, H), Image.LANCZOS))
        Image.fromarray(Anon(R)(im, still=True)).save(os.path.join(od, f"IMG_{n}.png")); print("done", n)
    for n, R in VIDEO.items():
        if only and n not in only: continue
        out = os.path.join(od, f"IMG_{n}.MP4")
        if os.path.realpath(out) == os.path.realpath(os.path.join(nd, f"IMG_{n}.MP4")): sys.exit("out is the source")
        video(os.path.join(nd, f"IMG_{n}.MP4"), out, R, KEYS.get(n, ()))
