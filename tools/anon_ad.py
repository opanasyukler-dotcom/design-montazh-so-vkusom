"""Stories «Адамович» (Drive folder 1qPZkKSzJBiQBFqKjoVeM0fsq4kAwHqI9): anonymisation. Her chin, lips and hair at the top edge and
the small tattoo under her collarbone are blurred together by one full-width band from the top down to y (frame px, 1080x1920,
soft edge 80 px), set per clip and per photo from frame sheets (the tattoo sits at y 190–300 when she stands at full height).
Her nipples carry the clinic's stickers; the briefs are opaque.

usage: python3 anon_ad.py NORM_DIR PNG_DIR OUT_DIR
(NORM_DIR: IMG_*.MP4 scaled to 1080x1920 at 30 fps; PNG_DIR: the HEIC photos as PNG, any size of 9:16)
"""
import os, sys, subprocess
import numpy as np
from PIL import Image, ImageFilter

W, H, FPS = 1080, 1920, 30
VIDEO = {"4306": 360, "4307": 210, "4845": 340, "4846": 350}
PHOTO = {"4291": 340, "4294": 380, "4298": 300, "4829": 380, "4833": 420, "4836": 360}
M = {}


def mask(y):
    if y not in M: M[y] = np.clip((y + 40 - np.arange(H)) / 80, 0, 1)[:, None, None].astype(np.float32)
    return M[y]


def blur(fr):
    im = Image.fromarray(fr).resize((W // 4, H // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(16))
    return np.asarray(im.resize((W, H), Image.BICUBIC)).astype(np.float32)


def band(fr, y):
    m = mask(y); return (fr.astype(np.float32) * (1 - m) + blur(fr) * m).clip(0, 255).astype(np.uint8)


def video(src, out, y):
    r = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    w = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", src, "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-crf", "14", "-preset", "fast", "-pix_fmt", "yuv420p",
                          "-c:a", "aac", "-shortest", out], stdin=subprocess.PIPE)
    while True:
        buf = r.stdout.read(W * H * 3)
        if len(buf) < W * H * 3: break
        w.stdin.write(band(np.frombuffer(buf, np.uint8).reshape(H, W, 3), y).tobytes())
    w.stdin.close(); w.wait(); print("done", out)


if __name__ == "__main__":
    nd, pd, od = sys.argv[1:4]; os.makedirs(od, exist_ok=True)
    for n, y in PHOTO.items():
        im = np.asarray(Image.open(os.path.join(pd, f"IMG_{n}.png")).convert("RGB").resize((W, H), Image.LANCZOS))
        Image.fromarray(band(im, y)).save(os.path.join(od, f"IMG_{n}.png")); print("done", n)
    for n, y in VIDEO.items():
        video(os.path.join(nd, f"IMG_{n}.MP4"), os.path.join(od, f"IMG_{n}.MP4"), y)
