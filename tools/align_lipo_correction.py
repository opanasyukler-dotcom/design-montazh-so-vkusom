import cv2, numpy as np, sys
D = sys.argv[1]; W, H = 1080, 1920
def mask(im, w=270):
    s = w / im.shape[1]; sm = cv2.resize(im, (w, int(im.shape[0] * s)), interpolation=cv2.INTER_AREA)
    hsv = cv2.cvtColor(sm, cv2.COLOR_BGR2HSV); m = ((hsv[..., 2] > 75)).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)); m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    return m.astype(np.float32), s
def shoulder(m):
    w = m.sum(1); mx = w.max(); return int(np.argmax(w > 0.42 * m.shape[1]))
out = {}
for ang in ("front", "34", "side"):
    a = cv2.imread(f"{D}/col/do_{ang}.png"); b = cv2.imread(f"{D}/col/po_{ang}.png")
    ma, sa = mask(a); mb, sb = mask(b)
    ya = shoulder(ma); y1 = ya + int(0.42 * ma.shape[0])          # shoulders → upper thighs
    band = np.zeros_like(ma); band[ya:y1] = 1
    best = (-1, None)
    for s in np.arange(0.75, 1.45, 0.01):
        for ty in range(-140, 141, 3):
            for tx in range(-60, 61, 3):
                M = np.float32([[s, 0, tx], [0, s, ty]]); wb = cv2.warpAffine(mb, M, (ma.shape[1], ma.shape[0]))
                i = (wb * ma * band).sum(); u = ((wb + ma) > 0).astype(np.float32)[band > 0].sum(); v = i / u
                if v > best[0]: best = (v, (s, tx, ty))
        pass
    v, (s, tx, ty) = best
    # coarse result in mask space of a → map po full-res onto do full-res: x_a = (s*x_b*sb + tx)/sa
    k = s * sb / sa; ox, oy = tx / sa, ty / sa
    out[ang] = (k, ox, oy, ya / sa, y1 / sa); print(ang, round(v, 3), round(s, 3), tx, ty, "shoulder do row", int(ya / sa))
np.save(f"{D}/_work/align.npy", out, allow_pickle=True)
