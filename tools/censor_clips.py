#!/usr/bin/env python3
"""Privacy pass for the lipofilling reel clips: the patient's head and neck under a strong soft blur, her nipples+areolae under the
round logo sticker, the pubic zone blurred (IMG_1794); her neck blurred at the top edge of the marking video (IMG_1723).
Points are found per frame on the white wall (profile apex of the breast, front of the lower belly) and smoothed over time.

usage: python3 tools/censor_clips.py <dir with _work/IMG_1794.mp4, _work/IMG_1723.mp4, sticker.png>
"""
import sys, os, subprocess, numpy as np, cv2
D = sys.argv[1]; W_ = os.path.join(D, "_work")
def soft_blur(f, mask, k=28):
    small = cv2.resize(f, (max(1, f.shape[1] // k), max(1, f.shape[0] // k)), interpolation=cv2.INTER_AREA)
    bl = cv2.GaussianBlur(cv2.resize(small, (f.shape[1], f.shape[0]), interpolation=cv2.INTER_CUBIC), (0, 0), 6)
    a = mask[..., None]; return (f * (1 - a) + bl * a).astype(np.uint8)
st = cv2.imread(os.path.join(D, "sticker.png")); h0, w0 = st.shape[:2]
sm = np.zeros((h0, w0), np.float32); cv2.circle(sm, (w0 // 2, h0 // 2), int(min(h0, w0) * 0.49), 1, -1, cv2.LINE_AA)
def put_sticker(f, cx, cy, d):
    d = int(d); s = cv2.resize(st, (d, d), interpolation=cv2.INTER_AREA).astype(np.float32); a = cv2.resize(sm, (d, d))[..., None]
    x0, y0 = int(cx - d / 2), int(cy - d / 2); xa, ya, xb, yb = max(0, x0), max(0, y0), min(f.shape[1], x0 + d), min(f.shape[0], y0 + d)
    if xb <= xa or yb <= ya: return
    reg = f[ya:yb, xa:xb].astype(np.float32); aa = a[ya - y0:yb - y0, xa - x0:xb - x0]
    f[ya:yb, xa:xb] = (reg * (1 - aa) + s[ya - y0:yb - y0, xa - x0:xb - x0] * aa).astype(np.uint8)
def frames(path):
    cap = cv2.VideoCapture(path)
    while True:
        ok, f = cap.read()
        if not ok: break
        yield f
def write(path, fr, h=1920, w=1080):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", "30", "-i", "-", "-c:v", "libx264", "-crf", "16", "-preset", "fast",
                          "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)
    for f in fr: p.stdin.write(f.tobytes())
    p.stdin.close(); p.wait()
def smooth(a, s=6):
    a = np.array(a, np.float64); k = np.exp(-0.5 * (np.arange(-3 * s, 3 * s + 1) / s) ** 2); k /= k.sum()
    pad = np.pad(a, ((3 * s, 3 * s), (0, 0)), mode="edge"); return np.stack([np.convolve(pad[:, c], k, "valid") for c in range(a.shape[1])], 1)
# ---- IMG_1794: profile on the white wall
H, Wd = 1920, 1080
nip, pub = [], []
for f in frames(os.path.join(W_, "IMG_1794.mp4")):
    hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV); body = ((hsv[..., 1] > 45) & (hsv[..., 2] > 60) & ((hsv[..., 0] < 25) | (hsv[..., 0] > 165))); body[:, :620] = False      # skin hues only (the blue bowl is not her)
    body = cv2.morphologyEx(body.astype(np.uint8), cv2.MORPH_OPEN, np.ones((7, 7), np.uint8)) > 0
    def apex(y0, y1):
        xs = [(np.argmax(body[y]) if body[y].any() else Wd, y) for y in range(y0, y1, 3)]; x, y = min(xs); return (x, y) if x < Wd else (nip[-1] if nip else (780, 860))
    nip.append(apex(700, 1000)); pub.append(apex(1220, 1420))
nip = smooth(nip); pub = smooth(pub)
FM = np.zeros((H, Wd), np.float32); cv2.ellipse(FM, (880, 330), (260, 360), 0, 0, 360, 1, -1)       # the head and neck (she turns, so generous)
FM = np.clip(cv2.GaussianBlur(FM, (0, 0), 40) * 1.5, 0, 1)
def gen():
  for i, f in enumerate(frames(os.path.join(W_, "IMG_1794.mp4"))):
    m = FM.copy(); px, py = pub[i]; pm = np.zeros_like(m); cv2.ellipse(pm, (int(px + 70), int(py)), (120, 110), 0, 0, 360, 1, -1)
    m = np.maximum(m, np.clip(cv2.GaussianBlur(pm, (0, 0), 25) * 1.5, 0, 1))
    g = soft_blur(f, m); nx, ny = nip[i]; put_sticker(g, nx + 22, ny, 70); yield g
write(os.path.join(W_, "IMG_1794c.mp4"), gen())
# ---- IMG_1723: her neck at the top edge (the surgeon's head, lower right, stays sharp)
NM = np.zeros((H, Wd), np.float32); NM[:190, :640] = 1; NM = np.clip(cv2.GaussianBlur(NM, (0, 0), 25) * 1.4, 0, 1)
write(os.path.join(W_, "IMG_1723c.mp4"), (soft_blur(f, NM) if i >= 7 * 30 else f for i, f in enumerate(frames(os.path.join(W_, "IMG_1723.mp4")))))
print("done")
