"""Anonymise the clips of the 'two births' patient (stories_two_births.py).

Interview IMG_1616: the whole head blurred in every frame (Haar-tracked keys, as anon_natural.py).
ДО clips IMG_6358 / IMG_6359: the shoulder and back tattoos smoothed out (CSRT-tracked spots, heavy skin-coloured blur).
Operating room IMG_6382 (first 4.2 s only): bare marked nipples covered with the brand sticker (CSRT-tracked).
Keys: anon_births_keys.json — <name>: head keys (t, x, y, w, h); <name>_spots: [[r, [(t, x, y), ...]], ...]; <name>_nipples: [[d, [(t, x, y), ...]], ...].

usage: python3 anon_births.py UP_DIR OUT_DIR [f1616 f6358 f6359]   (UP_DIR: upright 1080x1920 clips fNNNN.mp4)
"""
import os, sys, json, subprocess
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cv2  # noqa: E402
from anon_natural import blur_head, interp  # noqa: E402
from anonymize_clip import put_sticker  # noqa: E402

STICKER = os.path.join(HERE, "..", "assets", "brand_sticker.png")

KEYS = json.load(open(os.path.join(HERE, "anon_births_keys.json")))
FPS = 30


def blur_spot(fr, cx, cy, r):
    """a tattoo: smeared into the surrounding skin (heavy gaussian, feathered circle), no mosaic"""
    h, w = fr.shape[:2]; m = int(r * 0.8)
    x0, y0, x1, y1 = max(0, int(cx - r - m)), max(0, int(cy - r - m)), min(w, int(cx + r + m)), min(h, int(cy + r + m))
    if x1 - x0 < 4 or y1 - y0 < 4: return
    roi = fr[y0:y1, x0:x1]; b = cv2.GaussianBlur(roi, (0, 0), max(6, r * 0.3))
    b = cv2.GaussianBlur(b, (0, 0), max(4, r * 0.15))
    mk = np.zeros(roi.shape[:2], np.float32); cv2.circle(mk, (int(cx - x0), int(cy - y0)), int(r), 1.0, -1)
    mk = np.clip(cv2.GaussianBlur(mk, (0, 0), max(6, r * 0.25)) * 1.6, 0, 1)[..., None]
    fr[y0:y1, x0:x1] = (roi * (1 - mk) + b * mk).astype(np.uint8)


def run(src, out, head=(), spots=(), nips=()):
    w, h = 1080, 1920
    rd = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-vf", f"fps={FPS}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                          stdout=subprocess.PIPE)
    wr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", f"{FPS}",
                           "-i", "-", "-i", src, "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-crf", "14", "-preset", "fast",
                           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", out], stdin=subprocess.PIPE)
    n = 0; cache = {}
    while True:
        buf = rd.stdout.read(w * h * 3)
        if len(buf) < w * h * 3: break
        fr = np.frombuffer(buf, np.uint8).reshape(h, w, 3).copy(); t = n / FPS
        if len(head) and head[0][0] - 0.1 <= t <= head[-1][0] + 0.1:
            x, y, bw, bh = interp(head, t); blur_head(fr, x, y, bw / 2, bh / 2)
        for r, tr in spots:
            if tr[0][0] - 0.03 <= t <= tr[-1][0] + 0.03:
                x, y = interp(tr, t); blur_spot(fr, x, y, r)
        for dd, tr in nips:
            if tr[0][0] - 0.03 <= t <= tr[-1][0] + 0.03:
                x, y = interp(tr, t); put_sticker(fr, x, y, dd, cache, STICKER)
        wr.stdin.write(fr.tobytes()); n += 1
    wr.stdin.close(); wr.wait(); rd.wait()
    print("done", out, n, flush=True)


if __name__ == "__main__":
    up, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True)
    for name in sys.argv[3:] or ["f1616", "f6358", "f6359"]:
        run(os.path.join(up, name + ".mp4"), os.path.join(out, name + "_anon.mp4"), KEYS.get(name, ()), KEYS.get(name + "_spots", ()),
            KEYS.get(name + "_nipples", ()))
