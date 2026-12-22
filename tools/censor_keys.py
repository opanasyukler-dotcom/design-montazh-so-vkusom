"""Clinic stickers on the nipples and a soft blur over the groin, along hand-placed keys.
usage: python3 tools/censor_keys.py SRC OUT KEYS.json STICKER.png
KEYS.json: {"stickers": [{"r": 16, "keys": [[t, x, y], ...]}], "blurs": [{"rx": 40, "ry": 46, "keys": [[t, x, y], ...]}]}
Coordinates are in the source's pixels; positions are linear between keys and nothing is drawn outside a track's first..last key."""
import sys, json, subprocess, cv2, numpy as np
src, out, keys_path, png = sys.argv[1:5]
K = json.load(open(keys_path)); STK = cv2.imread(png, cv2.IMREAD_UNCHANGED)
cap = cv2.VideoCapture(src); fps = cap.get(cv2.CAP_PROP_FPS) or 30; w, h = int(cap.get(3)), int(cap.get(4))
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{w}x{h}', '-r', str(fps), '-i', '-',
                      '-c:v', 'libx264', '-crf', '14', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
def at(track, t):
    ks = track["keys"]
    if t < ks[0][0] or t > ks[-1][0]: return None
    ts = [k[0] for k in ks]; return np.interp(t, ts, [k[1] for k in ks]), np.interp(t, ts, [k[2] for k in ks])
def sticker(img, x, y, r):
    d = int(r * 2.3) // 2 * 2; s = cv2.resize(STK, (d, d), interpolation=cv2.INTER_AREA)
    x0, y0 = int(round(x - d / 2)), int(round(y - d / 2)); X0, Y0 = max(0, x0), max(0, y0); X1, Y1 = min(w, x0 + d), min(h, y0 + d)
    if X1 <= X0 or Y1 <= Y0: return
    sc = s[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0].astype(np.float32); al = sc[..., 3:4] / 255.0
    img[Y0:Y1, X0:X1] = (sc[..., :3] * al + img[Y0:Y1, X0:X1] * (1 - al)).astype(np.uint8)
def blur(img, x, y, rx, ry):
    m = np.zeros((h, w), np.uint8); cv2.ellipse(m, (int(x), int(y)), (int(rx), int(ry)), 0, 0, 360, 255, -1, cv2.LINE_AA)
    m = cv2.GaussianBlur(m, (0, 0), 5)[..., None] / 255.0
    sm = cv2.resize(cv2.resize(img, (w // 28, h // 28), interpolation=cv2.INTER_AREA), (w, h), interpolation=cv2.INTER_LINEAR)
    sm = cv2.GaussianBlur(sm, (0, 0), 6)
    img[:] = (sm * m + img * (1 - m)).astype(np.uint8)
i = 0
while True:
    ok, f = cap.read()
    if not ok: break
    t = i / fps
    for b in K.get("blurs", []):
        q = at(b, t)
        if q: blur(f, q[0], q[1], b["rx"], b["ry"])
    for s in K.get("stickers", []):
        q = at(s, t)
        if q: sticker(f, q[0], q[1], s["r"])
    p.stdin.write(f.tobytes()); i += 1
p.stdin.close(); p.wait(); print('ok', i)
