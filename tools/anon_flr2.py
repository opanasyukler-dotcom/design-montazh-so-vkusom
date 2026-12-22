"""Anonymise the clips of the fleur-de-lis patient's first result (stories_flr2.py): IMG_4558 (she sees herself in the mirror) and
IMG_4559 (the dressing, lying on the couch).

Every head of the patient blurred from the crown to the neck: her own head and her reflection in the mirror (Haar-detected in the
mirror, median-smoothed, hand keys where the hand or the surgeon covers it). The bare nipples under the brand sticker, the bare
pubic area in the mirror blurred (hand keys every 0.5 s, straight lines in between). The surgeon is not blurred.
Keys: anon_flr2_keys.json — <clip>_head: [[(t, x, y, w, h), ...], ...]; <clip>_nipple: [[d, [(t, x, y), ...]], ...]; <clip>_groin: [(t, x, y)].

usage: python3 anon_flr2.py DL_DIR OUT_DIR   (writes OUT_DIR/IMG_4558.MP4, IMG_4559.MP4: upright 1080x1920 30 fps, with sound)
"""
import os, sys, json, subprocess
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from anon_natural import blur_head, interp  # noqa: E402
from anonymize_clip import put_sticker  # noqa: E402
from anon_births import blur_spot  # noqa: E402

STICKER = os.path.join(HERE, "..", "assets", "brand_sticker.png")
KEYS = json.load(open(os.path.join(HERE, "anon_flr2_keys.json")))
FPS, W, H = 30, 1080, 1920
GROIN_R = 115


def inside(tr, t, pad=0.05): return tr[0][0] - pad <= t <= tr[-1][0] + pad


def run(src, out, name):
    heads, nips, groin = KEYS.get(name + "_head", []), KEYS.get(name + "_nipple", []), KEYS.get(name + "_groin")
    rd = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-vf", f"scale={W}:{H}:flags=lanczos,fps={FPS}", "-f", "rawvideo",
                           "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
    wr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", f"{FPS}",
                           "-i", "-", "-i", src, "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-crf", "14", "-preset", "fast",
                           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-shortest", out], stdin=subprocess.PIPE)
    cache = {}; n = 0
    while True:
        buf = rd.stdout.read(W * H * 3)
        if len(buf) < W * H * 3: break
        fr = np.frombuffer(buf, np.uint8).reshape(H, W, 3).copy(); t = n / FPS
        if groin and inside(groin, t):
            x, y = interp(groin, t)
            for _ in range(2): blur_spot(fr, x, y, GROIN_R)
        for tr in heads:
            if inside(tr, t):
                x, y, w, h = interp(tr, t); blur_head(fr, x, y, w / 2, h / 2)
        for d, tr in nips:
            if inside(tr, t, 0.02):
                x, y = interp(tr, t); put_sticker(fr, x, y, d, cache, STICKER)
        wr.stdin.write(fr.tobytes()); n += 1
    wr.stdin.close(); wr.wait(); rd.wait()
    print("done", out, n, flush=True)


if __name__ == "__main__":
    dl, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True)
    for name in sys.argv[3:] or ["4558", "4559"]:
        run(os.path.join(dl, f"IMG_{name}.MP4"), os.path.join(out, f"IMG_{name}.MP4"), name)
