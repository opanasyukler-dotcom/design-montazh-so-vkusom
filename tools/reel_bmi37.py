#!/usr/bin/env python3
"""Reels «ИМТ 37. Я возьмусь за эту операцию?» — the surgeon looks at a patient's photo on her tablet (BMI 37; she does
not want to lose weight and asks to keep her curves) and lays out a plan: abdominoplasty with diastasis repair and a
smaller waist, a T-shaped (anchor) breast lift with reduction, and all of it split into two stages (breast + tummy,
then liposuction of the thighs). The decision is not given away at the start.

Look: the soft card style of the reference — a pastel sky backdrop, a two-line headline at the top (Montserrat + an
italic serif line in rose), the shots in floating rounded cards that sway in 3D and flip on every cut, extruded 3D
tiles (section numbers, stages, stamps), medical schemes drawn over the photo (incision, diastasis, waist, the anchor
pattern), captions in phrases that change place, the strong words in big pink Bebas.
The patient's face is never shown: her photo is cropped below the chin. The "7 % of body mass" passage is left out.

usage: REEL_SRC=<dir: surgeon.mp4 (IMG_3534), screen.mp4 (tablet recording), surgeon_words.json (faster-whisper word
                 timings of surgeon.mp4), logo.png, sounds.wav (the client's sound pack)>  REEL_OUT=<dir>
       python3 tools/reel_bmi37.py [--preview t1,t2,... | --cover]
"""
import os, sys, json, subprocess, wave, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.environ.get("REEL_SRC", os.path.join(ROOT, "dl_bmi37"))
OUT = os.environ.get("REEL_OUT", ROOT)
WORK = os.path.join(SRC, "_work"); os.makedirs(WORK, exist_ok=True)
NAME = "Reels_bmi37"
W, H, FPS, SR = 1080, 1920, 30, 48000
NAVY = np.float32([0, 12, 40]) / 255; PINK = np.float32([233, 197, 193]) / 255; WHITE = np.float32([1, 1, 1])
ROSE = np.float32([168, 92, 92]) / 255; CREAM = np.float32([250, 245, 242]) / 255; SKIN = np.float32([236, 205, 188]) / 255

def cl(x): return min(1.0, max(0.0, float(x)))
def eo(x): x = cl(x); return 1 - (1 - x) ** 3
def eio(x): x = cl(x); return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2
def eback(x): x = cl(x); c = 1.7; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def lerp(a, b, p): return a + (b - a) * p
def win(t, a, b, fi=0.25, fo=0.25): return eo((t - a) / fi) * (1 - eio((t - b + fo) / fo)) if a <= t < b else 0.0

# ---------------- fonts & text bitmaps
FD = os.path.join(ROOT, "fonts"); _FC = {}; _TC = {}
def bebas(size):
    k = ("b", size)
    if k not in _FC: _FC[k] = ImageFont.truetype(os.path.join(FD, "bebas-neue-700-normal.woff"), size)
    return _FC[k]
def mont(size, wght=500):
    k = ("m", size, wght)
    if k not in _FC:
        f = ImageFont.truetype(os.path.join(FD, "Montserrat-VariableFont_wght.ttf"), size); f.set_variation_by_axes([wght]); _FC[k] = f
    return _FC[k]
def serif(size):
    k = ("s", size)
    if k not in _FC: _FC[k] = ImageFont.truetype(os.path.join(FD, "CormorantGaramond-SemiBoldItalic.ttf"), size)
    return _FC[k]
def alpha_img(txt, f):
    k = (txt, id(f))
    if k in _TC: return _TC[k]
    asc, desc = f.getmetrics(); w = int(f.getlength(txt)) + 8; P = int(f.size * 0.18)
    im = Image.new("L", (w, asc + desc + 4 + 2 * P), 0); ImageDraw.Draw(im).text((4, 2 + P + asc), txt, font=f, fill=255, anchor="ls")
    _TC[k] = np.asarray(im, np.float32) / 255; return _TC[k]
def blend(fr, a, x, y, col, op=1.0):
    x, y = int(round(x)), int(round(y)); h, w = a.shape[:2]; FH, FW = fr.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(FW, x + w), min(FH, y + h)
    if x1 <= x0 or y1 <= y0 or op <= 0.003: return
    m = a[y0 - y:y1 - y, x0 - x:x1 - x, None] * op
    reg = fr[y0:y1, x0:x1]; reg *= 1 - m; reg += m * col
def scaled(a, s):
    s = max(s, 0.02); return cv2.resize(a, (max(1, int(a.shape[1] * s)), max(1, int(a.shape[0] * s))), interpolation=cv2.INTER_LINEAR)
def rmask(w, h, r):
    """rounded rectangle mask of size h x w (anti-aliased, drawn at 2x)"""
    w2, h2, r2 = int(w * 2), int(h * 2), int(r * 2); m = np.zeros((h2, w2), np.uint8)
    cv2.rectangle(m, (r2, 0), (w2 - 1 - r2, h2 - 1), 255, -1); cv2.rectangle(m, (0, r2), (w2 - 1, h2 - 1 - r2), 255, -1)
    for cx, cy in ((r2, r2), (w2 - 1 - r2, r2), (r2, h2 - 1 - r2), (w2 - 1 - r2, h2 - 1 - r2)): cv2.circle(m, (cx, cy), r2, 255, -1, cv2.LINE_AA)
    return cv2.resize(m, (int(w), int(h)), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
def panel(fr, x0, y0, x1, y1, col, op, r=24):
    m = rmask(x1 - x0, y1 - y0, r); blend(fr, m, x0, y0, col, op)
def text_at(fr, txt, f, x, y, col, op=1.0, align="c"):
    a = alpha_img(txt, f); xx = {"c": x - a.shape[1] / 2, "l": x, "r": x - a.shape[1]}[align]
    blend(fr, a, xx, y - a.shape[0] / 2, col, op); return a.shape[1]
def pill(fr, txt, cx, cy, p, size=30, col=NAVY, tcol=WHITE, op=0.9, align="c"):
    """a rounded label that pops in (p: 0..1)"""
    if p <= 0: return
    a = alpha_img(txt, mont(size, 650)); s = 0.6 + 0.4 * eback(p); w, h = (a.shape[1] + 44) * s, (size * 1.9) * s
    x0 = {"c": cx - w / 2, "l": cx, "r": cx - w}[align]
    blend(fr, rmask(w, h, h / 2), x0, cy - h / 2, col, op * min(1, p * 2))
    g = scaled(a, s); blend(fr, g, x0 + w / 2 - g.shape[1] / 2, cy - g.shape[0] / 2, tcol, min(1, p * 2))
def path_draw(fr, pts, p, col, th=4, op=1.0, dash=0):
    """draw a polyline progressively (p: 0..1); dash > 0 draws it dashed"""
    if p <= 0 or len(pts) < 2: return
    pts = np.float32(pts); seg = np.sqrt(((pts[1:] - pts[:-1]) ** 2).sum(1)); L = seg.sum(); upto = L * cl(p)
    m = np.zeros(fr.shape[:2], np.uint8); acc = 0.0
    for i in range(len(seg)):
        if acc >= upto: break
        a, b = pts[i], pts[i + 1]; f = min(1, (upto - acc) / max(seg[i], 1e-6)); e = a + (b - a) * f
        if dash and int(acc / dash) % 2: acc += seg[i]; continue
        cv2.line(m, (int(a[0] * 4), int(a[1] * 4)), (int(e[0] * 4), int(e[1] * 4)), 255, th, cv2.LINE_AA, 2); acc += seg[i]
    blend(fr, m.astype(np.float32) / 255, 0, 0, col, op)
def curve(p0, p1, p2, n=40):
    t = np.linspace(0, 1, n)[:, None]; p0, p1, p2 = map(np.float32, (p0, p1, p2)); return (1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t ** 2 * p2
def arrow(fr, a, b, p, col=ROSE, th=6):
    if p <= 0: return
    a, b = np.float32(a), np.float32(b); e = a + (b - a) * eo(p); path_draw(fr, [a, e], 1, col, th)
    d = (b - a) / (np.linalg.norm(b - a) + 1e-6); n = np.float32([-d[1], d[0]]); k = 22
    path_draw(fr, [e - d * k + n * k * 0.7, e, e - d * k - n * k * 0.7], 1, col, th)

# ---------------- the backdrop: a pastel sky in the brand's colours, soft clouds drifting slowly
_y = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
TOP, MID, BOT = np.float32([214, 222, 236]) / 255, np.float32([238, 226, 228]) / 255, np.float32([240, 206, 200]) / 255
BG = np.where(_y < 0.55, TOP + (MID - TOP) * (_y / 0.55), MID + (BOT - MID) * ((_y - 0.55) / 0.45)) * np.ones((1, W, 1), np.float32)
_rng = np.random.default_rng(7); CW_, CH_ = W + 600, 900
_cl = np.zeros((CH_, CW_), np.float32)
for _ in range(38):
    cx, cy = _rng.uniform(0, CW_), _rng.uniform(120, CH_ - 60); rx, ry = _rng.uniform(90, 260), _rng.uniform(50, 120)
    cv2.ellipse(_cl, (int(cx), int(cy)), (int(rx), int(ry)), 0, 0, 360, float(_rng.uniform(0.5, 1.0)), -1, cv2.LINE_AA)
CLOUD = cv2.GaussianBlur(_cl, (0, 0), 38); CLOUD /= CLOUD.max(); CLOUD_C = np.float32([247, 214, 206]) / 255
VEIL = np.clip(np.sin(np.linspace(0, np.pi, 320, dtype=np.float32)), 0, 1)[:, None, None] ** 1.5
RAMP = np.clip(np.linspace(0, 840 / 260, 840, dtype=np.float32), 0, 1)[:, None, None] ** 2
def backdrop(t):
    fr = BG.copy(); dx = int(30 + 22 * t) % 600; c = CLOUD[:, dx:dx + W][..., None] * 0.95
    c = c[:CH_ - 60] * RAMP; fr[H - CH_ + 60:] = fr[H - CH_ + 60:] * (1 - c) + CLOUD_C * c
    c2 = CLOUD[200:520, (600 - dx) % 600:(600 - dx) % 600 + W][..., None] * 0.5
    fr[240:560] = fr[240:560] * (1 - c2 * VEIL) + WHITE * c2 * VEIL
    return fr

# ---------------- 3D: rotate a flat w x h plane (and its depth) and project it onto the frame
FOC = 2000.0
def rot(rx, ry, rz=0.0):
    cx, sx, cy, sy, cz, sz = np.cos(rx), np.sin(rx), np.cos(ry), np.sin(ry), np.cos(rz), np.sin(rz)
    Rx = np.float32([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]); Ry = np.float32([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]); Rz = np.float32([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Rz @ Rx @ Ry
def proj(P, cx, cy, z0=0.0):
    z = P[:, 2] + z0; k = FOC / (FOC + z); return np.stack([cx + P[:, 0] * k, cy + P[:, 1] * k], 1).astype(np.float32), z
def quad(w, h, z=0.0): return np.float32([[-w / 2, -h / 2, z], [w / 2, -h / 2, z], [w / 2, h / 2, z], [-w / 2, h / 2, z]])
def area(q): return 0.5 * sum(q[i][0] * q[(i + 1) % 4][1] - q[(i + 1) % 4][0] * q[i][1] for i in range(4))
def warp_onto(fr, img, mask, dst, op=1.0):
    h, w = mask.shape; src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    x0, y0 = np.floor(dst.min(0)).astype(int) - 2; x1, y1 = np.ceil(dst.max(0)).astype(int) + 2
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    if x1 <= x0 or y1 <= y0: return
    M = cv2.getPerspectiveTransform(src, dst - np.float32([x0, y0]))
    im = cv2.warpPerspective(img, M, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR)
    m = cv2.warpPerspective(mask, M, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR)[..., None] * op
    reg = fr[y0:y1, x0:x1]; reg[:] = reg * (1 - m) + im * m
def shadow(fr, dst, op=0.26, blur=26, dy=26):
    m = np.zeros((H // 4, W // 4), np.uint8); cv2.fillPoly(m, [np.round((dst + np.float32([0, dy])) / 4 * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
    m = cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), blur / 4); m = cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR)
    fr *= 1 - (m * op)[..., None]
def tile3d(fr, face, mask, cx, cy, rx, ry, rz=0.0, depth=26, side=NAVY, s=1.0, op=1.0, sh=0.22):
    """an extruded rounded tile: the sides are drawn, then the face; s scales it, op fades it"""
    if op <= 0.01 or s <= 0.02: return
    h, w = mask.shape; R = rot(rx, ry, rz); ins = min(w, h) * 0.08
    F = (quad(w * s, h * s) @ R.T); B = (quad((w - 2 * ins) * s, (h - 2 * ins) * s, depth * s) @ R.T)
    Fp, Fz = proj(F, cx, cy); Bp, Bz = proj(B, cx, cy)
    if sh > 0: shadow(fr, Fp, sh * op, 30, 30)
    if area(Fp) <= 0:                                                    # seen from behind: just its back
        m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.round(Bp * 4).astype(np.int32)], 255, cv2.LINE_AA, 2); blend(fr, m.astype(np.float32) / 255, 0, 0, side * 0.8, op); return
    sides = []
    for i in range(4):
        j = (i + 1) % 4; poly = np.float32([Fp[i], Fp[j], Bp[j], Bp[i]]); sides.append(((Fz[i] + Fz[j] + Bz[i] + Bz[j]) / 4, poly, i))
    for _, poly, i in sorted(sides, key=lambda x: -x[0]):
        m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.round(poly * 4).astype(np.int32)], 255, cv2.LINE_AA, 2)
        blend(fr, m.astype(np.float32) / 255, 0, 0, side * (0.55 + 0.25 * (i % 2)), op)
    warp_onto(fr, face, mask, Fp, op)

# ---------------- sources
SURG = os.path.join(SRC, "surgeon.mp4"); SCREEN = os.path.join(SRC, "screen.mp4")
class Reader:
    def __init__(s, path): s.cap = cv2.VideoCapture(path); s.i = -1; s.f = None
    def at(s, t):
        i = max(0, int(round(t * FPS)))
        if i == s.i: return s.f
        if i < s.i or i > s.i + 90: s.cap.set(cv2.CAP_PROP_POS_FRAMES, i); s.i = i - 1
        while s.i < i:
            ok, f = s.cap.read()
            if not ok: break
            s.i += 1; s.f = f
        return s.f
SR_ = Reader(SURG)
CROP = (76, 360, 442, 478)                                              # the photo on the tablet screen, cut below the chin
PW, PH = 860, 930; KP = PW / CROP[2]                                    # the photo card; KP: crop px -> card px
_SC = {}
def screen_photo(ts):
    """the patient's photo from the tablet recording at ts s, cropped below the chin and scaled to the card"""
    i = int(round(ts * FPS))
    if i in _SC: return _SC[i]
    p = os.path.join(WORK, f"scr_{i:05d}.png")
    if not os.path.exists(p):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{i / FPS:.4f}", "-i", SCREEN, "-frames:v", "1", "-vf", "crop=%d:%d:%d:%d" % (CROP[2], CROP[3], CROP[0], CROP[1]), p], check=True)
    im = cv2.cvtColor(cv2.imread(p), cv2.COLOR_BGR2RGB).astype(np.float32) / 255
    im = cv2.resize(im, (PW, PH), interpolation=cv2.INTER_CUBIC); im = np.clip(im + 0.6 * (im - cv2.GaussianBlur(im, (0, 0), 2.0)), 0, 1)
    if len(_SC) > 400: _SC.clear()
    _SC[i] = im; return im
def zoomed(img, z, fx, fy):
    """zoom an image by z about the point (fx, fy) (in its px), output the same size"""
    if abs(z - 1) < 1e-3: return img
    h, w = img.shape[:2]; M = np.float32([[z, 0, fx - z * fx], [0, z, fy - z * fy]])
    return cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
def C(x, y): return (x * KP, y * KP)                                    # crop px -> card px

# ---------------- voice: whole sentences from the surgeon's take, the "7 %" passage left out
PARTS_SRC = [(3.70, 8.10), (10.85, 20.40), (20.45, 30.00), (33.12, 37.25), (37.30, 41.38), (66.72, 70.95)]
GAP = 0.25; PARTS = []; _t = 0.3
for a, o in PARTS_SRC: PARTS.append((a, o, _t)); _t += (o - a) + GAP
T_VEND = PARTS[-1][2] + PARTS[-1][1] - PARTS[-1][0]
DUR = round(T_VEND + 4.2, 2)
def src_t(T):
    """the surgeon clip's time at timeline time T (lip-sync while she speaks, held in the gaps)"""
    for a, o, t0 in PARTS:
        if T < t0: return a
        if T < t0 + (o - a): return a + (T - t0)
    return PARTS[-1][1]
def tl(src):
    for a, o, t0 in PARTS:
        if a - 0.05 <= src <= o + 0.05: return t0 + src - a
    return None
_wj = json.load(open(os.path.join(SRC, "surgeon_words.json"), encoding="utf-8"))
WORDS = []
for a, b, w in _wj:
    T = tl(a)
    if T is None or tl(b) is None: continue
    w = w.strip()
    if w.startswith("-") and WORDS: WORDS[-1] = (WORDS[-1][0], T + (b - a), "Т" + w); continue   # "T" + "-образная"
    WORDS.append((T, T + (b - a), w))
def wt(w0, after=0.0): return next(x[0] for x in WORDS if x[0] >= after and x[2].lower().strip(",.?!").startswith(w0))

# ---------------- the shots (cuts are 3D flips)
T_DVA = wt("два"); T_HUD = wt("худой"); T_ABD = wt("абдомин"); T_DIA = wt("ушиван"); T_TAL = wt("уменьш", 10); T_TOBR = wt("т-обр")
T_UMN = wt("уменьш", 18); T_DVO = wt("двойку"); T_GR1 = wt("грудь", 33); T_ZH1 = wt("живот", 33); T_LIPO = wt("липосак")
SHOTS = [(0.0, "hook"), (2.55, "surg"), (7.55, "mark_abd"), (10.05, "abd"), (14.62, "surg"), (16.45, "mark_br"), (18.15, "breast"),
         (24.42, "wide"), (26.62, "close"), (28.86, "surg_stamp"), (31.85, "stages"), (33.35, "plan"), (37.6, "final")]
GEO = {"S": (860, 1400, 1150), "P": (PW, PH, 985), "G": (860, 1000, 985), "Q": (760, 822, 905)}
KIND_GEO = {"hook": "P", "surg": "S", "mark_abd": "P", "abd": "P", "mark_br": "P", "breast": "G", "wide": "P", "close": "S",
            "surg_stamp": "S", "stages": "G", "plan": "Q", "final": "Q"}
def shot_at(T):
    k = 0
    for i, (t0, _) in enumerate(SHOTS):
        if T >= t0: k = i
    return k

def surgeon_card(T, t0, close=False):
    f = SR_.at(src_t(T)); f = cv2.cvtColor(f, cv2.COLOR_BGR2RGB).astype(np.float32) / 255     # 720 x 1280
    w, h, _ = GEO["S"]; s = max(w / f.shape[1], h / f.shape[0]); fw, fh = int(f.shape[1] * s), int(f.shape[0] * s)
    f = cv2.resize(f, (fw, fh), interpolation=cv2.INTER_AREA); ox, oy = (fw - w) // 2, int((fh - h) * 0.25)
    f = f[oy:oy + h, ox:ox + w]
    z = (1.75 if close else 1.0) * (1 + 0.025 * (T - t0))                # a slow push in
    return zoomed(f, z, w * 0.58, h * (0.47 if close else 0.45))

# ---------------- medical schemes, drawn on the photo in card px
def scheme_abd(im, T):
    t0 = T_ABD - 0.1
    inc = curve(C(118, 268), C(244, 330), C(372, 268), 60)               # low abdominoplasty incision, along the underwear line
    path_draw(im, inc, eo((T - t0) / 0.8), WHITE, 16, 0.55); path_draw(im, inc, eo((T - t0) / 0.8), ROSE, 7, 1.0, dash=0)
    pill(im, "АБДОМИНОПЛАСТИКА", PW / 2, C(0, 372)[1], (T - t0 - 0.3) / 0.35, size=30)
    # the diastasis: two rectus bands apart, then sewn together
    p_in = eo((T - T_DIA + 0.15) / 0.4); p_join = eio((T - T_DIA - 0.45) / 0.7)
    if p_in > 0:
        gap = lerp(34, 6, p_join); y0, y1 = C(0, 168)[1], C(0, 300)[1]; cx = C(244, 0)[0]; bw = 64
        for sgn in (-1, 1):
            x0 = cx + sgn * gap / 2 - (bw if sgn < 0 else 0)
            m = rmask(bw, y1 - y0, 30); blend(im, m, x0, y0, ROSE, 0.42 * p_in)
            for k in range(5): path_draw(im, [(x0 + 10, y0 + 30 + k * (y1 - y0 - 60) / 4), (x0 + bw - 10, y0 + 30 + k * (y1 - y0 - 60) / 4)], p_in, WHITE, 3, 0.6)
        zz = [(cx + (12 if k % 2 else -12), y0 + 14 + k * (y1 - y0 - 28) / 14) for k in range(15)]
        path_draw(im, zz, p_join, WHITE, 6, 1.0)
        pill(im, "УШИВАНИЕ ДИАСТАЗА", PW / 2, C(0, 140)[1], (T - T_DIA - 0.2) / 0.35, size=30)
    # the waist: arrows in, a slimmer contour
    p_w = (T - T_TAL + 0.1) / 0.5
    if p_w > 0:
        for sgn in (-1, 1):
            xo, xi = C(244 + sgn * 160, 0)[0], C(244 + sgn * 112, 0)[0]; yy = C(0, 205)[1]
            arrow(im, (xo, yy), (xi, yy), p_w, NAVY, 7)
            cont = curve(C(244 + sgn * 112, 150), C(244 + sgn * 92, 205), C(244 + sgn * 118, 262), 30)
            path_draw(im, cont, eo(p_w - 0.3), WHITE, 6, 1.0, dash=14)
        pill(im, "ТАЛИЯ", C(372, 0)[0], C(0, 158)[1], (p_w - 0.4) / 0.7, size=30, col=WHITE, tcol=NAVY, op=0.92)

def breast_pts(cx, top, r, sag):
    """a breast outline: a round upper pole, a fuller lower one (sag stretches it down)"""
    a = np.linspace(-np.pi / 2, 3 * np.pi / 2, 90); x = cx + r * np.cos(a); y = top + r + np.where(np.sin(a) > 0, (r + sag) * np.sin(a), r * np.sin(a))
    return np.stack([x, y], 1)
def scheme_breast(T):
    """an illustrated pair of breasts on a cream card: the anchor (T) pattern, then the reduction and lift, size ≈ 2"""
    w, h, _ = GEO["G"]; im = np.ones((h, w, 3), np.float32) * CREAM
    t1 = T_TOBR - 0.1; pm = eio((T - T_UMN) / 1.1)                       # morph to the smaller, lifted shape
    # torso lines
    for sgn in (-1, 1):
        path_draw(im, curve((w / 2 + sgn * 330, 120), (w / 2 + sgn * 370, 520), (w / 2 + sgn * 300, 960)), 1, ROSE, 4, 0.35)
    for sgn in (-1, 1):
        cx = w / 2 + sgn * 170; r = lerp(150, 118, pm); top = lerp(330, 300, pm); sag = lerp(120, 10, pm)
        pts = breast_pts(cx, top, r, sag); m = np.zeros((h, w), np.uint8); cv2.fillPoly(m, [np.round(pts * 4).astype(np.int32)], 255, cv2.LINE_AA, 2)
        blend(im, m.astype(np.float32) / 255, 0, 0, SKIN, 1.0); path_draw(im, np.vstack([pts, pts[:1]]), 1, ROSE, 4, 0.9)
        ny = lerp(top + 2 * r + sag - 70, top + r + 25, pm); ar = np.zeros((h, w), np.uint8); cv2.circle(ar, (int(cx * 4), int(ny * 4)), int(30 * 4), 255, -1, cv2.LINE_AA, 2)
        blend(im, ar.astype(np.float32) / 255, 0, 0, np.float32([200, 140, 125]) / 255, 1.0)
        if pm < 1:                                                      # the anchor pattern marked on the breast before surgery
            k = 1 - pm; ny2 = top + r + 25; fold = top + 2 * r + sag
            path_draw(im, [(cx + 44 * np.cos(a), ny2 + 44 * np.sin(a)) for a in np.linspace(np.pi * 0.62, np.pi * 2.38, 50)], eo((T - t1) / 0.5), ROSE, 6, k, dash=10)
            path_draw(im, [(cx - 30, ny2 + 32), (cx - 70, fold - 8)], eo((T - t1 - 0.4) / 0.3), ROSE, 6, k, dash=10)
            path_draw(im, [(cx + 30, ny2 + 32), (cx + 70, fold - 8)], eo((T - t1 - 0.4) / 0.3), ROSE, 6, k, dash=10)
            path_draw(im, curve((cx - r - 10, fold - 30), (cx, fold + 12), (cx + r + 10, fold - 30)), eo((T - t1 - 0.7) / 0.5), ROSE, 6, k, dash=10)
        if pm > 0:                                                      # the scar after: an inverted T
            fold = top + 2 * r + sag
            path_draw(im, [(cx, ny + 32), (cx, fold - 4)], pm, ROSE, 4, pm * 0.9)
            path_draw(im, curve((cx - r * 0.8, fold - 18), (cx, fold + 4), (cx + r * 0.8, fold - 18)), pm, ROSE, 4, pm * 0.9)
    if pm > 0:
        for sgn in (-1, 1): arrow(im, (w / 2 + sgn * 170 + sgn * 175, 700), (w / 2 + sgn * 170 + sgn * 175, 560), (T - T_UMN - 0.2) / 0.5, NAVY, 6)
    pill(im, "Т-ОБРАЗНАЯ ПОДТЯЖКА", w / 2, 150, (T - t1 - 0.2) / 0.35, size=32)
    pill(im, "+ УМЕНЬШЕНИЕ", w / 2, 222, (T - T_UMN) / 0.35, size=32, col=WHITE, tcol=NAVY, op=0.95)
    p2 = (T - T_DVO + 0.1) / 0.4
    if p2 > 0:                                                          # the size she wants
        s = eback(p2); cx, cy = w / 2, 820; R_ = 92 * s
        c = np.zeros((h, w), np.uint8); cv2.circle(c, (int(cx * 4), int(cy * 4)), int(R_ * 4), 255, -1, cv2.LINE_AA, 2); blend(im, c.astype(np.float32) / 255, 0, 0, NAVY, 0.95)
        g = scaled(alpha_img("2", bebas(130)), s); blend(im, g, cx - g.shape[1] / 2, cy - g.shape[0] / 2 + 4, PINK)
        text_at(im, "РАЗМЕР ≈", mont(28, 650), cx - R_ - 18, cy, NAVY, cl(p2 * 2), "r")
    return im

def bmi_panel(im, T):
    """the hook: a glass panel on the photo with the BMI counting up to 37 and a scale with a marker"""
    p = eo((T - 0.35) / 0.4)
    if p <= 0: return
    x0, y0, x1, y1 = 70, 600, PW - 70, 900; panel(im, x0, y0 + 30 * (1 - p), x1, y1 + 30 * (1 - p), WHITE, 0.86 * p, 34)
    oy = 30 * (1 - p); n = int(round(37 * eo((T - 0.5) / 1.1)))
    text_at(im, "ИМТ", mont(44, 700), x0 + 60, y0 + 110 + oy, NAVY, p, "l")
    g = alpha_img(str(n), bebas(230)); blend(im, g, x1 - 60 - g.shape[1], y0 + 2 + oy, NAVY, p)
    bx0, bx1, by = x0 + 60, x1 - 60, y0 + 228 + oy; lo, hi = 15, 45
    bar = np.zeros((14, bx1 - bx0, 3), np.float32); u = np.linspace(0, 1, bx1 - bx0)[None, :, None]; bar[:] = PINK * (1 - u) + ROSE * u
    m = rmask(bx1 - bx0, 14, 7); reg = im[int(by):int(by) + 14, bx0:bx1]; reg[:] = reg * (1 - m[..., None] * p) + bar * m[..., None] * p
    for v in (18.5, 25, 30, 35, 40):
        x = bx0 + (v - lo) / (hi - lo) * (bx1 - bx0); text_at(im, f"{v:g}".replace(".", ","), mont(22, 600), x, by + 42, NAVY, p * 0.7)
    x = bx0 + (max(n, lo) - lo) / (hi - lo) * (bx1 - bx0); c = np.zeros(im.shape[:2], np.uint8)
    cv2.circle(c, (int(x * 4), int((by + 7) * 4)), 15 * 4, 255, -1, cv2.LINE_AA, 2); blend(im, c.astype(np.float32) / 255, 0, 0, NAVY, p)

def glow(im, cx, cy, rx, ry, p, col=PINK):
    """a soft lit zone with a ring (crop px)"""
    if p <= 0: return
    m = np.zeros(im.shape[:2], np.float32); X, Y = C(cx, cy); RX, RY = rx * KP, ry * KP
    cv2.ellipse(m, (int(X), int(Y)), (int(RX), int(RY)), 0, 0, 360, 1.0, -1); m = cv2.GaussianBlur(m, (0, 0), 22)
    blend(im, m, 0, 0, col, 0.22 * p)
    r = np.zeros(im.shape[:2], np.uint8); cv2.ellipse(r, (int(X * 4), int(Y * 4)), (int(RX * 4), int(RY * 4)), 0, 0, int(360 * eo(p)), 255, 3, cv2.LINE_AA, 2)
    blend(im, r.astype(np.float32) / 255, 0, 0, WHITE, 0.85 * p)

def card_content(k, T):
    """the image on the card of shot k at time T"""
    t0, kind = SHOTS[k]
    if kind in ("surg", "surg_stamp"): return surgeon_card(T, t0)
    if kind == "close": return surgeon_card(T, t0, True)
    if kind == "hook":
        im = zoomed(screen_photo(10.0), 1.12 - 0.08 * eo(T / 2.5), PW / 2, PH * 0.5).copy(); bmi_panel(im, T); return im
    if kind == "mark_abd": return zoomed(screen_photo(100.6 + (T - t0) * 9.8 / 2.5), 1.18, *C(244, 230))
    if kind == "mark_br": return zoomed(screen_photo(110.2 + (T - t0) * 4.3 / 1.7), 1.25, *C(226, 140))
    if kind == "abd":
        im = screen_photo(10.0).copy(); scheme_abd(im, T); return zoomed(im, 1.12, *C(244, 230))
    if kind == "breast": return scheme_breast(T)
    if kind == "wide": return zoomed(screen_photo(10.0), 1.0 + 0.18 * (1 - eo((T - t0) / 1.6)), PW / 2, PH * 0.45)
    if kind == "stages":
        w, h, _ = GEO["G"]; im = np.ones((h, w, 3), np.float32) * CREAM
        text_at(im, "ОПЕРАЦИЮ ДЕЛИМ", mont(40, 700), w / 2, 190, NAVY, eo((T - t0 - 0.1) / 0.3))
        text_at(im, "на два этапа", serif(84), w / 2, 270, ROSE, eo((T - t0 - 0.3) / 0.3))
        return cv2.resize(im, (w, h))
    if kind in ("plan", "final"):
        ts = 149.0 if kind == "plan" else 156.5
        if kind == "plan" and T >= T_LIPO - 0.7: ts = min(156.5, 150.0 + (T - T_LIPO + 0.7) * 4.2)
        im = cv2.resize(screen_photo(ts), (GEO["Q"][0], GEO["Q"][1]), interpolation=cv2.INTER_AREA).copy()
        if kind == "plan":
            big = cv2.resize(im, (PW, PH), interpolation=cv2.INTER_LINEAR)
            glow(big, 226, 118, 125, 58, (T - T_GR1 + 0.1) / 0.45)
            glow(big, 244, 228, 128, 72, (T - T_ZH1 + 0.1) / 0.45)
            for cx in (165, 322): glow(big, cx, 405, 72, 62, (T - T_LIPO + 0.2) / 0.45, np.float32([196, 214, 236]) / 255)
            pill(big, "1 ЭТАП", C(410, 0)[0], C(0, 175)[1], (T - T_GR1 - 0.1) / 0.35, size=30, align="r")
            pill(big, "2 ЭТАП", C(244, 0)[0], C(0, 452)[1], (T - T_LIPO) / 0.35, size=30, col=WHITE, tcol=NAVY, op=0.92)
            im = cv2.resize(big, (GEO["Q"][0], GEO["Q"][1]), interpolation=cv2.INTER_AREA)
        return im
    raise KeyError(kind)

# ---------------- putting the card on the frame: a gentle 3D sway, flips on the cuts
FLIP = 0.5
def card_state(T):
    """(image, w, h, cy, rx, ry, z) of the card at T"""
    k = shot_at(T); t0 = SHOTS[k][0]
    sway_x, sway_y = 0.035 * np.sin(T * 0.8 + 1.0), 0.06 * np.sin(T * 0.6)
    if k > 0 and T < t0 + FLIP / 2:                                       # second half of a flip: the new card comes round
        p = 0.5 + (T - t0) / FLIP
    elif k + 1 < len(SHOTS) and T >= SHOTS[k + 1][0] - FLIP / 2:          # first half: the old card turns away (frozen)
        p = 0.5 - (SHOTS[k + 1][0] - T) / FLIP
    else: p = None
    gw, gh, gcy = GEO[KIND_GEO[SHOTS[k][1]]]
    if T < 0.6:                                                           # the very first card swings in from deep
        e = eo(T / 0.6); return card_content(0, T), gw, gh, gcy, sway_x, lerp(-1.3, sway_y, e), lerp(900, 0, e)
    if p is None: return card_content(k, T), gw, gh, gcy, sway_x, sway_y, 0.0
    if p < 0.5:                                                          # the old card, frozen, turns away
        kn = k + 1; img = card_content(k, SHOTS[kn][0] - FLIP / 2); a = np.pi * eio(p); gA, gB = (gw, gh, gcy), GEO[KIND_GEO[SHOTS[kn][1]]]
    else:                                                                # the new one comes round
        kn = k; img = card_content(k, T); a = np.pi * (eio(p) - 1); gA, gB = GEO[KIND_GEO[SHOTS[k - 1][1]]], (gw, gh, gcy)
    ax = (kn % 3 == 2)                                                   # every third cut flips about the horizontal axis
    q = eio(p); w_, h_, cy_ = (lerp(gA[i], gB[i], q) for i in range(3))
    return img, w_, h_, cy_, (a if ax else sway_x), (sway_y if ax else a), 0.0

def put_card(fr, T):
    img, w, h, cy, rx, ry, z = card_state(T)
    if img.shape[1] != int(w) or img.shape[0] != int(h): img = cv2.resize(img, (int(w), int(h)), interpolation=cv2.INTER_AREA)
    bob = 6 * np.sin(T * 1.3); R = rot(rx, ry); P = quad(w, h) @ R.T; dst, _ = proj(P, W / 2, cy + bob, z)
    if abs(area(dst)) < 200: return
    if area(dst) < 0: dst = dst[[1, 0, 3, 2]]
    shadow(fr, dst, 0.28, 30, 28)
    shade = 1 - 0.25 * (1 - abs(np.cos(rx)) * abs(np.cos(ry)))
    warp_onto(fr, (img * shade).astype(np.float32), rmask(img.shape[1], img.shape[0], 34), dst)

# ---------------- tiles: section numbers, the two stages, the stamps
_TF = {}
def tile_face(key, w, h, draw, col=NAVY, r=30):
    if key not in _TF:
        im = np.ones((h, w, 3), np.float32) * col; draw(im); _TF[key] = (im, rmask(w, h, r))
    return _TF[key]
def num_face(txt, col=NAVY, tcol=PINK, w=170, h=170, sub=None):
    def d(im):
        g = alpha_img(txt, bebas(150 if not sub else 120)); blend(im, g, w / 2 - g.shape[1] / 2, h / 2 - g.shape[0] / 2 - (14 if sub else -6), tcol)
        if sub: text_at(im, sub, mont(26, 700), w / 2, h - 38, WHITE if col is NAVY else NAVY)
    return tile_face((txt, sub, w, h), w, h, d, col)
def stamp_face(lines, w=820, h=260):
    def d(im):
        f = bebas(118); y = h / 2 - (len(lines) - 1) * 52
        for ln in lines:
            parts = ln.split("*"); tw = sum(f.getlength(p) for p in parts); x = w / 2 - tw / 2
            for i, p in enumerate(parts):
                if p: g = alpha_img(p, f); blend(im, g, x - 4, y - g.shape[0] / 2, ROSE if i % 2 else NAVY)
                x += f.getlength(p)
            y += 104
    return tile_face(tuple(lines), w, h, d, WHITE, 34)
def tiles(fr, T):
    # section numbers, on the top-left corner of the card
    for ta, tb, txt in ((wt("первое") - 0.1, 14.5, "01"), (wt("второе") - 0.1, 24.3, "02")):
        if ta <= T < tb:
            pi = eo((T - ta) / 0.6); po = eio((T - tb + 0.35) / 0.35); face, m = num_face(txt)
            tile3d(fr, face, m, 205, 560 + 8 * np.sin(T * 1.5), 0.12 * np.sin(T), lerp(-1.6, 0.28 + 0.08 * np.sin(T * 0.9), pi) + 1.6 * po, 0, 34, NAVY, lerp(1.5, 1.0, pi), 1 - po)
    # the two stages
    t0 = SHOTS[[s[1] for s in SHOTS].index("stages")][0]; t1 = SHOTS[[s[1] for s in SHOTS].index("plan")][0]
    if t0 - 0.1 <= T < t1 + 0.2:
        po = eio((T - t1 + 0.05) / 0.3)
        for i, (txt, ta) in enumerate((("1", T_DVA - 0.25), ("2", T_DVA + 0.05))):
            pi = eo((T - ta) / 0.55)
            if pi <= 0: continue
            face, m = num_face(txt, NAVY if i == 0 else WHITE, PINK if i == 0 else NAVY, 250, 290, "ЭТАП")
            tile3d(fr, face, m, 540 + (i * 2 - 1) * 175, 1090 + 10 * np.sin(T * 1.6 + i), 0.18 * np.sin(T * 1.2 + i), lerp(-2.2, (0.3 if i == 0 else -0.3), pi) + 1.5 * po, 0.05 * (1 - 2 * i), 46, NAVY if i == 0 else PINK * 0.9, lerp(1.6, 1.0, pi), 1 - po)
    # stamps
    for ta, tb, lines, y in ((T_HUD - 0.25, SHOTS[8][0] - 0.05, ["НО ХУДЕТЬ ОНА", "*НЕ ХОЧЕТ!*"], 1030),
                             (SHOTS[9][0] + 0.45, SHOTS[10][0] - 0.05, ["ВСЁ ЗА ОДИН РАЗ", "*ДЕЛАТЬ НЕ БУДЕМ*"], 1180)):
        if ta <= T < tb:
            pi = (T - ta) / 0.35; po = eio((T - tb + 0.3) / 0.3); face, m = stamp_face(lines)
            s = lerp(1.9, 1.0, eo(pi)); sh = 10 * (1 - cl((T - ta - 0.35) / 0.3)) * np.sin(T * 80) if T > ta + 0.35 else 0
            tile3d(fr, face, m, 540 + sh, y, 0.10 * np.sin(T * 1.3), 0.12 * np.sin(T * 0.9) + 1.5 * po, -0.05, 24, PINK * 0.85, s, cl(pi * 2) * (1 - po))

# ---------------- headline (top) and the small lines
HEADS = [(0.0, SHOTS[2][0] - 2.6, "ИМТ 37.", "Я возьмусь за эту операцию?", "Разбираю запрос пациентки"),
         (SHOTS[2][0] - 2.6, 14.62, "Запрос 01", "живот и талия", None),
         (14.62, 24.42, "Запрос 02", "уменьшение и подтяжка груди", None),
         (24.42, 28.86, "Неожиданная деталь:", "её пышные формы", None),
         (28.86, 37.6, "Решение хирурга:", "два этапа", None),
         (37.6, 99, "А вы думали, что перед пластикой", "обязательно нужно стать худой?", None)]
def fit(txt, f0, maxw, mk):
    s = f0
    while mk(s).getlength(txt) > maxw and s > 30: s -= 2
    return mk(s)
def headline(fr, T):
    for t0, t1, a, b, c in HEADS:
        if not (t0 <= T < t1): continue
        fa = fit(a, 56, 920, lambda s: mont(s, 650)); fb = fit(b, 96, 940, serif)
        out = cl((t1 - T) / 0.25) if t1 < DUR else 1.0; lift = 14 * (1 - out)
        pa = eo((T - t0 - 0.05) / 0.35) * out; pb = eo((T - t0 - 0.35) / 0.45) * out
        ia, ib = alpha_img(a, fa), alpha_img(b, fb)
        blend(fr, ia, W / 2 - ia.shape[1] / 2, 238 + 12 * (1 - pa) - lift, NAVY, pa)
        blend(fr, ib, W / 2 - ib.shape[1] / 2, 288 + 16 * (1 - pb) - lift, ROSE, pb)
        if c:
            pc = eo((T - t0 - 0.8) / 0.4) * out; ic = alpha_img(c, mont(28, 500)); blend(fr, ic, W / 2 - ic.shape[1] / 2, 400 - lift, NAVY, pc * 0.8)
NOTES = [(SHOTS[8][0] + 0.3, SHOTS[9][0] - 0.05, ["Её желание сохранить пышные формы", "тоже учитываем при планировании."], 1405),
         ]
def notes(fr, T):
    for ta, tb, lines, y in NOTES:
        p = win(T, ta, tb, 0.35, 0.25)
        if p <= 0: continue
        f = mont(30, 600); w = max(f.getlength(l) for l in lines) + 70; h = 46 * len(lines) + 40; oy = 20 * (1 - p)
        panel(fr, W / 2 - w / 2, y - h / 2 + oy, W / 2 + w / 2, y + h / 2 + oy, WHITE, 0.9 * p, 26)
        for i, l in enumerate(lines): text_at(fr, l, f, W / 2, y - h / 2 + 20 + 23 + 46 * i + oy, NAVY, p)
    # the plan: the list under the card, then the caveat
    ta = SHOTS[11][0] + 0.2; tb = SHOTS[12][0]
    if ta <= T < tb:
        rows = [("1-й этап:", "грудь и живот", T_GR1 - 0.2), ("2-й этап:", "липосакция бёдер", T_LIPO - 0.1)]
        for i, (a, b, t_) in enumerate(rows):
            p = eo((T - t_) / 0.35) * (1 - eio((T - tb + 0.25) / 0.25))
            if p <= 0: continue
            y = 1352 + i * 62; x = 150 + 30 * (1 - p)
            panel(fr, x - 26, y - 26, x + 640, y + 26, WHITE, 0.88 * p, 26)
            wa = text_at(fr, a, mont(30, 750), x, y, ROSE, p, "l"); text_at(fr, b, mont(30, 600), x + wa + 6, y, NAVY, p, "l")
        p = win(T, ta + 0.6, tb, 0.4, 0.25); f = mont(22, 500)
        for i, l in enumerate(["Это предварительно озвученный план. Возможность и объём", "операции определяются после очного обследования."]):
            text_at(fr, l, f, W / 2, 1480 + i * 30, NAVY, p * 0.85)
    if T >= SHOTS[12][0]:
        p = eo((T - SHOTS[12][0] - 0.9) / 0.5); f = mont(26, 500)
        for i, l in enumerate(["Решение зависит от состояния здоровья, рисков", "и возможностей безопасной коррекции."]):
            text_at(fr, l, f, W / 2, 1360 + i * 36, NAVY, p * 0.9)

# ---------------- captions: short phrases that change place; the strong words in big pink Bebas
STRONG = ("37", "оперировать", "живот", "абдоминопластику", "диастаза", "талию", "грудь", "т-образная", "подтяжка", "уменьшением",
          "двойку", "худой", "пышные", "формы", "два", "этапа", "первый", "вторым", "липосакцию")
def is_strong(w): return w.lower().strip(",.?!") in STRONG
CHUNKS = []; _cur = []
for i, w in enumerate(WORDS):
    if _cur and (w[0] - _cur[-1][1] > 0.6): CHUNKS.append(_cur); _cur = []
    _cur.append(w)
    if w[2][-1] in ",.?!" or len(_cur) >= 3 or (is_strong(w[2]) and len(_cur) >= 2): CHUNKS.append(_cur); _cur = []
if _cur: CHUNKS.append(_cur)
ANCH = {"S": [(540, 1520, "c"), (110, 1340, "l"), (860, 1440, "r"), (540, 1250, "c")],
        "P": [(540, 1515, "c"), (110, 1515, "l"), (860, 1515, "r")],
        "G": [(540, 1540, "c"), (110, 1540, "l"), (860, 1540, "r")],
        "Q": [(540, 1300, "c")]}
def anchor_for(ci, T0):
    k = shot_at(T0 + 0.05); kind = SHOTS[k][1]; g = KIND_GEO[kind]
    if kind == "surg_stamp": return (540, 1520, "c")
    if kind == "close": return [(540, 1515, "c"), (110, 1290, "l")][ci % 2]
    if kind == "plan": return None                                       # the list speaks there
    if kind in ("hook",): return (540, 1515, "c")
    a = ANCH[g]; return a[ci % len(a)]
def captions(fr, T):
    for ci, ch in enumerate(CHUNKS):
        a = ch[0][0] - 0.05; o = min(ch[-1][1] + 0.2, CHUNKS[ci + 1][0][0] - 0.05) if ci + 1 < len(CHUNKS) else ch[-1][1] + 0.3
        if not (a <= T < o): continue
        anc = anchor_for(ci, a)
        if anc is None: return
        x, y, al = anc; p = eback((T - a) / 0.25); sc = 0.85 + 0.15 * p
        imgs = []
        for w in ch:
            s = is_strong(w[2]); txt = w[2].upper().strip(",.?!") if s else w[2].strip(",.")
            imgs.append((alpha_img(txt, bebas(64) if s else mont(36, 600)), s, w))
        sp = 12; tw = sum(m.shape[1] for m, _, _ in imgs) + sp * (len(imgs) - 1); hh = 34
        x0 = {"c": x - (tw / 2 + 24) * sc, "l": x, "r": x - (tw + 48) * sc}[al]
        blend(fr, rmask((tw + 48) * sc, hh * 2 * sc, hh * sc), x0, y - hh * sc, NAVY, 0.84 * min(1, p * 2))
        cx = x0 + 24 * sc
        for m, s, w in imgs:
            on = w[0] - 0.03 <= T < w[1] + 0.05; pop = 1 + (0.12 * (1 - cl((T - w[0]) / 0.25)) if s and T >= w[0] else 0)
            g = scaled(m, sc * pop); col = PINK if (s or on) else WHITE
            blend(fr, g, cx + (m.shape[1] * sc - g.shape[1]) / 2, y - g.shape[0] / 2 + (3 if s else 0), col if (s or on or T >= w[0]) else WHITE, min(1, p * 2) * (1.0 if T >= w[0] - 0.03 else 0.55))
            cx += (m.shape[1] + sp) * sc

# ---------------- logo
_lg = np.asarray(Image.open(os.path.join(SRC, "logo.png")).convert("RGBA"))[..., 3].astype(np.float32) / 255
_ys, _xs = np.where(_lg > 0.05); _lg = _lg[_ys.min():_ys.max() + 1, _xs.min():_xs.max() + 1]
LOGO = cv2.resize(_lg, (190, int(_lg.shape[0] * 190 / _lg.shape[1])), interpolation=cv2.INTER_AREA)
def logo(fr, T):
    kind = SHOTS[shot_at(T)][1]
    col, op = (WHITE, 0.85) if KIND_GEO[kind] == "S" else (NAVY, 0.75)
    blend(fr, LOGO, W / 2 - LOGO.shape[1] / 2, 1572, col, op)

def render(T):
    fr = backdrop(T); put_card(fr, T); tiles(fr, T); notes(fr, T); captions(fr, T); headline(fr, T); logo(fr, T)
    return fr
def to8(fr): return (np.clip(fr, 0, 1) * 255 + 0.5).astype(np.uint8)

# ---------------- audio: the voice, the client's sound pack, a few synthesized accents
rng = np.random.default_rng(11)
def lp(x, fc): X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(X / np.sqrt(1 + (f / fc) ** 2), len(x))
def hp(x, fc): return x - lp(x, fc)
def env(n, a, d): t = np.arange(n) / SR; return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)
def glass(f=1760, dur=1.4):
    n = int(dur * SR); t = np.arange(n) / SR
    return sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / d) for r, a, d in [(1, 1, 0.6), (2.76, 0.45, 0.3), (5.4, 0.2, 0.15)]) * env(n, 0.002, 9) / 1.6
def boom(dur=0.7):
    n = int(dur * SR); t = np.arange(n) / SR; f = 46 + 70 * np.exp(-t / 0.05); x = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.003, 0.22)
    return x + 0.3 * lp(rng.standard_normal(n), 300) * env(n, 0.001, 0.05)
def pop():
    n = int(0.08 * SR); t = np.arange(n) / SR; f = 1200 * np.exp(-t / 0.02) + 300; return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 0.025)
def scratch(dur):
    n = int(dur * SR); x = lp(hp(rng.standard_normal(n), 2500), 7000); g = 0.6 + 0.4 * np.abs(np.sin(np.arange(n) / SR * 2 * np.pi * 5.5))
    f = np.minimum(1, np.minimum(np.arange(n), n - np.arange(n)) / (0.04 * SR)); return x * g * f / 3
SOUNDS = {"whoosh": (0.0, 0.36), "snap": (0.58, 0.72), "ticks": (1.95, 3.05), "card": (3.15, 3.58), "roll": (3.98, 4.56)}
def build_audio(path):
    n = int(DUR * SR); vo = np.zeros(n); fx = np.zeros(n)
    s48 = os.path.join(WORK, "surgeon48.wav")
    if not os.path.exists(s48): subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", SURG, "-ac", "1", "-ar", str(SR), s48], check=True)
    w = wave.open(s48); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64) / 32768
    for a, o, t0 in PARTS:
        seg = x[int(a * SR):int(o * SR)].copy(); f = int(0.02 * SR); seg[:f] *= np.linspace(0, 1, f); seg[-f:] *= np.linspace(1, 0, f)
        i = int(t0 * SR); vo[i:i + len(seg)] += seg[:n - i]
    w = wave.open(os.path.join(SRC, "sounds.wav")); y = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64).reshape(-1, w.getnchannels()).mean(1) / 32768
    U = {k: y[int(a * SR):int(b * SR)] / (np.abs(y[int(a * SR):int(b * SR)]).max() + 1e-9) for k, (a, b) in SOUNDS.items()}
    def put(s, t, g):
        i = int(t * SR)
        if i < 0 or i >= n: return
        fx[i:i + len(s)] += s[:n - i] * g
    put(U["whoosh"], 0.0, 0.35)
    for k in range(1, len(SHOTS)): put(U["whoosh"], SHOTS[k][0] - 0.2, 0.3)
    for k in range(12): put(pop(), 0.5 + k * 0.09, 0.10)                 # the number counting up
    put(U["snap"], 1.6, 0.3)
    for ta in (wt("первое") - 0.1, wt("второе") - 0.1, T_DVA - 0.25, T_DVA + 0.05): put(U["card"], ta, 0.35)
    put(scratch(0.8), T_ABD - 0.1, 0.18); put(scratch(0.7), T_DIA + 0.45, 0.14); put(scratch(1.3), T_TOBR - 0.1, 0.18)
    put(scratch(2.4), SHOTS[2][0], 0.10); put(scratch(1.6), SHOTS[5][0], 0.10); put(scratch(1.4), T_LIPO - 0.7, 0.10)
    for ta in (T_HUD - 0.25 + 0.3, SHOTS[9][0] + 0.45 + 0.3): put(U["snap"], ta, 0.4); put(boom(), ta, 0.35)
    for ta in (T_GR1, T_ZH1, T_LIPO): put(glass(1760, 1.0), ta, 0.06)
    put(pop(), T_DVO, 0.2); put(glass(1320, 2.2), SHOTS[12][0] + 0.1, 0.10)
    mix = vo + fx; mix /= max(1e-9, np.abs(mix).max()) * 1.05
    raw = os.path.join(WORK, "mix_raw.wav")
    with wave.open(raw, "w") as o:
        o.setnchannels(1); o.setsampwidth(2); o.setframerate(SR); o.writeframes((mix * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", str(SR), "-ac", "2", path], check=True)

def cover(path):
    fr = backdrop(3.0); im = screen_photo(10.0); R = rot(0.03, 0.12); dst, _ = proj(quad(PW, PH) @ R.T, W / 2, 1000)
    shadow(fr, dst, 0.28, 30, 28); warp_onto(fr, im, rmask(PW, PH, 34), dst)
    face, m = num_face("37", NAVY, PINK, 230, 250, "ИМТ"); tile3d(fr, face, m, 830, 590, 0.12, -0.35, 0.06, 40, NAVY)
    fa = mont(60, 700); fb = serif(100)
    for txt, f, col, y in (("ИМТ 37.", fa, NAVY, 236), ("Возьмусь ли я за операцию?", fit("Возьмусь ли я за операцию?", 100, 950, serif), ROSE, 296)):
        a = alpha_img(txt, f); blend(fr, a, W / 2 - a.shape[1] / 2, y, col)
    for i, l in enumerate(["Разбор пациентки, которая хочет", "сохранить пышные формы"]):
        text_at(fr, l, mont(34, 600), W / 2, 1535 + i * 46, NAVY)
    cv2.imwrite(path, cv2.cvtColor(to8(fr), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 94])

if __name__ == "__main__":
    print(f"duration {DUR:.2f}s; voice ends {T_VEND:.2f}; shots", [(round(t, 2), k) for t, k in SHOTS])
    if "--preview" in sys.argv:
        for t in [float(v) for v in sys.argv[sys.argv.index("--preview") + 1].split(",")]:
            cv2.imwrite(os.path.join(WORK, f"pv_{t:05.2f}.jpg"), cv2.cvtColor(to8(render(t)), cv2.COLOR_RGB2BGR))
        sys.exit()
    if "--cover" in sys.argv: cover(os.path.join(OUT, f"{NAME}_cover.jpg")); sys.exit()
    build_audio(os.path.join(WORK, "mix.wav"))
    vid = os.path.join(WORK, "video.mp4")
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", vid], stdin=subprocess.PIPE)
    for i in range(int(round(DUR * FPS))): p.stdin.write(to8(render(i / FPS)).tobytes())
    p.stdin.close(); p.wait()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", vid, "-i", os.path.join(WORK, "mix.wav"), "-c:v", "copy", "-af", "volume=1.8dB,alimiter=limit=0.89:level=false", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
                    os.path.join(OUT, f"{NAME}.mp4")], check=True)
    cover(os.path.join(OUT, f"{NAME}_cover.jpg")); print("done")
