"""The monitor behind the surgeon in the operating room shows the patient's photos: find its pink screen on every frame and blur it.
usage: python3 tools/blur_monitor.py SRC OUT [START END] [--test t1,t2,...]
The screen is found by its pink figures (hue 150–8, saturation > 40, bright) above the table (y < 1150 in 1080x1920); the box is
padded to the whole screen, smoothed over time and held for a second when the surgeon covers it."""
import sys, subprocess, numpy as np, cv2
opt, args, it = {}, [], iter(sys.argv[1:])
for x in it:
    if x.startswith('--'): opt[x] = next(it)
    else: args.append(x)
src, out = args[0], args[1]
a = float(args[2]) if len(args) > 2 else 0.0
b = float(args[3]) if len(args) > 3 else None
W, H = 1080, 1920

def find(f):
    hsv = cv2.cvtColor(cv2.resize(f, (270, 480)), cv2.COLOR_BGR2HSV)
    hh, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    m = ((hh >= 148) & (hh <= 175) & (s > 45) & (s < 210) & (v > 140)).astype(np.uint8)
    m[290:] = 0
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    bs = [x for x in st[1:] if x[4] > 120 and x[3] > 18]
    if not bs: return None
    x0 = min(x[0] for x in bs); y0 = min(x[1] for x in bs); x1 = max(x[0] + x[2] for x in bs); y1 = max(x[1] + x[3] for x in bs)
    return np.array([x0, y0, x1, y1], float) * 4

DET = cv2.FaceDetectorYN.create(opt.get('--yunet', '/tmp/claude-0/s/324037927683/scratchpad/models/yunet.onnx'), '', (540, 960), 0.6, 0.3, 50)
def blur_box(f, bx):
    fs = DET.detect(cv2.resize(f, (540, 960)))[1]
    x0, y0, x1, y1 = bx; w, h = x1 - x0, y1 - y0
    x0, x1 = int(max(0, x0 - 0.2 * w - 30)), int(min(W, x1 + 0.2 * w + 30)); y0, y1 = int(max(0, y0 - 0.15 * h - 30)), int(min(H, y1 + 0.15 * h + 30))
    if x1 - x0 < 8 or y1 - y0 < 8: return
    roi = f[y0:y1, x0:x1]; hh, ww = roi.shape[:2]
    sm = cv2.resize(cv2.resize(roi, (max(1, ww // 40), max(1, hh // 40)), interpolation=cv2.INTER_AREA), (ww, hh), interpolation=cv2.INTER_LINEAR)
    sm = cv2.GaussianBlur(sm, (0, 0), 18)
    m = np.zeros((hh, ww), np.float32); cv2.rectangle(m, (12, 12), (ww - 13, hh - 13), 1, -1); m = cv2.GaussianBlur(m, (0, 0), 8)
    if fs is not None:      # the surgeon's face stays clear
        for d in fs:
            cx, cy, fw, fh = (d[0] + d[2] / 2) * 2 - x0, (d[1] + d[3] / 2) * 2 - y0, d[2] * 2, d[3] * 2
            k = np.ones((hh, ww), np.float32); cv2.ellipse(k, (int(cx), int(cy)), (int(fw * 0.75), int(fh * 0.8)), 0, 0, 360, 0, -1)
            m = m * cv2.GaussianBlur(k, (0, 0), 6)
    m = m[..., None]
    f[y0:y1, x0:x1] = (roi * (1 - m) + sm * m).astype(np.uint8)

def frame_at(t):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(t), '-i', src, '-frames:v', '1', '-vf', f'scale={W}:{H}', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(H, W, 3).copy()

if '--test' in opt:
    for t in map(float, opt['--test'].split(',')):
        f = frame_at(t); bx = find(f); print(t, None if bx is None else bx.astype(int).tolist())
        if bx is not None: blur_box(f, bx)
        cv2.imwrite(f'{out}_{t:.1f}.jpg', cv2.resize(f, (270, 480)))
    sys.exit()

dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', str(a)] + (['-t', str(b - a)] if b else []) + ['-i', src, '-vf', f'scale={W}:{H}:flags=lanczos,fps=30',
                        '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE)
frames, boxes = [], []
while True:
    buf = dec.stdout.read(W * H * 3)
    if len(buf) < W * H * 3: break
    f = np.frombuffer(buf, np.uint8).reshape(H, W, 3).copy(); frames.append(f); boxes.append(find(f))
# fill the gaps (held up to 1.5 s either side) and smooth
n = len(frames); fill = [None] * n
for i in range(n):
    if boxes[i] is not None: fill[i] = boxes[i]; continue
    for d in range(1, 46):
        for j in (i - d, i + d):
            if 0 <= j < n and boxes[j] is not None: fill[i] = boxes[j]; break
        if fill[i] is not None: break
sm = []
for i in range(n):
    win = [fill[j] for j in range(max(0, i - 4), min(n, i + 5)) if fill[j] is not None]
    sm.append(None if not win else np.array([np.min([w[0] for w in win]), np.min([w[1] for w in win]), np.max([w[2] for w in win]), np.max([w[3] for w in win])]))
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', '30', '-i', '-',
                        '-c:v', 'libx264', '-crf', '16', '-preset', 'medium', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
for f, bx in zip(frames, sm):
    if bx is not None: blur_box(f, bx)
    enc.stdin.write(f.tobytes())
enc.stdin.close(); enc.wait()
print('ok', n, sum(x is not None for x in boxes))
