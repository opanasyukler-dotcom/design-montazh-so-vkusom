#!/usr/bin/env python3
"""Reels — динамичный монтаж под трек «Burn For You»: грудь через 5 дней после операции.

Every cut lands on a beat of the track (librosa beat grid, reel time = track time - T0); every shot is used once, in story order:
the patient (ДО in motion, the surgeon's voice from the examination; the examination and marking with its own sound) → the surgeon
(the operating room, 0.5x slow motion, the close-up) → the results: front / 3/4 / side, ДО for 2 beats, the slider on a beat
(the 3/4 one on the chorus drop), ПОСЛЕ for 2 beats; her own clip and voice; the logo. The music ducks under the voices.
The patient is never shown above the neck (heads faded out / cropped; her own clip comes with the face blurred).

usage: REEL_SRC=<dir: logo.png, _work/{track.wav, beats.npy, p_{do,po}_{front,34,side}.png (tools/align_pairs_full.py),
                 do_vid.mp4, mark.mp4, surg.mp4, po_vid.mp4 (30 fps 1080x1920), or120.mp4 (120 fps 1080x1920),
                 IMG_0361/0362/0375.wav (48 kHz sound of do_vid / mark / po_vid)}>
       python3 tools/reel_dynamic_burn.py [--preview t1,t2 | --cover | --audio-only]
"""
import os, sys, subprocess, wave, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.environ.get("REEL_SRC", os.path.join(ROOT, "dl_dynamic_burn"))
WORK = os.path.join(SRC, "_work")
NAME = "Reels_dynamic_burn"
W, H, FPS, SR = 1080, 1920, 30, 48000
NAVY = np.float32([0, 12, 40]) / 255; PINK = np.float32([233, 197, 193]) / 255; WHITE = np.float32([1, 1, 1]); DEEP = np.float32([0, 5, 20]) / 255

def cl(x): return min(1.0, max(0.0, x))
def eo(x): x = cl(x); return 1 - (1 - x) ** 3
def eio(x): x = cl(x); return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2
def eback(x): x = cl(x); c = 1.7; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def lerp(a, b, p): return a + (b - a) * p

# ---------------- beat grid
T0 = 3.0                                                               # the reel starts 3 s into the track: its first big hit lands at 1.22 s
B = np.load(os.path.join(WORK, "beats.npy")) - T0
B = B[B > 0]                                                           # B[k]: k-th beat in reel time (B[2] = 1.25 the hit, B[34] = 16.99 the drop)

# ---------------- text
FD = os.path.join(ROOT, "fonts"); _FC = {}
def bebas(size):
    if ("b", size) not in _FC: _FC[("b", size)] = ImageFont.truetype(os.path.join(FD, "bebas-neue-700-normal.woff"), size)
    return _FC[("b", size)]
def mont(size, wght=300):
    if ("m", size, wght) not in _FC:
        f = ImageFont.truetype(os.path.join(FD, "Montserrat-VariableFont_wght.ttf"), size); f.set_variation_by_axes([wght]); _FC[("m", size, wght)] = f
    return _FC[("m", size, wght)]
def alpha_img(txt, f):
    asc, desc = f.getmetrics(); P = int(f.size * 0.18); im = Image.new("L", (int(f.getlength(txt)) + 8, asc + desc + 4 + 2 * P), 0)
    ImageDraw.Draw(im).text((4, 2 + P + asc), txt, font=f, fill=255, anchor="ls"); return np.asarray(im, np.float32) / 255
def blend(fr, a, x, y, col, op=1.0):
    x, y = int(round(x)), int(round(y)); h, w = a.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0 or op <= 0.003: return
    m = a[y0 - y:y1 - y, x0 - x:x1 - x, None] * op; reg = fr[y0:y1, x0:x1]; reg *= 1 - m; reg += m * col

class Head:
    """centred lines (*word* = pink), Bebas or Montserrat; every word rises and fades in on its own (a key click each)"""
    def __init__(s, lines, size, y, maxw=920, stag=0.07, font="bebas", wght=400):
        F = (lambda z: bebas(z)) if font == "bebas" else (lambda z: mont(z, wght))
        while max(F(size).getlength(ln.replace("*", "")) for ln in lines) > maxw: size -= 2
        f = F(size); s.rows = []; pink = False; s.y = y; s.lh = int(size * (0.95 if font == "bebas" else 1.3)); s.stag = stag; i = 0; sp = int(size * (0.18 if font == "bebas" else 0.28))
        for ln in lines:
            row, x = [], 0
            for wd in ln.split(" "):
                if wd.startswith("*"): pink = True
                a = alpha_img(wd.replace("*", ""), f); row.append((a, x, PINK if pink else WHITE, i)); i += 1; x += a.shape[1] + sp
                if wd.endswith("*"): pink = False
            s.rows.append((row, x - sp))
        s.h = s.lh * len(lines); s.n = i
    def draw(s, fr, t, t0, t1=99.0):
        lt = t - t0; out = 1 - eio((t - t1) / 0.25)
        if lt < 0 or out <= 0: return
        for r, (row, w) in enumerate(s.rows):
            for a, x, col, i in row:
                p = eo((lt - i * s.stag) / 0.35)
                if p > 0: blend(fr, a, W / 2 - w / 2 + x - 4, s.y + r * s.lh + 40 * (1 - p), col, p * out)

def caption(fr, txt, y, t, t0, t1, size=40):
    """thin Montserrat, centred, no underlay"""
    p = eo((t - t0) / 0.3) * (1 - eio((t - t1 + 0.25) / 0.25))
    if p <= 0: return
    a = _cap(txt, size); blend(fr, a, W / 2 - a.shape[1] / 2, y + 16 * (1 - p), WHITE, p)
_CAPS = {}
def _cap(txt, size):
    if (txt, size) not in _CAPS: _CAPS[(txt, size)] = alpha_img(txt, mont(size, 400))
    return _CAPS[(txt, size)]

def chip(fr, txt, x, y, op=1.0):
    if op <= 0: return
    a = alpha_img(txt, mont(30, 600)); w, h = a.shape[1] + 34, 58
    box = np.zeros((h + 4, w + 4), np.float32); box[2:h + 2, 2:w + 2] = 1; blend(fr, box, x, y, NAVY, 0.8 * op)
    ln = np.zeros((h + 4, w + 4), np.uint8); cv2.rectangle(ln, (2, 2), (w + 1, h + 1), 255, 2, cv2.LINE_AA); blend(fr, ln.astype(np.float32) / 255, x, y, PINK, op)
    blend(fr, a, x + 17, y + 2 + (h - a.shape[0]) / 2 + 2, WHITE, op)

_lg = np.asarray(Image.open(os.path.join(SRC, "logo.png")).convert("RGBA"))[..., 3].astype(np.float32) / 255
_ys, _xs = np.where(_lg > 0.05); _lg = _lg[_ys.min():_ys.max() + 1, _xs.min():_xs.max() + 1]
def logo_alpha(width): return cv2.resize(_lg, (width, int(_lg.shape[0] * width / _lg.shape[1])), interpolation=cv2.INTER_AREA)
LOGO_S = logo_alpha(200); LOGO_L = logo_alpha(380)

# ---------------- sources
class Src:
    """sequential reader (seeks only by reopening); the frame passes through fx (cleanup) once"""
    def __init__(s, name, fps=30, fx=None): s.path = os.path.join(WORK, name); s.fps = fps; s.fx = fx; s.cap = None; s.i = -1; s.f = None; s.out = None
    def get(s, i):
        i = max(0, int(i))
        if s.cap is None or i < s.i: s.cap = cv2.VideoCapture(s.path); s.i = -1
        moved = False
        while s.i < i:
            ok, f = s.cap.read()
            if not ok: break
            s.i += 1; s.f = f; moved = True
        if moved or s.out is None:
            f = s.fx(s.f) if s.fx else s.f; s.out = cv2.cvtColor(f, cv2.COLOR_BGR2RGB).astype(np.float32) / 255
        return s.out
    def at(s, t): return s.get(round(t * s.fps))

def detext(f, y0=1200, y1=1370):
    """her clip has white subtitles burned in at y≈1240–1330: thin bright strokes → inpainted"""
    b = f[y0:y1]; hsv = cv2.cvtColor(b, cv2.COLOR_BGR2HSV); g = cv2.cvtColor(b, cv2.COLOR_BGR2GRAY)
    th = cv2.morphologyEx(g, cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
    m = ((th > 18) & (hsv[..., 1] < 70) & (g > 150)).astype(np.uint8) * 255; m = cv2.dilate(m, np.ones((5, 5), np.uint8))
    out = f.copy(); out[y0:y1] = cv2.inpaint(b, m, 4, cv2.INPAINT_TELEA); return out
def surg_half(f):
    """the clip is a split screen (IV bag with an editor watermark on top) — keep the surgeon's half only"""
    return f[960:1920]
V = {"do": Src("do_vid.mp4"), "mark": Src("mark.mp4"), "surg": Src("surg.mp4", fx=surg_half),
     "po": Src("po_vid.mp4", fx=detext), "or": Src("or120.mp4", 120)}

def cover(img, z=1.0, fx=0.5, fy=0.5):
    ih, iw = img.shape[:2]; s = max(W / iw, H / ih) * z
    tx = min(0, max(W - iw * s, W / 2 - fx * iw * s)); ty = min(0, max(H - ih * s, H / 2 - fy * ih * s))
    return cv2.warpAffine(img, np.float32([[s, 0, tx], [0, s, ty]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
def zoomc(img, z, cx=540, cy=960):
    if abs(z - 1) < 1e-3: return img
    return cv2.warpAffine(img, np.float32([[z, 0, cx - cx * z], [0, z, cy - cy * z]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

P = {(a, n): cv2.imread(os.path.join(WORK, f"p_{a}_{n}.png"))[..., ::-1].astype(np.float32) / 255 for a in ("do", "po") for n in ("front", "34", "side")}

# ---------------- the edit: (start beat, kind, args); a shot runs until the next one starts
def b(k): return float(B[k])
SHOTS = [                                        # every shot once, in story order: the patient → the surgeon → the results
    (None, "do", (0.0, 1.0)),                   # ПАЦИЕНТКА: ДО in motion, the hands come down — the surgeon's voice from the examination
    (8, "mark", (0.0, 1.0)),                     # the examination and the marking, its own sound
    (21, "or", (0.3, 1.0, None)),                # ХИРУРГ: (source s, speed, label) 120 fps → 0.5 = slow motion
    (23, "surg", (0.6, 1.0, 0.62)),
    (25, "or", (4.9, 0.5, None)),
    (27, "or", (9.2, 0.5, None)),
    (30, "pair", ("front", 32)),                 # РЕЗУЛЬТАТЫ: ДО two beats, the slider on the beat, ПОСЛЕ two beats
    (34, "pair", ("34", 36)),                    # the chorus drop
    (38, "pair", ("side", 40)),
    (42, "po", (0.0, 1.22, 0.8)),                # her own clip and voice: «Господи, наконец-то они на своих местах»
    (48, "po", (6.75, 1.32, 1.0)),               # «…сразу чувствуешь себя другим человеком»
    (57, "end", None),
]
DUR = b(61) + 0.3
STARTS = [0.0 if s[0] is None else b(s[0]) for s in SHOTS]
DROP = b(34)
VOICE = [(1.75, "IMG_0361", 1.75, 4.22),         # (reel s, source wav, from, to): «Отпускаем. Отлично. Спасибо.»
         (b(8), "IMG_0362", 0.0, 6.43),          # the examination
         (b(42), "IMG_0375", 0.0, 2.98),         # «Господи, наконец-то они на своих местах.»
         (b(48), "IMG_0375", 6.75, 11.2)]        # «Прямо вот всё, когда на своём месте, сразу чувствуешь себя другим человеком.»
CAPS = [(2.0, 2.62, "Отпускаем."), (2.94, 4.1, "Отлично. Спасибо."), (b(8) + 4.56, b(8) + 6.42, "…Они уйдут. Отлично."),
        (b(42) + 0.0, b(42) + 1.3, "Господи, наконец-то"), (b(42) + 1.3, b(42) + 2.95, "они на своих местах!"),
        (b(48) + 0.1, b(48) + 2.1, "Прямо вот всё, когда на своём месте,"), (b(48) + 2.45, b(48) + 4.45, "сразу чувствуешь себя другим человеком")]

def vclip(k, st, t, z=1.0, fy=0.5, speed=1.0, fx=0.5):
    return cover(V[k].at(st + t * speed), z, fx, fy)
def gray(im, k=0.92):
    g = im @ np.float32([0.299, 0.587, 0.114]); return im * (1 - k) + g[..., None] * k
PG = {n: gray(P[("do", n)]) for n in ("front", "34", "side")}                 # ДО in black and white, ПОСЛЕ arrives in colour
NIP = {"front": (776, 645, 540), "34": (749, 679, 850)}                      # nipple-sticker row ДО, ПОСЛЕ (found on p_*.png), arrow x
def pair_z(t, b_slide): return 1.0 + 0.025 * (t - b(b_slide) + 1.0)
def pair(n, t, b_slide):
    """ДО until the slide beat, then a pink-lined slider sweeps ПОСЛЕ in from the left; a slow push all along"""
    ts = b(b_slide); z = pair_z(t, b_slide)
    d, a = zoomc(PG[n], z, 540, 760), zoomc(P[("po", n)], z, 540, 760)
    p = eio((t - ts) / 0.55)
    if p <= 0: fr = d.copy()
    elif p >= 1: fr = a.copy()
    else:
        x = lerp(-10, W + 10, p); m = np.clip((x - xx[:1]) / 3 + 0.5, 0, 1)[..., None]; fr = d * (1 - m) + a * m
        ln = np.clip(1 - np.abs(xx[:1] - x) / 3, 0, 1)[..., None]; fr = fr * (1 - ln) + PINK * ln
        hd = np.zeros((H, W), np.uint8); cv2.circle(hd, (int(x), 760), 40, 255, -1, cv2.LINE_AA); a_ = hd.astype(np.float32)[..., None] / 255; fr = fr * (1 - a_) + PINK * a_
    return fr, p

xx = np.mgrid[0:1, 0:W][1].astype(np.float32); yy = np.arange(H, dtype=np.float32)[:, None, None]
GBOT = (np.clip((yy - 1150) / 600, 0, 1) ** 1.4 * 0.8).astype(np.float32)
NECK = (1 - np.clip((yy - 330) / 90, 0, 1)).astype(np.float32)        # ДО clips: the chin is in the top ~300 rows → faded to deep navy
GCAP = (np.clip((yy - 1020) / 420, 0, 1) ** 1.2 * 0.72).astype(np.float32)   # a soft gradient under the captions on bright shots
GTOP = ((1 - np.clip((yy - 180) / 520, 0, 1)) ** 1.5 * 0.75).astype(np.float32)
def shade(fr, g): fr *= 1 - g; fr += g * DEEP

# the text, placed by meaning: hook → the problem → the task → the operation → the result → her words → the disclaimer
TEXTS = [(Head(["НАКОНЕЦ-ТО ВСЕ", "*НА СВОИХ МЕСТАХ!*"], 116, 258), 0.05, b(8) - 0.1),
         (Head(["ГРУДЬ ПОТЕРЯЛА ФОРМУ", "*И ОПУСТИЛАСЬ*"], 100, 258), b(8) + 0.1, b(14) - 0.05),
         (Head(["*Задача:*", "вернуть более высокое положение", "груди и скорректировать её форму."], 50, 262, maxw=940, font="mont", wght=500, stag=0.05), b(14) + 0.05, b(21) - 0.1),
         (Head(["ВЫПОЛНИЛИ", "*ПОДТЯЖКУ ГРУДИ*"], 116, 258), b(21) + 0.1, b(30) - 0.1),
         (Head(["*5 ДНЕЙ* ПОСЛЕ ОПЕРАЦИИ"], 100, 258), b(30) + 0.1, b(42) - 0.1),
         (Head(["СРАЗУ ЧУВСТВУЕШЬ СЕБЯ", "*ДРУГИМ ЧЕЛОВЕКОМ*"], 100, 258), b(48) + 0.1, b(57) - 0.1)]
DISC = ["Это первые дни после операции.", "Форма груди и рубцы продолжат меняться."]
def disclaimer(fr, t, t0, t1):
    for j, ln in enumerate(DISC): caption(fr, ln, 1500 + j * 44, t, t0 + 0.15 * j, t1, 28)
CAP_Y = 1330

def dashed_h(fr, y, x0, x1, p, op=1.0, dash=22):
    m = np.zeros((H, W), np.uint8); xe = lerp(x0, x1, p); x = x0
    while x < xe: cv2.line(m, (int(x), int(y)), (int(min(x + dash, xe)), int(y)), 255, 4, cv2.LINE_AA); x += 2 * dash
    blend(fr, m.astype(np.float32) / 255, 0, 0, PINK, op)
def arrow_up(fr, x, y0, y1, p, op=1.0):
    if p <= 0: return
    m = np.zeros((H, W), np.uint8); ye = lerp(y0, y1, p); cv2.line(m, (int(x), int(y0)), (int(x), int(ye)), 255, 6, cv2.LINE_AA)
    cv2.fillPoly(m, [np.int32([(x, ye - 26), (x - 18, ye + 4), (x + 18, ye + 4)])], 255, cv2.LINE_AA); blend(fr, m.astype(np.float32) / 255, 0, 0, PINK, op)
def lift_marks(fr, n, t, b_slide, Z):
    """the ДО level drawn while ДО holds; after the slide the ПОСЛЕ level and an arrow up between them"""
    if n not in NIP: return
    yd, yp, ax = NIP[n]; ts = b(b_slide); f = lambda y: 760 + (y - 760) * Z
    dashed_h(fr, f(yd), 110, 970, eo((t - ts + 0.85) / 0.4), 0.9 * (1 - cl((t - ts) / 0.25)) + 0.6 * cl((t - ts - 0.55) / 0.2))
    if t > ts + 0.55:
        q = (t - ts - 0.55) / 0.45; dashed_h(fr, f(yp), 110, 970, eo(q), 0.95); arrow_up(fr, ax, f(yd) - 8, f(yp) + 12, eo((q - 0.4) / 0.6))

def shot_at(t):
    i = max(j for j, s in enumerate(STARTS) if s <= t + 1e-6); return i, SHOTS[i], STARTS[i]

def base(t):
    i, (_, kind, arg), t0 = shot_at(t); lt = t - t0
    punch = 0.06 * (1 - eo(lt / 0.32)) if i else 0.0                    # every cut lands with a small zoom punch
    if kind == "do":
        st, z = arg; fr = vclip("do", st, lt, z + 0.01 * lt, 0.0); shade(fr, NECK); shade(fr, GTOP); shade(fr, GCAP)
        st, z = arg; fr = gray(fr, 0.85); chip(fr, "ДО", 80, 1420); return fr
    if kind == "mark":
        st, z = arg; fr = vclip("mark", st, lt, z * (1 + punch) + 0.012 * lt, 0.0); shade(fr, NECK); shade(fr, GTOP * 0.8); return fr
    if kind == "or":
        st, sp, lab = arg; fr = vclip("or", st, lt, 1.0 + punch + 0.02 * lt, 0.5, sp)
        shade(fr, GTOP * 0.7); return fr
    if kind == "surg":
        st, z, fx = arg; fr = vclip("surg", st, lt, z * (1 + punch), 0.5, fx=fx)
        shade(fr, GBOT * 0.8); shade(fr, GTOP * 0.7); blend(fr, LOGO_S, W / 2 - LOGO_S.shape[1] / 2, 1470, WHITE, 0.9 * eo(lt / 0.25)); return fr
    if kind == "pair":
        n, b_sl = arg; fr, p = pair(n, t, b_sl); zp = 1 + punch * (1.6 if t0 == DROP else 1); fr = zoomc(fr, zp, 540, 760); shade(fr, GTOP * 0.7); shade(fr, GBOT * 0.6)
        lift_marks(fr, n, t, b_sl, pair_z(t, b_sl) * zp); chip(fr, "ДО" if p < 0.5 else "ПОСЛЕ", 80, 1420); return fr
    if kind == "po":
        st, z, fy = arg; fr = vclip("po", st, lt, z * (1 + punch), fy); shade(fr, GCAP); shade(fr, GTOP * 0.75)
        if st < 4: chip(fr, "ПОСЛЕ · 5 дней", 80, 262, eo(lt / 0.3))
        return fr
    if kind == "end":
        fr = cv2.GaussianBlur(vclip("po", 11.2, 0, 1.32, 1.0), (0, 0), 14); k = eo(lt / 0.6); shade(fr, np.float32(0.35 + 0.3 * k))
        blend(fr, LOGO_L, W / 2 - LOGO_L.shape[1] / 2, 820, WHITE, eo((lt - 0.2) / 0.6)); return fr
    raise ValueError(kind)

def render(t):
    fr = np.ascontiguousarray(base(t), np.float32)
    for k in (8, 21, 30, 34, 42, 57):                                   # a white flash on the section hits
        d = t - b(k)
        if 0 <= d < 0.18: fr += (1 - fr) * (0.55 if k == 34 else 0.3) * (1 - d / 0.18) ** 2
    if 0 <= t - DROP < 0.3:                                             # the drop shakes
        k = 1 - (t - DROP) / 0.3; fr = np.roll(fr, (int(14 * k * np.sin((t - DROP) * 90)), int(10 * k * np.cos((t - DROP) * 70))), (0, 1))
    for hd, t0, t1 in TEXTS: hd.draw(fr, t, t0, t1)
    for t0, t1, txt in CAPS: caption(fr, txt, CAP_Y, t, t0, t1 + 0.15, 40 if len(txt) < 30 else 36)
    disclaimer(fr, t, b(30) + 0.6, b(42) - 0.1); disclaimer(fr, t, b(57) + 0.6, 99)
    fo = cl((DUR - t) / 0.6); return fr * fo

# ---------------- cover
COVERS = [["НАКОНЕЦ-ТО ВСЕ", "*НА СВОИХ МЕСТАХ!*"], ["СРАЗУ ЧУВСТВУЕШЬ СЕБЯ", "*ДРУГИМ ЧЕЛОВЕКОМ*"], ["*ПОДТЯЖКА ГРУДИ:*", "5 ДНЕЙ ПОСЛЕ ОПЕРАЦИИ"]]
def make_cover(path, k=0):
    fr = np.zeros((H, W, 3), np.float32) + DEEP
    for a, x0 in (("do", 0), ("po", 540)):
        c = cv2.resize(P[(a, "front")][230:1510], (675, 960), interpolation=cv2.INTER_AREA); fr[260:1220, x0:x0 + 540] = c[:, 67:607]
    fr[260:1220, 539:541] = PINK; chip(fr, "ДО", 40, 280); chip(fr, "ПОСЛЕ", 580, 280)
    g = np.clip((yy - 1000) / 220, 0, 1); fr = fr * (1 - g) + DEEP * g
    hd = Head(COVERS[k], 96, 1260); hd.draw(fr, 99, 0)
    blend(fr, logo_alpha(220), 540 - 110, 1500, WHITE, 0.9)
    cv2.imwrite(path, cv2.cvtColor((np.clip(fr, 0, 1) * 255).astype(np.uint8), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 95])

# ---------------- audio: the track from T0, the voices, sound effects; -14 LUFS
def _wav(name):
    w = wave.open(os.path.join(WORK, name + ".wav")); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64).reshape(-1, w.getnchannels()) / 32768
    return x if x.shape[1] == 2 else np.repeat(x, 2, 1)
def hp(x, fc):
    X = np.fft.rfft(x, axis=0); f = np.fft.rfftfreq(len(x), 1 / SR)[:, None]; return np.fft.irfft(X * (f / fc) ** 2 / (1 + (f / fc) ** 2), len(x), axis=0)
_rng = np.random.default_rng(11)
def _env(n, a, d): t = np.arange(n) / SR; return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)
def _lp(x, fc): X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(X / np.sqrt(1 + (f / fc) ** 2), len(x))
def swoosh(dur=0.45):
    n = int(dur * SR); t = np.arange(n) / SR; r = _rng.standard_normal(n); u = t / dur; x = (_lp(r, 900) * (1 - u) + _lp(r, 6000) * u) * np.sin(np.pi * u) ** 2
    x -= _lp(x, 300); return x / (np.abs(x).max() + 1e-9)
def boom(f=52, dur=1.2):
    n = int(dur * SR); t = np.arange(n) / SR; ph = 2 * np.pi * np.cumsum(f * (1 + 1.5 * np.exp(-t / 0.05))) / SR
    x = np.sin(ph) * _env(n, 0.003, 0.35) + 0.4 * _lp(_rng.standard_normal(n), 400) * _env(n, 0.001, 0.05); return x / np.abs(x).max()
def glass(f=1760, dur=1.6):
    n = int(dur * SR); t = np.arange(n) / SR
    return sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / d) for r, a, d in [(1, 1, 0.6), (2.76, 0.45, 0.3), (5.4, 0.2, 0.15)]) * _env(n, 0.002, 9) / 1.6
def pop(f0=1100, f1=380, dur=0.09):
    n = int(dur * SR); t = np.arange(n) / SR; ph = 2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-t / 0.015)) / SR; return np.sin(ph) * _env(n, 0.001, 0.025)
def _load(fn):
    w = wave.open(fn); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64) / 32768
    if w.getnchannels() == 2: x = x.reshape(-1, 2).mean(1)
    if w.getframerate() != SR: x = np.interp(np.arange(int(len(x) * SR / w.getframerate())) * w.getframerate() / SR, np.arange(len(x)), x)
    return x / (np.abs(x).max() + 1e-9)
def sfx_track(n):
    """the client's own key clicks and tick (keys/, tick.wav) for the words and marks; swooshes into the sections and on the sliders, a boom on the hit and the drop"""
    out = np.zeros(n + 3 * SR); KEYS = [_load(os.path.join(SRC, "keys", f"k{i:03d}.wav")) for i in range(1, 9)]; TICK = _load(os.path.join(SRC, "tick.wav"))
    def put(x, t, g): i = int(max(0, t) * SR); seg = out[i:i + len(x)]; seg += x[:len(seg)] * g
    for j, (hd, t0, _) in enumerate(TEXTS):
        for w in range(hd.n): put(KEYS[(w + j) % 8], t0 + w * hd.stag, 0.22)
    for k in (8, 21, 30, 42, 57): put(swoosh(0.45), b(k) - 0.3, 0.16)
    for _, kind, arg in SHOTS:
        if kind == "pair":
            ts = b(arg[1]); put(swoosh(0.55), ts - 0.05, 0.2); put(TICK, ts - 0.1, 0.35)
            if arg[0] in NIP: put(pop(), ts - 0.85, 0.25); put(pop(1300, 500), ts + 0.55, 0.25); put(TICK, ts + 1.0, 0.4)
    put(boom(), b(2), 0.35); put(boom(46, 1.6), DROP, 0.5); put(TICK, b(42) + 0.05, 0.35)
    put(glass(1174.7), b(57) + 0.25, 0.12)
    return out[:n]

def build_audio(path):
    """the track from T0; the voices from the examination and her clip on top, the music ducked under them; -14 LUFS"""
    n = int(DUR * SR); x = _wav("track"); mus = x[int(T0 * SR):int(T0 * SR) + n]; mus = np.pad(mus, ((0, n - len(mus)), (0, 0)))
    mus = mus / np.sqrt(np.mean(mus ** 2)) * 0.1; vo = np.zeros((n, 2)); act = np.zeros(n)
    for t0, name, a, o in VOICE:
        sg = hp(_wav(name)[int(a * SR):int(o * SR)].mean(1, keepdims=True).repeat(2, 1), 110); fi, fo = int(0.04 * SR), int(0.12 * SR)
        sg[:fi] *= (np.sin(np.linspace(0, np.pi / 2, fi)) ** 2)[:, None]; sg[-fo:] *= (np.cos(np.linspace(0, np.pi / 2, fo)) ** 2)[:, None]
        rr = np.sqrt(np.mean(sg[:len(sg) // 960 * 960, 0].reshape(-1, 960) ** 2, 1)); sg *= 0.2 / (np.sqrt(np.mean(np.sort(rr)[-max(1, len(rr) // 4):] ** 2)) + 1e-6)
        i = int(t0 * SR); vo[i:i + len(sg)] += sg[:n - i]; act[max(0, i - int(0.15 * SR)):i + len(sg)] = 1
    vo = np.tanh(vo * 1.4) / 1.4; k = int(0.2 * SR); duck = np.convolve(act, np.ones(k) / k, "same")
    tt = np.arange(n) / SR; mus *= ((1 - 0.72 * duck) * np.clip(tt / 0.04, 0, 1) * np.clip((DUR - tt) / 3.2, 0, 1) ** 1.6)[:, None]
    fx = sfx_track(n) * (1 - 0.5 * duck) * np.clip((DUR - tt) / 1.0, 0, 1)
    mix = mus + vo + fx[:, None] * np.float64([[0.95, 1.0]]); mix /= max(1, np.abs(mix).max() / 0.95); tmp = path + ".raw.wav"
    with wave.open(tmp, "wb") as o: o.setnchannels(2); o.setsampwidth(2); o.setframerate(SR); o.writeframes((mix * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", str(SR), path], check=True); os.remove(tmp)

def to8(fr): return (np.clip(fr, 0, 1) * 255 + 0.5).astype(np.uint8)
if __name__ == "__main__":
    print(f"duration {DUR:.2f}s; cuts", [round(s, 2) for s in STARTS])
    if "--preview" in sys.argv:
        for t in [float(x) for x in sys.argv[sys.argv.index("--preview") + 1].split(",")]:
            cv2.imwrite(os.path.join(WORK, f"prev_{t:05.2f}.jpg"), cv2.cvtColor(to8(render(t)), cv2.COLOR_RGB2BGR))
        sys.exit()
    if "--cover" in sys.argv:
        for k in range(len(COVERS)): make_cover(os.path.join(ROOT, f"{NAME}_cover{k + 1}.jpg"), k)
        sys.exit()
    build_audio(os.path.join(WORK, "mix.wav"))
    if "--audio-only" in sys.argv: sys.exit()
    vid = os.path.join(WORK, "video.mp4")
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", vid], stdin=subprocess.PIPE)
    for i in range(int(round(DUR * FPS))): p.stdin.write(to8(render(i / FPS)).tobytes())
    p.stdin.close(); p.wait()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", vid, "-i", os.path.join(WORK, "mix.wav"), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
                    os.path.join(ROOT, f"{NAME}.mp4")], check=True)
    for k in range(len(COVERS)): make_cover(os.path.join(ROOT, f"{NAME}_cover{k + 1}.jpg"), k)
    print("done")
