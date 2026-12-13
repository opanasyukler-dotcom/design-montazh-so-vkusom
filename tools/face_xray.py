"""Realistic face in profile (the author's reference image), close-up on the under-eye area, with translucent
'X-ray' anatomy in the reference's style: bluish see-through skin, pale bone, glowing yellow fat.

The anatomy is drawn so it reads at a glance:
  - the eyeball (ghost sphere),
  - the lower-lid fat pads = one compact glowing yellow pad right under the eye ("мешки"),
  - the bony orbital rim = pale arc under the pad,
  - the tear trough = shadow line where the lid meets the cheek,
  - the cheek fat = a second yellow pad on the cheekbone.
State (age / rem / rep / lipo / exc) as in bleph_illus:
  age: lid pad grows and bulges, cheek pad shrinks and drops, trough deepens;
  rem: lid pad removed (shrinks to almost nothing), hollow under the eye;
  rep: part of the lid pad slides over the rim into the trough; lipo: cheek pad refilled; exc: lid skin tightened.

render(state, w, h) -> (RGB float32 (h, w, 3), anchors dict in card px)
"""
import os
import numpy as np, cv2
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(os.path.dirname(HERE), "assets", "bleph", "face_ref.png")
CROP = (760, 690, 1320, 1052)            # source px of the reference -> card (aspect 960:620)
_src = {}

# landmarks (source px)
EYE_C, EYE_R = (1108, 858), 50
LIDPAD = (1122, 905, 40, 15)             # young lid fat pad: centre, half-axes
CHEEK = (1092, 990, 62, 36)              # young cheek fat pad
RIM = [(1040, 928), (1070, 938), (1105, 943), (1140, 940), (1158, 933)]
TROUGH = [(1170, 924), (1160, 940), (1140, 952), (1112, 958)]
CONTOUR = [(1165, 884), (1172, 905), (1170, 930), (1160, 960), (1140, 995), (1112, 1030)]   # lid -> cheek surface line


def ease(x): x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)


def panel(w, h):
    if (w, h) not in _src:
        im = Image.open(REF).convert("RGB").crop(CROP).resize((w, h), Image.LANCZOS)
        _src[(w, h)] = np.asarray(im).astype(np.float32) / 255
    return _src[(w, h)]


def smooth(pts, n=12):
    pts = np.float32(pts); out = []
    for i in range(len(pts) - 1):
        p0 = pts[max(i - 1, 0)]; p1, p2 = pts[i], pts[i + 1]; p3 = pts[min(i + 2, len(pts) - 1)]
        for t in np.linspace(0, 1, n, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(pts[-1]); return np.float32(out)


def state(st):
    """shapes (source px polygons) of the fat compartments for this state"""
    st = dict(dict(age=0.0, rem=0.0, rep=0.0, lipo=0.0, exc=0.0), **st)
    a, r, p, l, e = st["age"], st["rem"], st["rep"], st["lipo"], st["exc"]
    k = (1 - 0.82 * r) * (1 - 0.4 * p)
    def crescent(t0, t1, r0, T, bulge_at, bulge):
        th = np.radians(np.linspace(t0, t1, 40)); u = (th - th[0]) / (th[-1] - th[0])
        thick = T * np.sin(np.pi * u) ** 0.6 + bulge * np.exp(-((np.degrees(th) - bulge_at) / 22) ** 2)
        inner = np.stack([EYE_C[0] + r0 * np.cos(th), EYE_C[1] + r0 * np.sin(th)], 1)
        outer = np.stack([EYE_C[0] + (r0 + thick) * np.cos(th), EYE_C[1] + (r0 + thick) * np.sin(th)], 1)
        return np.concatenate([inner, outer[::-1]])
    pad = crescent(38, 135, EYE_R + 1, 24 * k * (1 + 0.15 * a), 62, 14 * a * k)
    moved = crescent(48, 100, 87, 12 * p, 70, 0) if p > 0.01 else None      # slid over the rim into the trough
    vol = 1 - 0.45 * a + 0.45 * a * l
    dy = 16 * a * (1 - l)
    base = np.float32([(1146, 961), (1135, 975), (1112, 1003), (1080, 1022), (1050, 1018), (1036, 995), (1045, 970), (1080, 956), (1120, 952)])
    c = base.mean(0); sc = np.float32([0.62 + 0.38 * vol, 0.5 + 0.5 * vol])
    cheek = (base - c) * sc + c + np.float32([4 * a * (1 - l), dy])
    groove = max(0.0, a * (1 - 0.7 * p) * (1 - 0.5 * l) + 0.7 * r)
    return st, pad, moved, cheek, groove


def render(st, w=960, h=620):
    st, pad, moved, cheek, groove = state(st)
    a, r, e = st["age"], st["rem"], st["exc"]
    s = w / (CROP[2] - CROP[0])
    def P(pt): return ((pt[0] - CROP[0]) * s, (pt[1] - CROP[1]) * s)
    img = panel(w, h).copy()
    X, Y = np.meshgrid(np.arange(w, dtype=np.float32) / s + CROP[0], np.arange(h, dtype=np.float32) / s + CROP[1])
    def G(cx, cy, sx, sy): return np.exp(-((X - cx) / sx) ** 2 - ((Y - cy) / sy) ** 2)
    def E(d, k=1.0): return np.clip(1 - ((X - d["cx"]) / max(d["rx"], 1e-3)) ** 2 - ((Y - d["cy"]) / max(d["ry"], 1e-3)) ** 2, 0, 1) ** k

    lum = img.mean(2); blue = img[..., 2] - img[..., 0]
    face = np.clip((lum - 0.12) * 6, 0, 1) * np.clip(1 - (blue - 0.05) * 5, 0, 1)
    face = cv2.GaussianBlur(face, (0, 0), 1.5)

    # 1) photo: bag bulge highlight + lid crease shadow, trough shadow, hollow, wrinkles
    bag = a * (1 - r) * (1 - 0.6 * st["rep"])
    sh = 0.10 * bag * G(1140, 908, 34, 12) - 0.06 * bag * G(1140, 926, 34, 5)
    tr = np.zeros_like(lum)
    for p in smooth(TROUGH, 8): tr = np.maximum(tr, G(p[0], p[1], 7, 5))
    sh -= 0.20 * groove * tr - 0.0
    sh -= 0.12 * r * G(1135, 900, 32, 12)
    wr = a * (1 - e) * 0.05 * (np.sin((Y - 0.35 * X) * 0.9) * 0.5 + 0.5) * G(1150, 905, 25, 14)
    img = np.clip(img * (1 + (sh - wr)[..., None] * 1.6), 0, 1)

    # 2) X-ray window around the under-eye area: skin turns translucent and bluish
    win = np.clip(G(1112, 930, 95, 95) * 1.7 - 0.3, 0, 1) * face
    gray = img.mean(2, keepdims=True)
    xr = gray * np.float32([0.5, 0.72, 1.0]) * 0.85 + np.float32([0.02, 0.07, 0.16])
    img = img * (1 - 0.75 * win[..., None]) + xr * 0.75 * win[..., None]

    # eyeball: translucent sphere behind the lids
    d = np.hypot(X - EYE_C[0], Y - EYE_C[1]) / EYE_R
    eye = (np.clip(1 - np.abs(d - 0.96) / 0.05, 0, 1) * 0.6 + np.clip(1 - d, 0, 1) ** 0.6 * 0.12) * (X < 1150) * win
    img = img + eye[..., None] * np.float32([0.6, 0.82, 1.0]) * 0.55

    # bone: orbital rim (pale arc) + cheekbone below it
    ss = 3; W3, H3 = w * ss, h * ss
    def PP(pts): return np.int32([[P(p)[0] * ss * 16, P(p)[1] * ss * 16] for p in pts])
    bone = np.zeros((H3, W3), np.uint8)
    cv2.polylines(bone, [PP(smooth(RIM))], False, 255, int(7 * s * ss), cv2.LINE_AA, shift=4)
    cv2.polylines(bone, [PP(smooth([(1040, 930), (1030, 965), (1055, 1000), (1110, 1010)]))], False, 80, int(5 * s * ss), cv2.LINE_AA, shift=4)
    bone = cv2.GaussianBlur(cv2.resize(bone, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255, (0, 0), 1.0) * np.clip(win * 1.4, 0, 1)
    img = img * (1 - 0.5 * bone[..., None]) + np.float32([0.95, 0.92, 0.84]) * 0.5 * bone[..., None]

    # 3) fat pads: translucent glowing lobules with organic outlines
    def mask(poly):
        m = np.zeros((H3, W3), np.uint8)
        cv2.fillPoly(m, [PP(np.concatenate([smooth(np.concatenate([poly, poly[:1]]), 6)]))], 255, cv2.LINE_AA, shift=4)
        m = cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA)
        return cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), 0.9)
    def fat(poly, seed):
        m = mask(poly)
        if m.max() < 0.05: return m, np.zeros_like(img)
        dist = cv2.distanceTransform((m > 0.5).astype(np.uint8), cv2.DIST_L2, cv2.DIST_MASK_PRECISE)
        dome = np.sqrt(np.clip(dist / max(dist.max(), 1), 0, 1))
        ys, xs = np.nonzero(m > 0.5); rng = np.random.default_rng(seed); tex = np.zeros_like(lum)
        br = 4.2 * s
        for i in rng.choice(len(xs), min(len(xs), int(len(xs) / (br * br * 1.3)) + 1), replace=False):
            bx, by = xs[i], ys[i]; rr = br * rng.uniform(0.75, 1.25)
            x0, x1, y0, y1 = int(max(bx - rr - 2, 0)), int(min(bx + rr + 3, w)), int(max(by - rr - 2, 0)), int(min(by + rr + 3, h))
            XX, YY = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1))
            q = np.clip(1 - ((XX - bx) ** 2 + (YY - by) ** 2) / rr ** 2, 0, 1)
            hl = np.clip(1 - ((XX - bx + rr * 0.35) ** 2 + (YY - by + rr * 0.35) ** 2) / (rr * 0.45) ** 2, 0, 1)
            tex[y0:y1, x0:x1] = np.maximum(tex[y0:y1, x0:x1], np.sqrt(q) * 0.55 + hl * 0.7)
        col = np.float32([0.98, 0.70, 0.16])[None, None] * (0.6 + 0.4 * dome[..., None]) + tex[..., None] * np.float32([0.40, 0.33, 0.14])
        return m * (0.55 + 0.35 * dome), col

    lay = np.zeros_like(img); alpha = np.zeros_like(lum)
    for poly, seed in ((cheek, 2), (pad, 1), (moved, 3)):
        if poly is None: continue
        al, col = fat(poly, seed)
        lay = lay * (1 - al[..., None]) + col * al[..., None]; alpha = 1 - (1 - alpha) * (1 - al)   # premultiplied
    glow = cv2.GaussianBlur(alpha, (0, 0), 9 * s)
    img = img + glow[..., None] * np.float32([1.0, 0.72, 0.2]) * 0.5
    img = img * (1 - alpha[..., None]) + lay
    img = np.clip(img, 0, 1)

    pc = pad.mean(0); cc = cheek.mean(0)
    A = dict(eye=P((EYE_C[0] - 12, EYE_C[1] - 20)), pad=P((pc[0] - 12, pc[1] + 4)), skin=P((1166, 898)),
             rim=P((1060, 934)), trough=P((1156, 948)), moved=P((1150, 955)), cheek=P((cc[0] - 15, cc[1] + 4)), hollow=P((1132, 905)))
    A["s"] = s; A["P"] = P
    A["contour"] = np.float32([P(p) for p in smooth(CONTOUR, 14)])
    return img, A


def outline(poly, P):
    pts = smooth(np.concatenate([poly, poly[:1]]), 6); return [P(p) for p in pts]
