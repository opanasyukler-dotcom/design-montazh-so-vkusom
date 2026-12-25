#!/usr/bin/env python3
"""Extra keyed blurs over a clip already made by face_blur.py, where the detector loses her head (she bends, turns away).
usage: extra_blur.py IN.mp4 OUT.mp4 KEYS.json   — KEYS: [{"rx":..,"ry":..,"keys":[[t, cx, cy], ...]}, ...] in 1080x1920 pixels;
each ellipse is interpolated between its keys and is on only from its first key to its last."""
import sys, json, subprocess, numpy as np, cv2
IN, OUT, KEYS = sys.argv[1:4]
K = json.load(open(KEYS)); W, H, FPS = 1080, 1920, 30
def blur(img, cx, cy, rx, ry):
    sm = cv2.resize(cv2.resize(img, (W // 30, H // 30), interpolation=cv2.INTER_AREA), (W, H), interpolation=cv2.INTER_LINEAR)
    sm = cv2.GaussianBlur(sm, (0, 0), 28)
    m = np.zeros((H, W), np.float32); cv2.ellipse(m, (int(cx), int(cy)), (int(rx), int(ry)), 0, 0, 360, 1, -1)
    m = cv2.GaussianBlur(m, (0, 0), 10)[..., None]
    return (img * (1 - m) + sm * m).astype(np.uint8)
dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", IN, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p", OUT], stdin=subprocess.PIPE)
i = 0
while True:
    b = dec.stdout.read(W * H * 3)
    if len(b) < W * H * 3: break
    f = np.frombuffer(b, np.uint8).reshape(H, W, 3).copy(); t = i / FPS
    for e in K:
        ks = np.array(e["keys"], float)
        if ks[0, 0] <= t <= ks[-1, 0]: f = blur(f, np.interp(t, ks[:, 0], ks[:, 1]), np.interp(t, ks[:, 0], ks[:, 2]), e["rx"], e["ry"])
    enc.stdin.write(f.tobytes()); i += 1
enc.stdin.close(); enc.wait(); print("ok", i)
