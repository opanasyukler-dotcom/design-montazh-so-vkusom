import sys, json, subprocess, numpy as np, cv2
# usage: python3 nipple_refine.py SRC.mp4 HAND_KEYS.json OUT.json [search radius px] (used for anon_flr2_keys.json nipple tracks)
# refine hand keys of a nipple track: per frame, the centre of the dark areola near the interpolated hand key; out: keys every 0.1 s
src, keysjs, out = sys.argv[1], sys.argv[2], sys.argv[3]; R = int(sys.argv[4]) if len(sys.argv) > 4 else 40
k = np.array(json.loads(open(keysjs).read()), float); a, b = k[0, 0], k[-1, 0]
W, H, FPS = 1080, 1920, 30
raw = subprocess.run(["ffmpeg","-v","error","-ss",f"{a:.3f}","-to",f"{b+0.05:.3f}","-i",src,"-vf",f"scale={W}:{H},fps={FPS}","-f","rawvideo","-pix_fmt","gray","-"],capture_output=True).stdout
fr = np.frombuffer(raw,np.uint8).reshape(-1,H,W)
pts = []
for i, g in enumerate(fr):
    t = a + i / FPS
    if t > b + 1e-6: break
    hx, hy = np.interp(t, k[:,0], k[:,1]), np.interp(t, k[:,0], k[:,2])
    x0, y0 = int(max(0, hx-R-30)), int(max(0, hy-R-30)); x1, y1 = int(min(W, hx+R+30)), int(min(H, hy+R+30))
    reg = cv2.GaussianBlur(g[y0:y1, x0:x1].astype(np.float32), (0,0), 4)
    bg = cv2.GaussianBlur(reg, (0,0), 20)
    sc = bg - reg
    yy, xx = np.mgrid[y0:y1, x0:x1]; d = np.hypot(xx-hx, yy-hy)
    sc[d > R] = -1e9; sc -= d * 0.08
    j = np.unravel_index(np.argmax(sc), sc.shape)
    if sc[j] > 6: pts.append([t, float(xx[j]), float(yy[j]), 1])
    else: pts.append([t, hx, hy, 0])
p = np.array(pts)
for c in (1, 2):                                  # median over 5 frames, then a light moving average
    m = np.array([np.median(p[max(0,i-2):i+3, c]) for i in range(len(p))])
    p[:, c] = np.convolve(np.pad(m, 1, mode="edge"), np.ones(3)/3, "valid")
ts = np.arange(a, b + 1e-6, 0.1); ts = np.append(ts, b) if ts[-1] < b - 0.01 else ts
res = [[round(float(t),3), round(float(np.interp(t, p[:,0], p[:,1]))), round(float(np.interp(t, p[:,0], p[:,2])))] for t in ts]
json.dump(res, open(out, "w")); print(len(res), "keys,", int(p[:,3].sum()), "/", len(p), "frames found")
