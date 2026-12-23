"""Lipofilling stories (Drive folder 1kIS2PYmQQeWKvNNhPItWMxQkF8cTe0GE): the patient's face blurred.
In every clip her face only ever enters at the top edge (lips, chin, the profile of the turntable), the surgeon is lower
and to the left (never in the band) - so a top band is blurred, solid down to y0 and fading out by y1, over the spans
where her head is in frame. Her nipples carry the clinic's stickers; the disposable briefs are opaque.

usage: python3 anon_lf.py NORM_DIR OUT_DIR   (NORM_DIR: IMG_0611/0612/4593.MP4 scaled to 1080x1920 at 30 fps)
"""
import os, sys, subprocess
import numpy as np
from PIL import Image, ImageFilter

W, H, FPS = 1080, 1920, 30
BAND = {"0611": (250, 330, [(0, 99)]),                          # she stands close: lips/chin at the top all the way
        "0612": (250, 330, [(0, 77), (109.5, 999)]),             # not over the back view (her head is out of the frame there)
        "4593": (310, 380, [(0, 99)])}                           # the turntable: the profile reaches lower


def run(src, out, name):
    y0, y1, spans = BAND[name]
    m = np.clip((y1 - np.arange(H)) / (y1 - y0), 0, 1)[:H, None, None].astype(np.float32)[:y1]
    r = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    w = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", src, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "14", "-preset", "fast", "-pix_fmt", "yuv420p",
                          "-c:a", "copy", "-shortest", out], stdin=subprocess.PIPE)
    i = 0
    while True:
        buf = r.stdout.read(W * H * 3)
        if len(buf) < W * H * 3: break
        t = i / FPS; fr = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
        if any(a <= t < b for a, b in spans):
            band = fr[:y1]
            b = np.asarray(Image.fromarray(band).filter(ImageFilter.GaussianBlur(34))).astype(np.float32)
            fr = fr.copy(); fr[:y1] = (b * m + band * (1 - m)).astype(np.uint8)
        w.stdin.write(fr.tobytes()); i += 1
    w.stdin.close(); w.wait(); r.wait(); print("done", out, i, flush=True)


if __name__ == "__main__":
    src, dst = sys.argv[1:3]; os.makedirs(dst, exist_ok=True)
    for n in sys.argv[3:] or BAND:
        run(os.path.join(src, f"IMG_{n}.MP4"), os.path.join(dst, f"IMG_{n}.MP4"), n)
