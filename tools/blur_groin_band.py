#!/usr/bin/env python3
"""Blur the groin zone in the head-end shot on the operating table (IMG_4521): the strip of skin between the drape edge and the
abdominoplasty scar at the top of the frame. Per frame, per column: the first skin row below the drape; smoothed over time and across;
the band from 60 px above that edge to 170 px below it is pixelated and blurred, feathered.
usage: python3 tools/blur_groin_band.py in.mp4 out.mp4 [--test t1,t2 outdir]"""
import sys, subprocess, numpy as np, cv2
src, out = sys.argv[1:3]
cap = cv2.VideoCapture(src); fps = cap.get(cv2.CAP_PROP_FPS); W, H = int(cap.get(3)), int(cap.get(4))
frames = []
while True:
    ok, f = cap.read()
    if not ok: break
    frames.append(f)
XS = np.arange(100, 1000, 25)
E = np.zeros((len(frames), len(XS)))
for i, f in enumerate(frames):
    hsv = cv2.cvtColor(f[:1100], cv2.COLOR_BGR2HSV)
    skin = ((hsv[..., 0] < 22) & (hsv[..., 1] > 70) & (hsv[..., 2] > 90)).astype(np.uint8)
    skin = cv2.morphologyEx(skin, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
    for j, x in enumerate(XS):
        c = np.where(skin[:, x] > 0)[0]; E[i, j] = c[0] if len(c) else np.nan
# the central columns are reliable; elsewhere fall back on them (the body's sides run down out of the strip)
for i in range(len(frames)):
    mid = np.nanmedian(E[i, (XS >= 300) & (XS <= 800)])
    bad = np.isnan(E[i]) | (np.abs(E[i] - mid) > 160)
    E[i, bad] = mid
from scipy.ndimage import median_filter, uniform_filter1d
E = median_filter(E, size=(9, 5)); E = uniform_filter1d(E, 7, axis=0); E = uniform_filter1d(E, 5, axis=1)
def blurred(f, i):
    m = np.zeros((H, W), np.float32)
    top = [(int(x), int(y - 60)) for x, y in zip(XS, E[i])]; bot = [(int(x), int(y + 170)) for x, y in zip(XS, E[i])][::-1]
    pts = np.array([(0, top[0][1])] + top + [(W, top[-1][1]), (W, bot[0][1])] + bot + [(0, bot[-1][1])], np.int32)
    cv2.fillPoly(m, [pts], 1.0); m = cv2.GaussianBlur(m, (0, 0), 18)[..., None]
    sm = cv2.resize(cv2.resize(f, (W // 36, H // 36), interpolation=cv2.INTER_AREA), (W, H), interpolation=cv2.INTER_LINEAR)
    sm = cv2.GaussianBlur(sm, (0, 0), 14)
    return (f * (1 - m) + sm * m).astype(np.uint8)
if len(sys.argv) > 3 and sys.argv[3] == '--test':
    for t in sys.argv[4].split(','):
        i = min(len(frames) - 1, int(float(t) * fps)); cv2.imwrite(f"{sys.argv[5]}/g_{t}.jpg", cv2.resize(blurred(frames[i], i), (360, 640)))
    sys.exit()
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-',
                      '-c:v', 'libx264', '-crf', '16', '-preset', 'medium', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
for i, f in enumerate(frames): p.stdin.write(blurred(f, i).tobytes())
p.stdin.close(); p.wait()
