#!/usr/bin/env python3
"""Blur tattoos (dark line-work on the arms) and the face at the top of the frame in the patient's ДО videos.
Tattoo ink = thin dark strokes inside the body silhouette near its edges (the arms), found by a black-hat filter; the round
nipple stickers (saturated navy) are left alone. The found spots are grown, held a few frames and blurred softly.

usage: python3 tools/blur_tattoos.py in.mp4 out.mp4 [--test t1,t2 sheet.jpg]
"""
import sys, subprocess, numpy as np, cv2
def tattoo_mask(f):
    """grey ink: clearly less saturated AND darker than the skin around it (a skin crease is darker but keeps its colour)"""
    hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV).astype(np.float32); H_, S_, V_ = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    skin = (((H_ < 25) | (H_ > 165)) & (S_ > 25) & (V_ > 90)).astype(np.float32); skin[1460:] = 0
    body = cv2.morphologyEx(skin.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8)); inner = cv2.erode(body, np.ones((19, 19), np.uint8))
    def nconv(ch): return cv2.GaussianBlur(ch * skin, (0, 0), 22) / (cv2.GaussianBlur(skin, (0, 0), 22) + 1e-3)
    lS, lV = nconv(S_), nconv(V_)
    sticker = cv2.dilate(((H_ > 95) & (H_ < 135) & (S_ > 70)).astype(np.uint8), np.ones((31, 31), np.uint8))
    edge = body - cv2.erode(body, np.ones((300, 300), np.uint8))              # within ~150 px of the silhouette: the arms
    m = (S_ < 0.82 * lS) & (V_ < 0.9 * lV) & (V_ > 60) & (inner > 0) & (edge > 0) & (sticker == 0)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), 8); keep = np.zeros(m.shape, np.uint8)
    for k in range(1, n):
        if st[k, 4] >= 30: keep[lab == k] = 1
    dens = cv2.boxFilter(keep.astype(np.float32), -1, (51, 51))
    return (dens > 0.06).astype(np.float32)
def apply(f, m, face_rows=0):
    m = cv2.dilate(m, np.ones((45, 45), np.uint8))
    if face_rows: m[:face_rows] = 1
    a = np.clip(cv2.GaussianBlur(m, (0, 0), 14) * 1.5, 0, 1)[..., None]
    sm = cv2.resize(f, (f.shape[1] // 22, f.shape[0] // 22), interpolation=cv2.INTER_AREA)
    bl = cv2.GaussianBlur(cv2.resize(sm, (f.shape[1], f.shape[0]), interpolation=cv2.INTER_CUBIC), (0, 0), 5)
    return (f * (1 - a) + bl * a).astype(np.uint8)
src, dst = sys.argv[1], sys.argv[2]; face = int(sys.argv[sys.argv.index("--face") + 1]) if "--face" in sys.argv else 0
cap = cv2.VideoCapture(src); hist = []
if "--test" in sys.argv:
    ts = [float(x) for x in sys.argv[sys.argv.index("--test") + 1].split(",")]; t = []
    for tt in ts:
        cap.set(0, tt * 1000); ok, f = cap.read(); t.append(cv2.resize(apply(f, tattoo_mask(f), face), (360, 640)))
    cv2.imwrite(dst, np.hstack(t)); sys.exit()
p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "1080x1920", "-r", "30", "-i", "-", "-c:v", "libx264", "-crf", "16", "-preset", "fast",
                      "-pix_fmt", "yuv420p", dst], stdin=subprocess.PIPE)
while True:
    ok, f = cap.read()
    if not ok: break
    hist = (hist + [tattoo_mask(f)])[-8:]; m = np.max(hist, 0)                 # held over ~¼ s so the blur does not flicker
    p.stdin.write(apply(f, m, face).tobytes())
p.stdin.close(); p.wait()
