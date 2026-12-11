#!/usr/bin/env python3
"""Reels «Грудь уже оперировали. Но на этом её история с пластикой не закончилась» — a patient who had her breasts done by
another surgeon came for a breast correction and body contouring (liposuction of the back, flanks, arms and the
«galife», her own fat moved to the buttocks).

Fast cuts (about one a second in the request and the result), a zoom kick on every cut, before/after rows (after on
top, before below — like her own collages), Bebas headlines at the bottom left, the spoken words as thin captions (the
word being said in pink), the client's sound pack, music under the voices. The photos: neck to knees, the face cut off;
the clips: the patient's face and bare chest cropped out of frame. No angle labels on the photos.
Her own before/after collages close the reel.

usage: REEL_SRC=<dir: logo.png, music.wav, sounds.wav, IMG_*.png (photos, upright), c_*.png (her collages),
                 tr_IMG_0900.txt, tr_IMG_0901.txt (word timings),
                 _work/A900.mp4 (IMG_0900 from 12 s), B901.mp4 (IMG_0901 from 8.5 s), C1707.mp4 (IMG_1707 from 4 s), all 1080x1920 30 fps,
                 cropped so that no face is in frame; _work/IMG_0900.wav, IMG_0901.wav (48 kHz)>  REEL_OUT=<dir>
       python3 tools/reel_liposculpt.py [--preview t1,t2 | --cover | --audio-only]
"""
import os, sys, json, subprocess, wave, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.environ.get("REEL_SRC", os.path.join(ROOT, "dl_liposculpt"))
OUT = os.environ.get("REEL_OUT", ROOT)
WORK = os.path.join(SRC, "_work")
NAME = "Reels_liposculpt"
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
# ---------------- the photos (upright PNGs): neck to knees, the face cut off
_PH = {}
def photo(n):
    n = n.rstrip("w")                                                  # «…w»: the same photo, framed wider (the whole body with its background)
    if n not in _PH:
        p = os.path.join(SRC, f"IMG_{n}.png") if os.path.exists(os.path.join(SRC, f"IMG_{n}.png")) else os.path.join(SRC, f"{n}.png")
        _PH[n] = cv2.imread(p)[..., ::-1].astype(np.float32) / 255
    return _PH[n]
# on the photo scaled to 900 px high: the cut (below the chin), the knees, the body from side to side
FIT = {"0716": (108, 765, 30, 380), "3125": (25, 600, 60, 300), "0728": (172, 800, 80, 330), "3130": (70, 615, 70, 330),
       "0740": (100, 765, 30, 380), "3134": (45, 600, 70, 310), "0742": (105, 775, 60, 370), "3136": (30, 600, 0, 350),
       "0716w": (108, 765, 0, 506), "0728w": (172, 800, 0, 506), "0742w": (105, 775, 0, 506)}   # nothing of the body cut off
_FR = {}
def fit(n, w=W, h=H, bg=NAVY):
    k_ = (n, w, h)
    if k_ not in _FR:
        im = photo(n); nk, kn, x0, x1 = FIT[n]; k = im.shape[0] / 900; iw = im.shape[1] / k
        g = min(h / (kn - nk), (w - 24) / (x1 - x0))
        xl = w / 2 - g * (x0 + x1) / 2
        if iw * g >= w: xl = min(0, max(w - iw * g, xl))
        xl = max(xl, 12 - g * x0); xl = min(xl, w - 12 - g * x1)
        xr = xl + iw * g; y0 = -g * nk; yb = y0 + g * 900
        fr = cv2.warpAffine(im, np.float32([[g / k, 0, xl], [0, g / k, y0]]), (w, h), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_CONSTANT)
        xs, ys = np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32)
        mx = np.clip((xs - xl) / 40, 0, 1) * np.clip((xr - xs) / 40, 0, 1) if (xl > 0 or xr < w) else np.ones(w, np.float32)
        my = np.clip((yb - ys) / 220, 0, 1) if yb < h else np.ones(h, np.float32)
        m = (my[:, None] * mx[None, :])[..., None]; _FR[k_] = (fr * m + bg * (1 - m)).astype(np.float32)
    return _FR[k_]
# whole photos with their own background, zoomed out as far as the face allows: the neck at the top edge, the photo's foot at
# the bottom, the body in the middle and upright (its midline turned vertical). Body midline on the 900-px-high photo:
# x at the waist and its slope dx/dy (measured on a person mask).
MID = {"0716": (249.2, 0.031), "3125": (245.5, 0.005), "0728": (232.0, 0.027), "0742": (247.5, 0.058),
       "3130": (244.5, 0.096), "3134": (253.5, 0.007), "0740": (259.5, 0.013), "3136": (175.0, 0.0)}
_WF = {}
# horizontal centre of the whole figure, arms included (person mask on the 900-px-high photo); 0716's arms reach both photo edges
CEN = {"0716": 253.0, "3125": 246.0, "0728": 264.5, "0742": 297.0}
def whole(n, w=W, h=H, match=None, post=None):
    """n's photo filling the whole frame — its own background, nothing blurred or added: the neck at the top edge, the photo's
    foot at the bottom, the figure in the middle and upright; with match, at the scale that gives the same neck-to-knee
    length as that photo (the slider)"""
    k_ = (n, w, h, match, post)
    if k_ not in _WF:
        im = photo(n); k = im.shape[0] / 900; nk, kn = FIT[n][:2]; _, a = MID[n]; cx = CEN.get(n, MID[n][0])
        g = h / (900 - nk) * 1.03                                       # a touch over the height, so the upright turn leaves no empty corner
        if match: mk, mn = FIT[match][:2]; g = h / (900 - mk) * 1.03 * (mn - mk) / (kn - nk)
        th = np.arctan(a); c, s_ = np.cos(th), np.sin(th); sc = g / k
        A = np.float32([[c, -s_], [s_, c]]) * sc; p0 = np.float32([cx * k, nk * k])
        M = np.hstack([A, (np.float32([w / 2, 0]) - A @ p0)[:, None]]).astype(np.float32)
        if post:                                                        # then lay its shoulders on a set line: (shoulder centre x, shoulder y, scale, target y), in frame px
            cx_, sy_, kk, ty = post; s0 = w / W
            P = np.float32([[kk, 0, w / 2 - kk * cx_ * s0], [0, kk, (ty - kk * sy_) * s0]])
            M = np.hstack([P[:, :2] @ M[:, :2], (P[:, :2] @ M[:, 2] + P[:, 2])[:, None]]).astype(np.float32)
        _WF[k_] = cv2.warpAffine(im, M, (w, h), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    return _WF[k_]
def pairs(before, after, t, t0, chips=True):
    """after on top, before below (as in her collages): each row neck to knees; the rows slide in from the sides"""
    fr = np.zeros((H, W, 3), np.float32) + NAVY
    for j, (n, lab) in enumerate(((after, "ПОСЛЕ"), (before, "ДО"))):
        p = eo((t - t0 - j * 0.08) / 0.3); im = fit(n, W, H // 2); dx = int((1 - p) * (W if j == 0 else -W) * 0.35)
        z = lerp(1.0, 1.03, cl((t - t0) / 1.4)); im = cv2.warpAffine(im, np.float32([[z, 0, W / 2 - W / 2 * z + dx], [0, z, H / 4 - H / 4 * z]]), (W, H // 2), borderMode=cv2.BORDER_REPLICATE)
        fr[j * H // 2:(j + 1) * H // 2] = im
        if chips: chip(fr, lab, LX, 262 if j == 0 else H // 2 + 28, p)
    fr[H // 2 - 2:H // 2 + 2] = PINK; return fr

# ---------------- the clips (1080x1920, 30 fps, already cropped: no face, no bare chest in frame)
V = {k: Src(os.path.join(WORK, f"{k}.mp4")) for k in ("A900", "A900s", "B901", "C1707")}
V0 = {"A900": 12.0, "A900s": 0.0, "B901": 8.5, "C1707": 4.0}                        # where each cut-down clip starts in its source
def clip(k, src_t, z=1.0, cy=960): return zoomc(V[k].at(max(0, src_t - V0[k])).astype(np.float32) / 255, z, 540, cy)

# ---------------- the voice: whole phrases, placed on the timeline
#  block, source, source parts, timeline start
T_A = 3.0                                                              # the surgeon opens, then the slider
GAP = 0.3
SP = [(1.56, 3.60, 0), (4.07, 5.66, 0), (5.78, 8.85), (8.95, 9.82, 0), (10.12, 10.66, 0), (11.38, 15.50, 0), (15.85, 18.66, 0), (18.86, 22.45)]   # the surgeon's story (see WORDS_S)
T_B = T_A + 6.0; T_C = round(0.15 + sum(p[1] - p[0] for p in SP) + sum(p[2] if len(p) > 2 else GAP for p in SP[:-1]) + 0.4, 2)   # her story runs on over the slider and the request photos
T_E, T_G = T_C + 7.5, T_C + 13.6
GAP = 0.3
# a part (a, o[, gap]) — gap 0 joins the next part straight on: that is how the drawn-out «эээ» sounds are cut out
VO = [("S", "K2", SP, 0.15),
      ("D", "IMG_0900", [(12.98, 17.76), (17.84, 19.76)], T_C + 0.2),    # «Ну тут ещё всё отекло, конечно. Вот эти уже уши, видите, хорошо, даже несмотря на то, что отёкшие. Но бока ещё как бы нет.»
      ("E", "IMG_0901", [(9.16, 14.76)], T_C + 7.75),                    # «вмятины вот эти, они же не просто вмятины, там и жир не разрастается, они прям плотные очень»
      ("G", "IMG_0900", [(21.70, 27.12)], T_C + 13.8)]                    # «Руки будут ещё меньше, вот тут это всё будет ещё меньше, но попа очень красивая! Вы видели свою попу?»
WORDS_S = [("Пациентка", 1.60, 2.38), ("обратилась", 2.38, 3.06), ("к", 3.06, 3.18), ("нам", 3.18, 3.45), ("от", 3.45, 3.58), ("другого", 4.10, 4.50), ("доктора,", 4.50, 5.40),
           ("и", 5.54, 5.66), ("нужно", 5.78, 6.14), ("отметить,", 6.14, 6.64), ("что", 6.76, 6.82), ("пациентка", 6.82, 7.38), ("перфекционистка.", 7.38, 8.80),
           ("Понятно,", 9.00, 9.72), ("что", 10.12, 10.32), ("у", 10.32, 10.34), ("неё", 10.34, 10.64), ("более-менее", 11.40, 12.24), ("неплохо", 12.24, 12.74),
           ("сделана", 12.74, 13.12), ("грудь,", 13.12, 13.98), ("но", 13.96, 14.44), ("у", 14.44, 14.56), ("неё", 14.56, 14.94), ("были", 14.94, 15.45),
           ("определённые", 15.96, 16.98), ("пожелания,", 16.98, 17.80), ("и", 17.80, 18.22), ("она", 18.22, 18.62), ("была", 19.02, 19.28), ("недовольна", 19.28, 19.84),
           ("тем,", 19.84, 20.04), ("что", 20.14, 20.48), ("у", 20.48, 20.50), ("неё", 20.50, 20.76), ("складки", 20.76, 21.26), ("на", 21.26, 21.46), ("разном", 21.46, 21.80), ("уровне.", 21.80, 22.42)]
# the recogniser misheard «попа» — the words as spoken, with its timings (source seconds)
WORDS_G = [("Руки", 21.76, 22.32), ("будут", 22.32, 22.62), ("ещё", 22.62, 23.04), ("меньше,", 23.04, 23.44), ("вот", 23.44, 23.68), ("тут", 23.68, 23.96),
           ("это", 23.96, 24.10), ("всё", 24.10, 24.22), ("будет", 24.22, 24.44), ("ещё", 24.44, 24.78), ("меньше,", 24.78, 24.98), ("но", 25.02, 25.20),
           ("попа", 25.20, 25.34), ("очень", 25.34, 25.64), ("красивая!", 25.64, 26.08), ("Вы", 26.08, 26.16), ("видели", 26.16, 26.44), ("свою", 26.44, 26.70), ("попу?", 26.70, 27.10)]
def parts3(ps): return [(p[0], p[1], p[2] if len(p) > 2 else GAP) for p in ps]
def vdur(b): x = next(x for x in VO if x[0] == b); ps = parts3(x[2]); return sum(o - a for a, o, _ in ps) + sum(g for _, _, g in ps[:-1])
def vstart(b): return next(x for x in VO if x[0] == b)[3]
def vend(b): return vstart(b) + vdur(b)
def src_at(b, t):
    _, _, parts, t0 = next(x for x in VO if x[0] == b); u = t - t0
    for a, o, g in parts3(parts):
        if u < o - a + g: return a + min(u, o - a)
        u -= o - a + g
    return parts[-1][1]
T_K = vend("G") + 0.35                                                 # her collages, in silence: front held, then 3/4, back, side
COLL = [("c_2E6E0D6C-F", 3.6), ("c_148D0955-B", 3.0), ("c_789B7EE9-4", 3.0), ("c_EAB517CB-1", 3.2)]   # held long enough to read what was done
KT = [T_K + sum(d for _, d in COLL[:k]) for k in range(len(COLL))]; DUR = T_K + sum(d for _, d in COLL)

# ---------------- captions: the spoken words, two-three at a time, the word being said in pink (small thin Montserrat on a navy pill)
FIX = {"все": "всё", "еще": "ещё", "отекшие.": "отёкшие.", "отекло,": "отекло,"}
def load_words():
    out = []
    for b, s_, parts, t0 in VO:
        if b == "G": ws = WORDS_G
        elif b == "S": ws = WORDS_S
        else:
            ws = []
            for ln in open(os.path.join(SRC, f"tr_{s_}.txt"), encoding="utf-8"):
                if "@" not in ln: continue
                for tok in ln.split():
                    if "@" not in tok: continue
                    w_, tt = tok.rsplit("@", 1); a, o = map(float, tt.split("-")); ws.append((FIX.get(w_, w_), a, o))
        u0 = t0
        for a, o, g in parts3(parts):
            for w_, wa, wo in ws:
                if wa >= a - 0.05 and wo <= o + 0.1: out.append((b, s_, w_, u0 + max(0, wa - a), u0 + min(wo, o) - a))
            u0 += o - a + g
    return out
WORDS = load_words()
def chunks():
    out, cur = [], []
    for x in WORDS:
        if cur and cur[-1][0] != x[0]: out.append(cur); cur = []
        cur.append(x); txt = " ".join(w[2] for w in cur)
        if len(cur) >= 3 or len(txt) > 18 or x[2][-1] in ",.?!": out.append(cur); cur = []
    if cur: out.append(cur)
    return out
CHUNKS = chunks(); CAP_Y = 1180
def captions(fr, t):
    for i, ch in enumerate(CHUNKS):
        a = ch[0][3] - 0.06; o = min(ch[-1][4] + 0.25, CHUNKS[i + 1][0][3] - 0.06 if i + 1 < len(CHUNKS) and CHUNKS[i + 1][0][0] == ch[0][0] else ch[-1][4] + 0.25)
        if not (a <= t < o): continue
        f = mont(27, 300); cy = CAP_Y
        imgs = [alpha_img(w[2].upper().strip(",.?!"), f) for w in ch]; sp = 9; tw = sum(m.shape[1] for m in imgs) + sp * (len(imgs) - 1)
        p = eback((t - a) / 0.22); sc = 0.8 + 0.2 * p
        hw, hh = (tw / 2 + 19) * sc, 24 * sc
        blend(fr, rrect(W / 2 - hw, cy - hh, W / 2 + hw, cy + hh, 12 * sc), 0, 0, NAVY, 0.85 * min(1, p * 2))
        x = W / 2 - tw * sc / 2
        for m, w in zip(imgs, ch):
            on = w[3] - 0.03 <= t < w[4] + 0.05
            g_ = scaled(m, sc * (1.05 if on else 1.0)); blend(fr, g_, x + (m.shape[1] * sc - g_.shape[1]) / 2, cy - g_.shape[0] / 2, PINK if on else WHITE, min(1, p * 2))
            x += (m.shape[1] + sp) * sc

# ---------------- medical overlays: zones drawn on the photos, the fold lines, a photo card with its zones, the surgeon's name plate
def wt(b, w0):
    """when the word starting with w0 is said in block b (timeline seconds)"""
    return next(x[3] for x in WORDS if x[0] == b and x[2].lower().startswith(w0))
def tag(fr, txt, cx, y, p, size=26, anchor="c"):
    """a small navy pill with a pink edge, centred on cx (or starting at cx: "l", or ending at it: "r")"""
    if p <= 0: return
    w = alpha_img(txt, mont(size, 600)).shape[1] + 86; k = {"c": 0.5, "l": 0.0, "r": 1.0}[anchor]; pillx(fr, txt, cx - w * eback(p) * k, y, p, size=size)
def zone(fr, cx, cy, rx, ry, t, t0, sc=1.0, ox=0, oy=0):
    """a pink ring drawn round a zone, then a soft pulse going out from it"""
    if t < t0: return
    u = t - t0; X, Y, rx, ry = ox + cx * sc, oy + cy * sc, rx * sc, ry * sc
    pts = lambda k: [(X + k * rx * np.cos(a), Y + k * ry * np.sin(a)) for a in np.linspace(-np.pi / 2, 1.5 * np.pi, 90)]
    path_draw(fr, pts(1.0), eio(u / 0.55), PINK, max(3, int(6 * sc + 2)))
    ph = (u % 1.3) / 1.3
    if u > 0.55: path_draw(fr, pts(1 + 0.18 * ph), 1, PINK, 3, op=0.6 * (1 - ph))
def card(fr, n, t, t0, x0, y0, w=360, h=640, zones=(), t1=None):
    """a photo card that pops in at (x0, y0); zones: (cx, cy, rx, ry, t_on) in full-frame photo px"""
    if t < t0 or (t1 and t >= t1 + 0.3): return
    p = eback((t - t0) / 0.4) * (1 - eio((t - t1) / 0.3) if t1 and t > t1 else 1); 
    if p <= 0.01: return
    im = whole(n, w, h); s_ = max(0.05, p); cw, ch_ = int(w * s_), int(h * s_)
    sm = cv2.resize(im, (cw, ch_), interpolation=cv2.INTER_AREA); X0, Y0 = int(x0 + (w - cw) / 2), int(y0 + (h - ch_) / 2)
    m = rrect(X0, Y0, X0 + cw, Y0 + ch_, 22 * s_)[Y0:Y0 + ch_, X0:X0 + cw, None]; op = min(1, p)
    fr[Y0:Y0 + ch_, X0:X0 + cw] = fr[Y0:Y0 + ch_, X0:X0 + cw] * (1 - m * op) + sm * m * op
    rrect_line(fr, X0, Y0, X0 + cw, Y0 + ch_, 22 * s_, PINK, 3, op)
    if p > 0.95:
        for cx, cy, rx, ry, tz in zones: zone(fr, cx, cy, rx, ry, t, tz, w / W, x0, y0)
FOLD_L = [(237, 483), (260, 507), (300, 523), (353, 527), (400, 517), (440, 497), (463, 470)]   # 0716, under each breast (frame px)
FOLD_R = [(560, 437), (587, 477), (627, 510), (673, 523), (727, 523), (773, 507), (800, 470)]
def nameplate(fr, t, t0=0.35, t1=2.75):
    """the surgeon's icon and name, top left"""
    if not (t0 <= t < t1 + 0.35): return
    p = eback((t - t0) / 0.45) * (1 - eio((t - t1) / 0.35) if t > t1 else 1); q = eio((t - t0 - 0.2) / 0.5) * (1 - eio((t - t1) / 0.35) if t > t1 else 1)
    x, y, r = 80 + 46, 262 + 46, 46 * p
    if r > 1:
        dot(fr, x, y, r, NAVY, 0.92); ring(fr, x, y, r, min(1, p), 4)
        a_, b_ = 0.42 * r, 0.13 * r                                         # a medical cross
        fill_poly(fr, [(x - b_, y - a_), (x + b_, y - a_), (x + b_, y + a_), (x - b_, y + a_)], PINK)
        fill_poly(fr, [(x - a_, y - b_), (x + a_, y - b_), (x + a_, y + b_), (x - a_, y + b_)], PINK)
    t1_ = alpha_img("ПЛАСТИЧЕСКИЙ ХИРУРГ", mont(24, 600)); t2_ = alpha_img("Тваури Анна Романовна", mont(38, 500))
    tw = max(t1_.shape[1], t2_.shape[1]) + 40
    if q > 0:
        blend(fr, rrect(x + 58, y - 46, x + 58 + tw * q, y + 46, 20), 0, 0, NAVY, 0.85 * q)
        if q > 0.6:
            o = cl((q - 0.6) / 0.4); blend(fr, t1_, x + 78 - 12 * (1 - o), y - 36, PINK, o); blend(fr, t2_, x + 78 - 12 * (1 - o), y - 4, WHITE, o)

# ---------------- scenes (no labels on the photos)
def punch(t, t0, a=0.07, d=0.35): return 1 + bump(t, t0, a, d)
HL_B = 1468
def lowtxt(lines, size=84, bottom=HL_B): return low(Drop(lines, size, LX, 0, maxw=920), bottom)
def smalltxt(lines, y=HL_B + 34): return Track(lines, 28, LX + 4, y)
HA = lowtxt(["ГРУДЬ УЖЕ ОПЕРИРОВАЛИ.", "*НО НА ЭТОМ ЕЁ ИСТОРИЯ*", "*С ПЛАСТИКОЙ НЕ ЗАКОНЧИЛАСЬ*"], 70)
TA = smalltxt(["Моя пациентка ранее оперировалась у другого хирурга."])
SH_B, SH_A = (502, 170, 1.02, 90), (537, 78, 1.16, 90)   # the slider pair laid shoulder to shoulder (measured on the upright photos)
SL = [(0.0, 1.0), (0.45, 1.0), (1.9, 0.2), (3.0, 0.7), (4.4, 0.0), (6.0, 0.0)]  # the slider: (time, where the line is, 1 = right edge)
def slider_x(t):
    t = t - T_A
    for (t0, a), (t1, b) in zip(SL, SL[1:]):
        if t < t1: return W * lerp(a, b, eio((t - t0) / (t1 - t0)) if t > t0 else 0)
    return 0.0
def s_a(t):
    """a before → after slider, front, neck to knees: before on the left of the line, after on the right"""
    b, a = whole("0716", post=SH_B), whole("3125", post=SH_A); x = slider_x(t); xi = int(round(x))
    fr = np.concatenate([b[:, :xi], a[:, xi:]], 1) if 0 < xi < W else (b.copy() if xi >= W else a.copy())
    if 0 < xi < W:
        fr[:, max(0, xi - 3):xi + 3] = WHITE
        cy = 760; ring(fr, x, cy, 46, 1.0, 5); dot(fr, x, cy, 40, NAVY, 0.85)
        path_draw(fr, [(x - 10, cy - 14), (x - 24, cy), (x - 10, cy + 14)], 1, WHITE, 5); path_draw(fr, [(x + 10, cy - 14), (x + 24, cy), (x + 10, cy + 14)], 1, WHITE, 5)
    fr = dark(flash(fr, t - T_A)); o = cl((t - T_A - 0.25) / 0.3)
    chip(fr, "ДО", 80, 250, o); chip(fr, "ПОСЛЕ", 1004 - alpha_img("ПОСЛЕ", mont(30, 600)).shape[1] - 34, 250, o)   # top corners
    HA.draw(fr, t, 0.15); TA.draw(fr, t, 1.6); return fr
def s_s(t):
    """the surgeon opens the story (her own voice)"""
    fr = clip("A900s", 0.3 + t, lerp(1.0, 1.06, cl(t / T_A)))
    fr = dark(fr); nameplate(fr, t); HA.draw(fr, t, 0.15); TA.draw(fr, t, 1.6); return fr
HB = lowtxt(["ЧТО МЫ РЕШИЛИ", "*СКОРРЕКТИРОВАТЬ?*"], 88)
TB = smalltxt(["Грудь после предыдущей операции, контуры талии,", "объём рук, область галифе и форму ягодиц."])
REQ = [(0.0, "C1707"), (1.3, "0728"), (3.3, "0740"), (5.6, "0716")]
# what was to be corrected, ringed on her photos: (cx, cy, rx, ry, seconds after the photo comes in), then a tag
ZONES = {"0728": ([(440, 900, 320, 170, 0.25), (190, 620, 85, 240, 0.7), (850, 820, 60, 200, 0.7)], [("ЖИВОТ И ТАЛИЯ", 0.4, 262), ("РУКИ", 0.85, 342)]),
         "0740": ([(230, 1210, 80, 120, 0.25), (810, 1210, 80, 120, 0.25), (510, 1120, 300, 190, 0.8)], [("ГАЛИФЕ", 0.4, 262), ("ЯГОДИЦЫ", 0.95, 342)])}
def s_b(t):
    u = t - T_B; k = max(i for i, (u0, _) in enumerate(REQ) if u >= u0); u0, n = REQ[k]; v = u - u0
    fr = clip("C1707", 5.0 + v) if n == "C1707" else whole(n).copy()            # the whole photo, neck to knees, nothing cut off
    if n == "0716":                                                     # the breast: the folds traced, then a slow push in
        tf = wt("S", "складки")
        path_draw(fr, FOLD_L, eio((t - tf + 0.1) / 0.6), PINK, 6); path_draw(fr, FOLD_R, eio((t - tf - 0.15) / 0.6), PINK, 6)
        fr = zoomc(fr, lerp(1.0, 1.32, eio((t - T_B - u0 - 0.3) / 2.2)), 540, 500)
    if k: fr = flash(fr, v)
    fr = dark(fr)
    if n in ZONES:
        zs, tags = ZONES[n]
        for cx, cy, rx, ry, dt in zs: zone(fr, cx, cy, rx, ry, t, T_B + u0 + dt)
        for k_, (txt, dt, y) in enumerate(tags): tag(fr, txt, W / 2, y, eback((t - T_B - u0 - dt) / 0.35) if t > T_B + u0 + dt else 0)
    if n == "0716": tag(fr, "СКЛАДКИ ПОД ГРУДЬЮ", W / 2, 610, (t - wt("S", "складки") - 0.4) / 0.35)
    HB.draw(fr, t, T_B + 0.1); TB.draw(fr, t, T_B + 0.7); return fr
HC = lowtxt(["РАБОТАЛИ И С ГРУДЬЮ,", "*И С ФИГУРОЙ*"], 84, HL_B - 70)
TC = smalltxt(["Выполнили коррекцию груди, липосакцию спины, боков,", "рук и области галифе, а полученную жировую ткань", "использовали для липофилинга ягодиц."], HL_B - 70 + 34)
def s_c(t):
    u = t - T_C; s_ = src_at("D", max(t, vstart("D"))) if t >= vstart("D") else 12.98 - (vstart("D") - t)
    fr = clip("A900", s_, punch(t, T_C) * lerp(1.0, 1.05, cl(u / 7.5)))
    fr = dark(fr)
    tu, tb = wt("D", "уши"), wt("D", "бока")                            # «уши» = the riding-breeches zone; «бока» = the flanks
    card(fr, "3134", t, tu - 0.5, 640, 250, zones=[(240, 1090, 75, 120, tu), (845, 1090, 75, 120, tu), (270, 640, 70, 110, tb), (800, 640, 70, 110, tb)], t1=T_E - 0.35)
    tag(fr, "«УШИ» — ЭТО ГАЛИФЕ", 1004, 910, (t - tu - 0.2) / 0.35 if t < tb - 0.1 else 0, anchor="r")
    tag(fr, "БОКА — ЕЩЁ ОТЁК", 1004, 910, (t - tb - 0.2) / 0.35 if t < T_E - 0.4 else 0, anchor="r")
    HC.draw(fr, t, T_C + 0.1); TC.draw(fr, t, T_C + 0.8); return fr
HE = lowtxt(["А С ЯГОДИЦАМИ БЫЛ", "*ОТДЕЛЬНЫЙ НЮАНС...*"], 84)
def s_e(t):
    u = t - T_E; s_ = src_at("E", max(t, vstart("E"))) if t >= vstart("E") else 9.16 - (vstart("E") - t)
    fr = clip("B901", s_, lerp(1.0, 1.08, cl(u / 6.1)) * punch(t, T_E), 1000)
    fr = dark(fr); tv = wt("E", "вмятины")
    card(fr, "0740", t, tv - 0.4, 80, 250, zones=[(330, 1080, 120, 150, tv), (700, 1080, 120, 150, tv + 0.2)], t1=T_G - 0.35)
    tag(fr, "ПЛОТНЫЕ ВМЯТИНЫ", 80, 910, (t - tv - 0.4) / 0.35 if t < T_G - 0.4 else 0, anchor="l")
    HE.draw(fr, t, T_E + 0.1); return fr
HG = lowtxt(["ПОСМОТРИТЕ, КАК ИЗМЕНИЛСЯ", "*ОБЩИЙ СИЛУЭТ*"], 84)
def s_g(t):
    u = t - T_G; s_ = src_at("G", max(t, vstart("G"))) if t >= vstart("G") else 21.70 - (vstart("G") - t)
    fr = clip("A900", s_, punch(t, T_G) * lerp(1.0, 1.05, cl(u / 5.6)))
    fr = dark(fr); tr_, tp = wt("G", "руки"), wt("G", "попа")
    card(fr, "3125", t, tr_ - 0.4, 640, 250, zones=[(215, 700, 65, 230, tr_), (865, 700, 65, 230, tr_ + 0.15)], t1=tp - 0.3)
    card(fr, "3134", t, tp, 640, 250, zones=[(540, 960, 240, 170, tp + 0.4)], t1=T_K - 0.35)
    tag(fr, "РУКИ — ЕЩЁ МЕНЬШЕ", 1004, 910, (t - tr_ - 0.2) / 0.35 if t < tp - 0.3 else 0, anchor="r")
    tag(fr, "ЛИПОФИЛИНГ ЯГОДИЦ", 1004, 910, (t - tp - 0.5) / 0.35 if t < T_K - 0.4 else 0, anchor="r")
    HG.draw(fr, t, T_G + 0.1); return fr
def coll(k):
    po = photo(COLL[k][0]); return cv2.resize(po, (W, H), interpolation=cv2.INTER_AREA) if po.shape[:2] != (H, W) else po
# what was done, called out on the after photo (top half): (two lines, the point on the body, side "l"/"r", label top y)
DONE = [[(["Коррекция", "груди"], (600, 225), "r", 250), (["Липосакция", "рук"], (318, 490), "l", 430), (["Липосакция", "галифе"], (715, 760), "r", 700)],
        [(["Коррекция", "груди"], (705, 215), "r", 250), (["Липосакция", "рук"], (360, 490), "l", 430), (["Липосакция", "боков"], (690, 560), "r", 520)],
        [(["Липосакция", "спины"], (450, 320), "l", 260), (["Липосакция", "боков"], (752, 470), "r", 420), (["Липофилинг", "ягодиц"], (600, 610), "r", 600), (["Липосакция", "галифе"], (445, 765), "l", 740)],
        [(["Коррекция", "груди"], (722, 205), "r", 250), (["Липосакция", "живота"], (705, 560), "r", 500), (["Липофилинг", "ягодиц"], (432, 680), "l", 630)]]
def callout(fr, lines, pt, side, y, p):
    """a navy label with a pink edge in the black margin, a thin pink line to the zone, a dot on it"""
    if p <= 0: return
    f = mont(25, 500); ims = [alpha_img(l.upper(), f) for l in lines]; tw = max(m.shape[1] for m in ims); w, h = tw + 36, 24 + 36 * len(ims)
    x0 = 76 if side == "l" else 1004 - w; op = min(1, p * 1.6)
    blend(fr, rrect(x0, y, x0 + w, y + h, 14), 0, 0, NAVY, 0.9 * op); rrect_line(fr, x0, y, x0 + w, y + h, 14, PINK, 2, op)
    for j, m in enumerate(ims): blend(fr, m, x0 + 18, y + 12 + 36 * j, PINK if j == 0 else WHITE, op)
    sx, sy = (x0 + w, y + h / 2) if side == "l" else (x0, y + h / 2)
    q = eio((p - 0.3) / 0.7)
    if q > 0:
        path_draw(fr, [(sx, sy), pt], q, PINK, 3); 
        if q > 0.95: dot(fr, pt[0], pt[1], 9, PINK); ring(fr, pt[0], pt[1], 16, 0.7, 2)
def s_k(t):
    """her collages, after on top, before below — held still, no sound; what was done called out on the after photo"""
    k = max(i for i, t0 in enumerate(KT) if t >= t0); fr = coll(k).copy(); v = t - KT[k]
    if k > 0 and v < 0.25: p = eio(v / 0.25); fr = coll(k - 1) * (1 - p) + fr * p
    fr = np.asarray(fr, np.float32).copy()
    if v >= 0.25 or k == 0:
        for j, (lines, pt, side, y) in enumerate(DONE[k]): callout(fr, lines, pt, side, y, (v - 0.35 - 0.35 * j) / 0.45)
    return fr

SCENES = [(0, s_s), (T_A, s_a), (T_B, s_b), (T_C, s_c), (T_E, s_e), (T_G, s_g), (T_K, s_k)]
TRANS = {T_B: ("zoom", 0.35), T_C: ("diag", 0.4), T_E: ("zoom", 0.35), T_G: ("diag", 0.4), T_K: ("iris", 0.5)}
def base(t):
    k = max(i for i, (s0, _) in enumerate(SCENES) if t >= s0); s0, fn = SCENES[k]; kind, d = TRANS.get(s0, ("none", 0))
    if kind != "none" and t < s0 + d:
        p = (t - s0) / d; old = np.asarray(SCENES[k - 1][1](t), np.float32); new = np.asarray(fn(t), np.float32)
        if kind == "iris": return iris(old, new, p, 540, 960)
        return zoom_through(old, new, p) if kind == "zoom" else diag_wipe(old, new, p)
    return fn(t)
LOGO_W = logo_alpha(180)
def render(t):
    fr = np.asarray(base(t), np.float32).copy(); captions(fr, t)
    if t < T_K: blend(fr, LOGO_W, W // 2 - LOGO_W.shape[1] // 2, 1566, WHITE, 0.8)
    return fr

# ---------------- sound: the voices and the client's sound pack, no music; the collages in silence
SOUNDS = {"whoosh": (0.0, 0.36), "snap": (0.58, 0.72), "clock": (1.30, 3.05), "ticks": (1.95, 3.05),
          "card": (3.15, 3.58), "roll": (3.98, 4.56), "ratchet": (5.15, 6.47)}
def load_wav(p):
    w = wave.open(p); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64).reshape(-1, w.getnchannels()).mean(1) / 32768
    if w.getframerate() != SR: x = np.interp(np.arange(int(len(x) * SR / w.getframerate())) * w.getframerate() / SR, np.arange(len(x)), x)
    return x / (np.abs(x).max() + 1e-9)
def SFX_HOOK(put, U):
    kd = os.path.join(SRC, "keyboard.wav")                                # the client's keyboard if present, else the keypress set
    KEYS = [load_wav(kd)] if os.path.exists(kd) else [load_wav(os.path.join(SRC, "keys", f"k{i:03d}.wav")) for i in range(1, 9)]
    n_ch = HA.n
    if len(KEYS) == 1: kl = int((n_ch * HA.stag + 0.35) * SR); kb = KEYS[0][:kl].copy(); f_ = int(0.2 * SR); kb[-f_:] *= np.linspace(1, 0, f_); put(kb, 0.15, 0.6)
    else:
        for j in range(n_ch): put(KEYS[j % len(KEYS)], 0.15 + j * HA.stag, 0.45)     # typing under the title, letter by letter
    put(U["ratchet"], T_A + 0.45, 0.18)                                         # the slider
    for t0 in (T_A, T_B, T_C, T_E, T_G): put(U["whoosh"], t0 - 0.12, 0.38)
    for u0, _ in REQ[1:]: put(U["card"], T_B + u0 - 0.04, 0.35)
MUSIC = None; M0 = 0.5; G_VO, G_GAP = 0.03, 0.08                         # no music (the client's call)
def track(n):
    if not MUSIC or not os.path.exists(MUSIC): return np.zeros((n, 2))
    w = wave.open(MUSIC); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64).reshape(-1, w.getnchannels()) / 32768
    if x.shape[1] == 1: x = np.repeat(x, 2, 1)
    if w.getframerate() != SR: x = np.stack([np.interp(np.arange(int(len(x) * SR / w.getframerate())) * w.getframerate() / SR, np.arange(len(x)), x[:, c]) for c in range(2)], 1)
    seg = x[int(M0 * SR):int(M0 * SR) + n]; seg = seg / np.sqrt(np.mean(seg.mean(1) ** 2)); return np.pad(seg, ((0, n - len(seg)), (0, 0)))
def build_audio(path):
    n = int(DUR * SR); vo = np.zeros(n); act = np.zeros(n); X = {}
    for b, s_, parts, t0 in VO:
        if s_ not in X:
            w = wave.open(os.path.join(WORK, f"{s_}.wav")); x_ = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64).reshape(-1, w.getnchannels()).mean(1) / 32768
            X[s_] = hp(x_, 90)
        segs = []
        ps = parts3(parts)
        for k, (a, o, g) in enumerate(ps):
            sg = X[s_][int(a * SR):int(o * SR)].copy(); fi = int((0.012 if k and ps[k - 1][2] == 0 else 0.015) * SR); fo = int((0.012 if g == 0 else 0.09) * SR)
            sg[:fi] *= np.sin(np.linspace(0, np.pi / 2, fi)) ** 2; sg[-fo:] *= np.cos(np.linspace(0, np.pi / 2, fo)) ** 2; segs += [sg, np.zeros(int(g * SR))]
        sg = np.concatenate(segs[:-1]); rr = np.sqrt(np.mean(sg[:len(sg) // 960 * 960].reshape(-1, 960) ** 2, 1)); g = 1 / (np.sqrt(np.mean(np.sort(rr)[-max(1, len(rr) * 2 // 5):] ** 2)) + 1e-6)
        i = int(t0 * SR); vo[i:i + len(sg)] += (sg * g)[:n - i]; act[max(0, i - int(0.25 * SR)):i + len(sg) + int(0.1 * SR)] = 1
    vo = np.tanh(vo * 0.16 * 1.6) / 1.6; dd = np.convolve(act, np.ones(int(0.25 * SR)) / int(0.25 * SR), "same")
    sfx = np.zeros(n + 2 * SR)
    def put(x_, t, g_): i = int(max(0, t) * SR); s_ = sfx[i:i + len(x_)]; s_ += x_[:len(s_)] * g_
    w_ = wave.open(os.path.join(SRC, "sounds.wav")); pk = np.frombuffer(w_.readframes(w_.getnframes()), np.int16).astype(np.float64).reshape(-1, w_.getnchannels()).mean(1) / 32768
    U = {}
    for k_, (a_, b_) in SOUNDS.items():
        x_ = pk[int(a_ * SR):int(b_ * SR)].copy(); f_ = int(0.01 * SR); x_[:f_] *= np.linspace(0, 1, f_); x_[-f_:] *= np.linspace(1, 0, f_); U[k_] = x_ / (np.abs(x_).max() + 1e-9)
    SFX_HOOK(put, U)
    sfx[:n] *= 1 - 0.45 * np.clip(dd, 0, 1)
    tt = np.arange(n) / SR; fade = np.clip((DUR - tt) / 2.0, 0, 1) ** 1.5 * np.clip(tt / 0.4, 0, 1)
    mus = track(n) * ((G_GAP - (G_GAP - G_VO) * np.clip(dd, 0, 1)) * fade)[:, None]
    mix = vo[:, None] + mus + (sfx[:n] * 0.3 * np.clip((DUR - tt) / 1.0, 0, 1))[:, None] * np.float64([[0.92, 1.0]])
    mix /= max(1, np.abs(mix).max() / 0.95); tmp = path + ".raw.wav"
    with wave.open(tmp, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", str(SR), path], check=True); os.remove(tmp)

# ---------------- cover: before and after, front, side by side; the title below
COVERS = [(["ПЕРВУЮ ОПЕРАЦИЮ НА ГРУДИ", "*ОНА СДЕЛАЛА У ДРУГОГО ХИРУРГА*"], "Повторная коррекция груди и липомоделирование фигуры")]
def make_cover(path, k=0):
    fr = np.zeros((H, W, 3), np.float32) + NAVY
    for j, (n, lab) in enumerate((("0716", "ДО"), ("3125", "ПОСЛЕ"))):
        fr[150:1110, j * 540:(j + 1) * 540] = whole(n, 540, 960, post=SH_B if n == "0716" else SH_A); chip(fr, lab, j * 540 + 20, 174)
    fr[150:1110, 538:542] = PINK
    g_ = np.clip((np.arange(H, dtype=np.float32) - 900) / 210, 0, 1)[:, None, None]; fr[:] = fr * (1 - g_) + NAVY * g_
    lines, sub = COVERS[k]; hd = Drop(lines, 92, 70, 1180, maxw=940); hd.draw(fr, 99, 0)
    ty = Track([sub], 32, 72, 0, 300); ty.y = 1180 + hd.h + 44 + ty.top; ty.draw(fr, 99, 0)
    blend(fr, logo_alpha(220), 540 - 110, max(1500, ty.y + 60), WHITE, 0.9)
    cv2.imwrite(path, cv2.cvtColor((np.clip(fr, 0, 1) * 255).astype(np.uint8), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 95])
def to8(fr): return (np.clip(fr, 0, 1) * 255 + 0.5).astype(np.uint8)
if __name__ == "__main__":
    print(f"duration {DUR:.2f}s; voice", [(b, round(vstart(b), 2), round(vend(b), 2)) for b, *_ in VO])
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
