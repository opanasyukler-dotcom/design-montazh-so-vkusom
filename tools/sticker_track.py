"""Cover nipples in a clip with round navy stickers that follow them.
usage: python3 tools/sticker_track.py SRC OUT SECONDS x,y,r | t:x:y/t:x:y/...@r ...
Start points are given for the first frame; each one is followed by the centroid of the reddest pixels near it (the areola)."""
import os, sys, subprocess, cv2, numpy as np
src, out, secs = sys.argv[1], sys.argv[2], float(sys.argv[3])
# x,y,r = tracked from a start point; t:x:y/t:x:y/...@r = placed by hand at keyframes (linear in between)
pts, keyed = [], []
for a in sys.argv[4:]:
    if '@' in a:
        ks, r = a.split('@'); keyed.append(([tuple(float(v) for v in k.split(':')) for k in ks.split('/')], float(r)))
    else: pts.append(tuple(float(v) for v in a.split(',')))
cap = cv2.VideoCapture(src); fps = cap.get(cv2.CAP_PROP_FPS) or 30
w, h = int(cap.get(3)), int(cap.get(4))
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{w}x{h}', '-r', str(fps), '-i', '-',
                      '-c:v', 'libx264', '-crf', '14', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
tr = [[x, y, r, None] for x, y, r in pts]; n = int(secs * fps); prev = None
PNG = os.environ.get('STICKER')                                     # STICKER=path.png: the clinic's round sticker instead of a plain disc
STK = cv2.imread(PNG, cv2.IMREAD_UNCHANGED) if PNG else None
def sticker(img, x, y, r):
    if STK is not None:
        d = int(r * 2.3) // 2 * 2; s = cv2.resize(STK, (d, d), interpolation=cv2.INTER_AREA)
        x0, y0 = int(x - d / 2), int(y - d / 2); X0, Y0 = max(0, x0), max(0, y0); X1, Y1 = min(img.shape[1], x0 + d), min(img.shape[0], y0 + d)
        if X1 <= X0 or Y1 <= Y0: return
        sc = s[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]; al = sc[..., 3:4] / 255.0
        img[Y0:Y1, X0:X1] = (sc[..., :3] * al + img[Y0:Y1, X0:X1] * (1 - al)).astype(np.uint8); return
    ov = img.copy()
    cv2.circle(ov, (int(x), int(y)), int(r * 1.12), (70, 42, 20), -1, cv2.LINE_AA)
    cv2.circle(ov, (int(x), int(y)), int(r * 0.55), (110, 70, 40), -1, cv2.LINE_AA)
    cv2.circle(ov, (int(x - r * .35), int(y - r * .35)), int(r * .22), (190, 160, 140), -1, cv2.LINE_AA)
    m = np.zeros(img.shape[:2], np.uint8); cv2.circle(m, (int(x), int(y)), int(r * 1.12), 255, -1, cv2.LINE_AA)
    m = cv2.GaussianBlur(m, (5, 5), 0)[..., None] / 255.0
    img[:] = (ov * m + img * (1 - m)).astype(np.uint8)
for i in range(n):
    ok, f = cap.read()
    if not ok: break
    b, gg, rr = [c.astype(np.float32) for c in cv2.split(f)]
    red = cv2.GaussianBlur(rr - 0.5 * (gg + b), (0, 0), 6)
    for t in tr:
        x, y, r, _ = t; R = int(r * 1.2)
        x0, y0 = int(max(0, x - R)), int(max(0, y - R))
        win = red[y0:int(min(h, y + R)), x0:int(min(w, x + R))]
        thr = np.percentile(win, 85); m = np.clip(win - thr, 0, None)
        if m.sum() > 0:
            ys, xs = np.mgrid[0:win.shape[0], 0:win.shape[1]]
            nx, ny = x0 + (m * xs).sum() / m.sum(), y0 + (m * ys).sum() / m.sum()
            t[0], t[1] = 0.5 * nx + 0.5 * x, 0.5 * ny + 0.5 * y
    for t in tr: sticker(f, t[0], t[1], t[2])
    for ks, r in keyed:
        tt = i / fps; ts = [k[0] for k in ks]
        sticker(f, np.interp(tt, ts, [k[1] for k in ks]), np.interp(tt, ts, [k[2] for k in ks]), r)
    p.stdin.write(f.tobytes())
p.stdin.close(); p.wait(); print('ok', i + 1, [(round(t[0]), round(t[1])) for t in tr])
