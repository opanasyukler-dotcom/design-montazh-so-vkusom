"""A 'before' video at its own framing (scaled to 1080x1920, nothing cut off, nothing blacked out): her face, at the top
of the frame, blurred (a soft ellipse that follows her head), and a tattoo blurred.
usage: python3 tools/body_clip.py SRC OUT START END HEAD [TATTOO]
  (env HEAD_BLUR=strong: a wider, taller ellipse over the head, pixelated and then blurred)
  HEAD    how far down from the top edge her face reaches, as a fraction of the height (the blur covers it with a margin)
  TATTOO  "x,y,r": the tattoo in the first frame (1080x1920 px), followed as the darkest spot near where it was; or
          "t:x:y/t:x:y/...@r": its positions at clip times (s), interpolated; blurred only within those times"""
import sys, subprocess, cv2, numpy as np
src, out, a, b, head = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
spec = sys.argv[6] if len(sys.argv) > 6 else ''
track = [float(v) for v in spec.split(',')] if spec and '@' not in spec else None
keys, kr = None, 0.0
if '@' in spec:
    ks, kr = spec.split('@'); kr = float(kr); keys = np.array([[float(v) for v in k.split(':')] for k in ks.split('/')])
W, H = 1080, 1920
dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', str(a), '-t', str(b - a), '-i', src, '-vf', f'scale={W}:{H}:flags=lanczos,fps=30',
                        '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE)
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', '30', '-i', '-',
                        '-c:v', 'libx264', '-crf', '16', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)

def blur_ellipse(f, cx, cy, rx, ry, sigma):
    X0, Y0, X1, Y1 = max(0, int(cx - rx * 1.4)), max(0, int(cy - ry * 1.4)), min(W, int(cx + rx * 1.4)), min(H, int(cy + ry * 1.4))
    if X1 - X0 < 4 or Y1 - Y0 < 4: return
    roi = f[Y0:Y1, X0:X1].astype(np.float32); bl = cv2.GaussianBlur(roi, (0, 0), sigma)
    m = np.zeros(roi.shape[:2], np.float32); cv2.ellipse(m, (int(cx - X0), int(cy - Y0)), (int(rx), int(ry)), 0, 0, 360, 1, -1)
    m = np.clip(cv2.GaussianBlur(m, (0, 0), max(rx, ry) * 0.18) * 1.5, 0, 1)[..., None]
    f[Y0:Y1, X0:X1] = (roi * (1 - m) + bl * m).astype(np.uint8)

import os
STRONG = os.environ.get('HEAD_BLUR') == 'strong'
def pixel_ellipse(f, cx, cy, rx, ry):
    X0, Y0, X1, Y1 = max(0, int(cx - rx * 1.3)), max(0, int(cy - ry * 1.3)), min(W, int(cx + rx * 1.3)), min(H, int(cy + ry * 1.3))
    if X1 - X0 < 16 or Y1 - Y0 < 16: return
    roi = f[Y0:Y1, X0:X1]; h, w = roi.shape[:2]
    sm = cv2.resize(cv2.resize(roi, (max(1, w // 24), max(1, h // 24)), interpolation=cv2.INTER_AREA), (w, h), interpolation=cv2.INTER_LINEAR)
    sm = cv2.GaussianBlur(sm, (0, 0), 16).astype(np.float32)
    m = np.zeros((h, w), np.float32); cv2.ellipse(m, (int(cx - X0), int(cy - Y0)), (int(rx), int(ry)), 0, 0, 360, 1, -1)
    m = np.clip(cv2.GaussianBlur(m, (0, 0), max(rx, ry) * 0.12) * 1.4, 0, 1)[..., None]
    f[Y0:Y1, X0:X1] = (roi * (1 - m) + sm * m).astype(np.uint8)
hd = int(head * H); hx = None; n = 0
while True:
    buf = dec.stdout.read(W * H * 3)
    if len(buf) < W * H * 3: break
    f = np.frombuffer(buf, np.uint8).reshape(H, W, 3).copy(); tc = n / 30; n += 1
    # the head: the lit (not black background) pixels in the top rows, their mean column
    g = cv2.cvtColor(f[:max(hd, 8)], cv2.COLOR_BGR2GRAY); cols = (g > 60).sum(0).astype(np.float32)
    if cols.sum() > 50: x = float((cols * np.arange(W)).sum() / cols.sum()); hx = x if hx is None else 0.8 * hx + 0.2 * x
    if hx is not None:
        if STRONG: pixel_ellipse(f, hx, 0, 380, hd * 1.9)
        else: blur_ellipse(f, hx, 0, 270, hd * 1.35, 36)
    if track:
        x, y, r = track; gg0 = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
        R = int(r * 1.3); x0, y0 = int(max(0, x - R)), int(max(0, y - R)); x1, y1 = int(min(W, x + R)), int(min(H, y + R))
        if x1 - x0 > 8 and y1 - y0 > 8:
            gg = gg0[y0:y1, x0:x1].astype(np.float32)
            dk = cv2.GaussianBlur(gg, (0, 0), 14) - cv2.GaussianBlur(gg, (0, 0), 3)
            dk[gg0[y0:y1, x0:x1] < 60] = 0
            thr = np.percentile(dk, 92); m = np.clip(dk - max(thr, 4), 0, None)
            if m.sum() > 0:
                ys, xs = np.mgrid[0:m.shape[0], 0:m.shape[1]]
                track[0] = 0.5 * track[0] + 0.5 * (x0 + (m * xs).sum() / m.sum()); track[1] = 0.5 * track[1] + 0.5 * (y0 + (m * ys).sum() / m.sum())
        blur_ellipse(f, track[0], track[1], r, r, r * 0.45)
    if keys is not None and keys[0, 0] - 0.3 <= tc <= keys[-1, 0] + 0.3:
        x = np.interp(tc, keys[:, 0], keys[:, 1]); y = np.interp(tc, keys[:, 0], keys[:, 2]); blur_ellipse(f, x, y, kr, kr, kr * 0.45)
    enc.stdin.write(f.tobytes())
enc.stdin.close(); enc.wait(); print('ok', n)
