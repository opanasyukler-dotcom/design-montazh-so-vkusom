"""Anonymise the full clips of the 'natural breast' patient (stories_natural_breast.py), v2.

The patient's face is hidden in every frame with a wide, strong head blur: coarse mosaic + heavy blur (also over the clinic's own blur in IMG_2027):
head keys (t, x, y, w, h) in px of the upright clip, interpolated per frame. They come from
anon_natural_keys.json: hand-marked for IMG_7980 / IMG_1991 and the entry of IMG_2022, Haar-tracked (IMG_2027 as a whole, 50 s) (median-
smoothed, w/h scaled from the face box) for IMG_2022 / IMG_2027.
IMG_7980 nipples get a small brand sticker: tracks of (t, x, y), each shown only inside its own time range.
Output: 30 fps, the clip's own audio.

usage: python3 anon_natural.py UP_DIR OUT_DIR [f7980 f2022 f2027 f1991]   (UP_DIR: upright full clips fNNNN.mp4)
"""
import os, sys, json, subprocess
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cv2  # noqa: E402
from anonymize_clip import put_sticker  # noqa: E402

STICKER = os.path.join(HERE, "..", "assets", "brand_sticker.png")
KEYS = json.load(open(os.path.join(HERE, "anon_natural_keys.json")))
NIP_D = 50          # default sticker diameter at 720 px width (per track: <name>_nipple_d)
FPS = 30


GROW = 1.15        # every head oval a bit wider than the keys


def blur_head(fr, cx, cy, rx, ry):
    """the whole head: coarse mosaic (~7 blocks across the face) + heavy blur, wide soft edge; worked on the region only"""
    rx, ry = rx * GROW, ry * GROW
    h, w = fr.shape[:2]; m = int(0.6 * max(rx, ry))
    x0, y0 = max(0, int(cx - rx - m)), max(0, int(cy - ry - m)); x1, y1 = min(w, int(cx + rx + m)), min(h, int(cy + ry + m))
    if x1 - x0 < 4 or y1 - y0 < 4: return
    roi = fr[y0:y1, x0:x1]; rh, rw = roi.shape[:2]; blk = max(8, int(rx / 3.5))
    small = cv2.resize(roi, (max(1, rw // blk), max(1, rh // blk)), interpolation=cv2.INTER_AREA)
    b = cv2.GaussianBlur(cv2.resize(small, (rw, rh), interpolation=cv2.INTER_LINEAR), (0, 0), max(6, rx * 0.22))
    mk = np.zeros((rh, rw), np.float32)
    cv2.ellipse(mk, (int(cx - x0), int(cy - y0)), (int(rx), int(ry)), 0, 0, 360, 1.0, -1)
    mk = np.clip(cv2.GaussianBlur(mk, (0, 0), max(8, rx * 0.2)) * 1.8, 0, 1)[..., None]
    fr[y0:y1, x0:x1] = (roi * (1 - mk) + b * mk).astype(np.uint8)


def interp(keys, t):
    k = np.array(keys, float)
    return [np.interp(t, k[:, 0], k[:, j]) for j in range(1, k.shape[1])]


def run(src, out, head, nips=(), ds=()):
    w, h = map(int, subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                                    "-of", "csv=p=0", src], capture_output=True, text=True).stdout.split()[0].split(","))
    rd = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-vf", f"fps={FPS}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                          stdout=subprocess.PIPE)
    wr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", f"{FPS}",
                           "-i", "-", "-i", src, "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-crf", "14", "-preset", "fast",
                           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", out], stdin=subprocess.PIPE)
    cache = {}; n = 0
    while True:
        buf = rd.stdout.read(w * h * 3)
        if len(buf) < w * h * 3: break
        fr = np.frombuffer(buf, np.uint8).reshape(h, w, 3).copy(); t = n / FPS
        if head[0][0] - 0.1 <= t <= head[-1][0] + 0.1:
            x, y, bw, bh = interp(head, t)
            blur_head(fr, x, y, bw / 2, bh / 2)
        for k, tr in enumerate(nips):
            if tr[0][0] - 0.03 <= t <= tr[-1][0] + 0.03:
                x, y = interp(tr, t); put_sticker(fr, x, y, (ds[k] if k < len(ds) else NIP_D) * w / 720, cache, STICKER)
        wr.stdin.write(fr.tobytes()); n += 1
    wr.stdin.close(); wr.wait(); rd.wait()


if __name__ == "__main__":
    up, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True)
    only = set(sys.argv[3:]) or {"f7980", "f2022", "f2027", "f1991"}
    for name in sorted(only):
        run(os.path.join(up, name + ".mp4"), os.path.join(out, name + "_anon.mp4"), KEYS[name], KEYS.get(name + "_nipples", ()), KEYS.get(name + "_nipple_d", ()))
        print("done", name, flush=True)
