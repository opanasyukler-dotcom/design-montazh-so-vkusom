"""Everyday-life stories (Drive folder 1oj1QOXlEUKuyCB-56NoIz1UAohhqtJXj): the patient's whole head blurred, crown to neck
(the back of the head too), in every clip the stories use.
IMG_9029 (front): her chin and neck at the top edge -> a top band; IMG_9030: a soft ellipse over the head, keyed by hand for the
spans the stories use (bending forward, the profile); the interviews (IMG_9178/9179/9435/9436): an ellipse from the crown to the
neck around her face, tracked (Haar frontal + profile faces, gaps interpolated, median-smoothed; anon_ev_keys.json: [t, cx, cy, face w]
per span, every 3rd frame). Her nipples carry the clinic's stickers, the briefs
and stockings are opaque.

usage: python3 anon_ev.py NORM_DIR OUT_DIR   (NORM_DIR: IMG_9029/9030.MP4 scaled to 1080x1920 at 30 fps)
"""
import os, sys, json, subprocess
import numpy as np
from PIL import Image, ImageFilter

W, H, FPS = 1080, 1920, 30
BAND = {"9029": (300, 360)}                                     # solid to y0, fading out by y1
BOX = {"9030": [(8.9, 11.7, (730, 0, 1200, 800)),           # bent forward: the head at the right edge
                (23.7, 26.3, (300, 0, 1080, 660))]}             # the profile turning: the head at the top


def ellipse_mask(x0, y0, x1, y1, feather=40):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
    d = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)
    return np.clip((1 + feather / max(rx, ry) - d) / (feather / max(rx, ry)), 0, 1)[..., None]


KEYS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "anon_ev_keys.json")))
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)


def head(cx, cy, fw):
    """crown to neck around a face box centre (cx, cy) of width fw, soft edge"""
    ex, ey, rx, ry = cx, cy - 0.05 * fw, 1.0 * fw, 1.25 * fw
    d = np.sqrt(((XX - ex) / rx) ** 2 + ((YY - ey) / ry) ** 2)
    return np.clip((1.12 - d) / 0.12, 0, 1)[..., None]


def tracked(name, t):
    for tr in KEYS.get(name, []):
        if tr[0][0] - 0.05 <= t <= tr[-1][0] + 0.05:
            k = np.array(tr); return head(*(np.interp(t, k[:, 0], k[:, j]) for j in (1, 2, 3)))
    return None


def run(src, out, name):
    masks = []
    if name in BAND:
        y0, y1 = BAND[name]; masks.append((0, 1e9, np.clip((y1 - np.arange(H)) / (y1 - y0), 0, 1)[:, None, None].astype(np.float32)
                                           * np.ones((1, W, 1), np.float32)))
    for a, b, box in BOX.get(name, []): masks.append((a, b, ellipse_mask(*box)))
    r = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    w = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", src, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "14", "-preset", "fast", "-pix_fmt", "yuv420p",
                          "-c:a", "copy", "-shortest", out], stdin=subprocess.PIPE)
    i = 0
    while True:
        buf = r.stdout.read(W * H * 3)
        if len(buf) < W * H * 3: break
        t = i / FPS; fr = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
        act = [m for a, b, m in masks if a <= t < b]
        hm = tracked(name, t)
        if hm is not None: act.append(hm)
        if act:
            m = np.max(np.stack(act), 0)
            bl = np.asarray(Image.fromarray(fr).filter(ImageFilter.GaussianBlur(36))).astype(np.float32)
            fr = (bl * m + fr * (1 - m)).astype(np.uint8)
        w.stdin.write(fr.tobytes()); i += 1
    w.stdin.close(); w.wait(); r.wait(); print("done", out, i, flush=True)


if __name__ == "__main__":
    src, dst = sys.argv[1:3]; os.makedirs(dst, exist_ok=True)
    for n in sys.argv[3:] or ["9029", "9030", "9178", "9179", "9435", "9436"]:
        run(os.path.join(src, f"IMG_{n}.MP4"), os.path.join(dst, f"IMG_{n}.MP4"), n)
