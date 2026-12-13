"""3D-look face in profile (looking right), sculpted mannequin style on a dark backdrop.

Coordinates in mm: origin near the pupil, x forward (towards the nose), y down.
The under-eye region follows the same state as bleph_illus (age / rem / rep / lipo / exc):
fat bag, tear-trough groove, hollow above the rim and cheek volume change the height field.

render(state, view_mm=(x0, y0, x1, y1), px_w) -> RGB float32, mm->px function
"""
import math
import numpy as np, cv2
import bleph_illus as BI

LIGHT = np.float32([0.42, -0.55, 0.72]); LIGHT /= np.linalg.norm(LIGHT)
HALF = LIGHT + np.float32([0, 0, 1]); HALF /= np.linalg.norm(HALF)
FILL = np.float32([-0.6, 0.1, 0.8]); FILL /= np.linalg.norm(FILL)

# anterior silhouette (forehead -> chin -> under chin), mm
PROFILE = [(-6, -95), (2, -78), (8, -58), (11.5, -40), (13, -27), (13, -21), (11, -14), (10, -10), (11.5, -4), (15, 5), (19.5, 14),
           (24.5, 23), (28.5, 29), (29.8, 32), (28.6, 35.2), (24.5, 37.8), (20, 40.2), (18.6, 42.5), (20.5, 47), (24.2, 53), (23.8, 56.5),
           (20.8, 59.8), (22.6, 62.5), (23.4, 66), (20, 71.5), (14, 76.5), (13, 80), (15.2, 87), (15.2, 93), (12, 99), (4, 104),
           (-10, 107), (-25, 111), (-32, 125), (-34, 150)]
HAIRLINE = [(14, -95), (6.5, -60), (-2, -52), (-14, -47), (-24, -40), (-30, -26), (-33, -10), (-37, 6), (-42, 22), (-50, 38),
            (-70, 50), (-120, 50), (-120, -95)]


def smooth_path(pts, n=8):
    p = np.float32(pts); p = np.vstack([p[0], p, p[-1]]); out = []
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(p[-2]); return np.float32(out)


def face_state(st):
    st = dict(dict(age=0.0, rem=0.0, rep=0.0, lipo=0.0, exc=0.0), **st)
    a, r, p, l, e = st["age"], st["rem"], st["rep"], st["lipo"], st["exc"]
    bag = a * (1 - r) * (1 - 0.8 * p)
    groove = max(0.0, a * (1 - 0.55 * p) * (1 - 0.6 * l) + 0.6 * r)
    hollow = r
    cheek = 1 - 0.55 * a + 0.5 * a * l
    lax = a * (1 - e)
    return bag, groove, hollow, cheek, lax


def render(st, view=(-62, -58, 44, 92), px_w=440):
    x0, y0, x1, y1 = view; s = px_w / (x1 - x0); w = int(px_w); h = int(round((y1 - y0) * s))
    P = lambda pts: np.stack([(np.float32(pts)[:, 0] - x0) * s, (np.float32(pts)[:, 1] - y0) * s], 1)
    X, Y = np.meshgrid(np.arange(w) / s + x0, np.arange(h) / s + y0)
    X = X.astype(np.float32); Y = Y.astype(np.float32)
    bag, groove, hollow, cheek, lax = face_state(st)

    # silhouette mask (supersampled)
    sil = smooth_path(PROFILE)
    poly = np.vstack([sil, [(-200, 150), (-200, -95)]])
    ss = 3; m = np.zeros((h * ss, w * ss), np.uint8)
    cv2.fillPoly(m, [np.int32(P(poly) * ss * 16)], 255, cv2.LINE_AA, shift=4)
    mask = cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255

    # height field (mm): rounded off towards the silhouette + sculpted features
    D = cv2.distanceTransform((mask > 0.5).astype(np.uint8), cv2.DIST_L2, cv2.DIST_MASK_PRECISE) / s
    R = 22.0; t = np.clip(D / R, 0, 1); Hh = R * np.sqrt(1 - (1 - t) ** 2)

    def G(cx, cy, sx, sy, amp, rot=0.0):
        c, si = math.cos(rot), math.sin(rot); dx, dy = X - cx, Y - cy
        u, v = c * dx + si * dy, -si * dx + c * dy
        return amp * np.exp(-(u / sx) ** 2 - (v / sy) ** 2)

    def line_g(pts, width, amp):
        p = smooth_path(pts, 12); acc = np.full_like(X, 1e9)
        for (ax, ay), (bx, by) in zip(p[:-1], p[1:]):
            vx, vy = bx - ax, by - ay; L2 = vx * vx + vy * vy + 1e-6
            tt = np.clip(((X - ax) * vx + (Y - ay) * vy) / L2, 0, 1)
            acc = np.minimum(acc, (X - ax - tt * vx) ** 2 + (Y - ay - tt * vy) ** 2)
        return amp * np.exp(-acc / width ** 2)

    F = np.zeros_like(X)
    F += G(3, -19, 15, 5, 1.4, -0.15)                 # brow ridge
    F += G(-4, -6, 11, 7, -4.5)                       # orbit / eye socket
    F += G(-2, -2, 7.5, 5.5, 3.2)                     # eyeball under the lids
    F += G(-25, -12, 12, 14, -1.0)                    # temple
    F += G(-14, 16, 16, 8, 2.0, -0.2)                 # cheekbone
    F += G(1, 22, 13, 12, 4.5 * cheek)                # malar / cheek mound
    F += G(-1, 7.8, 8.5, 4.2, 2.4 * bag)                # lower-lid fat bag
    F += G(-2, 5, 8, 4, -2.6 * hollow)                # hollowed lid
    F += line_g([(8, 9.5), (3, 12.5), (-4, 13.5), (-11, 12)], 3.6, -1.9 * groove)   # tear trough / lid-cheek junction
    F += line_g([(2, 3), (-6, 3.5)], 1.2, -0.7 * lax) + line_g([(3, 5.5), (-6, 6)], 1.2, -0.6 * lax)  # fine lid wrinkles
    F += line_g([(18, 43), (15, 50), (14, 58)], 2.4, -1.6)       # nasolabial fold
    F += G(14, 35, 5.5, 4.0, 2.4)                     # nasal ala
    F += line_g([(9.5, 33.5), (14, 30.5), (18.5, 33.5), (17.5, 39)], 1.0, -1.4)  # alar crease
    F += G(19.5, 55, 5.5, 3.8, 2.0) + G(18.5, 65, 5.5, 3.8, 2.4)  # lips
    F += G(10, 89, 9, 8, 2.5)                         # chin
    F += line_g([(-44, 20), (-42, 55), (-30, 85), (-12, 100)], 6, 1.5)  # jaw line
    F += G(-48, 30, 10, 25, -1.2)
    Hh = (Hh + F * np.clip(D / 6, 0, 1)) * mask
    Hh = cv2.GaussianBlur(Hh.astype(np.float32), (0, 0), 0.6 * s)

    # shading
    Hp = (Hh * s).astype(np.float32)
    gx = cv2.Sobel(Hp, cv2.CV_32F, 1, 0, ksize=5) / 48; gy = cv2.Sobel(Hp, cv2.CV_32F, 0, 1, ksize=5) / 48
    n = np.stack([-gx, -gy, np.ones_like(Hp)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    dif = np.clip(n @ LIGHT, 0, 1); fil = np.clip(n @ FILL, 0, 1); spc = np.clip(n @ HALF, 0, 1) ** 24
    rim = np.clip(1 - n[..., 2], 0, 1) ** 2

    rng_n = BI.noise(h, w, 2.5 * s, 9); big = BI.noise(h, w, 18 * s, 10)
    skin = np.float32([0.86, 0.64, 0.53]) * (0.97 + 0.04 * rng_n[..., None])
    blush = np.exp(-((X - 2) / 16) ** 2 - ((Y - 26) / 12) ** 2)[..., None]
    skin = skin * (1 - 0.18 * blush) + np.float32([0.88, 0.52, 0.47]) * 0.18 * blush
    lips = (np.exp(-((X - 19) / 5) ** 2 - ((Y - 60) / 6.5) ** 2) * (X > 12))[..., None]
    skin = skin * (1 - 0.55 * lips) + np.float32([0.76, 0.40, 0.40]) * 0.55 * lips
    under = (np.exp(-((X + 1) / 9) ** 2 - ((Y - 11) / 3.5) ** 2) * (0.25 * groove + 0.2 * hollow))[..., None]
    skin = skin * (1 - under) + np.float32([0.55, 0.38, 0.40]) * under       # darker circles with a groove / hollow
    col = skin * (0.30 + 0.72 * dif[..., None] + 0.16 * fil[..., None]) + 0.22 * spc[..., None] * (0.6 + 0.4 * big[..., None])
    col += np.float32([0.25, 0.08, 0.04]) * 0.35 * (1 - dif[..., None]) * 0.6          # warm bounce in the shadows
    col += np.float32([0.55, 0.70, 0.95]) * 0.22 * rim[..., None]                        # cool rim light

    # eye in profile: lid margins, cornea, iris edge-on, lashes, brow
    ov = np.zeros((h * ss, w * ss, 4), np.uint8)
    def pl(pts, c, wd, a=255):
        cv2.polylines(ov, [np.int32(P(smooth_path(pts, 10)) * ss * 16)], False, tuple(int(v * 255) for v in c) + (a,),
                      max(1, int(wd * s * ss)), cv2.LINE_AA, shift=4)
    eye_open = [(-6.5, -0.2), (-2, -2.6), (2.5, -3.4), (4.6, -1.6), (4.4, 1.0), (1.5, 2.0), (-3, 1.0), (-6.5, -0.2)]
    cv2.fillPoly(ov, [np.int32(P(smooth_path(eye_open, 8)) * ss * 16)], (226, 220, 216, 255), cv2.LINE_AA, shift=4)
    cv2.fillPoly(ov, [np.int32(P(smooth_path([(2.9, -3.1), (4.0, -2.5), (4.5, -0.6), (4.0, 1.2), (3.0, 1.7), (2.6, -0.6), (2.9, -3.1)], 8)) * ss * 16)],
                 (52, 80, 100, 255), cv2.LINE_AA, shift=4)
    pl([(-6.5, -0.3), (-2, -2.9), (2.5, -3.8), (4.9, -1.6)], (0.33, 0.20, 0.18), 0.5)     # upper lid margin
    pl([(-6.5, -0.1), (-3, 1.3), (1.5, 2.3), (4.6, 1.1)], (0.55, 0.32, 0.30), 0.35)        # lower lid margin
    pl([(-8, -2.4), (-3, -6.2), (3, -6.4), (6.5, -3.6)], (0.45, 0.28, 0.25), 0.35, 150)  # upper lid crease
    for k in range(9):
        bx = -2.5 + k * 0.85; by = -3.3 - 0.12 * k
        pl([(bx, by), (bx + 2.2, by - 1.4), (bx + 3.6, by - 3.2)], (0.10, 0.07, 0.06), 0.22)
    for k in range(5):
        bx = -1 + k * 1.1
        pl([(bx, 2.1), (bx + 1.2, 3.0), (bx + 1.9, 4.0)], (0.12, 0.08, 0.07), 0.15, 200)
    rng = np.random.default_rng(4)
    for k in range(60):                                                                  # brow hairs (thin, arched)
        u = rng.uniform(0, 1); bx = -13 + 22 * u; by = -15.5 - 3.2 * math.sin(math.pi * min(u / 0.7, 1) * 0.5 + (u > 0.7) * (u - 0.7) * 2) + rng.normal(0, 0.35)
        th = 1.0 - 0.6 * abs(u - 0.35)
        pl([(bx, by), (bx + 1.4, by - 0.45), (bx + 2.6, by - 0.2)], (0.28, 0.19, 0.14), 0.15 * th, 190)
    ova = cv2.resize(ov, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    # cornea gloss
    spot = np.exp(-((X - 4.0) / 0.6) ** 2 - ((Y + 1.5) / 0.5) ** 2)[..., None]
    col = col * (1 - ova[..., 3:]) + ova[..., :3] * ova[..., 3:] * (0.55 + 0.5 * dif[..., None])
    col += spot * 0.9 * ova[..., 3:]

    # hair, pulled back: dark chestnut, strands flowing backwards
    hm = np.zeros((h * ss, w * ss), np.uint8)
    cv2.fillPoly(hm, [np.int32(P(smooth_path(HAIRLINE, 6)) * ss * 16)], 255, cv2.LINE_AA, shift=4)
    hmask = cv2.GaussianBlur(cv2.resize(hm, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255, (0, 0), 0.5 * s)
    Dh = cv2.distanceTransform((hmask > 0.5).astype(np.uint8), cv2.DIST_L2, cv2.DIST_MASK_PRECISE) / s
    warp = BI.noise(h, w, 14 * s, 12) * 9
    ang = np.arctan2(Y + 70, X + 10) * 0.0 + 0.35
    u = (X * math.sin(0.35) - Y * math.cos(0.35)) + warp
    strands = 0.5 + 0.5 * np.sin(u * 2.4 + BI.noise(h, w, 1.2 * s, 13) * 4)
    Hhair = (6 * np.sqrt(1 - (1 - np.clip(Dh / 6, 0, 1)) ** 2) + 0.25 * strands).astype(np.float32) * s
    hx = cv2.Sobel(Hhair, cv2.CV_32F, 1, 0, ksize=5) / 48; hy = cv2.Sobel(Hhair, cv2.CV_32F, 0, 1, ksize=5) / 48
    nh = np.stack([-hx, -hy, np.ones_like(Hhair)], -1); nh /= np.linalg.norm(nh, axis=-1, keepdims=True)
    dh = np.clip(nh @ LIGHT, 0, 1)[..., None]; sh_ = (np.clip(nh @ HALF, 0, 1) ** 40)[..., None]
    hc = np.float32([0.25, 0.15, 0.10]) * (0.35 + 0.8 * dh) * (0.8 + 0.3 * strands[..., None]) + np.float32([0.55, 0.42, 0.32]) * 0.35 * sh_
    hshadow = cv2.GaussianBlur(hmask, (0, 0), 2.5 * s)
    col = col * (1 - 0.35 * (hshadow * (1 - hmask))[..., None])
    col = col * (1 - hmask[..., None]) + hc * hmask[..., None]

    # backdrop, fade the back of the head into it
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    bg = (np.float32(BI.BG_TOP) * (1 - yy) + np.float32(BI.BG_BOT) * yy) * np.ones((1, w, 1), np.float32)
    fade = np.clip((X - x0 - 4) / 30, 0, 1) * np.clip((Y - y0 + 2) / 22, 0, 1) * np.clip((y1 - Y) / 14, 0, 1)
    al = (mask * fade)[..., None]
    out = bg * (1 - al) + np.clip(col, 0, 1) * al
    return np.clip(out, 0, 1), (lambda pts: P(pts))
