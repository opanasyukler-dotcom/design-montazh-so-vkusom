"""Stories «Чуть не ушла с операционного стола» (Drive folder 12uVqtzKj1RilPVaZX7g72A6H2Ug9gYBg): anonymisation of the clips the
stories use. Everything is blurred wide, with a soft edge (anon_ds_keys.json):
- hbox: the whole head, crown and top-knot to the neck, around a head box [t, x0, y0, x1, y1] tracked with OpenCV's CSRT
  through every span of the interview IMG_4771 (smoothed over 0.3 s; where she walks past the door, 280–283.4 s, keyed by hand),
  checked against face detections (check_ds.py);
- bands: the full width from the top down to y(t) — IMG_4664 and IMG_4639 at the start (her hair and chin at the top edge);
- boxes: ellipses over the lower-back tattoo in IMG_4664 wherever it shows (the side views, the back view);
- rects: the operating-room monitor in IMG_4519 (it shows her ДО photos, the tattoo and her hair), found per frame by its pink
  picture, widened.
Her nipples carry the clinic's stickers; the briefs are opaque. Only the spans listed under "spans" are processed (the rest of a
long clip is written black, to save time).

usage: python3 anon_ds.py NORM_DIR OUT_DIR [4519 4639 4664 4771]   (NORM_DIR: IMG_*.MP4 scaled to 1080x1920 at 30 fps)
"""
import os, sys, json, subprocess
import numpy as np
from PIL import Image, ImageFilter

W, H, FPS = 1080, 1920, 30
K = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "anon_ds_keys.json")))
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)


def ell(cx, cy, rx, ry, feather=0.14):
    d = np.sqrt(((XX - cx) / rx) ** 2 + ((YY - cy) / ry) ** 2)
    return np.clip((1 + feather - d) / feather, 0, 1)


def head(cx, cy, fw):
    """crown (with the top-knot) to the neck, wide"""
    return ell(cx, cy - 0.2 * fw, 1.2 * fw, 1.65 * fw)


def interp(keys, t):
    k = np.array(keys, dtype=np.float64); return [np.interp(t, k[:, 0], k[:, j]) for j in range(1, k.shape[1])]


def mask(name, t):
    m = np.zeros((H, W), np.float32)
    for tr in K["heads"].get(name, []):
        if tr[0][0] - 0.05 <= t <= tr[-1][0] + 0.05: m = np.maximum(m, head(*interp(tr, t)))
    for tr in K.get("hbox", {}).get(name, []):                                 # a tracked head box (face + hair)
        if tr[0][0] - 0.05 <= t <= tr[-1][0] + 0.05:
            x0, y0, x1, y1 = interp(tr, t); w, h = x1 - x0, y1 - y0
            m = np.maximum(m, ell((x0 + x1) / 2, (y0 + y1) / 2 - 0.2 * h, 1.1 * w, 1.2 * h))
    for a, b, keys in K["bands"].get(name, []):
        if a <= t <= b:
            y = interp(keys, t)[0]; m = np.maximum(m, np.clip((y - YY) / 80, 0, 1))
    for a, b, (x0, y0, x1, y1) in K["boxes"].get(name, []):
        if a <= t <= b: m = np.maximum(m, ell((x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2))
    rs = K["rects"].get(name)
    if rs:
        k = np.array(rs, dtype=np.float64); i = np.searchsorted(k[:, 0], t)
        win = k[max(0, i - 4):i + 5, 1:]                                           # a few neighbours: min/max, so it never shrinks fast
        x0, y0, x1, y1 = win[:, 0].min() - 45, win[:, 1].min() - 45, win[:, 2].max() + 45, win[:, 3].max() + 45
        r = np.clip(np.minimum.reduce([(XX - x0) / 30, (x1 - XX) / 30, (YY - y0) / 30, (y1 - YY) / 30]), 0, 1)
        m = np.maximum(m, r)
    return m


def blur(fr):
    im = Image.fromarray(fr).resize((W // 4, H // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(16))
    return np.asarray(im.resize((W, H), Image.BICUBIC)).astype(np.float32)


def run(src, out, name):
    if os.path.exists(out) and os.path.samefile(src, out): sys.exit(f"{out} is {src} itself (a link?): it would be overwritten")
    if os.path.islink(out): os.remove(out)
    spans = K["spans"].get(name)
    end = max(b for a, b in spans) if spans else None
    cmd = ["ffmpeg", "-v", "error", "-i", src] + (["-t", str(end)] if end else []) + ["-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    r = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    w = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", src, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "14", "-preset", "fast", "-pix_fmt", "yuv420p",
                          "-c:a", "aac", "-b:a", "192k", "-shortest", out], stdin=subprocess.PIPE)
    i = 0; black = np.zeros((H, W, 3), np.uint8).tobytes()
    while True:
        buf = r.stdout.read(W * H * 3)
        if len(buf) < W * H * 3: break
        t = i / FPS; i += 1
        if spans and not any(a <= t <= b for a, b in spans): w.stdin.write(black); continue
        fr = np.frombuffer(buf, np.uint8).reshape(H, W, 3); m = mask(name, t)
        if m.max() > 0:
            m3 = m[..., None]; fr = (fr.astype(np.float32) * (1 - m3) + blur(fr) * m3).clip(0, 255).astype(np.uint8)
        w.stdin.write(fr.tobytes())
    w.stdin.close(); w.wait(); print("done", out, i, flush=True)


if __name__ == "__main__":
    src_dir, out_dir = sys.argv[1:3]; os.makedirs(out_dir, exist_ok=True)
    for n in sys.argv[3:] or ["4519", "4639", "4664", "4771"]:
        run(os.path.join(src_dir, f"IMG_{n}.MP4"), os.path.join(out_dir, f"IMG_{n}.MP4"), n)
