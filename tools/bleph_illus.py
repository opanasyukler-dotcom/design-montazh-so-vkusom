"""3D-look medical illustration: sagittal section of the lower eyelid / orbit / cheek (face looks right).

Every tissue is a 2D shape in scene units (1000 x 760); each is turned into a height field (rounded "dome" profile,
or bubbly lobules for fat), lit with diffuse + specular + soft shadows -> a sculpted, rendered look.
The anatomy is parametric so the same scene can morph:
    age   0 young  -> 1 aged (fat pads bulge, cheek volume drops and descends, trough deepens, skin laxity)
    rem   excessive fat removal (septum retracts, lobules shrink, hollow above the rim)
    rep   fat repositioning (part of the orbital fat moved over the rim into the trough)
    lipo  lipofilling (volume added to the trough and the cheek)
    exc   skin excision (lid skin laxity removed)

render(state, view=(x0, y0, x1, y1), px_w=...) -> (RGB float32 HxWx3, anchors dict in output px)
"""
import math
import numpy as np, cv2

LIGHT = np.float32([-0.45, -0.62, 0.64]); LIGHT /= np.linalg.norm(LIGHT)
HALF = LIGHT + np.float32([0, 0, 1]); HALF /= np.linalg.norm(HALF)

C_BONE, C_BONE2 = (0.90, 0.84, 0.72), (0.80, 0.72, 0.58)
C_FAT, C_FAT2 = (0.98, 0.76, 0.30), (0.93, 0.62, 0.18)
C_MUS, C_MUS2 = (0.70, 0.22, 0.21), (0.55, 0.14, 0.15)
C_SKIN, C_DERM = (0.90, 0.66, 0.54), (0.95, 0.80, 0.70)
C_SCLERA, C_IRIS = (0.95, 0.94, 0.92), (0.24, 0.40, 0.52)
C_FASCIA = (0.96, 0.90, 0.84)
BG_TOP, BG_BOT = (0.075, 0.13, 0.20), (0.035, 0.065, 0.11)

GLOBE = (440.0, 280.0, 175.0)
CORNEA = (548.0, 280.0, 88.0)


def lerp(a, b, t): return a + (b - a) * t


def ease(t):
    t = min(max(t, 0.0), 1.0); return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ anatomy (scene units)
def septum_mid(st):
    x = 618 + 50 * st["age"]
    x = lerp(x, 596, st["rem"])
    x = lerp(x, 630, st["rep"])
    return x


def bez(p0, p1, p2, n=40):
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 2 * np.float32(p0) + 2 * (1 - t) * t * np.float32(p1) + t * t * np.float32(p2)


YS = np.linspace(338, 760, 300)


def base_x(st):
    """inner support of the lower lid / cheek soft tissue: tarsus -> septum -> anterior maxilla"""
    sep = bez((628, 400), (septum_mid(st), 445), (614, 488))
    bone_y = np.float32([488, 515, 580, 660, 760]); bone_x = np.float32([614, 610, 598, 590, 592])
    ys = np.concatenate([[338, 400], sep[1:, 1], bone_y[1:]]); xs = np.concatenate([[626, 628], sep[1:, 0], bone_x[1:]])
    x = np.interp(YS, ys, xs)
    k = np.exp(-np.arange(-12, 13) ** 2 / 30.0); k /= k.sum()
    xp = np.pad(x, 12, mode="edge"); return np.convolve(xp, k, mode="valid")


def g(y, c, w): return np.exp(-((y - c) / w) ** 2)


def sst(t): return t * t * (3 - 2 * t)


def ramp(y, a, b): return np.clip((y - a) / (b - a), 0, 1)


def layers(st):
    """cumulative outer offsets (scene units, +x) of: soof, repositioned fat, muscle, malar fat, skin"""
    a, y = st["age"], YS
    soof = lerp(46, 32, a) * ramp(y, 494, 580)
    rep = 30 * g(y, 506, 28) * st["rep"]
    mus = (22 + 6 * g(y, 505, 45)) * (1 - 0.5 * ramp(y, 660, 760)) * lerp(1, 0.85, a)
    young_mal = 112 * sst(ramp(y, 470, 660)) - 10 * ramp(y, 680, 760)
    aged_mal = 58 * sst(ramp(y, 545, 700)) + 34 * g(y, 735, 45)
    mal = lerp(lerp(young_mal, aged_mal, a), young_mal + 6 * g(y, 520, 40), 0.9 * st["lipo"])   # lipofilling restores volume
    lax = a * (1 - st["exc"])
    skin = 18 + 4 * np.sin((y - 350) / 9.0) * lax * g(y, 425, 50) + 10 * lax * g(y, 474, 22)
    c1 = soof; c2 = c1 + rep; c3 = c2 + mus; c4 = c3 + mal; c5 = c4 + skin
    return [c1, c2, c3, c4, c5]


def upper_outline():
    ys = np.linspace(0, 222, 120)
    xs = np.interp(ys, [0, 70, 120, 150, 180, 222], [700, 690, 660, 642, 648, 640])
    return ys, xs


# ------------------------------------------------------------------ raster helpers
class Canvas:
    def __init__(self, view, px_w):
        self.x0, self.y0, x1, y1 = view
        self.s = px_w / (x1 - self.x0)
        self.w, self.h = int(px_w), int(round((y1 - self.y0) * self.s))
        yy = np.linspace(0, 1, self.h, dtype=np.float32)[:, None, None]
        self.img = (np.float32(BG_TOP) * (1 - yy) + np.float32(BG_BOT) * yy) * np.ones((1, self.w, 1), np.float32)
        r = np.hypot(*np.meshgrid(np.linspace(-1, 1, self.w), np.linspace(-1, 1, self.h)))
        self.img *= (1 - 0.35 * np.clip(r - 0.4, 0, 1))[..., None]
        self.occ = np.zeros((self.h, self.w), np.float32)

    def P(self, pts):
        p = np.float32(pts); return np.stack([(p[:, 0] - self.x0) * self.s, (p[:, 1] - self.y0) * self.s], 1)

    def mask_poly(self, pts, ss=2):
        m = np.zeros((self.h * ss, self.w * ss), np.uint8)
        cv2.fillPoly(m, [np.int32(self.P(pts) * ss * 16)], 255, cv2.LINE_AA, shift=4)
        return cv2.resize(m, (self.w, self.h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255

    def mask_circle(self, cx, cy, r, ss=2):
        m = np.zeros((self.h * ss, self.w * ss), np.uint8)
        (px, py), = self.P([(cx, cy)])
        cv2.circle(m, (int(px * ss * 16), int(py * ss * 16)), int(r * self.s * ss * 16), 255, -1, cv2.LINE_AA, shift=4)
        return cv2.resize(m, (self.w, self.h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255


def noise(h, w, scale, seed):
    rng = np.random.default_rng(seed)
    n = rng.random((max(2, int(h / scale)) + 2, max(2, int(w / scale)) + 2)).astype(np.float32)
    return cv2.resize(n, (w, h), interpolation=cv2.INTER_CUBIC)


def dome(mask, radius_px):
    m8 = (mask > 0.5).astype(np.uint8)
    D = cv2.distanceTransform(m8, cv2.DIST_L2, 5).astype(np.float32)
    t = np.clip(D / max(radius_px, 1), 0, 1)
    return radius_px * np.sqrt(1 - (1 - t) ** 2)


def lobules(cv, mask, spacing, rmin, rmax, seed, shrink=1.0):
    """bubbly fat: max of spheres on a jittered hex grid (scene coords so they do not swim), clipped by mask"""
    rng = np.random.default_rng(seed)
    H = np.zeros((cv.h, cv.w), np.float32); ID = np.zeros((cv.h, cv.w), np.float32)
    ys_, xs_ = np.nonzero(mask > 0.02)
    if len(ys_) == 0: return H, ID
    bx0, bx1, by0, by1 = xs_.min(), xs_.max(), ys_.min(), ys_.max()
    sx0 = (bx0 / cv.s + cv.x0); sy0 = (by0 / cv.s + cv.y0); sx1 = bx1 / cv.s + cv.x0; sy1 = by1 / cv.s + cv.y0
    gx0 = math.floor(sx0 / spacing) - 1; gy0 = math.floor(sy0 / (spacing * 0.87)) - 1
    for j in range(gy0, int(sy1 / (spacing * 0.87)) + 2):
        for i in range(gx0, int(sx1 / spacing) + 2):
            rr = np.random.default_rng((seed * 7919 + i * 104729 + j * 1299709) & 0xFFFFFFFF)
            cx = (i + 0.5 * (j & 1)) * spacing + rr.uniform(-0.25, 0.25) * spacing
            cy = j * spacing * 0.87 + rr.uniform(-0.25, 0.25) * spacing
            r = rr.uniform(rmin, rmax) * shrink * cv.s
            (px, py), = cv.P([(cx, cy)])
            x0, x1 = int(max(px - r, 0)), int(min(px + r + 1, cv.w)); y0, y1 = int(max(py - r, 0)), int(min(py + r + 1, cv.h))
            if x1 <= x0 or y1 <= y0: continue
            X, Y = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1))
            hh = np.sqrt(np.clip(r * r - (X - px) ** 2 - (Y - py) ** 2, 0, None)).astype(np.float32)
            sub = H[y0:y1, x0:x1]; upd = hh > sub
            sub[upd] = hh[upd]; ID[y0:y1, x0:x1][upd] = rr.random()
    return H * (mask > 0.02), ID


def light(H, albedo, kd=0.75, amb=0.32, ks=0.35, shin=28, scale=1.0):
    H = H.astype(np.float32)
    gx = cv2.Sobel(H, cv2.CV_32F, 1, 0, ksize=3) / 8 * scale
    gy = cv2.Sobel(H, cv2.CV_32F, 0, 1, ksize=3) / 8 * scale
    n = np.stack([-gx, -gy, np.ones_like(H)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    diff = np.clip(n @ LIGHT, 0, 1)[..., None]
    spec = (np.clip(n @ HALF, 0, 1) ** shin)[..., None] * ks
    return albedo * (amb + kd * diff) + spec


def comp(cv, mask, rgb, shadow=0.35, off=(5, 7), blur=9):
    if shadow > 0:
        sh = cv2.GaussianBlur(mask, (0, 0), blur * cv.s / 1.6)
        M = np.float32([[1, 0, off[0] * cv.s / 1.6], [0, 1, off[1] * cv.s / 1.6]])
        sh = cv2.warpAffine(sh, M, (cv.w, cv.h))
        cv.img *= (1 - shadow * sh * (1 - mask))[..., None]
    cv.img = cv.img * (1 - mask[..., None]) + rgb * mask[..., None]


def tint(c1, c2, n):
    return np.float32(c1) * (1 - n[..., None]) + np.float32(c2) * n[..., None]


# ------------------------------------------------------------------ the scene
def render(st, view=(330, 300, 960, 694), px_w=960):
    st = dict(dict(age=0.0, rem=0.0, rep=0.0, lipo=0.0, exc=0.0), **st)
    cv = Canvas(view, px_w); s = cv.s; h, w = cv.h, cv.w
    n1, n2, n3 = noise(h, w, 18 * s, 1), noise(h, w, 5 * s, 2), noise(h, w, 2.2 * s, 3)

    xb = base_x(st); C = layers(st)
    sm = septum_mid(st)

    # orbital fat (behind the septum, above the floor, around the globe)
    sep = bez((628, 400), (sm, 445), (614, 488))
    fat_poly = [(150, 466), (560, 466), (600, 474), (614, 488)] + [tuple(p) for p in sep[::-1]] + [(626, 395), (626, 300), (150, 300)]
    fat_m = cv.mask_poly(fat_poly)
    Hf, idf = lobules(cv, fat_m, 30, 15, 21, 11, shrink=lerp(1.0, 0.62, st["rem"]))
    lob_m = np.clip(Hf * 3, 0, 1) * fat_m
    alb = tint(C_FAT, C_FAT2, np.clip(0.55 * idf + 0.45 * n2, 0, 1))
    # what the fat leaves behind after removal: dark empty pocket
    pocket = fat_m * (1 - lob_m)
    cv.img = cv.img * (1 - 0.8 * pocket[..., None]) + np.float32((0.20, 0.09, 0.08)) * 0.8 * pocket[..., None]
    comp(cv, lob_m, light(Hf, alb, ks=0.55, shin=40), shadow=0.25)

    # bone: lower orbit floor + rim + maxilla (with the sinus), and the orbital roof / brow
    bone_lo = [(150, 488), (420, 478), (520, 468), (566, 466), (592, 470), (607, 478), (614, 490), (612, 512), (604, 548), (596, 600),
               (590, 660), (592, 760), (150, 760)]
    bone_hi = [(150, 20), (600, 10), (642, 36), (652, 80), (628, 108), (560, 98), (300, 106), (150, 112)]
    bm = np.maximum(cv.mask_poly(bone_lo), cv.mask_poly(bone_hi))
    Hb = dome(bm, 40 * s) + 0.45 * s * n3 + 0.8 * s * n2
    sp = [(400 + 120 * math.cos(t), 650 + 70 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 80)]
    sinus = cv2.GaussianBlur(cv.mask_poly(sp), (0, 0), 14 * s) * 0.8
    Hb = Hb - sinus * 30 * s
    alb = tint(C_BONE, C_BONE2, np.clip(0.6 * n1 + 0.4 * n3, 0, 1))
    alb = alb * (1 - 0.35 * sinus[..., None])
    comp(cv, bm, light(Hb, alb, ks=0.25, shin=18), shadow=0.45, off=(6, 9), blur=12)

    # globe + cornea + iris + lens
    gx, gy, gr = GLOBE; cx_, cy_, cr = CORNEA
    gm = np.maximum(cv.mask_circle(gx, gy, gr), cv.mask_circle(cx_, cy_, cr))
    X, Y = np.meshgrid((np.arange(w) / s + cv.x0), (np.arange(h) / s + cv.y0))
    Hg = np.sqrt(np.clip(gr ** 2 - (X - gx) ** 2 - (Y - gy) ** 2, 0, None)) * s
    Hc = np.sqrt(np.clip(cr ** 2 - (X - cx_) ** 2 - (Y - cy_) ** 2, 0, None)) * s * 0.9
    Hg = np.maximum(Hg, Hc).astype(np.float32)
    veins = np.clip((noise(h, w, 3 * s, 5) - 0.8) * 4, 0, 1) * 0.12
    alb = tint(C_SCLERA, (0.85, 0.55, 0.55), veins)
    iris = np.clip(1 - ((X - 601.5) / 5) ** 2 - ((Y - gy) / 44) ** 6, 0, 1) ** 0.4
    iris *= (np.hypot(X - cx_, Y - cy_) < cr)
    alb = alb * (1 - iris[..., None]) + np.float32(C_IRIS) * iris[..., None]
    lens = np.clip(1 - ((X - 585) / 15) ** 2 - ((Y - gy) / 40) ** 2, 0, 1)
    alb = alb * (1 - 0.25 * np.sqrt(lens)[..., None]) + np.float32((0.75, 0.80, 0.86)) * 0.25 * np.sqrt(lens)[..., None]
    corn = np.clip((np.hypot(X - cx_, Y - cy_) < cr) * (X > 598), 0, 1).astype(np.float32)
    alb = alb * (1 - 0.18 * corn[..., None]) + np.float32((0.70, 0.85, 0.95)) * 0.18 * corn[..., None]
    comp(cv, gm, light(Hg, alb, ks=0.8, shin=60, amb=0.38, scale=0.8), shadow=0.4)

    # septum (thin fascia line over the fat) + tarsus
    tarsus = [(614, 338), (628, 338), (630, 400), (618, 402)]
    tm = cv.mask_poly(tarsus)
    comp(cv, tm, light(dome(tm, 6 * s), tint(C_FASCIA, (0.88, 0.76, 0.70), n2), ks=0.3), shadow=0.2)
    sp_px = cv.P(sep)
    fl = np.zeros((h, w), np.uint8); cv2.polylines(fl, [np.int32(sp_px * 16)], False, 255, max(1, int(3.2 * s)), cv2.LINE_AA, shift=4)
    flm = fl.astype(np.float32) / 255
    comp(cv, flm, light(dome(flm, 2 * s), np.float32(C_FASCIA) * np.ones((h, w, 1), np.float32), ks=0.4), shadow=0.15)

    # lower lid & cheek layers (soof, repositioned fat, muscle, malar fat, skin)
    def band(ca, cb):
        return [(x, y) for x, y in zip(xb + ca, YS)] + [(x, y) for x, y in zip((xb + cb)[::-1], YS[::-1])]
    zero = np.zeros_like(YS)
    # soof + repositioned fat (lobules)
    m_soof = cv.mask_poly(band(zero, C[0]))
    Hs, ids = lobules(cv, m_soof, 16, 9, 12, 21)
    comp(cv, m_soof, light(np.maximum(Hs, dome(m_soof, 4 * s)), tint((0.97, 0.80, 0.42), C_FAT2, np.clip(0.5 * ids + 0.5 * n2, 0, 1)), ks=0.4, shin=30), shadow=0.25)
    if st["rep"] > 0.01:
        m_rep = cv.mask_poly(band(C[0], C[1]))
        Hr, idr = lobules(cv, m_rep, 22, 12, 15, 31)
        comp(cv, m_rep, light(np.maximum(Hr, dome(m_rep, 4 * s)), tint(C_FAT, C_FAT2, np.clip(0.55 * idr + 0.45 * n2, 0, 1)), ks=0.55, shin=40), shadow=0.3)
    # muscle: fibres cut across -> fine speckled striation
    m_mus = cv.mask_poly(band(C[1], C[2]))
    fib = np.clip((noise(h, w, 1.6 * s, 7) - 0.35) * 2.2, 0, 1)
    alb = tint(C_MUS, C_MUS2, np.clip(0.55 * fib + 0.45 * n3, 0, 1))
    comp(cv, m_mus, light(dome(m_mus, 9 * s) + 0.5 * s * fib, alb, ks=0.45, shin=30), shadow=0.3)
    # malar fat (+ lipofilling volume)
    m_mal = cv.mask_poly(band(C[2], C[3]))
    Hm, idm = lobules(cv, m_mal, 20, 11, 14, 41)
    comp(cv, m_mal, light(np.maximum(Hm, dome(m_mal, 5 * s)), tint(C_FAT, C_FAT2, np.clip(0.5 * idm + 0.5 * n2, 0, 1)), ks=0.5, shin=36), shadow=0.3)
    # skin: dermis + epidermis edge
    m_sk = cv.mask_poly(band(C[3], C[4]))
    Dsk = cv2.distanceTransform((m_sk > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    alb = tint(C_DERM, C_SKIN, np.clip(n2 * 0.4 + 0.75 * np.exp(-Dsk / (2.5 * s)), 0, 1))
    comp(cv, m_sk, light(dome(m_sk, 6 * s), alb, ks=0.45, shin=24), shadow=0.35)

    # lid margin (top of the lower lid)
    xo = xb[0] + C[4][0]
    ecx, erx = (612 + xo) / 2, (xo - 612) / 2 + 1
    top = [(ecx + erx * math.cos(t), 341 + 9 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 60)]
    mt = cv.mask_poly(top)
    comp(cv, mt, light(dome(mt, 9 * s), tint(C_SKIN, (0.85, 0.50, 0.45), n2), ks=0.4), shadow=0.2)

    # upper lid: skin, muscle, preaponeurotic fat down to the globe / roof
    uy, ux = upper_outline()
    inner = []
    for y in uy:
        if y >= 108:
            inner.append(gx + math.sqrt(max(gr ** 2 - (y - gy) ** 2, 0)) + 3)
        else:
            inner.append(642)
    inner = np.float32(inner)
    for (a_, b_, kind) in [(0, 1, "fat"), (1, 2, "mus"), (2, 3, "skin")]:
        ca, cb = (np.maximum(ux - 27, inner), inner) if kind == "fat" else ((np.maximum(ux - 9, inner), np.maximum(ux - 27, inner)) if kind == "mus" else (ux, np.maximum(ux - 9, inner)))
        poly = [(x, y) for x, y in zip(ca, uy)] + [(x, y) for x, y in zip(cb[::-1], uy[::-1])]
        m = cv.mask_poly(poly)
        if kind == "fat":
            Hu, idu = lobules(cv, m, 18, 10, 13, 51)
            comp(cv, m, light(np.maximum(Hu, dome(m, 4 * s)), tint(C_FAT, C_FAT2, np.clip(0.5 * idu + 0.5 * n2, 0, 1)), ks=0.5), shadow=0.25)
        elif kind == "mus":
            comp(cv, m, light(dome(m, 6 * s) + 0.8 * s * fib, tint(C_MUS, C_MUS2, np.clip(0.55 * fib + 0.45 * n3, 0, 1)), ks=0.45), shadow=0.25)
        else:
            Du = cv2.distanceTransform((m > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
            comp(cv, m, light(dome(m, 5 * s), tint(C_DERM, C_SKIN, np.clip(n2 * 0.4 + 0.6 * (Du < 3 * s), 0, 1)), ks=0.45), shadow=0.3)
    um = cv.mask_poly([(626, 214), (640, 214), (642, 224), (626, 226)])
    comp(cv, um, light(dome(um, 4 * s), tint(C_SKIN, (0.85, 0.5, 0.45), n2), ks=0.4), shadow=0.15)

    # lashes
    lash = np.zeros((h, w), np.uint8)
    for k in range(5):
        p0 = (636 + k * 1.2, 220); pts = bez(p0, (660 + k * 3, 206 - k * 3), (676 + k * 4, 196 - k * 6), 12)
        cv2.polylines(lash, [np.int32(cv.P(pts) * 16)], False, 255, max(1, int(1.6 * s)), cv2.LINE_AA, shift=4)
        p0 = (xo - 1, 342); pts = bez(p0, (xo + 16 + k * 2, 348 + k * 2), (xo + 26 + k * 3, 360 + k * 4), 12)
        cv2.polylines(lash, [np.int32(cv.P(pts) * 16)], False, 255, max(1, int(1.3 * s)), cv2.LINE_AA, shift=4)
    lm = lash.astype(np.float32) / 255
    cv.img = cv.img * (1 - lm[..., None] * 0.9) + np.float32((0.12, 0.08, 0.07)) * lm[..., None] * 0.9

    # posterior fade into the backdrop (the cut "dissolves" -> rendered-on-dark look)
    xs_scene = np.arange(w) / s + cv.x0
    fade = np.clip((xs_scene - 255) / 150, 0, 1) ** 1.5
    bg = Canvas(view, px_w).img
    cv.img = bg * (1 - fade[None, :, None]) + cv.img * fade[None, :, None]

    # anchors (output px) for labels
    outer = xb + C[4]
    i_tr = np.argmin(np.where((YS > 470) & (YS < 560), outer, 1e9))
    i_bul = np.argmax(np.where((YS > 380) & (YS < 480), outer, -1e9))
    i_ch = np.argmin(abs(YS - 600))
    A = {"trough": (outer[i_tr], YS[i_tr]), "bulge": (outer[i_bul], YS[i_bul]), "cheek": (outer[i_ch], YS[i_ch]),
         "fat": (sm - 60, 432), "rim": (606, 486), "skin": (outer[np.argmin(abs(YS - 420))], 420),
         "malar": (xb[np.argmin(abs(YS - 590))] + (C[2] + C[3])[np.argmin(abs(YS - 590))] / 2, 590),
         "lid_skin": (outer[np.argmin(abs(YS - 440))], 440)}
    A = {k: tuple(cv.P([v])[0]) for k, v in A.items()}
    A["outer"] = cv.P(np.stack([outer, YS], 1))
    return np.clip(cv.img, 0, 1), A
