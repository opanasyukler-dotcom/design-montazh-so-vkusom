#!/usr/bin/env python3
"""Reels «После липосакции живот остался неровным?» — повторная коррекция живота (абдоминопластика) + подтяжка и липофилинг груди.

Hybrid montage: something changes every 1–3 s (cuts with a punch zoom, a slide, a circle reveal, a card that shrinks away, a short
glitch), a slow zoom on every shot, the surgeon's own voice from the examination carrying the story, word-by-word subtitles
(the key word pink and bigger, navy letters on bright areas, no underlay), headlines on navy plates in the lower part (never over
a face or the breasts), the navel shown against the midline (ДО: off-centre; ПОСЛЕ: on the line), ДО/ПОСЛЕ in the same scale and
angle (whole silhouette first, then a zoom to the belly and the waist), a sound effect for every element; the logo on the end card.
The patient is never shown above the neck (shots framed below the chin, the rest faded to deep navy).

usage: REEL_SRC=<dir: logo.png, keys/, tick.wav, sfx_ref/{title_hit,click,bloom,clock,flutter,squish,vinyl}.wav,
                 _work/{IMG_3556,3636,3637,3641,3642,3643,3651}.mp4 (1080x1920 30 fps), IMG_3641/3642.wav (48 kHz),
                 _work/p_{do,po}_{front,34,side}.png (aligned pairs: tools/align_pairs_full.py)}>
       python3 tools/reel_lipo_correction.py [--preview t1,t2 | --cover | --audio-only]
"""
import os, sys, subprocess, wave, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.environ.get("REEL_SRC", os.path.join(ROOT, "dl_lipo_correction"))
WORK = os.path.join(SRC, "_work")
OUT = os.environ.get("REEL_OUT", ROOT)
NAME = "Reels_lipo_correction"
W, H, FPS, SR = 1080, 1920, 30, 48000
NAVY = np.float32([0, 12, 40]) / 255; PINK = np.float32([233, 197, 193]) / 255; WHITE = np.float32([1, 1, 1]); DEEP = np.float32([0, 5, 20]) / 255

def cl(x): return min(1.0, max(0.0, x))
def eo(x): x = cl(x); return 1 - (1 - x) ** 3
def eio(x): x = cl(x); return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2
def eback(x): x = cl(x); c = 1.7; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def lerp(a, b, p): return a + (b - a) * p
yy = np.arange(H, dtype=np.float32)[:, None, None]

# ---------------- type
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
    ImageDraw.Draw(im).text((4, 2 + P + asc), txt, font=f, fill=255, anchor="ls"); return np.asarray(im, np.float32) / 255, 2 + P + asc
def blend(fr, a, x, y, col, op=1.0):
    x, y = int(round(x)), int(round(y)); h, w = a.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0 or op <= 0.003: return
    m = a[y0 - y:y1 - y, x0 - x:x1 - x, None] * op; reg = fr[y0:y1, x0:x1]; reg *= 1 - m; reg += m * col

class Head:
    """centred lines (*word* = pink); every word rises and fades in on its own (a click each)"""
    def __init__(s, lines, size, y, maxw=900, stag=0.06, font="bebas", wght=400):
        F = (lambda z: bebas(z)) if font == "bebas" else (lambda z: mont(z, wght))
        while max(F(size).getlength(ln.replace("*", "")) for ln in lines) > maxw: size -= 2
        f = F(size); s.rows = []; pink = False; s.y = y; s.lh = int(size * (0.95 if font == "bebas" else 1.3)); s.stag = stag; i = 0; sp = int(size * (0.2 if font == "bebas" else 0.28))
        for ln in lines:
            row, x = [], 0
            for wd in ln.split(" "):
                if wd.startswith("*"): pink = True
                a, _ = alpha_img(wd.replace("*", ""), f); row.append((a, x, PINK if pink else WHITE, i)); i += 1; x += a.shape[1] + sp
                if wd.endswith("*"): pink = False
            s.rows.append((row, x - sp))
        s.h = s.lh * len(lines); s.n = i
    def draw(s, fr, t, t0, t1=99.0, col=None):
        lt = t - t0; out = 1 - eio((t - t1) / 0.25)
        if lt < 0 or out <= 0: return
        for r, (row, w) in enumerate(s.rows):
            for a, x, c, i in row:
                p = eo((lt - i * s.stag) / 0.32)
                if p > 0: blend(fr, a, W / 2 - w / 2 + x - 4, s.y + r * s.lh + 36 * (1 - p), c if col is None else col, p * out)

def rr(x0, y0, x1, y1, r, w=W, h=H):
    m = np.zeros((h, w), np.uint8); x0, y0, x1, y1, r = int(x0), int(y0), int(x1), int(y1), int(max(1, min(r, (x1 - x0) / 2 - 1, (y1 - y0) / 2 - 1)))
    if x1 - x0 < 3 or y1 - y0 < 3: return m
    cv2.rectangle(m, (x0 + r, y0), (x1 - r, y1), 255, -1); cv2.rectangle(m, (x0, y0 + r), (x1, y1 - r), 255, -1)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)): cv2.circle(m, (cx, cy), r, 255, -1, cv2.LINE_AA)
    return m
def plate_bg(fr, x0, y0, x1, y1, r, op):
    m = rr(x0, y0, x1, y1, r).astype(np.float32) / 255; blend(fr, m, 0, 0, NAVY, 0.88 * op)
    e = cv2.morphologyEx((m > 0.5).astype(np.uint8) * 255, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)); blend(fr, e.astype(np.float32) / 255, 0, 0, PINK, 0.9 * op)

class Plate:
    """a navy plate with a pink hairline, bottom-anchored; it springs open, then the words rise in one by one"""
    def __init__(s, lines, size, bottom, maxw=880, stag=0.06):
        s.hd = Head(lines, size, 0, maxw=maxw, stag=stag); s.stag = stag
        s.w = max(w for _, w in s.hd.rows) + 2 * 44; s.h = s.hd.h + 58
        s.x0 = W / 2 - s.w / 2; s.y0 = bottom - s.h; s.n = s.hd.n
    def draw(s, fr, t, t0, t1):
        if t < t0 or t > t1 + 0.3: return
        bob = 5 * np.sin((t - t0) * 2.4); y0 = s.y0 + bob; s.hd.y = y0 + 16
        p = eback((t - t0) / 0.35); out = 1 - eio((t - t1) / 0.3); sw = s.w * min(1, p); sh = s.h * min(1, p); cx, cy = W / 2, y0 + s.h / 2
        if sw > 4: plate_bg(fr, cx - sw / 2, cy - sh / 2, cx + sw / 2, cy + sh / 2, 26, out)
        if t > t0 + 0.15: s.hd.draw(fr, t, t0 + 0.15, t1)
        u = eo((t - t0 - 0.35 - s.n * s.stag) / 0.45)                       # a pink marker sweeps under the last (pink) line
        if u > 0:
            row, w = s.hd.rows[-1]; x0 = W / 2 - w / 2; yb = y0 + s.h - 24
            m = np.zeros((14, int(w) + 8), np.float32); m[3:10, :int(4 + w * u)] = 1; blend(fr, cv2.GaussianBlur(m, (0, 0), 0.8), x0 - 4, yb, PINK, out)

class Pill:
    """one item of the list: a navy pill that pops in from the left"""
    def __init__(s, txt, y, size=70):
        s.a, _ = alpha_img(txt, bebas(size)); s.y = y; s.h = int(size * 1.25); s.w = s.a.shape[1] + 64 + s.h - 10; s.x0 = W / 2 - s.w / 2
    def draw(s, fr, t, t0, t1):
        if t < t0 or t > t1 + 0.3: return
        p = eback((t - t0) / 0.35); out = 1 - eio((t - t1) / 0.25); dx = -60 * (1 - eo((t - t0) / 0.35)); sw = s.w * min(1, max(0, p))
        if sw < 6: return
        plate_bg(fr, s.x0 + dx, s.y, s.x0 + dx + sw, s.y + s.h, s.h / 2, out)
        q = eo((t - t0 - 0.12) / 0.25); blend(fr, s.a, s.x0 + dx + 22 + s.h - 10, s.y + (s.h - s.a.shape[0]) / 2 + 3 + 12 * (1 - q), WHITE, q * out)
        c = eback((t - t0 - 0.2) / 0.3); r = (s.h / 2 - 12) * max(0, c); cx, cy = s.x0 + dx + s.h / 2 + 6, s.y + s.h / 2
        if r > 2:
            m = np.zeros((H, W), np.uint8); cv2.circle(m, (int(cx), int(cy)), int(r), 255, -1, cv2.LINE_AA); blend(fr, m.astype(np.float32) / 255, 0, 0, PINK, out)
            k = eo((t - t0 - 0.38) / 0.3)
            if k > 0:
                pts = [(cx - r * 0.45, cy), (cx - r * 0.1, cy + r * 0.38), (cx + r * 0.5, cy - r * 0.38)]; m = np.zeros((H, W), np.uint8)
                a, b = (pts[0], pts[1]) if k < 0.4 else (pts[1], pts[2]); f = k / 0.4 if k < 0.4 else (k - 0.4) / 0.6
                if k >= 0.4: cv2.line(m, tuple(map(int, pts[0])), tuple(map(int, pts[1])), 255, 6, cv2.LINE_AA)
                cv2.line(m, tuple(map(int, a)), (int(lerp(a[0], b[0], f)), int(lerp(a[1], b[1], f))), 255, 6, cv2.LINE_AA)
                blend(fr, m.astype(np.float32) / 255, 0, 0, NAVY, out)

def chip(fr, txt, x, y, op=1.0):
    if op <= 0: return
    a, _ = alpha_img(txt, mont(30, 600)); w, h = a.shape[1] + 34, 58
    box = np.zeros((h + 4, w + 4), np.float32); box[2:h + 2, 2:w + 2] = 1; blend(fr, box, x, y, NAVY, 0.8 * op)
    ln = np.zeros((h + 4, w + 4), np.uint8); cv2.rectangle(ln, (2, 2), (w + 1, h + 1), 255, 2, cv2.LINE_AA); blend(fr, ln.astype(np.float32) / 255, x, y, PINK, op)
    blend(fr, a, x + 17, y + 2 + (h - a.shape[0]) / 2 + 2, WHITE, op)
def chip_fade(fr, txt, x, y, t, t0, t1):
    op = eo((t - t0) / 0.2) * (1 - eio((t - t1) / 0.2))
    if op > 0: chip(fr, txt, x, y, op)

_lg = np.asarray(Image.open(os.path.join(SRC, "logo.png")).convert("RGBA"))[..., 3].astype(np.float32) / 255
_ys, _xs = np.where(_lg > 0.05); _lg = _lg[_ys.min():_ys.max() + 1, _xs.min():_xs.max() + 1]
def logo_alpha(width): return cv2.resize(_lg, (width, int(_lg.shape[0] * width / _lg.shape[1])), interpolation=cv2.INTER_AREA)

# ---------------- subtitles: chunks of 1–4 words, word by word with a blur-in; *key* words pink (navy on bright areas) and bigger
_WC = {}
def _word(wd, size, key):
    k = (wd, size, key)
    if k not in _WC: _WC[k] = alpha_img(wd, mont(int(size * 1.16) if key else size, 650 if key else 400))
    return _WC[k]
class Sub:
    def __init__(s, txt, t0, t1, y, size=50):
        s.t0, s.t1, s.y = t0, t1, y; words = []; key = False
        for wd in txt.split(" "):
            if wd.startswith("*"): key = True
            words.append((wd.replace("*", ""), key))
            if wd.endswith("*"): key = False
        while True:
            im = [_word(w, size, k) for w, k in words]; sp = int(size * 0.3); tw = sum(a.shape[1] for a, _ in im) + sp * (len(im) - 1)
            if tw <= 920: break
            size -= 2
        x = W / 2 - tw / 2; base = max(b for _, b in im); s.items = []; nch = sum(len(w) + 1 for w, _ in words); c = 0
        for (a, b), (w, k) in zip(im, words):
            s.items.append((a, x, y + base - b, k, t0 + (t1 - t0) * 0.75 * c / nch)); x += a.shape[1] + sp; c += len(w) + 1
        s.box = (int(W / 2 - tw / 2), int(y), int(W / 2 + tw / 2), int(y + max(a.shape[0] for a, _ in im)))
    def draw(s, fr, t, t_end):
        if t < s.t0 - 0.05 or t > t_end + 0.2: return
        out = 1 - eio((t - t_end) / 0.18); x0, y0, x1, y1 = s.box; lum = float(fr[y0 + 10:y1 - 10, x0:x1].mean())
        dark = lum > 0.62
        for a, x, y, k, tw in s.items:
            p = eo((t - tw) / 0.22)
            if p <= 0: continue
            aa = a if p > 0.97 else cv2.GaussianBlur(a, (0, 0), 0.3 + 7 * (1 - p))
            col = NAVY if dark else (PINK if k else WHITE)
            if k and p < 1: sc = 1 + 0.25 * (1 - eback((t - tw) / 0.3)); aa = cv2.resize(aa, None, fx=sc, fy=sc) if sc > 1.01 else aa
            blend(fr, aa, x - (aa.shape[1] - a.shape[1]) / 2, y - (aa.shape[0] - a.shape[0]) / 2 + 10 * (1 - p), col, p * out)

# ---------------- sources
class Src:
    """sequential reader (seeks only by reopening)"""
    def __init__(s, name, fps=30): s.path = os.path.join(WORK, name + ".mp4"); s.fps = fps; s.cap = None; s.i = -1; s.out = None
    def at(s, t):
        i = max(0, int(round(t * s.fps)))
        if s.cap is None or i < s.i: s.cap = cv2.VideoCapture(s.path); s.i = -1
        moved = False
        while s.i < i:
            ok, f = s.cap.read()
            if not ok: break
            s.i += 1; s.f = f; moved = True
        if moved or s.out is None: s.out = cv2.cvtColor(s.f, cv2.COLOR_BGR2RGB).astype(np.float32) / 255
        return s.out
def zoomc(img, z, cx=540, cy=960):
    if abs(z - 1) < 1e-3: return img.copy()
    return cv2.warpAffine(img, np.float32([[z, 0, cx - cx * z], [0, z, cy - cy * z]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
def fade_top(fr, y0, span=150):
    if y0 <= 0: return fr
    g = 1 - np.clip((yy - y0) / span, 0, 1); fr *= 1 - g; fr += g * DEEP; return fr
P = {(a, n): cv2.imread(os.path.join(WORK, f"p_{a}_{n}.png"))[..., ::-1].astype(np.float32) / 255 for a in ("do", "po") for n in ("front", "34", "side")}

def vshot(name, off, z0, z1, cx, cy, ftop=0, dur=2.0):
    """a clip at source time t + off with a slow zoom z0→z1 (fixed point cx, cy); rows above ftop faded (the chin never in frame)"""
    src = Src(name)
    def f(t, lt): return fade_top(zoomc(src.at(t + off), lerp(z0, z1, eio(lt / dur)), cx, cy), ftop)
    return f

# ---------------- voice: the surgeon at the examination (reel t0, source, from, to)
VOICE = [(0.30, "IMG_3641", 9.30, 14.85),     # «У пациентки в анамнезе есть липосакция живота, немножко неровности здесь у неё образовались,»
         (6.30, "IMG_3641", 15.62, 18.30),    # «и поэтому мы хотим выровнять живот полностью.»
         (9.70, "IMG_3642", 14.05, 17.30),    # «Пупочек немножко у нас не по серединке, видите, расположен.»
         (13.50, "IMG_3642", 27.85, 32.12),   # «Поэтому после операции мы, конечно, постараемся его выровнять, чтобы он был по центру.»
         (18.30, "IMG_3641", 3.05, 9.20)]     # «Мы делаем абдоминопластику, делаем подтяжку груди и липофилинг груди.»
def R(k, s): return VOICE[k][0] + s - VOICE[k][2]               # source second of voice k → reel time
CAP_Y = 1392
SUBS_SRC = [(0, 9.38, 10.22, "У пациентки"), (0, 10.10, 11.50, "в *анамнезе* есть"), (0, 11.50, 12.80, "*липосакция* живота,"),
            (0, 12.92, 13.82, "немножко *неровности*"), (0, 13.82, 14.85, "здесь у неё образовались,"),
            (1, 15.74, 16.58, "и поэтому мы"), (1, 16.58, 17.30, "хотим *выровнять*"), (1, 17.30, 18.25, "*живот* полностью."),
            (2, 14.05, 14.90, "*Пупочек* немножко"), (2, 14.90, 15.84, "у нас не по"), (2, 15.84, 17.30, "*серединке*, видите, расположен."),
            (3, 27.85, 28.98, "Поэтому после операции"), (3, 28.98, 30.94, "мы, конечно, постараемся его *выровнять,*"), (3, 30.94, 32.12, "чтобы он был *по центру.*")]
SUBS = [Sub(txt, R(k, a), R(k, b), CAP_Y) for k, a, b, txt in SUBS_SRC]

# ---------------- the navel against the midline (coordinates on p_*_front.png): ДО the navel sits left of the sternum line, ПОСЛЕ on it
NAV_DO, MID_DO = (550, 1020), 563
NAV_PO, MID_PO = (533, 1008), 536
def dashed_v(m, x, y0, y1, dash=18, th=5):
    y = y0
    while y < y1: cv2.line(m, (int(x), int(y)), (int(x), int(min(y + dash, y1))), 255, th, cv2.LINE_AA); y += 2 * dash
def midline(fr, mid, nav, z, cx, cy, lt, col_line=NAVY, label=None):
    """the plumb line drops down the midline, then a ring closes around the navel"""
    T = lambda x, y: (cx + (x - cx) * z, cy + (y - cy) * z)
    p = eo(lt / 0.8)
    if p <= 0: return
    (lx, ly0), (_, ly1) = T(mid, 520), T(mid, 1500); ye = lerp(ly0, ly1, p)
    m = np.zeros((H, W), np.uint8); dashed_v(m, lx, max(0, ly0), ye); cv2.circle(m, (int(lx), int(ye)), 11, 255, -1, cv2.LINE_AA)
    blend(fr, m.astype(np.float32) / 255, 0, 0, col_line, 0.95)
    q = eo((lt - 0.75) / 0.6)
    if q > 0:
        nx, ny = T(*nav); r = 30 * z; m = np.zeros((H, W), np.uint8)
        cv2.ellipse(m, (int(nx), int(ny)), (int(r), int(r)), -90, 0, 360 * q, 255, 5, cv2.LINE_AA); blend(fr, m.astype(np.float32) / 255, 0, 0, PINK, 1)
        m2 = np.zeros((H, W), np.uint8); cv2.ellipse(m2, (int(nx), int(ny)), (int(r) + 5, int(r) + 5), -90, 0, 360 * q, 255, 2, cv2.LINE_AA); blend(fr, m2.astype(np.float32) / 255, 0, 0, NAVY, 0.9)
    if label and lt > 1.3:
        u = eo((lt - 1.3) / 0.35); nx, ny = T(*nav); a, _ = alpha_img(label, mont(36, 600)); w, h = a.shape[1] + 30, 56
        x0, y0 = int(nx + 30 * z + 24), int(ny - h / 2); plate_bg(fr, x0, y0, x0 + w * u, y0 + h, 18, u)
        if u > 0.6: blend(fr, a, x0 + 15, y0 + (h - a.shape[0]) / 2 + 2, WHITE, (u - 0.6) / 0.4)

def sparkle(fr, cx, cy, r, lt):
    if lt < 0 or lt > 1.2: return
    s = eback(lt / 0.3) * (1 - eio((lt - 0.8) / 0.4)); a = -np.pi / 2 + lt * 1.2
    pts = [(cx + (r * s if k % 2 == 0 else r * s * 0.22) * np.cos(a + k * np.pi / 4), cy + (r * s if k % 2 == 0 else r * s * 0.22) * np.sin(a + k * np.pi / 4)) for k in range(8)]
    m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.int32(pts)], 255, cv2.LINE_AA); blend(fr, m.astype(np.float32) / 255, 0, 0, PINK, 1)

def pointer(fr, tip, lt, d=-1, size=1.0):
    """a bouncing arrow pointing at the problem (d=-1: points left)"""
    if lt < 0: return
    u = eback(lt / 0.35); b = 16 * np.sin(lt * 9) * size; L = 120 * size * u; hw = 30 * size * u
    if L < 4: return
    tx, ty = tip[0] - d * b, tip[1]; hx = tx - d * hw * 1.5
    poly = np.int32([(tx, ty), (hx, ty - hw), (hx, ty - hw * 0.4), (tx - d * L, ty - hw * 0.4), (tx - d * L, ty + hw * 0.4), (hx, ty + hw * 0.4), (hx, ty + hw)])
    m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [poly], 255, cv2.LINE_AA); e = cv2.morphologyEx(m, cv2.MORPH_GRADIENT, np.ones((5, 5), np.uint8))
    blend(fr, m.astype(np.float32) / 255, 0, 0, PINK, 1); blend(fr, e.astype(np.float32) / 255, 0, 0, NAVY, 1)
def dashed_ellipse(fr, c, ax, lt, col=PINK):
    """a dashed ring that draws itself around the area and keeps slowly turning"""
    p = eo(lt / 0.7)
    if p <= 0: return
    m = np.zeros((H, W), np.uint8); rot = lt * 25; n = 28
    for k in range(int(n * p)):
        a0 = rot + k * 360 / n; cv2.ellipse(m, (int(c[0]), int(c[1])), (int(ax[0]), int(ax[1])), 0, a0, a0 + 360 / n * 0.55, 255, 6, cv2.LINE_AA)
    blend(fr, m.astype(np.float32) / 255, 0, 0, col, 1)
def progress(fr, t):
    m = np.zeros((8, W), np.float32); m[1:7] = 1; blend(fr, m, 0, 236, NAVY, 0.45)
    m2 = np.zeros((8, W), np.float32); m2[1:7, :int(W * t / DUR)] = 1; blend(fr, m2, 0, 236, PINK, 1)
def with_fx(f, fx):
    def g(t, lt): fr = f(t, lt); fx(fr, lt); return fr
    return g

# ---------------- shots
def do_belly(t, lt):
    z = lerp(1.30, 1.50, eio(lt / 1.9)); fr = zoomc(P[("do", "front")], z, 550, 1140); T = lambda x, y: (550 + (x - 550) * z, 1140 + (y - 1140) * z)
    dashed_ellipse(fr, T(555, 960), (300 * z, 125 * z), lt - 0.35); pointer(fr, (T(555, 960)[0] + 300 * z + 20, T(555, 960)[1]), lt - 0.8, -1, 0.9); return fr
NZ = (556, 1240)
def navel_do(t, lt):
    z = lerp(1.95, 2.15, eio(lt / 2.3)); fr = zoomc(P[("do", "front")], z, *NZ)
    midline(fr, MID_DO, NAV_DO, z, *NZ, lt - 0.3); return fr
def body_span(n):
    xs = []
    for a in ("do", "po"):
        m = cv2.cvtColor((P[(a, n)] * 255).astype(np.uint8), cv2.COLOR_RGB2HSV)[..., 2][300:1500] > 75; c = np.where(m.mean(0) > 0.05)[0]; xs += [c.min(), c.max()]
    return min(xs), max(xs)
def pair(n, dur):
    x0, x1 = body_span(n); cx = (x0 + x1) / 2; zmax = min(1.35, (W - 60) / (x1 - x0))     # the whole silhouette stays in frame
    def f(t, lt):
        zd = 1.0 + 0.02 * cl(lt / 1.3); wp = eio((lt - 1.3) / 0.8)
        zp = zd + (zmax - zd) * eio((lt - 2.2) / (dur - 2.3)) if zmax > zd else zd
        do = zoomc(P[("do", n)], zd, cx, 1000)
        if wp <= 0: fr = do
        else:
            po = zoomc(P[("po", n)], zp, cx, 1000); x = int(W * wp); fr = do; fr[:, :x] = po[:, :x]
            if 0 < x < W:
                g = np.exp(-((np.arange(W) - x) / 10.0) ** 2)[None, :, None] * 0.55; fr = fr * (1 - g) + g * PINK; fr[:, max(0, x - 2):x + 2] = PINK
                m = np.zeros((H, W), np.uint8); cv2.circle(m, (x, 1000), 34, 255, -1, cv2.LINE_AA); blend(fr, m.astype(np.float32) / 255, 0, 0, PINK, 1)
                m = np.zeros((H, W), np.uint8)
                for d in (-1, 1): cv2.fillPoly(m, [np.int32([(x + d * 22, 1000), (x + d * 8, 988), (x + d * 8, 1012)])], 255, cv2.LINE_AA)
                blend(fr, m.astype(np.float32) / 255, 0, 0, NAVY, 1)
        chip_fade(fr, "ДО", 80, 270, t, t - lt + 0.05, t - lt + 1.6); chip_fade(fr, "ПОСЛЕ", 80, 270, t, t - lt + 1.7, 99)
        if n == "front": midline(fr, MID_PO, NAV_PO, zp, cx, 1000, lt - 2.3, label="по центру")
        else:
            sparkle(fr, cx - 300, 900, 30, lt - 2.1); sparkle(fr, cx + 290, 1060, 22, lt - 2.35)
        return fr
    return f
CARD = (220, 250, 860, 1060); CROP = (72, 230, 1008, 1430)
END_HEAD = Head(["НЕ УСТРАИВАЕТ РЕЗУЛЬТАТ", "*ПРЕДЫДУЩЕЙ ЛИПОСАКЦИИ?*"], 84, 1100)
END_TXT = Head(["*Жду вас на консультации!*", "Подберём решение именно для вас"], 40, 1300, font="mont", wght=500, stag=0.05)
LOGO = logo_alpha(330)
def endcard(t, lt):
    fr = np.zeros((H, W, 3), np.float32) + DEEP; p = eio(lt / 0.9)
    rng = np.random.default_rng(5); m = np.zeros((H, W), np.uint8)                       # pink dust drifting up behind the card
    for k in range(40):
        x, y0, sp, r = rng.uniform(40, W - 40), rng.uniform(0, H), rng.uniform(30, 90), rng.uniform(2, 5)
        cv2.circle(m, (int(x + 12 * np.sin(lt * 1.5 + k)), int((y0 - sp * lt) % H)), int(r), 255, -1, cv2.LINE_AA)
    blend(fr, m.astype(np.float32) / 255, 0, 0, PINK, 0.5); im = zoomc(P[("po", "front")], 1.0 + 0.03 * lt, 540, 830)
    sx0, sy0, sx1, sy1 = [lerp(a, b, p) for a, b in zip((0, 0, W, H), CROP)]; dx0, dy0, dx1, dy1 = [lerp(a, b, p) for a, b in zip((0, 0, W, H), CARD)]
    crop = im[int(sy0):int(sy1), int(sx0):int(sx1)]; w, h = int(dx1 - dx0), int(dy1 - dy0)
    c = cv2.resize(crop, (w, h), interpolation=cv2.INTER_AREA); m = rr(0, 0, w - 1, h - 1, 40 * p, w, h).astype(np.float32)[..., None] / 255
    reg = fr[int(dy0):int(dy0) + h, int(dx0):int(dx0) + w]; reg *= 1 - m; reg += m * c
    if p > 0.05:
        e = cv2.morphologyEx((rr(dx0, dy0, dx0 + w - 1, dy0 + h - 1, 40 * p) > 127).astype(np.uint8) * 255, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8))
        blend(fr, e.astype(np.float32) / 255, 0, 0, PINK, p)
    chip_fade(fr, "ПОСЛЕ", CARD[0] + 20, CARD[1] + 20, lt, 0.9, 99)
    END_HEAD.draw(fr, lt, 0.7); END_TXT.draw(fr, lt, 1.5)
    u = eo((lt - 2.0) / 0.5); blend(fr, LOGO, W / 2 - LOGO.shape[1] / 2, 1460 + 20 * (1 - u), WHITE, u)
    return fr

V1, V2, V3, V4, V5 = [v[0] for v in VOICE]
HOOK_TIP = (860, 880)
SHOTS = [  # (start, frame(t, local t), transition in)
    (0.00, with_fx(vshot("IMG_3636", 9.0, 1.42, 1.30, 540, 960, 0, 2.3), lambda fr, lt: pointer(fr, HOOK_TIP, lt - 0.5)), None),   # hands on the belly
    (2.30, vshot("IMG_3637", 4.2 - 2.30, 1.18, 1.24, 180, 1150, 0, 1.7), "slide"),        # bending forward in profile (the head out of frame on the right)
    (4.00, with_fx(vshot("IMG_3636", 12.2 - 4.00, 1.20, 1.32, 540, 1000, 0, 2.0), lambda fr, lt: pointer(fr, (850, 900), lt - 0.4)), "slide"),
    (6.00, vshot("IMG_3641", 15.62 - V2, 1.06, 1.14, 330, 1000, 0, 1.9), "circle"),         # the surgeon shows the belly — her own voice in sync
    (7.90, do_belly, "card"),                                                                # ДО: the belly close up, the uneven area ringed
    (9.80, vshot("IMG_3642", 14.05 - V3, 1.22, 1.30, 700, 1500, 0, 1.5), "slide"),           # the marking, in sync
    (11.30, navel_do, "circle"),                                                             # the navel left of the midline
    (13.60, vshot("IMG_3642", 27.85 - V4, 1.30, 1.40, 760, 1500, 0, 2.3), "card"),          # «после операции постараемся его выровнять»
    (15.90, vshot("IMG_3643", 7.2 - 15.90, 1.18, 1.26, 540, 1500, 0, 2.3), "slide"),         # the plumb line
    (18.20, vshot("IMG_3641", 3.05 - V5, 1.05, 1.12, 700, 900, 0, 2.2), "punch"),            # «мы делаем абдоминопластику…»
    (20.40, vshot("IMG_3642", 50.0 - 20.40, 1.20, 1.28, 540, 1500, 0, 2.0), "slide"),
    (22.40, vshot("IMG_3651", 0.5 - 22.40, 1.08, 1.16, 540, 700, 0, 2.2), "card"),           # the operating room
    (24.60, pair("front", 3.9), "glitch"), (28.50, pair("34", 3.9), "slide"), (32.40, pair("side", 3.9), "slide"),
    (36.30, vshot("IMG_3556", 0.3 - 36.30, 1.05, 1.15, 540, 900, 0, 1.7), "circle"),         # ПОСЛЕ: the belly close up
    (38.00, endcard, "punch")]
DUR = 42.80
STARTS = [s[0] for s in SHOTS]
TD = {"punch": 0.4, "slide": 0.6, "circle": 0.7, "card": 0.8, "glitch": 0.3}
CIRC = {6.00: (330, 1000), 11.30: None, 36.30: (540, 900)}

def transition(kind, A, B, p, key):
    e = eio(p)
    if kind == "punch":
        z = 1 + 0.18 * (1 - eo(p)); return zoomc(B, z)
    if kind == "slide":
        dx = int(W * e); out = np.empty_like(B); out[:, :W - dx] = A[:, dx:]; out[:, W - dx:] = B[:, :dx]
        k = int(60 * np.sin(np.pi * p)) * 2 + 1
        return cv2.blur(out, (k, 1)) if k > 3 else out
    if kind == "circle":
        cx, cy = CIRC.get(key) or (540, 900); r = e * 1.15 * np.hypot(max(cx, W - cx), max(cy, H - cy))
        m = np.zeros((H, W), np.uint8); cv2.circle(m, (int(cx), int(cy)), int(r), 255, -1, cv2.LINE_AA); m = m.astype(np.float32)[..., None] / 255
        out = A * (1 - m) + B * m; ring = np.zeros((H, W), np.uint8); cv2.circle(ring, (int(cx), int(cy)), int(r), 255, 6, cv2.LINE_AA)
        blend(out, ring.astype(np.float32) / 255, 0, 0, PINK, 1 - e); return out
    if kind == "card":
        s = 1 - 0.22 * eo(p / 0.6); y = -H * 1.1 * eio((p - 0.35) / 0.65); out = B.copy()
        a = cv2.resize(A, (int(W * s), int(H * s)), interpolation=cv2.INTER_AREA); x0, y0 = int((W - a.shape[1]) / 2), int((H - a.shape[0]) / 2 + y)
        m = rr(0, 0, a.shape[1] - 1, a.shape[0] - 1, 60, a.shape[1], a.shape[0]).astype(np.float32) / 255
        sh = np.zeros((H, W), np.float32); ys0, ys1 = max(0, y0 + 30), min(H, y0 + a.shape[0] + 30)
        if ys1 > ys0: sh[ys0:ys1, x0 + 10:x0 + a.shape[1] - 10] = 1
        blend(out, cv2.GaussianBlur(sh, (0, 0), 30), 0, 0, DEEP, 0.5 * (1 - p))
        yy0, yy1 = max(0, y0), min(H, y0 + a.shape[0])
        if yy1 > yy0:
            mm = m[yy0 - y0:yy1 - y0, :, None]; reg = out[yy0:yy1, x0:x0 + a.shape[1]]; reg *= 1 - mm; reg += mm * a[yy0 - y0:yy1 - y0]
            e2 = cv2.morphologyEx((m > 0.5).astype(np.uint8) * 255, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)).astype(np.float32) / 255
            blend(out, e2, x0, y0, PINK, 1)
        return out
    if kind == "glitch":
        base = A if p < 0.5 else B; rng = np.random.default_rng(int(key * 100) + int(p * 10)); out = base.copy()
        sh = int(26 * np.sin(np.pi * p)); out[..., 0] = np.roll(base[..., 0], sh, 1); out[..., 2] = np.roll(base[..., 2], -sh, 1)
        for _ in range(7):
            y0 = int(rng.integers(0, H - 80)); h = int(rng.integers(20, 120)); out[y0:y0 + h] = np.roll(out[y0:y0 + h], int(rng.integers(-90, 90)), 1)
        return out
    return B

def shot_frame(k, t):
    st = SHOTS[k][0]; return SHOTS[k][1](t, t - st)

# ---------------- text by meaning (plates bottom-anchored at 1330: below the breasts, above the subtitles)
B0 = 1330
TEXT = [(Plate(["ПОСЛЕ ЛИПОСАКЦИИ", "*ЖИВОТ ОСТАЛСЯ НЕРОВНЫМ?*"], 96, B0), 0.06, 5.85),
        (Plate(["МОЖНО ЛИ ИСПРАВИТЬ", "*РЕЗУЛЬТАТ ПРЕДЫДУЩЕЙ ОПЕРАЦИИ?*"], 84, B0), 6.15, 9.55),
        (Plate(["ДАЖЕ ПУПОК РАСПОЛОЖЕН", "*НЕ СОВСЕМ ПО ЦЕНТРУ*"], 86, B0), 9.95, 13.45),
        (Plate(["А ВОТ ЧТО ПОЛУЧИЛОСЬ", "*ПОСЛЕ КОРРЕКЦИИ*"], 92, B0 + 120), 24.75, 28.30)]
PILLS = [(Pill("АБДОМИНОПЛАСТИКА", 950), R(4, 3.62)), (Pill("КОРРЕКЦИЯ ТАЛИИ", 1062), R(4, 4.85)), (Pill("ПОДТЯЖКА И ЛИПОФИЛИНГ ГРУДИ", 1174), R(4, 5.84))]
PILL_END = 24.40

def render(t):
    k = max(i for i, s in enumerate(STARTS) if s <= t + 1e-6); st, fn, kind = SHOTS[k]; fr = fn(t, t - st)
    if kind and k > 0 and t - st < TD[kind]: fr = transition(kind, shot_frame(k - 1, t), fr, (t - st) / TD[kind], st)
    for pl, t0, t1 in TEXT: pl.draw(fr, t, t0, t1)
    for pi, t0 in PILLS: pi.draw(fr, t, t0, PILL_END)
    for i, s in enumerate(SUBS):
        nxt = SUBS[i + 1].t0 if i + 1 < len(SUBS) else 99; s.draw(fr, t, min(nxt - 0.2, s.t1 + 0.35))
    if t < 0.12: fr = zoomc(fr, 1 + 0.12 * (1 - eo(t / 0.12)))
    progress(fr, t)
    return fr

# ---------------- covers
COVERS = [(["СДЕЛАЛА ЛИПОСАКЦИЮ.", "*НО ЖИВОТ ОСТАЛСЯ НЕРОВНЫМ*"], "показываю результат повторной коррекции"),
          (["ПОЧЕМУ ПОСЛЕ ЛИПОСАКЦИИ", "*МОГУТ ОСТАТЬСЯ НЕРОВНОСТИ?*"], None),
          (["МОЖНО ЛИ ИСПРАВИТЬ ЖИВОТ", "*ПОСЛЕ НЕУДАЧНОЙ ЛИПОСАКЦИИ?*"], None),
          (["ПОСЛЕ ПЕРВОЙ ОПЕРАЦИИ ОСТАЛИСЬ", "НЮАНСЫ. *ЧТО МЫ СДЕЛАЛИ?*"], None),
          (["ЛИПОСАКЦИЯ УЖЕ БЫЛА.", "*ПОЧЕМУ ПОТРЕБОВАЛАСЬ*", "*АБДОМИНОПЛАСТИКА?*"], None),
          (["ДАЖЕ ПУПОК БЫЛ НЕ ПО ЦЕНТРУ.", "*ПОКАЗЫВАЮ КОРРЕКЦИЮ*"], None)]
def make_cover(path, k=0):
    fr = np.zeros((H, W, 3), np.float32) + DEEP
    for a, x0 in (("do", 0), ("po", 540)):
        c = cv2.resize(P[(a, "front")][230:1510], (675, 960), interpolation=cv2.INTER_AREA); fr[250:1210, x0:x0 + 540] = c[:, 67:607]
    fr[250:1210, 539:541] = PINK; chip(fr, "ДО", 80, 270); chip(fr, "ПОСЛЕ", 580, 270)
    g = np.clip((yy - 990) / 220, 0, 1); fr = fr * (1 - g) + DEEP * g
    lines, sub = COVERS[k]; hd = Head(lines, 92 if len(lines) == 2 else 84, 1230, maxw=930); hd.draw(fr, 99, 0)
    y = 1230 + hd.h + 18
    if sub: s = Head([sub], 36, y, font="mont", wght=400); s.draw(fr, 99, 0); y += s.h + 10
    blend(fr, logo_alpha(260), 540 - 130, max(y + 20, 1500), WHITE, 0.9)
    cv2.imwrite(path, cv2.cvtColor((np.clip(fr, 0, 1) * 255).astype(np.uint8), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 95])

# ---------------- sound: the surgeon's voice + an effect for every element; -14 LUFS
def _wav(name):
    w = wave.open(os.path.join(WORK, name + ".wav")); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64).reshape(-1, w.getnchannels()) / 32768
    return x.mean(1)
def hp(x, fc):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(X * (f / fc) ** 2 / (1 + (f / fc) ** 2), len(x))
_rng = np.random.default_rng(11)
def _env(n, a, d): t = np.arange(n) / SR; return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)
def _lp(x, fc): X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(X / np.sqrt(1 + (f / fc) ** 2), len(x))
def swoosh(dur=0.45):
    n = int(dur * SR); t = np.arange(n) / SR; r = _rng.standard_normal(n); u = t / dur; x = (_lp(r, 900) * (1 - u) + _lp(r, 6000) * u) * np.sin(np.pi * u) ** 2
    x -= _lp(x, 300); return x / (np.abs(x).max() + 1e-9)
def boom(f=52, dur=1.0):
    n = int(dur * SR); t = np.arange(n) / SR; ph = 2 * np.pi * np.cumsum(f * (1 + 1.5 * np.exp(-t / 0.05))) / SR
    x = np.sin(ph) * _env(n, 0.003, 0.3) + 0.4 * _lp(_rng.standard_normal(n), 400) * _env(n, 0.001, 0.05); return x / np.abs(x).max()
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
    out = np.zeros(n + 3 * SR); FX = {k: _load(os.path.join(SRC, "sfx_ref", k + ".wav")) for k in ("title_hit", "click", "bloom", "clock", "flutter", "squish", "vinyl")}
    KEYS = [_load(os.path.join(SRC, "keys", f"k{i:03d}.wav")) for i in range(1, 9)]; TICK = _load(os.path.join(SRC, "tick.wav"))
    def put(x, t, g): i = int(max(0, t) * SR); seg = out[i:i + len(x)]; seg += x[:len(seg)] * g
    for j, (pl, t0, _) in enumerate(TEXT):
        put(FX["title_hit"], t0, 0.42)
        for w in range(pl.n): put(KEYS[(w + j) % 8], t0 + 0.15 + w * pl.stag, 0.16)
    for pi, t0 in PILLS: put(FX["squish"], t0 - 0.03, 0.3); put(FX["click"], t0 + 0.12, 0.25)
    for st, _, kind in SHOTS[1:]:
        if kind == "punch": put(boom(70, 0.5), st, 0.22); put(FX["click"], st, 0.2)
        elif kind == "glitch": put(FX["vinyl"][:int(0.4 * SR)] * np.linspace(1, 0, int(0.4 * SR)), st - 0.05, 0.35)
        else: put(swoosh(0.42 if kind == "slide" else 0.6), st - 0.18, 0.2)
    put(boom(), 0.0, 0.3)
    nv = SHOTS[6][0]; put(TICK, nv + 0.3, 0.4); put(FX["clock"], nv + 0.3, 0.22); put(pop(), nv + 1.05, 0.25)   # ДО: the line drops, the ring closes
    put(pop(1300, 600), 0.5, 0.2); put(pop(1300, 600), 4.4, 0.2); put(FX["squish"], 7.9 + 0.35, 0.25); put(pop(1300, 600), 7.9 + 0.8, 0.2)   # arrows, the ring on the belly
    for k in range(12, 15):
        st = SHOTS[k][0]; put(TICK, st + 0.05, 0.3); put(swoosh(0.9), st + 1.25, 0.18); put(FX["bloom"], st + 2.05, 0.4)
        if k == 12: put(TICK, st + 2.3, 0.35); put(pop(1300, 500), st + 3.05, 0.25); put(FX["click"], st + 3.6, 0.25)
        else: put(FX["flutter"], st + 2.1, 0.3)
    for pi, t0 in PILLS: put(FX["click"], t0 + 0.4, 0.2)
    e = SHOTS[-1][0]; put(FX["title_hit"], e + 0.7, 0.4); put(FX["click"], e + 1.5, 0.25); put(glass(1174.7), e + 2.0, 0.1)
    return out[:n]
def build_audio(path):
    n = int(DUR * SR); vo = np.zeros(n)
    for t0, name, a, o in VOICE:
        sg = hp(_wav(name)[int(a * SR):int(o * SR)], 110); fi, fo = int(0.04 * SR), int(0.12 * SR)
        sg[:fi] *= np.sin(np.linspace(0, np.pi / 2, fi)) ** 2; sg[-fo:] *= np.cos(np.linspace(0, np.pi / 2, fo)) ** 2
        rr_ = np.sqrt(np.mean(sg[:len(sg) // 960 * 960].reshape(-1, 960) ** 2, 1)); sg *= 0.2 / (np.sqrt(np.mean(np.sort(rr_)[-max(1, len(rr_) // 4):] ** 2)) + 1e-6)
        i = int(t0 * SR); vo[i:i + len(sg)] += sg[:n - i]
    vo = np.tanh(vo * 1.4) / 1.4; tt = np.arange(n) / SR
    fx = sfx_track(n) * 0.75 * np.clip((DUR - tt) / 0.6, 0, 1)
    mix = np.stack([vo + fx * 0.95, vo + fx], 1); mix /= max(1, np.abs(mix).max() / 0.95); tmp = path + ".raw.wav"
    with wave.open(tmp, "wb") as o: o.setnchannels(2); o.setsampwidth(2); o.setframerate(SR); o.writeframes((mix * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", "loudnorm=I=-13:TP=-1.5:LRA=11", "-ar", str(SR), path], check=True); os.remove(tmp)

def to8(fr): return (np.clip(fr, 0, 1) * 255 + 0.5).astype(np.uint8)
if __name__ == "__main__":
    if "--preview" in sys.argv:
        for t in sorted(float(x) for x in sys.argv[sys.argv.index("--preview") + 1].split(",")):
            cv2.imwrite(os.path.join(WORK, f"prev_{t:05.2f}.jpg"), cv2.cvtColor(to8(render(t)), cv2.COLOR_RGB2BGR))
        sys.exit()
    if "--cover" in sys.argv:
        for k in range(len(COVERS)): make_cover(os.path.join(OUT, f"{NAME}_cover{k + 1}.jpg"), k)
        sys.exit()
    build_audio(os.path.join(WORK, "mix.wav"))
    if "--audio-only" in sys.argv: sys.exit()
    vid = os.path.join(WORK, "video.mp4")
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", vid], stdin=subprocess.PIPE)
    for i in range(int(round(DUR * FPS))): p.stdin.write(to8(render(i / FPS)).tobytes())
    p.stdin.close(); p.wait()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", vid, "-i", os.path.join(WORK, "mix.wav"), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
                    os.path.join(OUT, f"{NAME}.mp4")], check=True)
    for k in range(len(COVERS)): make_cover(os.path.join(OUT, f"{NAME}_cover{k + 1}.jpg"), k)
    print("done")
