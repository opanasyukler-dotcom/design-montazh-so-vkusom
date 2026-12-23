"""Clinic stickers on the nipples, soft blur over the patient's face and groin, along hand-placed keys.
usage: python3 tools/censor_keys.py SRC OUT KEYS.json STICKER.png [DENSE_OUT.json]
KEYS.json: {"stickers": [{"r": 16, "keys": [[t, x, y], ...]}],
            "blurs":    [{"rx": 40, "ry": 46, "keys": [[t, x, y], ...]}]}      (faces and the groin)
Coordinates are the source's pixels. Each sticker is first refined frame by frame: around the position the keys give,
the patch seen at the nearest key is searched for (±SEARCH px) and the best match is taken when it is clear; the path is
then smoothed and written out as keys every 0.1 s (DENSE_OUT), which is what gets drawn. Nothing is drawn outside a
track's first..last key."""
import sys, json, subprocess, cv2, numpy as np
src, out, keys_path, png = sys.argv[1:5]
dense_out = sys.argv[5] if len(sys.argv) > 5 else None
K = json.load(open(keys_path)); STK = cv2.imread(png, cv2.IMREAD_UNCHANGED)
cap = cv2.VideoCapture(src); fps = cap.get(cv2.CAP_PROP_FPS) or 30; w, h = int(cap.get(3)), int(cap.get(4))
N = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); SEARCH, HALF = 10, 13
def interp(ks, t):
    if t < ks[0][0] - 1e-6 or t > ks[-1][0] + 1e-6: return None
    ts = [k[0] for k in ks]; return float(np.interp(t, ts, [k[1] for k in ks])), float(np.interp(t, ts, [k[2] for k in ks]))
def gray(f): return cv2.GaussianBlur(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (3, 3), 0)
def patch(g, x, y, r):
    x, y = int(round(x)), int(round(y))
    if x - r < 0 or y - r < 0 or x + r + 1 > w or y + r + 1 > h: return None
    return g[y - r:y + r + 1, x - r:x + r + 1]
# templates: the patch at every key of every sticker
tmpl = []
for s in K.get("stickers", []):
    row = []
    for t, x, y in s["keys"]:
        cap.set(cv2.CAP_PROP_POS_FRAMES, round(t * fps)); ok, f = cap.read()
        row.append(patch(gray(f), x, y, HALF) if ok else None)
    tmpl.append(row)
# pass 1: refine every sticker on every frame
paths = [dict() for _ in K.get("stickers", [])]
cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
for i in range(N):
    ok, f = cap.read()
    if not ok: break
    t = i / fps; g = None
    for j, s in enumerate(K.get("stickers", [])):
        q = interp(s["keys"], t)
        if q is None: continue
        ts = [k[0] for k in s["keys"]]; n = int(np.argmin([abs(t - a) for a in ts])); T = tmpl[j][n]
        x, y = q
        if T is not None and abs(t - ts[n]) > 0.5 / fps:
            g = gray(f) if g is None else g
            win = patch(g, x, y, HALF + SEARCH)
            if win is not None:
                res = cv2.matchTemplate(win, T, cv2.TM_CCOEFF_NORMED); _, mv, _, ml = cv2.minMaxLoc(res)
                if mv > 0.6: x, y = x - SEARCH + ml[0], y - SEARCH + ml[1]
        paths[j][i] = (x, y)
# smooth (5 frames), then keys every 0.1 s
dense = {"stickers": [], "blurs": K.get("blurs", [])}
for j, s in enumerate(K.get("stickers", [])):
    fr = sorted(paths[j]); xs = np.array([paths[j][k] for k in fr]); ks = []
    if not len(fr): continue
    sm = np.array([xs[max(0, a - 2):a + 3].mean(0) for a in range(len(fr))])
    step = max(1, round(fps / 10)); idx = list(range(0, len(fr), step))
    if idx[-1] != len(fr) - 1: idx.append(len(fr) - 1)
    for a in idx: ks.append([round(fr[a] / fps, 3), round(float(sm[a][0]), 1), round(float(sm[a][1]), 1)])
    dense["stickers"].append({"r": s["r"], "keys": ks})
if dense_out:
    with open(dense_out, "w") as fo:
        fo.write('{"stickers": [\n' + ',\n'.join('  {"r": %s, "keys": %s}' % (d["r"], json.dumps(d["keys"])) for d in dense["stickers"]) +
                 '\n ],\n "blurs": [\n' + ',\n'.join('  ' + json.dumps(b) for b in dense["blurs"]) + '\n ]}\n')
# pass 2: draw
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{w}x{h}', '-r', str(fps), '-i', '-',
                      '-c:v', 'libx264', '-crf', '14', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
def sticker(img, x, y, r):
    d = int(r * 2.3) // 2 * 2; s = cv2.resize(STK, (d, d), interpolation=cv2.INTER_AREA)
    x0, y0 = int(round(x - d / 2)), int(round(y - d / 2)); X0, Y0 = max(0, x0), max(0, y0); X1, Y1 = min(w, x0 + d), min(h, y0 + d)
    if X1 <= X0 or Y1 <= Y0: return
    sc = s[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0].astype(np.float32); al = sc[..., 3:4] / 255.0
    img[Y0:Y1, X0:X1] = (sc[..., :3] * al + img[Y0:Y1, X0:X1] * (1 - al)).astype(np.uint8)
def blur(img, x, y, rx, ry):
    m = np.zeros((h, w), np.uint8); cv2.ellipse(m, (int(x), int(y)), (int(rx), int(ry)), 0, 0, 360, 255, -1, cv2.LINE_AA)
    m = cv2.GaussianBlur(m, (0, 0), 6)[..., None] / 255.0
    sm = cv2.resize(cv2.resize(img, (w // 16, h // 16), interpolation=cv2.INTER_AREA), (w, h), interpolation=cv2.INTER_LINEAR)
    sm = cv2.GaussianBlur(sm, (0, 0), 14)
    img[:] = (sm * m + img * (1 - m)).astype(np.uint8)
cap.set(cv2.CAP_PROP_POS_FRAMES, 0); i = 0
while True:
    ok, f = cap.read()
    if not ok: break
    t = i / fps
    for b in dense["blurs"]:
        q = interp(b["keys"], t)
        if q: blur(f, q[0], q[1], b["rx"], b["ry"])
    for s in dense["stickers"]:
        q = interp(s["keys"], t)
        if q: sticker(f, q[0], q[1], s["r"])
    p.stdin.write(f.tobytes()); i += 1
p.stdin.close(); p.wait(); print('ok', i)
