"""A 'before' video at its own framing (scaled to 1080x1920, nothing cut off): the head hidden under a black band
with a soft edge, and a tattoo followed (the darkest spot near where it was) and blurred.
usage: python3 tools/body_clip.py SRC OUT START END TOP [x,y,r]
  TOP   the black band, as a fraction of the height (her chin and face stay above it)
  x,y,r the tattoo in the first frame, in 1080x1920 pixels (optional)"""
import sys, subprocess, cv2, numpy as np
src, out, a, b, top = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
tat = [float(v) for v in sys.argv[6].split(',')] if len(sys.argv) > 6 else None
W, H = 1080, 1920
dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', str(a), '-t', str(b - a), '-i', src, '-vf', f'scale={W}:{H}:flags=lanczos,fps=30',
                        '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE)
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', '30', '-i', '-',
                        '-c:v', 'libx264', '-crf', '16', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
yc = int(top * H); ramp = np.clip((np.arange(H) - yc) / 40.0, 0, 1)[:, None, None]
n = 0
while True:
    buf = dec.stdout.read(W * H * 3)
    if len(buf) < W * H * 3: break
    f = np.frombuffer(buf, np.uint8).reshape(H, W, 3).copy(); n += 1
    if tat:
        x, y, r = tat; s = int(r * 1.1); g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
        # the ink is the darkest spot near where it was: local darkness = fine blur minus coarse blur, its centroid
        R = int(r * 1.3); x0, y0 = int(max(0, x - R)), int(max(0, y - R)); x1, y1 = int(min(W, x + R)), int(min(H, y + R))
        if x1 - x0 > 8 and y1 - y0 > 8:
            gg = g[y0:y1, x0:x1].astype(np.float32)
            dk = cv2.GaussianBlur(gg, (0, 0), 14) - cv2.GaussianBlur(gg, (0, 0), 3)
            dk[g[y0:y1, x0:x1] < 60] = 0                                   # not the black background
            thr = np.percentile(dk, 92); m = np.clip(dk - max(thr, 4), 0, None)
            if m.sum() > 0:
                ys, xs = np.mgrid[0:m.shape[0], 0:m.shape[1]]
                tat[0] = 0.5 * tat[0] + 0.5 * (x0 + (m * xs).sum() / m.sum()); tat[1] = 0.5 * tat[1] + 0.5 * (y0 + (m * ys).sum() / m.sum())
        x, y = tat[0], tat[1]
        rr = int(r * 1.5); X0, Y0, X1, Y1 = max(0, int(x - rr)), max(0, int(y - rr)), min(W, int(x + rr)), min(H, int(y + rr))
        roi = f[Y0:Y1, X0:X1].astype(np.float32); bl = cv2.GaussianBlur(roi, (0, 0), r * 0.45)
        m = np.zeros(roi.shape[:2], np.float32); cv2.circle(m, (int(x - X0), int(y - Y0)), int(r), 1, -1)
        m = np.clip(cv2.GaussianBlur(m, (0, 0), r * 0.3) * 1.5, 0, 1)[..., None]
        f[Y0:Y1, X0:X1] = (roi * (1 - m) + bl * m).astype(np.uint8)
    f = (f * ramp).astype(np.uint8)
    enc.stdin.write(f.tobytes())
enc.stdin.close(); enc.wait(); print('ok', n, tat and [round(v) for v in tat])
