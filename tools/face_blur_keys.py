#!/usr/bin/env python3
"""Blurs the patient's head along hand-placed keyframes (tools/face_keys_lift.json), for clips where a detector mixes her up
with the surgeon or misses a face cut by the frame edge. A soft ellipse, pixelated and blurred, so nothing of the face reads.

usage: python3 face_blur_keys.py <keys.json> <clip key> <in> <out> <a> <b> [sigma]   (the clip [a, b) seconds, no audio; a larger sigma
   smears small bright things, e.g. a green marker on the body, into the rest)"""
import sys, json, subprocess, numpy as np, cv2
KEYS, NAME, SRC, OUT = sys.argv[1:5]; A, B = float(sys.argv[5]), float(sys.argv[6]); SIG = float(sys.argv[7]) if len(sys.argv) > 7 else 10
K = np.array(json.load(open(KEYS))[NAME], float)
s = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate", "-of", "json", SRC],
                              capture_output=True, text=True).stdout)["streams"][0]
w, h = s["width"], s["height"]; n_, d_ = map(int, s["r_frame_rate"].split("/")); fps = n_ / d_
dec = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(A), "-t", str(B - A), "-i", SRC, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", f"{fps}", "-i", "-", "-an",
                        "-c:v", "libx264", "-crf", "14", "-preset", "fast", "-pix_fmt", "yuv420p", OUT], stdin=subprocess.PIPE)
i = 0
while True:
    buf = dec.stdout.read(w * h * 3)
    if len(buf) < w * h * 3: break
    fr = np.frombuffer(buf, np.uint8).reshape(h, w, 3).copy(); t = A + i / fps
    if t >= K[0, 0]:
        cx, cy, ax, ay = [np.interp(t, K[:, 0], K[:, j]) for j in range(1, 5)]
        pad = 40; x0, y0, x1, y1 = max(int(cx - ax - pad), 0), max(int(cy - ay - pad), 0), min(int(cx + ax + pad), w), min(int(cy + ay + pad), h)
        if x1 > x0 + 4 and y1 > y0 + 4:
            roi = fr[y0:y1, x0:x1].astype(np.float32)
            bl = cv2.GaussianBlur(cv2.resize(cv2.resize(roi, (max((x1 - x0) // 28, 2), max((y1 - y0) // 28, 2)), interpolation=cv2.INTER_AREA),
                                             (x1 - x0, y1 - y0), interpolation=cv2.INTER_CUBIC), (0, 0), SIG)
            m = np.zeros((y1 - y0, x1 - x0), np.float32); cv2.ellipse(m, (int(cx - x0), int(cy - y0)), (int(ax), int(ay)), 0, 0, 360, 1, -1)
            m = np.clip(cv2.GaussianBlur(m, (0, 0), 14) * 1.4, 0, 1)[..., None]
            fr[y0:y1, x0:x1] = (roi * (1 - m) + bl * m).astype(np.uint8)
    enc.stdin.write(fr.tobytes()); i += 1
enc.stdin.close(); enc.wait(); print("wrote", OUT, i, "frames")
