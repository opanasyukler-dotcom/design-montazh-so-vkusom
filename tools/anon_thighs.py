"""Anonymise IMG_2668 (first dressing after thigh/buttock correction) for stories_thighs.py.

Whole head from the crown to the neck blurred (hand keys every 0.25–0.5 s), the bare nipple with areola under the brand sticker,
the bare pubic area blurred. Nipple and pubic keys every 0.125 s (straight lines in between), so the sticker neither lags nor floats.
Keys: anon_thighs_keys.json (t, x, y[, w, h]) in 1080x1920 frame coordinates.

usage: python3 anon_thighs.py IN.mp4 OUT.mp4   (IN: upright 1080x1920 30 fps)
"""
import os, sys, json, subprocess
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cv2  # noqa: E402
from anon_natural import blur_head, interp  # noqa: E402
from anonymize_clip import put_sticker  # noqa: E402
from anon_births import blur_spot  # noqa: E402

STICKER = os.path.join(HERE, "..", "assets", "brand_sticker.png")
KEYS = json.load(open(os.path.join(HERE, "anon_thighs_keys.json")))
FPS, W, H = 30, 1080, 1920
NIP_D, GROIN_R = 128, 125


def read(src):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-vf", f"fps={FPS}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                       capture_output=True).stdout
    return np.frombuffer(r, np.uint8).reshape(-1, H, W, 3)


def follow(frames, keys, box=90):
    """per-frame (x, y) between the first and last key: CSRT from each key, the miss at the next key spread linearly"""
    out = {}
    for (t0, x0, y0), (t1, x1, y1) in zip(keys, keys[1:]):
        f0, f1 = int(round(t0 * FPS)), min(int(round(t1 * FPS)), len(frames) - 1)
        tr, ok = None, False
        bx = (int(x0 - box / 2), int(y0 - box / 2), box, box)
        if 0 <= bx[0] and 0 <= bx[1] and bx[0] + box < W and bx[1] + box < H:
            tr = cv2.TrackerCSRT_create(); tr.init(frames[f0], bx); ok = True
        path = [(x0, y0)]
        for f in range(f0 + 1, f1 + 1):
            if ok:
                ok, b = tr.update(frames[f])
                if ok: path.append((b[0] + b[2] / 2, b[1] + b[3] / 2)); continue
            path = None; break
        n = f1 - f0
        for i in range(n + 1):
            k = i / max(1, n)
            if path is None: out[f0 + i] = (x0 + (x1 - x0) * k, y0 + (y1 - y0) * k)
            else:
                ex, ey = x1 - path[-1][0], y1 - path[-1][1]
                px, py = path[i]
                # a tracker that ran off (miss > 60 px) is not trusted: straight line instead
                out[f0 + i] = (px + ex * k, py + ey * k) if abs(ex) + abs(ey) < 60 else (x0 + (x1 - x0) * k, y0 + (y1 - y0) * k)
    return out


def lerp(keys):
    """per-frame (x, y) on straight lines between hand keys (they are 0.125 s apart where the camera pans)"""
    k = np.array(keys, float)
    return {f: (float(np.interp(f / FPS, k[:, 0], k[:, 1])), float(np.interp(f / FPS, k[:, 0], k[:, 2])))
            for f in range(int(np.ceil(k[0, 0] * FPS)), int(k[-1, 0] * FPS) + 1)}


def main(src, dst):
    frames = read(src)
    nip, groin = lerp(KEYS["f2668_nipple"]), lerp(KEYS["f2668_groin"])
    hk = KEYS["f2668_head"]; cache = {}
    wr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", f"{FPS}",
                           "-i", "-", "-i", src, "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-crf", "14", "-preset", "fast",
                           "-pix_fmt", "yuv420p", "-c:a", "copy", "-shortest", dst], stdin=subprocess.PIPE)
    for i, fr in enumerate(frames):
        fr = fr.copy(); t = i / FPS
        if t <= hk[-1][0] + 0.1:
            cx, cy, w, h = interp(hk, t); blur_head(fr, cx, cy, w / 2, h / 2)
        if i in groin:
            for _ in range(2): blur_spot(fr, *groin[i], GROIN_R)
        if i in nip: put_sticker(fr, *nip[i], NIP_D, cache, STICKER)
        wr.stdin.write(fr.tobytes())
    wr.stdin.close(); wr.wait()
    json.dump({"nip": nip, "groin": groin}, open(dst + ".track.json", "w"))


if __name__ == "__main__":
    main(*sys.argv[1:3])
