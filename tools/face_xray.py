"""Realistic face in profile (the author's reference image) with translucent 'X-ray' anatomy around the eye,
in the reference's style: skin turns bluish-translucent, bone is pale, fat pads are glowing yellow beads.

The anatomy follows the same state as bleph_illus (age / rem / rep / lipo / exc):
  orbital fat pads grow with age, shrink when removed, partly move down over the rim when repositioned;
  cheek fat shrinks and descends with age, comes back with lipofilling;
  the photo itself gets a soft bag highlight and a tear-trough shadow.

render(state, w=400, h=620) -> RGB float32 (h, w, 3); MARK = (cx, cy, r) under-eye circle in panel px
"""
import os, math
import numpy as np, cv2
from PIL import Image
import face_profile as FP

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(os.path.dirname(HERE), "assets", "bleph", "face_ref.png")
CROP = (880, 560, 1320, 1242)            # source px of the reference -> panel
_src = {}


def panel(w, h):
    key = (w, h)
    if key not in _src:
        im = Image.open(REF).convert("RGB").crop(CROP).resize((w, h), Image.LANCZOS)
        _src[key] = np.asarray(im).astype(np.float32) / 255
    return _src[key]


def S(w): return w / (CROP[2] - CROP[0])          # panel px per source px


def P(pt, w):
    s = S(w); return ((pt[0] - CROP[0]) * s, (pt[1] - CROP[1]) * s)


# landmarks (source px of the reference)
PUPIL = (1155, 858)
EYE_C = (1100, 862)            # globe centre (behind the cornea)
EYE_R = 52
RIM = [(1035, 905), (1075, 915), (1115, 920), (1155, 918), (1190, 905)]     # inferior orbital rim seen from the side
MARK_SRC = (1150, 915, 58)


def MARK(w):
    x, y = P(MARK_SRC[:2], w); return x, y, MARK_SRC[2] * S(w)


def beads(cx, cy, rx, ry, n, rmin, rmax, seed):
    rng = np.random.default_rng(seed); out = []
    while len(out) < n:
        u, v = rng.uniform(-1, 1, 2)
        if u * u + v * v <= 1: out.append((cx + u * rx, cy + v * ry, rng.uniform(rmin, rmax), rng.random()))
    return out


def render(st, w=400, h=620):
    st = dict(dict(age=0.0, rem=0.0, rep=0.0, lipo=0.0, exc=0.0), **st)
    bag, groove, hollow, cheek, lax = FP.face_state(st)
    a = st["age"]; s = S(w)
    img = panel(w, h).copy()
    X, Y = np.meshgrid(np.arange(w, dtype=np.float32) / s + CROP[0], np.arange(h, dtype=np.float32) / s + CROP[1])

    def G(cx, cy, sx, sy): return np.exp(-((X - cx) / sx) ** 2 - ((Y - cy) / sy) ** 2)

    # face mask (skin/hair vs backdrop) from the photo: backdrop is dark blue
    lum = img.mean(2); blue = img[..., 2] - img[..., 0]
    face = np.clip((lum - 0.12) * 6, 0, 1) * np.clip(1 - (blue - 0.05) * 5, 0, 1)
    face = cv2.GaussianBlur(face, (0, 0), 1.2)

    # 1) the photo: bag highlight, tear-trough / hollow shadow, cheek volume
    shade = np.zeros_like(lum)
    shade += 0.10 * bag * G(1140, 903, 45, 13)
    trough = np.zeros_like(lum)
    for (x1, y1), (x2, y2) in zip([(1185, 915), (1150, 930), (1110, 934)], [(1150, 930), (1110, 934), (1070, 928)]):
        for t in np.linspace(0, 1, 8):
            trough = np.maximum(trough, G(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, 9, 6))
    shade -= 0.16 * groove * trough
    shade -= 0.10 * hollow * G(1130, 895, 40, 12)
    shade += 0.05 * (cheek - 0.7) * G(1120, 990, 55, 40)
    img = np.clip(img * (1 + shade[..., None] * 1.6), 0, 1)

    # 2) X-ray window: skin becomes translucent and bluish around the eye
    win = np.clip(G(1125, 935, 115, 105) * 1.6 - 0.25, 0, 1) * face
    gray = img.mean(2, keepdims=True)
    xr = gray * np.float32([0.55, 0.75, 1.0]) * 0.9 + np.float32([0.02, 0.06, 0.14])
    img = img * (1 - 0.72 * win[..., None]) + xr * 0.72 * win[..., None]

    ss = 3; W3, H3 = w * ss, h * ss
    def Pp(pt): x, y = P(pt, w); return int(x * ss * 16), int(y * ss * 16)

    # bone: inferior orbital rim + zygoma, pale and translucent
    bone = np.zeros((H3, W3), np.uint8)
    rim = FP.smooth_path(RIM, 10)
    cv2.polylines(bone, [np.int32([Pp(p) for p in rim])], False, 255, int(9 * s * ss), cv2.LINE_AA, shift=4)
    zyg = FP.smooth_path([(1035, 905), (1020, 940), (1040, 975), (1090, 985)], 10)
    cv2.polylines(bone, [np.int32([Pp(p) for p in zyg])], False, 190, int(7 * s * ss), cv2.LINE_AA, shift=4)
    bone = cv2.resize(bone, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    bone = cv2.GaussianBlur(bone, (0, 0), 0.8) * win
    img = img * (1 - 0.6 * bone[..., None]) + np.float32([0.93, 0.89, 0.80]) * 0.6 * bone[..., None]

    # eyeball ghost (rim-lit sphere)
    d = np.hypot(X - EYE_C[0], Y - EYE_C[1]) / EYE_R
    ghost = np.clip(1 - np.abs(d - 0.97) / 0.06, 0, 1) * 0.55 + np.clip(1 - d, 0, 1) ** 0.5 * 0.10
    ghost *= (X < PUPIL[0] - 8) * win
    img = img + ghost[..., None] * np.float32([0.6, 0.8, 1.0]) * 0.5

    # fat beads: orbital pads (behind the rim, below the globe), repositioned fat, cheek fat
    size = (0.55 + 0.55 * a) * (1 - 0.7 * st["rem"])
    rep = st["rep"]
    orb = beads(1125, 893, 52, 13, 70, 3.2, 5.0, 1)
    cheek_b = beads(1115, 985 + 22 * a * (1 - st["lipo"]), 62, 40, 110, 3.0, 4.6, 2)
    lay = np.zeros((H3, W3, 3), np.float32); al = np.zeros((H3, W3), np.float32)
    def bead(x, y, r, k):
        cx, cy = P((x, y), w); cx *= ss; cy *= ss; rr = r * s * ss
        x0, x1 = int(max(cx - rr - 1, 0)), int(min(cx + rr + 2, W3)); y0, y1 = int(max(cy - rr - 1, 0)), int(min(cy + rr + 2, H3))
        if x1 <= x0 or y1 <= y0 or rr < 0.5: return
        XX, YY = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1))
        q = np.clip(1 - ((XX - cx) ** 2 + (YY - cy) ** 2) / rr ** 2, 0, 1)
        z = np.sqrt(q); hl = np.clip(1 - ((XX - cx + rr * 0.35) ** 2 + (YY - cy + rr * 0.35) ** 2) / (rr * 0.45) ** 2, 0, 1)
        c = np.float32([1.0, 0.78, 0.25]) * (0.55 + 0.45 * z[..., None]) + hl[..., None] * 0.5
        m = np.clip(q * 4, 0, 1) * k
        sub = lay[y0:y1, x0:x1]; sa = al[y0:y1, x0:x1]
        sub[:] = sub * (1 - m[..., None]) + c * m[..., None]; sa[:] = np.maximum(sa, m)
    for i, (x, y, r, rnd) in enumerate(orb):
        moved = rnd < 0.45 * rep                       # part of the pad slides over the rim into the trough
        yy = y + (32 if moved else 0) * min(1, rep * 1.4); xx = x + (8 if moved else 0) * rep
        bead(xx, yy, r * size, 1.0)
    cvol = np.clip(0.45 + 0.55 * (1 - a) + 0.5 * a * st["lipo"], 0, 1)
    for x, y, r, rnd in cheek_b:
        if rnd < cvol: bead(x, y, r * (0.7 + 0.3 * cvol), 0.9)
    lay = cv2.resize(lay, (w, h), interpolation=cv2.INTER_AREA); al = cv2.resize(al, (w, h), interpolation=cv2.INTER_AREA)
    al *= np.clip(win * 1.5, 0, 1)
    glow = cv2.GaussianBlur(al, (0, 0), 6) * 0.55
    img = img + glow[..., None] * np.float32([1.0, 0.72, 0.2]) * 0.6
    img = img * (1 - al[..., None] * 0.92) + lay * al[..., None] * 0.92
    return np.clip(img, 0, 1)
