"""A clip at 1080x1920 30 fps (its own framing: nothing cut off) with the patient's face, hair and the back of her head blurred:
pixelated, then softened, inside an ellipse that follows her face (YuNet face detector) and holds where it last saw it when the
detector loses her (a turn, a bend); optionally also the top edge where her chin or head is cut by the frame.
usage: python3 tools/face_blur.py SRC OUT START END YUNET.onnx [--top FRAC] [--k K] [--minw PX] [--ignore x0,y0,x1,y1]
  --top FRAC   also blur the head at the top edge (how far down it reaches, as a fraction of the height)
  --k K        the ellipse size, in face widths (default 1.25)
  --minw PX    ignore faces narrower than this (default 40); --maxw PX wider than this (a body read as a face)
  --pix N --sig S  the strength: cells of 1/N of the box, then a Gaussian of S px (default 9, 26)
  --score S    the detector's threshold (default 0.55); --noface 1: the top edge only
  --ignore box faces whose centre falls in this box (1080x1920 px) are someone else's (the surgeon), left clear"""
import sys, subprocess, cv2, numpy as np
src, out, a, b, onnx = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
opt = dict(zip(sys.argv[6::2], sys.argv[7::2]))
TOP = float(opt.get('--top', 0)); K = float(opt.get('--k', 1.25)); MINW = float(opt.get('--minw', 40)); MAXW = float(opt.get('--maxw', 9999))
NOFACE = opt.get('--noface') == '1'; SCORE = float(opt.get('--score', 0.55)); PIX = int(opt.get('--pix', 9)); SIG = float(opt.get('--sig', 26))
IGN = [float(v) for v in opt['--ignore'].split(',')] if '--ignore' in opt else None
W, H = 1080, 1920
dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', str(a), '-t', str(b - a), '-i', src, '-vf', f'scale={W}:{H}:flags=lanczos,fps=30',
                        '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE)
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', '30', '-i', '-',
                        '-c:v', 'libx264', '-crf', '16', '-preset', 'medium', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
det = cv2.FaceDetectorYN.create(onnx, '', (540, 960), SCORE, 0.3, 50)
def pixel_ellipse(f, cx, cy, rx, ry):
    X0, Y0, X1, Y1 = max(0, int(cx - rx * 1.3)), max(0, int(cy - ry * 1.3)), min(W, int(cx + rx * 1.3)), min(H, int(cy + ry * 1.3))
    if X1 - X0 < 16 or Y1 - Y0 < 16: return
    roi = f[Y0:Y1, X0:X1]; h, w = roi.shape[:2]
    sm = cv2.resize(cv2.resize(roi, (max(1, w // PIX), max(1, h // PIX)), interpolation=cv2.INTER_AREA), (w, h), interpolation=cv2.INTER_LINEAR)   # coarse: no features survive
    sm = cv2.GaussianBlur(sm, (0, 0), SIG).astype(np.float32)
    m = np.zeros((h, w), np.float32); cv2.ellipse(m, (int(cx - X0), int(cy - Y0)), (int(rx), int(ry)), 0, 0, 360, 1, -1)
    m = np.clip(cv2.GaussianBlur(m, (0, 0), max(rx, ry) * 0.12) * 1.4, 0, 1)[..., None]
    f[Y0:Y1, X0:X1] = (roi * (1 - m) + sm * m).astype(np.uint8)
hd = int(TOP * H); hx = None
tr = None; lost = 99; n = 0
while True:
    buf = dec.stdout.read(W * H * 3)
    if len(buf) < W * H * 3: break
    f = np.frombuffer(buf, np.uint8).reshape(H, W, 3).copy(); n += 1
    fs = None if NOFACE else det.detect(cv2.resize(f, (540, 960)))[1]
    best = None
    if fs is not None:
        for d in fs:
            x, y, w, h = [v * 2 for v in d[:4]]
            cx, cy = x + w / 2, y + h / 2
            if w < MINW or w > MAXW: continue
            if IGN and IGN[0] <= cx <= IGN[2] and IGN[1] <= cy <= IGN[3]: continue
            # the patient: the face nearest the one followed so far, else the largest
            sc = -((cx - tr[0]) ** 2 + (cy - tr[1]) ** 2) if tr is not None and lost < 30 else w * h
            if best is None or sc > best[0]: best = (sc, cx, cy - 0.12 * h, w)
    if best is not None:
        _, cx, cy, w = best
        tr = (cx, cy, w) if tr is None or lost > 15 else (0.6 * tr[0] + 0.4 * cx, 0.6 * tr[1] + 0.4 * cy, 0.8 * tr[2] + 0.2 * w); lost = 0
    else: lost += 1
    if tr is not None and lost < 45:                         # held 1.5 s where it was last seen, a little larger
        g = 1 + min(lost, 45) / 45 * 0.35
        pixel_ellipse(f, tr[0], tr[1], tr[2] * K * g, tr[2] * K * 1.3 * g)
    if hd:
        gg = cv2.cvtColor(f[:max(hd, 8)], cv2.COLOR_BGR2GRAY); cols = (gg > 60).sum(0).astype(np.float32)
        if cols.sum() > 50: x = float((cols * np.arange(W)).sum() / cols.sum()); hx = x if hx is None else 0.8 * hx + 0.2 * x
        if hx is not None: pixel_ellipse(f, hx, 0, 380, hd * 1.9)
    enc.stdin.write(f.tobytes())
enc.stdin.close(); enc.wait(); print('ok', n)
