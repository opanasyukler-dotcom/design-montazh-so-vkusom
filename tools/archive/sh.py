# sh.py video out.jpg step cols [t0 t1] [scale]  — frames with a light 100 px grid, source coordinates
import sys, cv2, numpy as np
v, out, step, cols = sys.argv[1], sys.argv[2], float(sys.argv[3]), int(sys.argv[4])
cap = cv2.VideoCapture(v); fps = cap.get(5); n = cap.get(7); d = n / fps
t0 = float(sys.argv[5]) if len(sys.argv) > 5 else 0; t1 = float(sys.argv[6]) if len(sys.argv) > 6 else d - 0.05
sc = float(sys.argv[7]) if len(sys.argv) > 7 else 0.4
Y0 = int(sys.argv[8]) if len(sys.argv) > 8 else 0; Y1 = int(sys.argv[9]) if len(sys.argv) > 9 else 99999
tiles = []; t = t0
while t <= t1 + 1e-6:
    cap.set(cv2.CAP_PROP_POS_FRAMES, int(round(t * fps))); ok, f = cap.read()
    if not ok: break
    h, w = f.shape[:2]
    for x in range(100, w, 100): cv2.line(f, (x, 0), (x, h), (0, 255, 255), 1)
    for y in range(100, h, 100): cv2.line(f, (0, y), (w, y), (0, 255, 255), 1)
    f = f[Y0:Y1]
    f = cv2.resize(f, None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA)
    for x in range(100, w, 200): cv2.putText(f, str(x), (int(x * sc) + 2, 12), 0, 0.35, (0, 0, 255), 1)
    for y in range((Y0 // 100 + 1) * 100, min(h, Y1), 100): cv2.putText(f, str(y), (2, int((y - Y0) * sc) - 2), 0, 0.35, (0, 0, 255), 1)
    cv2.putText(f, f"{t:.1f}", (4, f.shape[0] - 6), 0, 0.7, (255, 0, 255), 2)
    tiles.append(f); t += step
while len(tiles) % cols: tiles.append(np.zeros_like(tiles[0]))
rows = [np.hstack(tiles[i:i + cols]) for i in range(0, len(tiles), cols)]
cv2.imwrite(out, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 85])
