#!/usr/bin/env python3
"""Reels «Одна грудь. Три этапа» — увеличение груди (импланты 250 и 270 мл, коррекция асимметрии): ДО, первые дни и через год.

The classic patient-breakdown look (Bebas headlines dropping in letter by letter at the bottom left, thin Montserrat lines,
navy chips and pills, flashes / diagonal / iris transitions, sounds for every element), with the three stages in the same scale
and angle: the photos are aligned on the shoulder line and the shoulder-to-elbow length (implants change neither).
An operating-room opening with the headline. No voice-over, no music: quiet sound effects only, and one live exchange from the one-year clip (subtitled, speaker chips).
The patient's face is never readable: everything above the neck is heavily blurred (no dark patches, no outlines on the text).

usage: REEL_SRC=<dir: logo.png, music.wav, tick.wav, keys/, sfx_ref/, IMG_*.png (the photos, upright; IMG_6060/6063/6065 = the clinic's retouched first-days shots, registered onto the originals by tools/register_retouched.py),
                 _work/IMG_{5863,5871,6071,2289}.mp4 (1080x1920 30 fps) + IMG_2289.wav>  REEL_OUT=<dir>
       python3 tools/reel_breast_year.py [--preview t1,t2 | --cover | --audio-only]
"""
import os, sys, json, subprocess, wave, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.environ.get("REEL_SRC", os.path.join(ROOT, "dl_breast_year"))
OUT = os.environ.get("REEL_OUT", ROOT)
WORK = os.path.join(SRC, "_work")
NAME = "Reels_breast_year"
W, H, FPS, SR = 1080, 1920, 30, 48000
NAVY = np.float32([0, 12, 40]) / 255; PINK = np.float32([233, 197, 193]) / 255; WHITE = np.float32([1, 1, 1])
DEEP = np.float32([0, 5, 20]) / 255

def cl(x): return min(1.0, max(0.0, x))
def eo(x): x = cl(x); return 1 - (1 - x) ** 3
def eio(x): x = cl(x); return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2
def eback(x): x = cl(x); c = 1.7; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def lerp(a, b, p): return a + (b - a) * p

# ---------------- fonts & text bitmaps ----------------
FD = os.path.join(ROOT, "fonts"); _FC = {}
def bebas(size, bold=True):
    k = ("b", size, bold)
    if k not in _FC: _FC[k] = ImageFont.truetype(os.path.join(FD, f"bebas-neue-{700 if bold else 400}-normal.woff"), size)
    return _FC[k]
def mont(size, wght=300):
    k = ("m", size, wght)
    if k not in _FC:
        f = ImageFont.truetype(os.path.join(FD, "Montserrat-VariableFont_wght.ttf"), size); f.set_variation_by_axes([wght]); _FC[k] = f
    return _FC[k]
def alpha_img(txt, f):
    asc, desc = f.getmetrics(); w = int(f.getlength(txt)) + 8; P = _pad(f)          # room above the cap height for Й / Ё, the same below so centring holds
    im = Image.new("L", (w, asc + desc + 4 + 2 * P), 0); ImageDraw.Draw(im).text((4, 2 + P + asc), txt, font=f, fill=255, anchor="ls")
    return np.asarray(im, np.float32) / 255
def _pad(f): return int(f.size * 0.18)
def cap_top(f): asc, _ = f.getmetrics(); return 2 + _pad(f) + asc + f.getbbox("Н", anchor="ls")[1]
def blend(fr, a, x, y, col, op=1.0):
    x, y = int(round(x)), int(round(y)); h, w = a.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0 or op <= 0.003: return
    m = a[y0 - y:y1 - y, x0 - x:x1 - x, None] * op
    reg = fr[y0:y1, x0:x1]; reg *= 1 - m; reg += m * col
def scaled(a, s):
    s = max(s, 0.02); return cv2.resize(a, (max(1, int(a.shape[1] * s)), max(1, int(a.shape[0] * s))), interpolation=cv2.INTER_LINEAR)

class Drop:
    """Bebas line(s), letter by letter: every glyph drops in from 1.7x size and fades in (*word* = pink)"""
    def __init__(s, lines, size, x, y, maxw=940, lh=0.93, stag=0.03):
        while True:
            f = bebas(size); rows = []; pink = False
            for ln in lines:
                glyphs, cx = [], 0
                for wd in ln.split(" "):
                    if wd.startswith("*"): pink = True
                    w0 = wd.strip("*")
                    for ch in w0:
                        glyphs.append((alpha_img(ch, f), PINK if pink else WHITE, cx)); cx += f.getlength(ch)
                    if wd.endswith("*"): pink = False
                    cx += f.getlength(" ")
                rows.append((glyphs, cx - f.getlength(" ")))
            if max(r[1] for r in rows) <= maxw or size < 40: break
            size -= 4
        s.rows, s.size, s.x, s.y, s.stag, s.lh, s.top = rows, size, x, y, stag, int(size * lh), cap_top(f)
        s.h = s.lh * (len(rows) - 1) + size * 0.72; s.n = sum(len(g) for g, _ in rows)
    def draw(s, fr, t, t0, t1=1e9, dur=0.32):
        if t < t0 or t > t1 + 0.4: return
        q = eio((t - t1) / 0.3) if t > t1 else 0.0; k = 0
        for r, (glyphs, _) in enumerate(s.rows):
            for a, col, dx in glyphs:
                p = eo((t - t0 - k * s.stag) / dur); k += 1
                if p <= 0: continue
                sc = 1 + 0.7 * (1 - p); g = scaled(a, sc)
                cx = s.x + dx + a.shape[1] / 2 - 4; cy = s.y + r * s.lh - s.top + a.shape[0] / 2
                o_ = min(1, p * 1.6) * (1 - q)                                # no dark outline on the letters (the client's call)
                blend(fr, g, cx - g.shape[1] / 2, cy - g.shape[0] / 2 - q * 30, col, o_)

class Track:
    """small Montserrat line that condenses from wide letter-spacing while fading in"""
    def __init__(s, lines, size=36, x=72, y=0, wght=300, col=WHITE, center=False):
        f = mont(size, wght); s.lines = []
        for ln in lines: s.lines.append([(alpha_img(ch, f), f.getlength(ln[:i])) for i, ch in enumerate(ln) if ch != " "] + [(None, f.getlength(ln))])
        s.x, s.y, s.lh, s.col, s.top, s.center = x, y, int(size * 1.5), col, cap_top(f), center
    def draw(s, fr, t, t0, t1=1e9):
        if t < t0 or t > t1 + 0.4: return
        p = eo((t - t0) / 0.8); op = min(1, (t - t0) / 0.4) * (1 - eio((t - t1) / 0.3) if t > t1 else 1)
        for k, ln in enumerate(s.lines):
            wtot = ln[-1][1]; sp = 14 * (1 - p); ox = s.x - (wtot + sp * len(ln)) / 2 if s.center else s.x
            for i, (a, dx) in enumerate(ln[:-1]):
                blend(fr, a, ox + dx + i * sp - 4, s.y + k * s.lh - s.top, s.col, op)

class Marker:
    """Bebas line where one word sits on a pink marker bar that sweeps in (word turns navy)"""
    def __init__(s, pre, key, size, x, y):
        f = bebas(size); s.a = alpha_img(pre + " ", f); s.k = alpha_img(key, f); s.x, s.y, s.top, s.size = x, y, cap_top(f), size
        s.kx = x + f.getlength(pre + " ")
    def draw(s, fr, t, t0, t1=1e9):
        if t < t0 or t > t1 + 0.4: return
        op = (1 - eio((t - t1) / 0.3)) if t > t1 else 1.0; p = eo((t - t0) / 0.4)
        a = s.a.copy(); a[:, int(a.shape[1] * p):] = 0; blend(fr, a, s.x - 4, s.y - s.top, WHITE, op)
        pb = eio((t - t0 - 0.3) / 0.35)
        if pb > 0:
            bw = int((s.k.shape[1] + 6) * pb); bar = np.ones((int(s.size * 0.86), max(1, bw)), np.float32)
            blend(fr, bar, s.kx - 10, s.y - s.size * 0.07, PINK, op)
        kc = WHITE * (1 - pb) + NAVY * pb; blend(fr, s.k, s.kx - 4, s.y - s.top, kc, op * eo((t - t0 - 0.2) / 0.3))

class Roll:
    """slot-machine swap: the old word rolls up out of its mask, the new one rolls in from below"""
    def __init__(s, pre, w_old, w_new, size, x, y, maxw=940):
        while True:
            f = bebas(size); px = f.getlength(pre + " ")
            if px + max(f.getlength(w_old), f.getlength(w_new)) <= maxw or size < 40: break
            size -= 4
        s.pre, s.o, s.n = alpha_img(pre, f) if pre else np.zeros((2, 2), np.float32), alpha_img(w_old, f), alpha_img(w_new, f)
        s.x, s.y, s.top, s.px, s.size = x, y, cap_top(f), (px if pre else 0), size
    def draw(s, fr, t, t0, tswap, t1=1e9):
        if t < t0 or t > t1 + 0.4: return
        op = (1 - eio((t - t1) / 0.3)) if t > t1 else 1.0; p = eo((t - t0) / 0.45)
        def masked(a, dy):
            b = np.zeros_like(a); h = a.shape[0]; dy = int(dy)
            if 0 <= dy < h: b[dy:] = a[:h - dy]
            elif -h < dy < 0: b[:h + dy] = a[-dy:]
            return b
        hh = s.o.shape[0]
        blend(fr, masked(s.pre, (1 - p) * hh), s.x - 4, s.y - s.top, WHITE, op)
        q = eio((t - tswap) / 0.45) if t > tswap else 0.0
        blend(fr, masked(s.o, (1 - p) * hh - q * hh), s.x + s.px - 4, s.y - s.top, WHITE if not s.pre.any() else PINK, op)
        if q > 0: blend(fr, masked(s.n, (1 - q) * hh), s.x + s.px - 4, s.y - s.top, PINK, op)

# ---------------- line drawing ----------------
def path_draw(fr, pts, p, col, th=3, closed=False, op=1.0):
    if p <= 0 or op <= 0: return
    P = [tuple(map(float, q)) for q in pts] + ([tuple(map(float, pts[0]))] if closed else [])
    L = [np.hypot(P[i + 1][0] - P[i][0], P[i + 1][1] - P[i][1]) for i in range(len(P) - 1)]
    left = p * sum(L); xs = [q[0] for q in P]; ys = [q[1] for q in P]
    x0, y0 = int(max(0, min(xs) - th - 2)), int(max(0, min(ys) - th - 2)); x1, y1 = int(min(W, max(xs) + th + 3)), int(min(H, max(ys) + th + 3))
    if x1 <= x0 or y1 <= y0: return
    m = np.zeros((y1 - y0, x1 - x0), np.uint8)
    for i in range(len(L)):
        if left <= 0: break
        a = np.float32(P[i]); b = np.float32(P[i + 1]); f = min(1, left / max(L[i], 1e-6)); e = a + (b - a) * f
        cv2.line(m, (int((a[0] - x0) * 16), int((a[1] - y0) * 16)), (int((e[0] - x0) * 16), int((e[1] - y0) * 16)), 255, th, cv2.LINE_AA, shift=4); left -= L[i]
    blend(fr, m.astype(np.float32) / 255, x0, y0, col, op)
def fill_poly(fr, pts, col, op=1.0):
    m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.round(np.float32(pts) * 4).astype(np.int32)], 255, cv2.LINE_AA, shift=2)
    blend(fr, m.astype(np.float32) / 255, 0, 0, col, op)
def star_pts(cx, cy, r, n=5, inner=0.45, rot=-np.pi / 2):
    return [(cx + (r if i % 2 == 0 else r * inner) * np.cos(rot + i * np.pi / n), cy + (r if i % 2 == 0 else r * inner) * np.sin(rot + i * np.pi / n)) for i in range(2 * n)]
def heart_pts(cx, cy, s):
    u = np.linspace(0, 2 * np.pi, 60)
    return list(zip(cx + s * 16 * np.sin(u) ** 3 / 16, cy - s * (13 * np.cos(u) - 5 * np.cos(2 * u) - 2 * np.cos(3 * u) - np.cos(4 * u)) / 16))
def sparkle(fr, cx, cy, r, t, t0, col=PINK):
    """4-point twinkle: pops in, breathes, fades"""
    lt = t - t0
    if lt < 0 or lt > 1.6: return
    s = eback(lt / 0.35) * (1 - eio((lt - 1.1) / 0.5)) * (1 + 0.12 * np.sin(lt * 12))
    if s > 0.02: fill_poly(fr, star_pts(cx, cy, r * s, 4, 0.22, -np.pi / 2 + lt * 0.8), col)

# ---------------- sources ----------------
class Src:
    def __init__(s, path): s.path = path; s.cap = None; s.i = -1; s.f = None
    def get(s, i):
        i = max(0, int(i))
        if s.cap is None or i < s.i: s.cap = cv2.VideoCapture(s.path); s.i = -1
        while s.i < i:
            ok, f = s.cap.read()
            if not ok: break
            s.i += 1; s.f = f
        return cv2.cvtColor(s.f, cv2.COLOR_BGR2RGB)
    def at(s, t): return s.get(round(t * FPS))

def cover(img, w, h, fx=0.5, fy=0.5, z=1.0):
    ih, iw = img.shape[:2]; s = max(w / iw, h / ih) * z
    tx = min(0, max(w - iw * s, w / 2 - fx * iw * s)); ty = min(0, max(h - ih * s, h / 2 - fy * ih * s))
    M = np.float32([[s, 0, tx], [0, s, ty]])
    return cv2.warpAffine(img, M, (int(w), int(h)), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32) / 255, M
def full(img, fx=0.5, fy=0.5, z=1.0): return cover(img, W, H, fx, fy, z)[0]

yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
BG = np.clip(NAVY * (1 + 0.35 * np.exp(-(((xx - 540) / 900) ** 2 + ((yy - 520) / 900) ** 2)))[..., None], 0, 1).astype(np.float32)
def ramp(y0, y1): return np.clip((yy[:, :1] - y0) / (y1 - y0), 0, 1)[..., None]
GBOT = (ramp(950, 1650) ** 1.3 * 0.92).astype(np.float32); GTOP = ((1 - ramp(330, 900)) ** 1.4 * 0.92).astype(np.float32)
VIG = (np.clip(((xx - 540) / 760) ** 2 + ((yy - 960) / 1250) ** 2, 0, 1) ** 1.5 * 0.35)[..., None].astype(np.float32)
def shade(fr, g, col=DEEP): fr *= 1 - g; fr += g * col

_lg = np.asarray(Image.open(os.path.join(SRC, "logo.png")).convert("RGBA"))[..., 3].astype(np.float32) / 255
_ys, _xs = np.where(_lg > 0.05); _lg = _lg[_ys.min():_ys.max() + 1, _xs.min():_xs.max() + 1]
_cols = np.where(_lg.max(0) > 0.05)[0]; _gap = np.argmax(np.diff(_cols)); _split = (_cols[_gap] + _cols[_gap + 1]) // 2
def logo_alpha(width): return cv2.resize(_lg, (width, int(_lg.shape[0] * width / _lg.shape[1])), interpolation=cv2.INTER_AREA)

def chip(fr, txt, x, y, op=1.0):
    a = alpha_img(txt, mont(30, 600)); w, h = a.shape[1] + 34, 58
    box = np.zeros((h + 4, w + 4), np.float32); box[2:h + 2, 2:w + 2] = 1; blend(fr, box, x, y, NAVY, 0.8 * op)
    ln = np.zeros((h + 4, w + 4), np.uint8); cv2.rectangle(ln, (2, 2), (w + 1, h + 1), 255, 2, cv2.LINE_AA); blend(fr, ln.astype(np.float32) / 255, x, y, PINK, op)
    blend(fr, a, x + 17, y + 2 + (h - a.shape[0]) / 2 + 2, WHITE, op)

def notch_poly(x0, y0, x1, y1, nw, nh, o=0):
    """brand frame, mirrored for this reel: the step is cut out of the top-left corner"""
    return np.float32([(x0 + nw - o, y0 - o), (x1 + o, y0 - o), (x1 + o, y1 + o), (x0 - o, y1 + o), (x0 - o, y0 + nh - o), (x0 + nw - o, y0 + nh - o)])
def poly_mask(pts):
    m = np.zeros((H * 2, W * 2), np.uint8); cv2.fillPoly(m, [np.round(pts * 2).astype(np.int32)], 255, cv2.LINE_AA)
    return cv2.resize(m, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
def card(fr, img, box, nw, nh, p_in, t_line_p, dx=0, dy=0, fx=0.5, fy=0.45, z=1.0):
    """photo inside a notched card that slides in; the outline draws itself"""
    x0, y0, x1, y1 = box; w, h = x1 - x0, y1 - y0
    im, _ = cover(img, w, h, fx, fy, z); m = poly_mask(notch_poly(x0 + dx, y0 + dy, x1 + dx, y1 + dy, nw, nh))[..., None] * p_in
    sub = np.zeros_like(fr); xi, yi = int(x0 + dx), int(y0 + dy)
    xa, xb, ya, yb = max(0, xi), min(W, xi + w), max(0, yi), min(H, yi + h)
    if xb > xa and yb > ya: sub[ya:yb, xa:xb] = im[ya - yi:yb - yi, xa - xi:xb - xi]
    fr[:] = fr * (1 - m) + sub * m
    path_draw(fr, notch_poly(x0, y0, x1, y1, nw, nh, 12), t_line_p, WHITE, 2, True)

def iris(old, new, p, cx=540, cy=760):
    r = eio(p) * 1500; d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2); m = np.clip((r - d) / 3 + 0.5, 0, 1)[..., None]
    fr = old * (1 - m) + new * m; ring_ = np.clip(1 - np.abs(d - r) / 4, 0, 1)[..., None] * (0 < p < 1)
    return (fr * (1 - ring_) + PINK * ring_).astype(np.float32)
def zoom_through(old, new, p):
    e = eio(p); o = cv2.resize(old, None, fx=1 + 0.35 * e, fy=1 + 0.35 * e); oy, ox = (o.shape[0] - H) // 2, (o.shape[1] - W) // 2
    o = o[oy:oy + H, ox:ox + W]; s = 0.88 + 0.12 * e; n = cv2.resize(new, None, fx=s, fy=s); nn = np.zeros_like(new) + DEEP
    py, px = (H - n.shape[0]) // 2, (W - n.shape[1]) // 2; nn[py:py + n.shape[0], px:px + n.shape[1]] = n
    return (o * (1 - e) + nn * e).astype(np.float32)
def diag_wipe(old, new, p):
    e = eio(p); d = (xx * 0.45 + yy) - lerp(-500, H + 600, e); m = np.clip(-d / 3 + 0.5, 0, 1)[..., None]
    ln = np.clip(1 - np.abs(d) / 4, 0, 1)[..., None] * (0 < p < 1)
    fr = old * (1 - m) + new * m; return (fr * (1 - ln) + PINK * ln).astype(np.float32)


def lift(hd, bottom=1230):
    """bottom-anchor a headline inside the safe zone"""
    hd.y = bottom - hd.h; return hd

# ---------------- building blocks ----------------
def ring(fr, cx, cy, r, op=1.0, th=5):
    path_draw(fr, [(cx + r * np.cos(a), cy + r * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 120)], 1, PINK, th, op=op)
_rng = np.random.default_rng(5); DOTS = [(_rng.uniform(60, 1020), _rng.uniform(0, 1920), _rng.uniform(2, 6), _rng.uniform(20, 60)) for _ in range(22)]
def gbg(t):
    """navy backdrop with slow pink dust drifting up"""
    fr = BG.copy(); m = np.zeros((H, W), np.uint8)
    for x, y, r, v in DOTS: cv2.circle(m, (int(x + 12 * np.sin(t + y)), int((y - v * t) % H)), int(r), 255, -1, cv2.LINE_AA)
    blend(fr, m.astype(np.float32) / 255, 0, 0, PINK, 0.22); return fr
def pull(t, t0, z0=1.16, z1=1.0, d=1.4):
    """camera pull-back: the shot starts tight and eases out to the wide framing"""
    return lerp(z0, z1, eo(cl((t - t0) / d)))
def bump(t, t0, a=0.05, d=0.3): return a * (1 - eo((t - t0) / d)) if t >= t0 else 0.0
def shake(fr, t, t0, amp=10, d=0.35):
    if not (t0 <= t < t0 + d): return fr
    k = 1 - (t - t0) / d; dx, dy = int(amp * k * np.sin((t - t0) * 90)), int(amp * k * np.cos((t - t0) * 70))
    return np.roll(fr, (dy, dx), (0, 1))
def rrect(x0, y0, x1, y1, r):
    m = np.zeros((H, W), np.uint8); x0, y0, x1, y1, r = int(x0), int(y0), int(x1), int(y1), int(r)
    cv2.rectangle(m, (x0 + r, y0), (x1 - r, y1), 255, -1); cv2.rectangle(m, (x0, y0 + r), (x1, y1 - r), 255, -1)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)): cv2.circle(m, (cx, cy), r, 255, -1, cv2.LINE_AA)
    return m.astype(np.float32) / 255
def rrect_line(fr, x0, y0, x1, y1, r, col, th=3, op=1.0):
    m = np.zeros((H, W), np.uint8); x0, y0, x1, y1, r = int(x0), int(y0), int(x1), int(y1), int(r)
    for a, b in (((x0 + r, y0), (x1 - r, y0)), ((x0 + r, y1), (x1 - r, y1)), ((x0, y0 + r), (x0, y1 - r)), ((x1, y0 + r), (x1, y1 - r))): cv2.line(m, a, b, 255, th, cv2.LINE_AA)
    for (cx, cy), a0 in (((x0 + r, y0 + r), 180), ((x1 - r, y0 + r), 270), ((x1 - r, y1 - r), 0), ((x0 + r, y1 - r), 90)): cv2.ellipse(m, (cx, cy), (r, r), 0, a0, a0 + 90, 255, th, cv2.LINE_AA)
    blend(fr, m.astype(np.float32) / 255, 0, 0, col, op)
def text_c(fr, txt, cx, cy, f, col, op=1.0):
    a = alpha_img(txt, f); blend(fr, a, cx - a.shape[1] / 2, cy - a.shape[0] / 2, col, op); return a.shape[1]

# icons, drawn in a ±100 box around (cx, cy) at scale s; p = draw-on progress
def icon(fr, kind, cx, cy, s=1.0, p=1.0, col=WHITE, th=6, t=0.0):
    P_ = lambda pts: [(cx + x * s, cy + y * s) for x, y in pts]; th = max(2, int(th * min(1, s * 1.2)))
    if kind == "shorts":                                                 # compression garment
        path_draw(fr, P_([(-80, -82), (80, -82), (80, -56), (-80, -56)]), p, col, th, True)
        path_draw(fr, P_([(-80, -56), (80, -56), (96, 72), (16, 82), (0, 6), (-16, 82), (-96, 72)]), p, col, th, True)
        for y in (-20, 14, 46): path_draw(fr, P_([(-70 - y * 0.1, y), (-12, y)]), p, PINK, max(2, th - 2)); path_draw(fr, P_([(12, y), (70 + y * 0.1, y)]), p, PINK, max(2, th - 2))
    elif kind == "dumbbell":
        path_draw(fr, P_([(-60, 0), (60, 0)]), p, col, th + 4)
        for sx in (-1, 1):
            path_draw(fr, P_([(sx * 46, -48), (sx * 70, -48), (sx * 70, 48), (sx * 46, 48)]), p, col, th, True)
            path_draw(fr, P_([(sx * 70, -30), (sx * 92, -30), (sx * 92, 30), (sx * 70, 30)]), p, PINK, th, True)
    elif kind == "weight":                                               # kettlebell
        path_draw(fr, P_([(64 * np.cos(a), 28 + 64 * np.sin(a)) for a in np.linspace(-0.95 * np.pi / 2 - 0.8, 1.5 * np.pi + 0.8, 50)]), p, col, th)
        path_draw(fr, P_([(42 * np.cos(a), -40 + 42 * np.sin(a)) for a in np.linspace(np.pi * 1.05, np.pi * 1.95, 30)]), p, col, th)
        path_draw(fr, P_([(-40, -36), (-40, -14)]), p, col, th); path_draw(fr, P_([(40, -36), (40, -14)]), p, col, th)
        if p > 0.7: text_c(fr, "10 КГ", cx, cy + 32 * s, bebas(max(12, int(46 * s))), PINK, cl((p - 0.7) / 0.3))
    elif kind == "calendar":
        path_draw(fr, P_([(-82, -64), (82, -64), (82, 86), (-82, 86)]), p, col, th, True)
        if p > 0.3: fill_poly(fr, P_([(-82, -64), (82, -64), (82, -30), (-82, -30)]), PINK, cl((p - 0.3) / 0.3))
        for x in (-44, 44): path_draw(fr, P_([(x, -84), (x, -50)]), p, col, th)
        for i in range(3):
            for j in range(4):
                if p > 0.5: fill_poly(fr, P_([(-54 + j * 36 + 6 * np.cos(a), -2 + i * 30 + 6 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 8)]), col, 0.7 * cl((p - 0.5) / 0.3))
    elif kind == "stop":
        path_draw(fr, P_([(86 * np.cos(np.pi / 8 + k * np.pi / 4), 86 * np.sin(np.pi / 8 + k * np.pi / 4)) for k in range(8)]), p, PINK, th, True)
        path_draw(fr, P_([(0, -44), (0, 18)]), p, col, th + 4)
        if p > 0.8: fill_poly(fr, P_([(8 * np.cos(a), 46 + 8 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 12)]), col)
    elif kind == "down":                                                 # recovery curve goes the wrong way
        path_draw(fr, P_([(-86, -84), (-86, 80), (90, 80)]), p, col, th - 1)
        path_draw(fr, P_([(-70, -50), (-30, -20), (0, -36), (34, 10), (70, 50)]), p, PINK, th + 1)
        if p > 0.9: fill_poly(fr, P_([(80, 62), (50, 52), (72, 30)]), PINK)
    elif kind == "plus":
        path_draw(fr, P_([(72 * np.cos(a), 72 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 60)]), p, col, th)
        path_draw(fr, P_([(0, -38), (0, 38)]), p, PINK, th + 6); path_draw(fr, P_([(-38, 0), (38, 0)]), p, PINK, th + 6)
    elif kind == "drop":                                                 # swelling drop that shrinks
        k = 1 - 0.35 * cl(t); pts = [(0, -80 * k)] + [(52 * k * np.cos(a), 22 * k + 52 * k * np.sin(a)) for a in np.linspace(-0.25 * np.pi, 1.25 * np.pi, 40)]
        path_draw(fr, P_(pts), p, col, th, True); path_draw(fr, P_([(0, -20), (0, 60)]), p * cl(t * 2), PINK, th); fill_poly(fr, P_([(-16, 46), (16, 46), (0, 68)]), PINK, cl(t * 2) * p)
    elif kind == "spark":
        fill_poly(fr, P_(star_pts(0, 0, 80, 4, 0.28)), PINK, p); fill_poly(fr, P_(star_pts(58, -52, 26, 4, 0.3)), col, cl((p - 0.5) * 2))
    elif kind == "warn":
        path_draw(fr, P_([(0, -84), (92, 72), (-92, 72)]), p, PINK, th, True)
        path_draw(fr, P_([(0, -30), (0, 24)]), p, col, th + 3)
        if p > 0.8: fill_poly(fr, P_([(7 * np.cos(a), 48 + 7 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 12)]), col)
def xmark(fr, cx, cy, r, p, col=PINK, th=8):
    path_draw(fr, [(cx - r, cy - r), (cx + r, cy + r)], eio(p * 2), col, th); path_draw(fr, [(cx + r, cy - r), (cx - r, cy + r)], eio(p * 2 - 1), col, th)
def card(fr, kind, cx, cy, s, op, t_icon, t=0.0):
    hw = 125 * s
    if op <= 0: return
    blend(fr, rrect(cx - hw, cy - hw, cx + hw, cy + hw, 34 * s), 0, 0, NAVY, 0.9 * op)
    rrect_line(fr, cx - hw, cy - hw, cx + hw, cy + hw, 34 * s, PINK, max(2, int(4 * s)), op)
    icon(fr, kind, cx, cy, 0.95 * s, t_icon, t=t)

# ---------------- scenes ----------------
def fit_size(txt, maxw, size):
    while bebas(size).getlength(txt) > maxw and size > 30: size -= 2
    return size
def pillx(fr, txt, x, y, p, tick_p=0.0, size=30):
    if p <= 0: return
    f = mont(size, 600); a = alpha_img(txt, f); s = eback(p); w, h = a.shape[1] + 86, 64
    blend(fr, rrect(x, y, x + w * s, y + h * s, 32 * s), 0, 0, NAVY, 0.9 * min(1, p * 2))
    rrect_line(fr, x, y, x + w * s, y + h * s, 32 * s, PINK, 2, min(1, p * 2))
    if s > 0.9: blend(fr, a, x + (64 if tick_p > 0 else 43), y + h / 2 - a.shape[0] / 2 + 2, WHITE, cl((p - 0.5) * 2))
    if s > 0.9 and tick_p > 0: path_draw(fr, [(x + 22, y + 33), (x + 32, y + 43), (x + 48, y + 22)], tick_p, PINK, 5)
def arrow(fr, p0, p1, p, col=PINK, th=6):
    if p <= 0: return
    x0, y0 = p0; x1, y1 = p1; xe, ye = lerp(x0, x1, p), lerp(y0, y1, p); path_draw(fr, [(x0, y0), (xe, ye)], 1, col, th)
    a = np.arctan2(ye - y0, xe - x0); hs = 22
    fill_poly(fr, [(xe, ye), (xe - hs * np.cos(a - 0.45), ye - hs * np.sin(a - 0.45)), (xe - hs * np.cos(a + 0.45), ye - hs * np.sin(a + 0.45))], col)
def anon_top(img, y=150):
    top = img[:y + 80].astype(np.float32); bl = cv2.resize(cv2.GaussianBlur(cv2.resize(top, None, fx=0.1, fy=0.1), (0, 0), 3), (img.shape[1], y + 80))
    m = np.clip((y + 40 - np.arange(y + 80)) / 80, 0, 1)[:, None, None]; out = img.copy(); out[:y + 80] = (top * (1 - m) + bl * m).astype(np.uint8); return out
def vid(k, src_t, top=0):
    f = V[k].at(src_t); return anon_top(f, top) if top else f
def line_src(b, t):
    """source time of block b's own footage at reel time t (the picture keeps running before and after the line)"""
    _, _, parts, t0, d = next(x for x in SEG if x[0] == b); return parts[0][0] + (t - t0)
def anon_face(f, y=280): return anon_top(f, y)

def src_t(k, t):
    """source time of video k at reel time t (keeps running between that video's own lines)"""
    best = None
    for b_, s_, parts, t0, d in SEG:
        if s_ != k: continue
        if t < t0: return parts[0][0] - (t0 - t) if best is None else min(best[0] + t - best[1], parts[0][0])
        acc = 0
        for a, o in parts:
            if t <= t0 + acc + o - a: return a + t - t0 - acc
            acc += o - a
        best = (parts[-1][1], t0 + d)
    return best[0] + t - best[1]
_STK = None
def sticker_rgba(r):
    global _STK
    if _STK is None:
        im = cv2.imread(os.path.join(SRC, "sticker.png"), cv2.IMREAD_UNCHANGED); _STK = np.dstack([im[..., 2::-1], im[..., 3]]).astype(np.float32) / 255
    sz = 2 * int(r) + 2; return cv2.resize(_STK, (sz, sz), interpolation=cv2.INTER_AREA)
def put_sticker(img, cx, cy, r):
    s_ = sticker_rgba(r); h, w = s_.shape[:2]; x0, y0 = int(cx - w / 2), int(cy - h / 2)
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(img.shape[1], x0 + w), min(img.shape[0], y0 + h)
    if xb <= xa or yb <= ya: return
    a = s_[ya - y0:yb - y0, xa - x0:xb - x0, 3:4]; c = s_[ya - y0:yb - y0, xa - x0:xb - x0, :3]
    reg = img[ya:yb, xa:xb].astype(np.float32) / 255; img[ya:yb, xa:xb] = ((reg * (1 - a) + c * a) * 255 + 0.5).astype(np.uint8)
def tick_list(fr, t, items, x=80, y0=1080, dy=82, size=62):
    for k, (lab, t0) in enumerate(items):
        lt = t - t0
        if lt < 0: continue
        y = y0 + k * dy                                                   # each line pops in on the word (no tick marks)
        a = alpha_img(lab, bebas(fit_size(lab, 860, size))); s_ = 0.85 + 0.15 * eback(lt / 0.3); a2 = scaled(a, s_)
        blend(fr, a2, x, y + 22 - a2.shape[0] / 2 + 5, WHITE, min(1, lt / 0.12))
def hearts(fr, t, t0, pts=((820, 560, 0.0), (260, 640, 0.35), (700, 420, 0.7))):
    for x, y, d in pts:
        u = t - t0 - d
        if 0 <= u < 1.8: fill_poly(fr, heart_pts(x, y - 120 * u, eback(u / 0.3) * 3.2), PINK, 0.9 * (1 - eio((u - 1.2) / 0.6)))




# ==== shared helpers (from the whole-figure reel)
def skin(rgb):
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV); return (hsv[..., 2] > 90) & (hsv[..., 1] > 25) & (hsv[..., 1] < 170) & ((hsv[..., 0] < 25) | (hsv[..., 0] > 165))
def onphoto(img, fx, fy, z, t, t0, z0=None, d=2.5):
    """a photo full screen with a slow pull-back; returns the frame and a mapping photo px → screen"""
    zz = z if z0 is None else lerp(z0, z, eo((t - t0) / d)); im, M = cover(img, W, H, fx, fy, zz)
    return im, (lambda x, y: (M[0, 0] * x + M[0, 2], M[1, 1] * y + M[1, 2]))
def top(hd, y=330): hd.y = y; return hd
def under(hd, gap=26): return hd.y + hd.h + gap
def dot(fr, x, y, r, col=PINK, op=1.0):
    if r <= 0.5: return
    m = np.zeros((H, W), np.uint8); cv2.circle(m, (int(x * 4), int(y * 4)), int(r * 4), 255, -1, cv2.LINE_AA, shift=2); blend(fr, m.astype(np.float32) / 255, 0, 0, col, op)
def dashed(fr, pts, p, col=PINK, th=4, dash=18, op=1.0):
    P = np.float32(pts); L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; tot = L[-1] * p; s = 0.0
    while s < tot:
        e = min(s + dash, tot); a = [np.interp(s, L, P[:, 0]), np.interp(s, L, P[:, 1])]; b = [np.interp(e, L, P[:, 0]), np.interp(e, L, P[:, 1])]
        path_draw(fr, [a, b], 1, col, th, op=op); s += dash * 1.9
def drop_pts(cx, cy, r):
    return [(cx, cy - 1.9 * r)] + [(cx + r * np.cos(a), cy + r * np.sin(a)) for a in np.linspace(-0.2 * np.pi, 1.2 * np.pi, 20)]
def ellipse_pts(cx, cy, rx, ry, rot=0.0, a0=0.0, a1=2 * np.pi, n=80):
    a = np.linspace(a0, a1, n); c, s = np.cos(rot), np.sin(rot); x, y = rx * np.cos(a), ry * np.sin(a)
    return list(zip(cx + x * c - y * s, cy + x * s + y * c))
def pip(fr, img, cx, cy, r, p, fx=0.5, fy=0.5, z=1.0):
    """the surgeon in a circle: the consultation shot inside a round window with a pink rim; pops in with p"""
    if p <= 0: return
    rr = max(4, r * eback(p)); d = int(2 * rr); sub, _ = cover(img, d, d, fx, fy, z)
    m = np.zeros((d, d), np.uint8); cv2.circle(m, (d // 2, d // 2), int(rr) - 1, 255, -1, cv2.LINE_AA); m = (m.astype(np.float32) / 255)[..., None] * min(1, p * 2)
    x0, y0 = int(cx - d / 2), int(cy - d / 2); xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + d), min(H, y0 + d)
    if xb <= xa or yb <= ya: return
    reg = fr[ya:yb, xa:xb]; mm = m[ya - y0:yb - y0, xa - x0:xb - x0]; reg[:] = reg * (1 - mm) + sub[ya - y0:yb - y0, xa - x0:xb - x0] * mm
    ring(fr, cx, cy, rr, min(1, p * 2), 5)
def pills_row(fr, t, items, x0, y0, maxw=940, size=28, gap=14, dy=74):
    """pills that pop one by one, wrapping into rows"""
    x, y = x0, y0
    for lab, t0 in items:
        w = alpha_img(lab, mont(size, 600)).shape[1] + 86
        if x + w > x0 + maxw: x, y = x0, y + dy
        pillx(fr, lab, x, y, eo((t - t0) / 0.3), 0.0, size); x += w + gap
def pip_on(t, t_in, t_out): return eo((t - t_in) / 0.35) * (1 - eio((t - t_out + 0.3) / 0.3))

# ---------------- audio ----------------
def lp(x, fc):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(X / np.sqrt(1 + (f / fc) ** 2), len(x))
def hp(x, fc): return x - lp(x, fc)
rng = np.random.default_rng(11)
def env(n, a, d): t = np.arange(n) / SR; return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)
def tick(): n = int(0.012 * SR); return hp(rng.standard_normal(n), 3000) * env(n, 0.0005, 0.003)
def felt(f=95, dur=0.3):
    n = int(dur * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * f * t) * env(n, 0.002, 0.07) + 0.5 * lp(rng.standard_normal(n), 600) * env(n, 0.001, 0.018)
def glass(f=1760, dur=1.4):
    n = int(dur * SR); t = np.arange(n) / SR
    return sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / d) for r, a, d in [(1, 1, 0.6), (2.76, 0.45, 0.3), (5.4, 0.2, 0.15)]) * env(n, 0.002, 9) / 1.6
def water(f0=500, f1=1700):
    n = int(0.12 * SR); t = np.arange(n) / SR; ph = 2 * np.pi * np.cumsum(f0 + (f1 - f0) * (1 - np.exp(-t / 0.015))) / SR
    return np.sin(ph) * env(n, 0.001, 0.035)
def swoosh(dur=0.5):
    n = int(dur * SR); t = np.arange(n) / SR; x = lp(hp(rng.standard_normal(n), 800), 5000) * np.sin(np.pi * t / dur) ** 2
    return x / (np.abs(x).max() + 1e-9)
def click():
    n = int(0.09 * SR); t = np.arange(n) / SR; x = hp(rng.standard_normal(n), 2500)
    e = np.exp(-t / 0.004) + 0.7 * np.exp(-np.clip(t - 0.045, 0, None) / 0.005) * (t > 0.045)
    x = x * e / 2; k = felt(160, 0.08); x[:len(k)] += k * 0.4; return x

# ---------------- look (safe zone: x 72-1018, y 234-1600, not x > 864 below y 1347)
LX = 80; BLK = np.float32([0, 0, 0]); HB_ = 1336
GTOP = np.repeat((np.clip(1 - (yy[:, :1] - 150) / 700, 0, 1) ** 1.3 * 0.35)[..., None], W, 1).astype(np.float32)
GBOT = np.repeat((np.clip((yy[:, :1] - 950) / 560, 0, 1) ** 1.2 * 0.7)[..., None], W, 1).astype(np.float32)
def dark(fr): fr = np.asarray(fr, np.float32).copy(); shade(fr, GBOT, BLK); return fr          # only a soft bottom gradient under the text — never a dark band on top
def low(hd, bottom=HB_): hd.y = bottom - hd.h; return hd
def navy_card(fr, cx, cy, hw, hh, s, op=1.0):
    if s <= 0.02: return
    blend(fr, rrect(cx - hw * s, cy - hh * s, cx + hw * s, cy + hh * s, 28 * s), 0, 0, NAVY, 0.92 * op)
    rrect_line(fr, cx - hw * s, cy - hh * s, cx + hw * s, cy + hh * s, 28 * s, PINK, 3, op)
def label(fr, txt, x, y, p, size=28):
    if p <= 0: return
    a = alpha_img(txt, mont(size, 400)); w = a.shape[1] + 44; h = int(size * 1.9); s_ = eback(p)
    blend(fr, rrect(x, y - h * s_ / 2, x + w * s_, y + h * s_ / 2, h * s_ / 2), 0, 0, NAVY, 0.9 * min(1, p * 2))
    rrect_line(fr, x, y - h * s_ / 2, x + w * s_, y + h * s_ / 2, h * s_ / 2, PINK, 2, min(1, p * 2))
    if s_ > 0.9: blend(fr, a, x + 22, y - a.shape[0] / 2 + 2, WHITE, cl((p - 0.5) * 2))
def flash(fr, lt, d=0.12):
    if 0 <= lt < d: f_ = 0.3 * (1 - lt / d); fr = fr * (1 - f_) + f_
    return fr
def small(hd, lines, gap=22): tr = Track(lines, 30, LX, 0, 300); tr.y = hd.y + hd.h + gap + tr.top; return tr
def bubble(fr, txt, cx, cy, p, tail=-1):
    """a speech bubble that pops in (somebody else's comment)"""
    if p <= 0: return
    a = alpha_img(txt, mont(34, 500)); w, h = a.shape[1] + 56, 84; s_ = eback(p); op = min(1, p * 2)
    x0, y0, x1, y1 = cx - w * s_ / 2, cy - h * s_ / 2, cx + w * s_ / 2, cy + h * s_ / 2
    blend(fr, rrect(x0, y0, x1, y1, 30 * s_), 0, 0, WHITE, 0.96 * op)
    fill_poly(fr, [(cx + tail * 40 * s_, y1 - 2), (cx + tail * 80 * s_, y1 - 2), (cx + tail * 95 * s_, y1 + 30 * s_)], WHITE, 0.96 * op)
    if s_ > 0.85: blend(fr, a, cx - a.shape[1] / 2, cy - a.shape[0] / 2 + 2, NAVY, cl((p - 0.5) * 2))
def counter_card(fr, t, t0, cx, cy, top_txt, vals, step=0.22, col=PINK, t1=1e9):
    s_ = 0.82 * eback((t - t0) / 0.35) * (1 - eio((t - t1) / 0.3) if t > t1 else 1)
    if t < t0 or s_ <= 0.02: return
    navy_card(fr, cx, cy, 150, 115, s_)
    if s_ > 0.6:
        k = min(len(vals) - 1, int((t - t0 - 0.1) / step)) if t > t0 + 0.1 else 0
        text_c(fr, vals[k], cx, cy + 18, bebas(110), col); text_c(fr, top_txt, cx, cy - 72, mont(24, 500), WHITE)
def white_card(img, t, t0, d=1.2, z1=0.78):
    """the photo pulls back from full screen to a card on a white page (a soft shadow under it)"""
    p = eio((t - t0) / d); z = lerp(1.0, z1, p); fr = np.ones((H, W, 3), np.float32)
    w, h = int(W * z), int(H * z); im = cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    x0, y0 = (W - w) // 2, (H - h) // 2 - int(60 * p)
    sh = np.zeros((H, W), np.float32); sh[y0 + 20:y0 + h + 20, x0 + 10:x0 + w + 10] = 1; sh = cv2.GaussianBlur(sh, (0, 0), 24) * 0.35 * p
    fr *= 1 - sh[..., None]; fr[y0:y0 + h, x0:x0 + w] = im; return fr

def counter_card(fr, t, t0, cx, cy, top_txt, vals, step=0.22, col=PINK, t1=1e9):
    s_ = 0.82 * eback((t - t0) / 0.35) * (1 - eio((t - t1) / 0.3) if t > t1 else 1)
    if t < t0 or s_ <= 0.02: return
    navy_card(fr, cx, cy, 150, 115, s_)
    if s_ > 0.6:
        k = min(len(vals) - 1, int((t - t0 - 0.1) / step)) if t > t0 + 0.1 else 0
        text_c(fr, vals[k], cx, cy + 18, bebas(110), col); text_c(fr, top_txt, cx, cy - 72, mont(24, 500), WHITE)

def strike_pill(fr, txt, x, y, p):
    label(fr, txt, x, y, min(1, p * 3), 30); a = alpha_img(txt, mont(30, 400)); q = eio((p - 0.5) / 0.35)
    if q > 0: path_draw(fr, [(x + 16, y + 2), (x + 30 + a.shape[1], y - 2)], q, PINK, 5)

# ==== this reel ====
def zoomc(img, z, cx=540, cy=960):
    if abs(z - 1) < 1e-3: return img.copy()
    return cv2.warpAffine(img, np.float32([[z, 0, cx - cx * z], [0, z, cy - cy * z]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
def labels_up(fr, t, items, bottom, x=LX, dy=76):
    """labels that pop one by one, stacked upwards from just above the headline"""
    for k, (lab, t0, strike) in enumerate(items):
        u = t - t0
        if u > 0:
            y = bottom - 46 - (len(items) - 1 - k) * dy
            (strike_pill(fr, lab, x, y, cl(u / 1.2)) if strike else label(fr, lab, x, y, eo(u / 0.3), 36))
def ticks_up(fr, t, items, bottom, x=LX, dy=78):
    for k, (lab, t0) in enumerate(items):
        u = t - t0
        if u > 0: pillx(fr, lab, x, bottom - 76 - (len(items) - 1 - k) * dy, eo(u / 0.3), eo((u - 0.25) / 0.3), 34)
def text_shadow(fr, hd, t, t0, t1=1e9):
    m = np.zeros((H, W, 3), np.float32); hd.draw(m, t, t0, t1); a = cv2.GaussianBlur(m[..., 0], (0, 0), 9) * 1.6; shade(fr, np.clip(a, 0, 0.8)[..., None], BLK)
def center_drop(hd):
    mw = max(w for _, w in hd.rows); hd.rows = [([(a_, c_, dx + (mw - w) / 2) for a_, c_, dx in g], w) for g, w in hd.rows]; hd.x = W / 2 - mw / 2; return hd

def title_plate(fr, hd, t, t0, t1=1e9):
    """a navy plate with a pink rim behind a centred headline (springs open) — no outline on the letters"""
    p = eback((t - t0) / 0.35) * (1 - eio((t - t1) / 0.3) if t > t1 else 1)
    if t < t0 or p <= 0.02: return
    mw = max(w for _, w in hd.rows); cx, cy = W / 2, hd.y + hd.h / 2; hw, hh = (mw / 2 + 44) * min(1, p), (hd.h / 2 + 36) * min(1, p)
    blend(fr, rrect(cx - hw, cy - hh, cx + hw, cy + hh, 26), 0, 0, NAVY, 0.9 * min(1, p * 2)); rrect_line(fr, cx - hw, cy - hh, cx + hw, cy + hh, 26, PINK, 3, min(1, p * 2))

# ==== this reel ====
# ---------------- the photos: one framing rule for every stage, the head blurred
# landmarks measured on the upright photos scaled to 900 px high: (body centre x, shoulder top y, shoulder-to-elbow length)
_PH = {}
def photo(n):
    if n not in _PH: _PH[n] = cv2.imread(os.path.join(SRC, f"IMG_{n}.png"))[..., ::-1].astype(np.float32) / 255
    return _PH[n]
def head_blur(fr, y_cut, feather):
    """strong blur above y_cut (face unreadable), feathered into the sharp picture below — no dark patch"""
    h, w = fr.shape[:2]; sm = cv2.resize(fr, None, fx=0.04, fy=0.04, interpolation=cv2.INTER_AREA)
    bl = cv2.GaussianBlur(cv2.resize(sm, (w, h), interpolation=cv2.INTER_LINEAR), (0, 0), 25)
    m = np.clip((y_cut - np.arange(h, dtype=np.float32)) / feather, 0, 1)[:, None, None]; return fr * (1 - m) + bl * m
# per photo, on the photo scaled to 900 px high: the cut (below the chin), the knees (or the photo's foot), the chest from side to side (profile: back to breast)
FIT = {"5847": (80, 760, 240, 525), "6060": (95, 900, 155, 580), "2272": (150, 900, 95, 440),
       "5850": (70, 790, 175, 430), "2284": (50, 760, 125, 370),
       "5854": (75, 800, 197, 432), "6065": (105, 900, 172, 467), "2282": (50, 760, 133, 328),
       "6063": (55, 900, 50, 495)}
_FR = {}
def fit(n, w=W, h=H):
    """neck to knees filling the frame, the whole chest always inside, the face cut off above the neck;
    where the photo ends, the navy page — never mirrored or stretched"""
    k_ = (n, w, h)
    if k_ not in _FR:
        im = photo(n); nk, kn, x0, x1 = FIT[n]; k = im.shape[0] / 900; iw = im.shape[1] / k
        g = min(h / (kn - nk), (w - 24) / (x1 - x0))                               # 900-px units → frame px
        xl = w / 2 - g * (x0 + x1) / 2
        if iw * g >= w: xl = min(0, max(w - iw * g, xl))                           # cover the frame when the photo is wide enough …
        xl = max(xl, 12 - g * x0); xl = min(xl, w - 12 - g * x1)                    # … but never cut the chest
        xr = xl + iw * g; y0 = -g * nk; yb = y0 + g * 900
        G = g / k; M = np.float32([[G, 0, xl], [0, G, y0]])
        fr = cv2.warpAffine(im, M, (w, h), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_CONSTANT)
        xs, ys = np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32)
        mx = np.clip((xs - xl) / 40, 0, 1) * np.clip((xr - xs) / 40, 0, 1) if (xl > 0 or xr < w) else np.ones(w, np.float32)
        my = np.clip((yb - ys) / 220, 0, 1) if yb < h else np.ones(h, np.float32)
        m = (my[:, None] * mx[None, :])[..., None]
        _FR[k_] = (fr * m + NAVY * (1 - m)).astype(np.float32)
    return _FR[k_]
def full_photo(n, cx=None): return fit(n, W, H)
# shoulder line y and shoulder-to-elbow length (900-px photo): every photo of a collage on one shoulder line, at one body scale
LM = {"5847": (88, 252), "6060": (103, 345), "2272": (165, 287), "5850": (70, 260), "2284": (60, 260),
      "5854": (95, 270), "6065": (115, 340), "2282": (50, 235), "6063": (100, 410)}
SH = 0.06                                             # the shoulder line sits this many spans under the card's top edge (the cut: below the chin)
def aligned(n, s, w, h, yb):
    """shoulder line at SH*s, body scale s px per shoulder-to-elbow, the chest centred and never cut; the foot fades out at yb"""
    k_ = ("al", n, int(s), w, h, int(yb))
    if k_ not in _FR:
        im = photo(n); by, bs = LM[n]; _, _, x0, x1 = FIT[n]; k = im.shape[0] / 900; iw = im.shape[1] / k; g = s / bs
        xl = w / 2 - g * (x0 + x1) / 2
        if iw * g >= w: xl = min(0, max(w - iw * g, xl))
        xl = max(xl, 12 - g * x0); xl = min(xl, w - 12 - g * x1)
        xr = xl + iw * g; y0 = SH * s - g * by; ye = min(yb, y0 + g * 900)
        G = g / k; fr = cv2.warpAffine(im, np.float32([[G, 0, xl], [0, G, y0]]), (w, h), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_CONSTANT)
        xs, ys = np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32)
        mx = np.clip((xs - xl) / 40, 0, 1) * np.clip((xr - xs) / 40, 0, 1) if (xl > 0 or xr < w) else np.ones(w, np.float32)
        my = np.clip((ye - ys) / 180, 0, 1) if ye < h + 1 else np.ones(h, np.float32)
        m = (my[:, None] * mx[None, :])[..., None]; _FR[k_] = (fr * m + NAVY * (1 - m)).astype(np.float32)
    return _FR[k_]
def layout(names, cw, chmax):
    """one body scale for the whole collage: as large as the narrowest chest allows; all cards end on one line"""
    s = min((cw - 24) * LM[n][1] / (FIT[n][3] - FIT[n][2]) for n in names)
    s = min(s, min(chmax / (SH + (900 - LM[n][0]) / LM[n][1]) for n in names))
    return s, int(min(chmax, min(SH * s + (900 - LM[n][0]) * s / LM[n][1] for n in names)))

# ---------------- the clips (1080x1920): the face blurred above the neck
V = {k: Src(os.path.join(WORK, f"{k}.mp4")) for k in ("IMG_5863", "IMG_5871", "IMG_6071", "IMG_2289", "C0820")}   # C0820: the operating room (1080x1920 30 fps, 5 s)
NECK = {"IMG_5863": 380, "IMG_5871": 230, "IMG_2289": 385}                    # rows below the chin, checked on the frames used
def clip(k, st, z=1.0, cx=540, cy=960):
    f = V[k].at(st).astype(np.float32) / 255
    if k in NECK: f = head_blur(f, NECK[k], 80)
    return zoomc(f, z, cx, cy)

# ---------------- timeline
INTRO = 4.6                                          # the operating room with the headline, then the stages
HK = [INTRO + x for x in (0.0, 1.5, 5.5, 11.5)]    # the stages: ДО, несколько дней (signed), через год (signed, held), then all three
T_S = HK[3] + 1.0; T_D, T_Y = T_S + 5.0, T_S + 10.5
Y0, Y1 = 15.6, 22.9                                  # the one-year clip, source seconds: «Потрогаем?» … «Нет, боюсь…» (cut before «А вы в бюстгальтере?»)
T_C = T_Y + (Y1 - Y0); CD = 2.2; T_F = T_C + 3 * CD; T_E = T_F + 3.3; ED = 2.2; DUR = T_E + 2 * ED + 0.2
def Ry(src): return T_Y + src - Y0

# ---------------- the hook: three stages, a cut on every beat, then all three side by side
HH = low(Drop(["ПОКАЗЫВАЮ,", "*КАК ВОССТАНАВЛИВАЕТСЯ*", "*ГРУДЬ ПОСЛЕ ОПЕРАЦИИ:*"], 80, LX, 0, maxw=920))   # held over all three first frames
STAGES = [("5847", "ДО"), ("6060", "НЕСКОЛЬКО ДНЕЙ"), ("2272", "ЧЕРЕЗ ГОД")]
def stage_dots(fr, k, op=1.0, x0=None, y0=380):
    """three dots under the chip: where we are on the way ДО → дни → год"""
    for j in range(3):
        r = 13 if j == k else 9; dot(fr, (LX + 18 if x0 is None else x0) + j * 40, y0, r, PINK if j <= k else WHITE, op if j <= k else 0.5 * op)
def bigchip(fr, txt, x, y, op=1.0):
    """the stage label, large: navy box, pink edge"""
    a = alpha_img(txt, mont(46, 600)); w, h = a.shape[1] + 52, 84
    box = np.zeros((h + 4, w + 4), np.float32); box[2:h + 2, 2:w + 2] = 1; blend(fr, box, x, y, NAVY, 0.85 * op)
    ln = np.zeros((h + 4, w + 4), np.uint8); cv2.rectangle(ln, (2, 2), (w + 1, h + 1), 255, 3, cv2.LINE_AA); blend(fr, ln.astype(np.float32) / 255, x, y, PINK, op)
    blend(fr, a, x + 26, y + 2 + (h - a.shape[0]) / 2 + 2, WHITE, op)
NOTES = {1: ["Сохраняется отёк", "Ткани напряжены", "Верхний полюс выражен"],
         2: ["Отёк сошёл", "Ткани адаптировались", "Нижний полюс расправился", "Более плавный контур верхнего полюса", "Естественная каплевидная форма груди"]}
NOTE_DT = 0.7
def notes(fr, k, u):
    for j, txt in enumerate(NOTES.get(k, [])):
        v = u - 0.4 - j * NOTE_DT
        if v > 0: pillx(fr, txt, LX, 680 + 78 * j, eback(v / 0.35), eio((v - 0.3) / 0.3), 31)
CY0 = 190                                                                      # collage cards: the photos on a navy page, never stretched past their edge
FADE = np.clip((np.arange(1100, dtype=np.float32)[:, None, None] - 900) / 200, 0, 1)
def collage(names, labels, t, t0, stag=0.12, cy0=CY0, chmax=1100):
    fr = np.zeros((H, W, 3), np.float32) + NAVY; n_ = len(names); cw = W // n_
    s, ch = layout(names, cw, chmax)
    for j, (n, lab) in enumerate(zip(names, labels)):
        p = eo(0.25 + 0.75 * (t - t0 - j * stag) / 0.35) if t >= t0 + j * stag else 0
        if p <= 0: continue
        im = aligned(n, s, cw, ch, ch); dy = int(90 * (1 - p)); y0 = cy0 + dy
        reg = fr[y0:y0 + ch, j * cw:(j + 1) * cw]; reg[:] = reg * (1 - p) + im[:reg.shape[0]] * p
        chip(fr, lab, j * cw + 20, cy0 + 20, p)
    for j in range(1, n_): fr[cy0:cy0 + ch - 60, j * cw - 1:j * cw + 1] = PINK
    return fr
def three_cols(n3, labels, t, t0): return collage(n3, labels, t, t0)
def s_h(t):
    if t < HK[3]:
        k = max(i for i in range(3) if t >= HK[i]); u = t - HK[k]; n, lab = STAGES[k]
        fr = flash(zoomc(full_photo(n), (1.06 - 0.06 * eo(u / 0.5)) * (1 + 0.035 * eo(u / (HK[k + 1] - HK[k]))), 540, 760), u)
        fr = dark(fr); bigchip(fr, lab, LX, 250); stage_dots(fr, k, 1.0, LX + alpha_img(lab, mont(46, 600)).shape[1] + 52 + 40, 293); notes(fr, k, u)
    else: fr = three_cols([s_[0] for s_ in STAGES], ["ДО", "ПЕРВЫЕ ДНИ", "ЧЕРЕЗ ГОД"], t, HK[3])
    return fr
def s_o(t):
    """the operating room, the headline over it"""
    fr = dark(zoomc(V["C0820"].at(t).astype(np.float32) / 255, 1.08 - 0.08 * eo(t / INTRO), 540, 900)); HH.draw(fr, t, 0.2, INTRO - 0.35); return fr

# ---------------- where we started: her turn ДО, then the surgeon's marking
HS = low(Drop(["ЗАДАЧА: УВЕЛИЧИТЬ ГРУДЬ", "*И СКОРРЕКТИРОВАТЬ АСИММЕТРИЮ*"], 80, LX, 0, maxw=920), 1260)
TS = Track(["Установили импланты разного объёма: 250 и 270 мл."], 30, LX + 4, 1260 + 34)
def s_s(t):
    u = t - T_S
    if u < 2.5: fr = clip("IMG_5863", 3.6 + u, lerp(1.0, 1.06, eo(u / 2.5)), 540, 1100); chip(fr, "ДО", LX, 262, eo(u / 0.3))
    else: fr = flash(clip("IMG_5871", 16.0 + u - 2.5, lerp(1.04, 1.1, eo((u - 2.5) / 2.5)), 540, 900), u - 2.5); chip(fr, "РАЗМЕТКА", LX, 262, eo((u - 2.5) / 0.3))
    fr = dark(fr); HS.draw(fr, t, T_S + 0.1); TS.draw(fr, t, T_S + 1.3)
    for j, (txt, t0) in enumerate((("250 мл", T_S + 2.3), ("270 мл", T_S + 2.6))):
        pillx(fr, txt, LX + j * 210, HS.y - 100, eo((t - t0) / 0.3), eo((t - t0 - 0.25) / 0.3), 34)
    return fr

# ---------------- the first days: the clip, then profile ДО → несколько дней in the same scale
HD = low(Drop(["ПЕРВЫЕ ДНИ", "*ПОСЛЕ ОПЕРАЦИИ*"], 96, LX, 0, maxw=920), 1260)
TD = Track(["Грудь ещё отёчная, ткани адаптируются к имплантам."], 30, LX + 4, 1260 + 34)
def s_d(t):
    u = t - T_D
    if u < 4.0: fr = clip("IMG_6071", 2.3 + u, lerp(1.0, 1.05, eo(u / 4.0)), 540, 900); chip(fr, "НЕСКОЛЬКО ДНЕЙ", LX, 262, eo(u / 0.3))
    else:
        v = u - 4.0; a, b = full_photo("5854", 470), full_photo("6065", 470)
        fr = a.copy() if v < 0.45 else (diag_wipe(a, b, (v - 0.45) / 0.45) if v < 0.9 else b.copy())
        fr = zoomc(fr, 1.0 + 0.03 * eo(v / 1.5), 540, 900); chip(fr, "ДО" if v < 0.7 else "НЕСКОЛЬКО ДНЕЙ", LX, 262)
    fr = dark(fr); HD.draw(fr, t, T_D + 0.1); TD.draw(fr, t, T_D + 1.0); return fr

# ---------------- one year later: she turns in front of the camera, the live exchange
HY = low(Drop(["А ТЕПЕРЬ ПОСМОТРИТЕ", "*НА РЕЗУЛЬТАТ ЧЕРЕЗ ГОД*"], 84, LX, 0, maxw=920))
DIAL = [("ХИРУРГ", "Потрогаем?", 16.38, 17.0), ("ХИРУРГ", "Вы не бойтесь её трогать,", 18.1, 19.55),
        ("ХИРУРГ", "там уже ничего с ней не случится.", 19.6, 21.2), ("ПАЦИЕНТКА", "Нет, боюсь…", 21.3, 22.85)]
def s_y(t):
    u = t - T_Y; fr = dark(clip("IMG_2289", Y0 + u, lerp(1.0, 1.05, eo(u / 7.0)), 540, 1000)); chip(fr, "ЧЕРЕЗ ГОД", LX, 262, eo(u / 0.3))
    HY.draw(fr, t, T_Y + 0.1); return fr
def dialogue(fr, t):
    for who, txt, a, b in DIAL:
        t0, t1 = Ry(a) - 0.05, Ry(b) + 0.15
        if not (t0 <= t < t1): continue
        p = eo((t - t0) / 0.18); op = min(1, (t1 - t) / 0.1) * min(1, (t - t0) / 0.1)
        w_ = alpha_img(who, mont(24, 600)); blend(fr, w_, W / 2 - w_.shape[1] / 2, 1398 + 10 * (1 - p), PINK, op)
        a_ = alpha_img(txt, mont(42 if len(txt) < 28 else 38, 400)); blend(fr, a_, W / 2 - a_.shape[1] / 2, CAP_Y - a_.shape[0] / 2 + 14 * (1 - p), WHITE, op)
CAP_Y = 1470

# ---------------- comparison: ДО | через год, the same scale and angle (profile: all three stages)
HC = center_drop(Drop(["250 И 270 МЛ.", "*РЕЗУЛЬТАТ ЧЕРЕЗ ГОД*"], 80, LX, 0, maxw=920)); HC.y = 1420
PAIRS = [(("5847", "2272"), ("ДО", "ЧЕРЕЗ ГОД"), "АНФАС"), (("5850", "6063", "2284"), ("ДО", "ПЕРВЫЕ ДНИ", "ЧЕРЕЗ ГОД"), "ТРИ ЧЕТВЕРТИ"),
         (("5854", "6065", "2282"), ("ДО", "ПЕРВЫЕ ДНИ", "ЧЕРЕЗ ГОД"), "ПРОФИЛЬ")]
def s_c(t):
    u = t - T_C; k = min(2, int(u / CD)); v = u - k * CD; names, labs, ang = PAIRS[k]
    fr = collage(names, labs, t, T_C + k * CD, 0.12 if len(names) == 3 else 0.35)
    title_plate(fr, HC, t, T_C + 0.1); HC.draw(fr, t, T_C + 0.2)
    return fr

# ---------------- the end: the best angle one year later
HF = low(Drop(["А КАКОЙ РЕЗУЛЬТАТ", "*ХОТЕЛИ БЫ ВЫ?*"], 100, LX, 0, maxw=920), 1250)
TF = Track(["Подбор имплантов и прогноз результата", "обсуждаем на консультации."], 30, LX + 4, 1250 + 34)
def s_f(t):
    u = t - T_F; fr = dark(zoomc(full_photo("2284", 430), 1.0 + 0.05 * eo(u / 3.3), 540, 800)); chip(fr, "ЧЕРЕЗ ГОД", LX, 262)
    HF.draw(fr, t, T_F + 0.15); TF.draw(fr, t, T_F + 1.0); return fr

# ---------------- the very end: ПОСЛЕ on top, ДО below, on black — as the clinic's own collage; one shoulder line and one scale
BLACK_PG = np.float32([0, 0, 0])
CAPE = Track(["Результат спустя год", "после операции"], 44, W // 2, 0, 500, WHITE, center=True)
STACK = [("2284", "5850"), ("2282", "5854")]          # no straight-on (front) collage at the end: the client's call
R0, RH = 0, 960                                       # two rows, edge to edge
_CUT = {}
def cutout(n):
    """the body cut out of the studio backdrop (rembg, human segmentation model), RGBA 0..1; made once into SRC/cut"""
    if n not in _CUT:
        fn = os.path.join(SRC, "cut", f"IMG_{n}.png")
        if not os.path.exists(fn):
            from rembg import remove, new_session; from PIL import Image
            os.makedirs(os.path.dirname(fn), exist_ok=True); im = Image.open(os.path.join(SRC, f"IMG_{n}.png")).convert("RGB"); im.thumbnail((1400, 1400))
            remove(im, session=new_session("u2net_human_seg")).save(fn)
        a = cv2.imread(fn, cv2.IMREAD_UNCHANGED); _CUT[n] = np.concatenate([a[..., 2::-1], a[..., 3:]], 2).astype(np.float32) / 255
    return _CUT[n]
ROW_TOP = 70                                          # the neck cut sits this far under the row's top edge
def stack_s(a, b): return min((RH - ROW_TOP - 40) * LM[n][1] / (FIT[n][1] - FIT[n][0]) for n in (a, b))   # neck to knees fits the row
def body_row(n, s):
    """neck to knees, cut out, on black: the shoulder line on the row's fixed line, the chest centred"""
    k_ = ("row", n, int(s))
    if k_ not in _FR:
        im = cutout(n); by, bs = LM[n]; nk, kn, x0, x1 = FIT[n]; k = im.shape[0] / 900; g = s / bs
        top = ROW_TOP + SH * s                                                        # the shoulder line, the same in every row
        xl = W / 2 - g * (x0 + x1) / 2; y0 = top - g * by; G = g / k
        rgba = cv2.warpAffine(im, np.float32([[G, 0, xl], [0, G, y0]]), (W, RH), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_CONSTANT)
        ys = np.arange(RH, dtype=np.float32); y_kn = min(y0 + kn * g, RH - 10)
        m = rgba[..., 3:] * (np.clip((ys - ROW_TOP) / 45, 0, 1) * np.clip((y_kn - ys) / 80, 0, 1))[:, None, None]   # neck melts in, knees melt out
        _FR[k_] = (rgba[..., :3] * m + BLACK_PG * (1 - m)).astype(np.float32)
    return _FR[k_]
def s_e(t):
    u = t - T_E; k = min(len(STACK) - 1, int(u / ED)); t0 = T_E + k * ED; a, b = STACK[k]; s = stack_s(a, b)
    fr = np.zeros((H, W, 3), np.float32) + BLACK_PG
    for j, (n, lab, cy) in enumerate(((a, "ПОСЛЕ", 420), (b, "ДО", 1060))):
        p = eo(0.25 + 0.75 * (t - t0 - j * 0.2) / 0.35) if t >= t0 + j * 0.2 else 0
        if p <= 0: continue
        y0 = R0 + j * RH; im = body_row(n, s); dx = int((1 - p) * (-120 if j == 0 else 120))
        reg = fr[y0:y0 + RH]; sh_ = np.roll(im, dx, 1) if dx else im; reg[:] = reg * (1 - p) + sh_ * p
        chip(fr, lab, 40, cy, p)
    CAPE.y = 930; CAPE.draw(fr, t, T_E + 0.3)
    return fr

SCENES = [(0, s_o), (INTRO, s_h), (T_S, s_s), (T_D, s_d), (T_Y, s_y), (T_C, s_c), (T_F, s_f), (T_E, s_e)]
TRANS = {INTRO: ("diag", 0.5), T_S: ("zoom", 0.4), T_D: ("diag", 0.5), T_Y: ("iris", 0.6), T_C: ("diag", 0.5), T_F: ("iris", 0.6), T_E: ("diag", 0.5)}
def base(t):
    k = max(i for i, (s0, _) in enumerate(SCENES) if t >= s0); s0, fn = SCENES[k]; kind, d = TRANS.get(s0, ("none", 0))
    if kind != "none" and t < s0 + d:
        p = (t - s0) / d; old = np.asarray(SCENES[k - 1][1](t), np.float32); new = np.asarray(fn(t), np.float32)
        if kind == "iris": return iris(old, new, p, 540, 900)
        return zoom_through(old, new, p) if kind == "zoom" else diag_wipe(old, new, p)
    return fn(t)
LOGO_W = logo_alpha(200)
def render(t):
    fr = np.asarray(base(t), np.float32).copy()
    if not (T_C <= t < T_F or t >= T_E): blend(fr, LOGO_W, W // 2 - LOGO_W.shape[1] // 2, 1545, WHITE, 0.8)
    return fr

# ---------------- sound: music, the live exchange, a sound for every element
SEG = []                                              # no live voice: music and the client's sound pack only
BOOST = {}
SOUNDS = {"whoosh": (0.0, 0.36), "snap": (0.58, 0.72), "clock": (1.30, 3.05), "ticks": (1.95, 3.05),   # sounds.wav: the sound pack, seconds
          "card": (3.15, 3.58), "roll": (3.98, 4.56), "ratchet": (5.15, 6.47)}
def SFX_HOOK(put, U):
    U = dict(U, whoosh=np.zeros(1), clock=np.zeros(1), ticks=np.zeros(1), ratchet=np.zeros(1), roll=np.zeros(1))   # the client: no music-like beds, no whooshes; only the short snaps and card taps
    for k in (1, 2): put(U["snap"], HK[k], 0.45)
    for k in (1, 2):
        for j in range(len(NOTES[k])): put(U["card"], HK[k] + 0.4 + j * NOTE_DT, 0.3)   # each note
    put(U["whoosh"], HK[3] - 0.15, 0.4); put(U["card"], HK[3], 0.45)               # the three side by side
    put(U["whoosh"], T_S - 0.15, 0.4); put(U["snap"], T_S + 2.3, 0.4); put(U["snap"], T_S + 2.6, 0.4)
    put(U["whoosh"], T_D - 0.15, 0.4); put(U["card"], T_D + 4.45, 0.45)
    put(U["ratchet"], T_Y - 1.0, 0.45); put(U["whoosh"], T_Y - 0.1, 0.4)          # the year wound forward
    for k in range(3): s0 = T_C + k * CD; put(U["whoosh" if k == 0 else "card"], s0 - 0.08, 0.4); put(U["roll"], s0 + 0.05, 0.4)
    put(U["whoosh"], T_F - 0.1, 0.4); put(U["snap"], T_F + 1.0, 0.4)
    for k in range(len(STACK)): s0 = T_E + k * ED; put(U["whoosh" if k == 0 else "card"], s0 - 0.08, 0.4); put(U["snap"], s0 + 0.3, 0.35)
MUSIC = os.path.join(SRC, "music.wav"); M0 = 0.5; G_VO, G_GAP = 0.022, 0.075
USE_MUSIC = False                                     # the client asked: no music, the sound pack only
def track(n):
    if not USE_MUSIC or not os.path.exists(MUSIC): return np.zeros((n, 2))
    w = wave.open(MUSIC); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64).reshape(-1, w.getnchannels()) / 32768
    if x.shape[1] == 1: x = np.repeat(x, 2, 1)
    if w.getframerate() != SR: x = np.stack([np.interp(np.arange(int(len(x) * SR / w.getframerate())) * w.getframerate() / SR, np.arange(len(x)), x[:, c]) for c in range(2)], 1)
    seg = x[int(M0 * SR):int(M0 * SR) + n]; seg = seg / np.sqrt(np.mean(seg.mean(1) ** 2)); return np.pad(seg, ((0, n - len(seg)), (0, 0)))
def build_audio(path):
    n = int(DUR * SR); vo = np.zeros(n); act = np.zeros(n); X = {}
    for b, s_, parts, t0, d in SEG:
        if s_ not in X:
            w = wave.open(os.path.join(WORK, f"{s_}.wav")); x_ = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64).reshape(-1, w.getnchannels()).mean(1) / 32768
            if w.getframerate() != SR: x_ = np.interp(np.arange(int(len(x_) * SR / w.getframerate())) * w.getframerate() / SR, np.arange(len(x_)), x_)
            X[s_] = hp(x_, 90)
            for a_, b_, db in BOOST.get(s_, []):                                  # the quiet voice (further from the phone) brought up to the surgeon's
                e_ = np.clip(np.minimum((np.arange(len(X[s_])) / SR - a_) / 0.08, (b_ - np.arange(len(X[s_])) / SR) / 0.08), 0, 1)
                X[s_] *= 1 + (10 ** (db / 20) - 1) * e_
        segs = []
        for a, o in parts:
            sg = X[s_][int(a * SR):int(o * SR)].copy(); fi, fo = int(0.015 * SR), int(0.06 * SR)
            sg[:fi] *= np.sin(np.linspace(0, np.pi / 2, fi)) ** 2; sg[-fo:] *= np.cos(np.linspace(0, np.pi / 2, fo)) ** 2; segs.append(sg)
        sg = np.concatenate(segs); rr = np.sqrt(np.mean(sg[:len(sg) // 960 * 960].reshape(-1, 960) ** 2, 1)); g = 1 / (np.sqrt(np.mean(np.sort(rr)[-max(1, len(rr) * 2 // 5):] ** 2)) + 1e-6)
        i = int(t0 * SR); vo[i:i + len(sg)] += (sg * g)[:n - i]; act[max(0, i - int(0.25 * SR)):i + len(sg) + int(0.1 * SR)] = 1
    vo = np.tanh(vo * 0.16 * 1.6) / 1.6; dd = np.convolve(act, np.ones(int(0.25 * SR)) / int(0.25 * SR), "same")
    sfx = np.zeros(n + 2 * SR)
    def put(x_, t, g_): i = int(max(0, t) * SR); s_ = sfx[i:i + len(x_)]; s_ += x_[:len(s_)] * g_
    def load(fn):
        w_ = wave.open(fn); x_ = np.frombuffer(w_.readframes(w_.getnframes()), np.int16).astype(np.float64) / 32768
        if w_.getnchannels() == 2: x_ = x_.reshape(-1, 2).mean(1)
        if w_.getframerate() != SR: x_ = np.interp(np.arange(int(len(x_) * SR / w_.getframerate())) * w_.getframerate() / SR, np.arange(len(x_)), x_)
        return x_ / (np.abs(x_).max() + 1e-9)
    pack = load(os.path.join(SRC, "sounds.wav")); U = {}
    for k_, (a_, b_) in SOUNDS.items():
        x_ = pack[int(a_ * SR):int(b_ * SR)].copy(); f_ = int(0.01 * SR); x_[:f_] *= np.linspace(0, 1, f_); x_[-f_:] *= np.linspace(1, 0, f_); U[k_] = x_ / (np.abs(x_).max() + 1e-9)
    SFX_HOOK(put, U)
    sfx[:n] *= 1 - 0.55 * np.clip(dd, 0, 1)
    tt = np.arange(n) / SR; fade = np.clip((DUR - tt) / 2.5, 0, 1) ** 1.5 * np.clip(tt / 1.0, 0, 1)
    mus = track(n) * ((G_GAP - (G_GAP - G_VO) * np.clip(dd, 0, 1)) * fade)[:, None]
    mix = vo[:, None] + mus + (sfx[:n] * 0.3 * np.clip((DUR - tt) / 1.0, 0, 1))[:, None] * np.float64([[0.92, 1.0]])
    mix /= max(1, np.abs(mix).max() / 0.95); tmp = path + ".raw.wav"
    LOUD = "loudnorm=I=-26:TP=-6:LRA=11"                                       # sound effects only, kept quiet (the client asked for less)
    with wave.open(tmp, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", LOUD, "-ar", str(SR), path], check=True); os.remove(tmp)

# ---------------- covers: the three stages in front, the title below
COVERS = [(["ПЕРВЫЕ ДНИ И ГОД ПОСЛЕ", "УВЕЛИЧЕНИЯ ГРУДИ.", "*В ЧЁМ РАЗНИЦА?*"], "импланты 250 и 270 мл, коррекция асимметрии"),
          (["ПОЧЕМУ НЕ СТОИТ ОЦЕНИВАТЬ", "*ГРУДЬ СРАЗУ ПОСЛЕ ОПЕРАЦИИ?*"], "импланты 250 и 270 мл, коррекция асимметрии"),
          (["КАК МЕНЯЕТСЯ ГРУДЬ", "*ЗА ГОД ПОСЛЕ ИМПЛАНТОВ?*"], "импланты 250 и 270 мл, коррекция асимметрии"),
          (["250 И 270 МЛ.", "*ПОКАЗЫВАЮ РЕЗУЛЬТАТ ЧЕРЕЗ ГОД*"], "коррекция асимметрии")]
def make_cover(path, k=0):
    fr = np.zeros((H, W, 3), np.float32) + NAVY
    fr[:] = collage(("5847", "6060", "2272"), ("ДО", "ДНИ", "ГОД"), 99, 0, 0, 150, 960)
    lines, sub = COVERS[k]; hd = Drop(lines, 92 if len(lines) == 2 else 80, 70, 1180, maxw=940); hd.draw(fr, 99, 0)
    ty = Track([sub], 32, 72, 0, 300); ty.y = 1180 + hd.h + 44 + ty.top; ty.draw(fr, 99, 0)
    blend(fr, logo_alpha(220), 540 - 110, max(1500, ty.y + 60), WHITE, 0.9)
    cv2.imwrite(path, cv2.cvtColor((np.clip(fr, 0, 1) * 255).astype(np.uint8), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 95])
def to8(fr): return (np.clip(fr, 0, 1) * 255 + 0.5).astype(np.uint8)
if __name__ == "__main__":
    print(f"duration {DUR:.2f}s; scenes", [round(s, 2) for s, _ in SCENES])
    if "--preview" in sys.argv:
        for t in [float(x) for x in sys.argv[sys.argv.index("--preview") + 1].split(",")]:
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
