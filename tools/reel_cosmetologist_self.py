"""Reels «10 000 пациентов. Что я делаю собственному лицу?» — личный выбор врача-косметолога.

usage: python3 reel_cosmetologist_self.py BUILD_DIR MAT_DIR OUT.mp4 [--cover]

BUILD_DIR: base.mov (take 2 cut to the six phrases, no pauses, 1.25x, 1080x1920/30),
           voice.wav (its audio), ai1080.mp4 (the AI clip scaled to 1080x1920),
           music.wav (tools/music_soft_piano.py)
MAT_DIR:   p1.png (Lumecca), p2.png (peptides), p3.png (vial + syringe), p4.png (home care),
           Nexa-ExtraLight.ttf, NyghtSerif-Regular.ttf
Brand palette: #2F0600 #825D4D #C5A29C #C5B0AD #F7DFDD.
Nyght Serif has no Ы/Э/Ё, those glyphs fall back to Forum (repo fonts/).
"""
import sys, os, math, wave, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

BUILD, MAT, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NEXA = os.path.join(MAT, "Nexa-ExtraLight.ttf")
NYGHT = os.path.join(MAT, "NyghtSerif-Regular.ttf")
FORUM = os.path.join(ROOT, "fonts", "Forum-Regular.ttf")

W, H, FPS = 1080, 1920, 30
DARK, BROWN, ROSE, MAUVE, BLUSH = (47, 6, 0), (130, 93, 77), (197, 162, 156), (197, 176, 173), (247, 223, 221)
SPEED = 1.25

# ---------------------------------------------------------------- timeline
# reel start of every voice piece (see build step in the commit message / README of the reel)
SEG = [0.0, 3.088, 8.24, 9.472, 14.288, 15.472, 16.72, 19.488, 25.424, 30.48, 31.024]
DUR = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                     "-of", "csv=p=0", os.path.join(BUILD, "base.mov")]).decode())
NF = int(DUR * FPS)
SEC = {"hook": (0.0, 3.088), "bio": (3.088, 8.24), "botox": (8.24, 14.288),
       "lum": (14.288, 19.488), "home": (19.488, 25.424), "final": (25.424, DUR)}
ITEMS = [("01", "bio", "БИОРЕВИТАЛИЗАЦИЯ", "Качество кожи"),
         ("02", "botox", "БОТУЛИНОТЕРАПИЯ", "Мимические морщины"),
         ("03", "lum", "ФОТОТЕРАПИЯ LUMECCA", "Пигментация и сосуды"),
         ("04", "home", "ДОМАШНИЙ УХОД", "Ежедневный уход")]

# shots: (t0, t1, kind, params)   kinds: doc, ai, stk
FACE = (480, 560)          # face centre in the 1080 base frame
FORE = (470, 430)          # forehead / glabella


def shots():
    L = []
    def add(sec, a, b, kind, **p):
        s0, s1 = SEC[sec]
        L.append((s0 + a, min(s0 + b, s1) if b is not None else s1, kind, p))
    add("hook", 0.0, 0.5, "ai", start=0.0, speed=1.3)
    add("hook", 0.5, 1.0, "ai", start=2.1, speed=1.0)
    add("hook", 1.0, None, "doc", z0=1.28, z1=1.04, c=FACE)
    add("bio", 0.0, 2.0, "doc", z0=1.0, z1=1.1, c=FACE)
    add("bio", 2.0, 3.0, "ai", start=1.0, speed=0.9)
    add("bio", 3.0, 4.2, "stk", img="p2")
    add("bio", 4.2, None, "doc", z0=1.14, z1=1.0, c=FACE)
    add("botox", 0.0, 2.0, "doc", z0=1.0, z1=1.12, c=FORE)
    add("botox", 2.0, 2.9, "doc", z0=1.75, z1=1.9, c=FORE, fore=True)
    add("botox", 2.9, 4.2, "stk", img="p3")
    add("botox", 4.2, 5.0, "ai", start=0.0, speed=0.8, mirror=True)
    add("botox", 5.0, None, "doc", z0=1.12, z1=1.0, c=FACE)
    add("lum", 0.0, 2.0, "doc", z0=1.0, z1=1.1, c=FACE)
    add("lum", 2.0, 3.4, "stk", img="p1", flash=True)
    add("lum", 3.4, 4.3, "ai", start=3.0, speed=0.9)
    add("lum", 4.3, None, "doc", z0=1.15, z1=1.0, c=FACE)
    add("home", 0.0, 2.0, "doc", z0=1.0, z1=1.1, c=FACE)
    add("home", 2.0, 3.6, "stk", img="p4")
    add("home", 3.6, 4.8, "ai", start=4.0, speed=0.85)
    add("home", 4.8, None, "doc", z0=1.12, z1=1.0, c=FACE)
    add("final", 0.0, 3.5, "doc", z0=1.22, z1=1.0, c=FACE, ez=True)
    add("final", 3.5, 5.5, "doc", z0=1.0, z1=1.06, c=FACE)
    add("final", 5.5, None, "doc", z0=1.06, z1=1.12, c=FACE)
    return L


SHOTS = shots()

# subtitles: (piece index, text) — timed inside the piece by vowel weight
SUBS = [(0, "Какие процедуры я делаю себе как врач-косметолог, и вот почему"),
        (1, "Себе я делаю курс биоревитализации с пептидным комплексом, для того чтобы кожа сияла и была холёной"),
        (2, "Ботокс в верхней трети"),
        (3, "по показаниям, для того чтобы предотвратить появление глубоких морщин"),
        (4, "Фототерапия"),
        (5, "на аппарате Lumecca"),
        (6, "чтобы убрать пигмент и сосуды для ровного тона")]


def vowels(s): return max(1, sum(ch in "аеёиоуыэюяaeiouy" for ch in s.lower()))


def build_subs():
    out = []
    for idx, text in SUBS:
        a = SEG[idx] + 0.04
        b = (SEG[idx + 1] if idx + 1 < len(SEG) else DUR) - 0.06
        words = text.split()
        chunks, cur = [], []
        for w in words:
            if cur and (len(" ".join(cur + [w])) > 18 or len(cur) == 3):
                chunks.append(" ".join(cur)); cur = []
            cur.append(w)
        if cur: chunks.append(" ".join(cur))
        tot = sum(vowels(c) for c in chunks); t = a
        for c in chunks:
            d = (b - a) * vowels(c) / tot
            out.append((t, t + d, c)); t += d
    return out


SUBT = build_subs()

# ---------------------------------------------------------------- drawing helpers
from fontTools.ttLib import TTFont
CMAP = {p: set(TTFont(p).getBestCmap()) for p in (NEXA, NYGHT, FORUM)}
_fc = {}


def F(p, s):
    k = (p, s)
    if k not in _fc: _fc[k] = ImageFont.truetype(p, s)
    return _fc[k]


def text_img(s, path, size, color, track=0):
    f = F(path, size); fb = F(FORUM, size)
    asc, desc = f.getmetrics(); h = asc + desc + size // 6
    ok = all(ord(c) in CMAP[path] or c == " " for c in s)
    if ok and track == 0:
        w = int(f.getlength(s)) + 8
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((4, 0), s, font=f, fill=color)
        return im
    parts, x = [], 0.0
    for c in s:
        fo = f if (ord(c) in CMAP[path] or c == " ") else fb
        parts.append((x, c, fo)); x += fo.getlength(c) + track
    im = Image.new("RGBA", (int(x - track) + 8, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for x0, c, fo in parts: d.text((x0 + 4, 0), c, font=fo, fill=color)
    return im


def fit_text(s, path, maxw, size, color, track=0):
    im = text_img(s, path, size, color, track)
    while im.width > maxw and size > 20:
        size -= 2; im = text_img(s, path, size, color, track)
    return im


def rounded(w, h, r, fill, alpha=255):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, w - 1, h - 1), r, fill=fill + (alpha,))
    return im


def shadowed(im, blur=18, off=(0, 10), a=0.28, col=DARK):
    pad = blur * 2
    out = Image.new("RGBA", (im.width + pad * 2, im.height + pad * 2), (0, 0, 0, 0))
    sh = Image.new("RGBA", out.size, col + (0,))
    al = Image.new("L", out.size, 0); al.paste(im.getchannel("A"), (pad + off[0], pad + off[1]))
    al = al.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: int(v * a))
    sh.putalpha(al); out = Image.alpha_composite(out, sh)
    out.alpha_composite(im, (pad, pad))
    return out


def pill(s, size=40, fg=DARK, bg=BLUSH, alpha=235, padx=34, pady=16, path=NEXA, track=1):
    t = text_img(s, path, size, fg, track)
    b = rounded(t.width + padx * 2, t.height + pady * 2 - size // 6, (t.height + pady * 2) // 2, bg, alpha)
    b.alpha_composite(t, (padx, pady - 2))
    return b


def paste(dst, img, cx, cy, scale=1.0, alpha=1.0, anchor="c"):
    if alpha <= 0.003 or scale <= 0.01: return
    if abs(scale - 1) > 0.002:
        img = img.resize((max(1, int(img.width * scale)), max(1, int(img.height * scale))), Image.BILINEAR)
    if alpha < 0.999:
        a = img.getchannel("A").point(lambda v: int(v * alpha)); img = img.copy(); img.putalpha(a)
    if anchor == "c": x, y = int(cx - img.width / 2), int(cy - img.height / 2)
    elif anchor == "l": x, y = int(cx), int(cy - img.height / 2)
    else: x, y = int(cx), int(cy)
    x0, y0 = max(0, x), max(0, y); x1, y1 = min(W, x + img.width), min(H, y + img.height)
    if x1 <= x0 or y1 <= y0: return
    dst.alpha_composite(img.crop((x0 - x, y0 - y, x1 - x, y1 - y)), (x0, y0))


def cl(p): return min(max(p, 0.0), 1.0)
def ease(p): p = cl(p); return 1 - (1 - p) ** 3
def inout(p): p = cl(p); return p * p * (3 - 2 * p)
def back(p, c=1.9): p = cl(p); return 1 + (c + 1) * (p - 1) ** 3 + c * (p - 1) ** 2
def win(t, a, b, fi=0.18, fo=0.18): return min(ease((t - a) / fi), 1 - ease((t - (b - fo)) / fo)) if a <= t <= b else 0.0


# ---------------------------------------------------------------- assets
print("loading assets", flush=True)
STK = {k: Image.open(os.path.join(MAT, k + ".png")).convert("RGBA") for k in ("p1", "p2", "p3", "p4")}
for k, im in STK.items():
    s = 760 / max(im.size); im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    STK[k] = shadowed(im, blur=26, off=(0, 26), a=0.30)


def read_frames(path, n=None):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         stdout=subprocess.PIPE)
    i = 0
    while n is None or i < n:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3: break
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3); i += 1
    p.stdout.close(); p.wait()


AI = [f.copy() for f in read_frames(os.path.join(BUILD, "ai1080.mp4"))]
AIFPS = 24.0

yy = np.linspace(0, 1, H)[:, None, None]
grad = (np.array(BLUSH)[None, None, :] * (1 - yy) + np.array(MAUVE)[None, None, :] * yy).repeat(W, 1)
STKBG = Image.fromarray(grad.astype(np.uint8)).convert("RGBA")
_d = ImageDraw.Draw(STKBG, "RGBA")
for (cx, cy, r, a) in [(170, 420, 260, 70), (930, 760, 330, 60), (260, 1500, 380, 55), (880, 1700, 220, 70)]:
    _d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=ROSE + (a,))
STKBG = STKBG.filter(ImageFilter.GaussianBlur(40))

CIRC_D = 380
_m = Image.new("L", (CIRC_D * 4, CIRC_D * 4), 0)
ImageDraw.Draw(_m).ellipse((0, 0, CIRC_D * 4 - 1, CIRC_D * 4 - 1), fill=255)
CMASK = _m.resize((CIRC_D, CIRC_D), Image.LANCZOS)
RING = Image.new("RGBA", (CIRC_D + 24, CIRC_D + 24), (0, 0, 0, 0))
_r = Image.new("L", (RING.width * 4, RING.height * 4), 0)
ImageDraw.Draw(_r).ellipse((0, 0, _r.width - 1, _r.height - 1), fill=255)
RING.paste(BLUSH + (255,), (0, 0), _r.resize(RING.size, Image.LANCZOS))
RING = shadowed(RING, blur=22, off=(0, 14), a=0.35)

# section title cards + chips
CARDS, CHIPS = {}, {}
for num, key, name, label in ITEMS:
    n_img = text_img(num, NYGHT, 170, BROWN)
    of = text_img("/ 04", NEXA, 44, ROSE, 2)
    nm = fit_text(name, NYGHT, 860, 92, DARK)
    lb = text_img(label, NEXA, 46, BROWN, 1)
    CARDS[key] = (n_img, of, nm, lb)
    CHIPS[key] = shadowed(pill(f"{num}  ·  {name}", 32, BLUSH, DARK, 235, 30, 14), 12, (0, 6), 0.25)
CARD_BG = shadowed(rounded(960, 400, 44, BLUSH, 236), 28, (0, 16), 0.25)

HOOK_L1 = text_img("10 000+ ПАЦИЕНТОВ.", NEXA, 46, BROWN, 3)
HOOK_L2 = fit_text("А ЧТО Я ДЕЛАЮ", NYGHT, 860, 100, DARK)
HOOK_L3 = fit_text("СОБСТВЕННОМУ ЛИЦУ?", NYGHT, 860, 100, DARK)
HOOK_BG = shadowed(rounded(960, 380, 44, BLUSH, 236), 28, (0, 16), 0.25)
PAT = text_img("ПАЦИЕНТОВ", NEXA, 70, DARK, 14)

SUB_CACHE = {}
RECAP = [shadowed(pill(f"{n}   {t}", 40, DARK, BLUSH, 238, 34, 16), 14, (0, 8), 0.22)
         for n, t in [("01", "Биоревитализация"), ("02", "Ботулинотерапия"), ("03", "Фототерапия Lumecca"), ("04", "Домашний уход")]]
Q1 = text_img("А ЧТО ИЗ ЭТОГО", NEXA, 64, BROWN, 6)
Q2 = fit_text("НУЖНО ИМЕННО ВАМ?", NYGHT, 860, 96, DARK)
Q_BG = shadowed(rounded(960, 270, 44, BLUSH, 238), 28, (0, 16), 0.25)
CTA = shadowed(pill("Напишите «КОНСУЛЬТАЦИЯ»", 46, BLUSH, DARK, 250, 46, 24), 18, (0, 12), 0.35)
DISC = shadowed(rounded(900, 128, 30, BLUSH, 225), 14, (0, 6), 0.18)
_dl1 = text_img("Мой личный набор — не универсальная рекомендация.", NEXA, 31, DARK)
_dl2 = text_img("Процедуры подбираются по показаниям на консультации.", NEXA, 31, DARK)
HOME_CH = [(2.25, 3.6, shadowed(pill("активы", 42), 14, (0, 8), 0.22)),
           (3.75, 4.8, shadowed(pill("строго по показаниям", 42), 14, (0, 8), 0.22))]
FORE_LB = shadowed(pill("верхняя треть лица", 40, BLUSH, DARK, 240), 14, (0, 8), 0.25)


def sub_img(s):
    if s not in SUB_CACHE:
        SUB_CACHE[s] = shadowed(pill(s, 50, DARK, BLUSH, 228, 30, 14, track=0), 12, (0, 6), 0.20)
    return SUB_CACHE[s]


# ---------------------------------------------------------------- backgrounds
def zoom_np(fr, z, c):
    cw, ch = W / z, H / z
    x0 = min(max(c[0] - cw / 2, 0), W - cw); y0 = min(max(c[1] - ch / 2, 0), H - ch)
    im = Image.fromarray(fr)
    if z <= 1.0005: return im, (0, 0, 1)
    return im.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch)), (x0, y0, z)


def punch(im, lt):
    z = 1 + 0.085 * (1 - ease(lt / 0.32))
    if z <= 1.001: return im
    cw, ch = W / z, H / z
    return im.resize((W, H), Image.BILINEAR, box=((W - cw) / 2, (H - ch) / 2, (W + cw) / 2, (H + ch) / 2))


def background(t, fr):
    for i, (a, b, kind, p) in enumerate(SHOTS):
        if a <= t < b or (i == len(SHOTS) - 1 and t >= a): break
    lt, d = t - a, b - a
    info = {"kind": kind, "lt": lt, "d": d, "p": p, "idx": i}
    if kind == "doc":
        pr = inout(lt / max(d, 0.01)) if p.get("ez") else lt / max(d, 0.01)
        if p.get("ez"): pr = ease(lt / 1.6)
        z = p["z0"] + (p["z1"] - p["z0"]) * cl(pr)
        im, geo = zoom_np(fr, z, p["c"]); info["geo"] = geo
    elif kind == "ai":
        k = int((p["start"] + lt * p["speed"]) * AIFPS); k = min(max(k, 0), len(AI) - 1)
        arr = AI[k][:, ::-1] if p.get("mirror") else AI[k]
        z = 1.04 + 0.08 * lt / max(d, 0.01)
        im, _ = zoom_np(np.ascontiguousarray(arr), z, (W / 2, H / 2))
    else:
        im = STKBG.convert("RGB")
    im = punch(im, lt) if i > 0 else im
    return im.convert("RGBA"), info


def circle(dst, fr, lt, d):
    s = 0.0 if lt < 0 else back(lt / 0.32) * (1 - ease((lt - (d - 0.12)) / 0.12))
    if s <= 0.01: return
    side = 760
    x0, y0 = FACE[0] - side // 2, FACE[1] - side // 2 + 20
    face = Image.fromarray(fr).resize((CIRC_D, CIRC_D), Image.BILINEAR, box=(x0, y0, x0 + side, y0 + side)).convert("RGBA")
    face.putalpha(CMASK)
    cx, cy = 820, 1160 + 8 * math.sin(lt * 3.2)
    paste(dst, RING, cx, cy + 4, s)
    paste(dst, face, cx, cy, s)


def sticker_scene(dst, info, t):
    lt, d, p = info["lt"], info["d"], info["p"]
    img = STK[p["img"]]
    s = back(lt / 0.38, 2.2) * (1 + 0.025 * math.sin(lt * 4))
    cy = 740 + 16 * math.sin(lt * 3.6)
    if p.get("flash"):
        # Lumecca light pulses from the handpiece window
        ph = (lt * 2.6) % 1.0; g = max(0.0, 1 - ph / 0.35)
        if lt > 0.3 and g > 0:
            gl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            cx = 540 + (0.72 - 0.5) * img.width * s; gy = cy + (0.36 - 0.5) * img.height * s
            r = 120 + 260 * (1 - g)
            ImageDraw.Draw(gl).ellipse((cx - r, gy - r, cx + r, gy + r), fill=(255, 250, 240, int(170 * g)))
            gl = gl.filter(ImageFilter.GaussianBlur(60))
            paste(dst, img, 540, cy, s)
            dst.alpha_composite(gl)
            if g > 0.75:
                fl = Image.new("RGBA", (W, H), (255, 248, 244, int(70 * (g - 0.75) / 0.25)))
                dst.alpha_composite(fl)
            return
    paste(dst, img, 540, cy, s)


def forehead_marks(dst, info):
    lt = info["lt"]; x0, y0, z = info["geo"]
    def sc(x, y): return ((x - x0) * z, (y - y0) * z)
    d = ImageDraw.Draw(dst, "RGBA")
    pr = ease(lt / 0.45)
    for k, yy_ in enumerate([372, 394, 416]):
        xa, xb = 405, 540
        pts = []
        for j in range(30):
            u = j / 29
            if u > pr: break
            x = xa + (xb - xa) * u; y = yy_ + 3 * math.sin(u * math.pi * 2 + k)
            pts.append(sc(x, y))
        if len(pts) > 1: d.line(pts, fill=BLUSH + (230,), width=7, joint="curve")
    if lt > 0.25:
        a = int(230 * ease((lt - 0.25) / 0.25))
        for dx in (-10, 10):
            d.line([sc(FORE[0] + dx, 436), sc(FORE[0] + dx * 0.6, 462)], fill=BLUSH + (a,), width=7)
    paste(dst, FORE_LB, 540, 520, back((lt - 0.15) / 0.3))


# ---------------------------------------------------------------- overlays
def progress(dst, t):
    if t < SEC["bio"][0]: return
    d = ImageDraw.Draw(dst, "RGBA")
    w, g, x = 150, 16, 540 - (4 * 150 + 3 * 16) / 2
    a = int(255 * ease((t - SEC["bio"][0]) / 0.3))
    for num, key, _, _ in ITEMS:
        s0, s1 = SEC[key]; f = cl((t - s0) / (s1 - s0))
        d.rounded_rectangle((x, 196, x + w, 206), 5, fill=(255, 255, 255, int(a * 0.6)))
        if f > 0: d.rounded_rectangle((x, 196, x + max(10, w * f), 206), 5, fill=DARK + (a,))
        x += w + g


def card(dst, key, lt):
    if lt > 2.05: return
    n_img, of, nm, lb = CARDS[key]
    s = back(lt / 0.3) * (1 - 0.12 * ease((lt - 1.8) / 0.22))
    al = ease(lt / 0.15) * (1 - ease((lt - 1.82) / 0.2))
    if al <= 0: return
    layer = Image.new("RGBA", CARD_BG.size, (0, 0, 0, 0))
    layer.alpha_composite(CARD_BG)
    ox, oy = 56 + 40, 56 + 22
    jx = int(9 * math.sin(lt * 70) * (1 - ease((lt - 0.12) / 0.3))) if lt > 0.12 else 0
    if lt > 0.08:
        layer.alpha_composite(n_img, (ox + jx, oy))
        layer.alpha_composite(of, (ox + n_img.width + 10, oy + 110))
    wp = ease((lt - 0.2) / 0.35)
    if wp > 0:
        c = nm.crop((0, 0, max(1, int(nm.width * wp)), nm.height))
        layer.alpha_composite(c, (ox, oy + 190))
    lp = ease((lt - 0.4) / 0.3)
    if lp > 0:
        l2 = lb.copy(); l2.putalpha(l2.getchannel("A").point(lambda v: int(v * lp)))
        layer.alpha_composite(l2, (ox + 4, int(oy + 300 + 20 * (1 - lp))))
    paste(dst, layer, 540, 1060, s, al)


def chip(dst, key, lt, d):
    if lt < 1.95: return
    a = ease((lt - 1.95) / 0.25) * (1 - ease((lt - (d - 0.12)) / 0.12))
    paste(dst, CHIPS[key], 540, 262, 0.9 + 0.1 * back((lt - 1.95) / 0.3), a)


def subtitles(dst, t):
    for a, b, s in SUBT:
        if a <= t < b:
            img = sub_img(s)
            paste(dst, img, 540, 1440, 0.86 + 0.14 * back((t - a) / 0.14), ease((t - a) / 0.06))
            return


def hook(dst, t, info):
    if t < 1.0:
        v = int(10000 * ease(t / 0.62)); v = round(v / 50) * 50 if v < 10000 else 10000
        s = f"{v:,}".replace(",", " ") + ("+" if v >= 10000 else "")
        num = text_img(s, NYGHT, 230, DARK)
        glow = num.filter(ImageFilter.GaussianBlur(18)); glow.putalpha(glow.getchannel("A").point(lambda q: int(q * 0.0)))
        bl = Image.new("RGBA", num.size, BLUSH + (0,)); bl.putalpha(num.getchannel("A").filter(ImageFilter.GaussianBlur(22)))
        sc = 1 + 0.12 * (1 - ease(t / 0.25))
        paste(dst, bl, 540, 860, sc); paste(dst, bl, 540, 860, sc); paste(dst, num, 540, 860, sc)
        pb = Image.new("RGBA", PAT.size, BLUSH + (0,)); pb.putalpha(PAT.getchannel("A").filter(ImageFilter.GaussianBlur(14)))
        pa = ease((t - 0.25) / 0.25)
        paste(dst, pb, 540, 1030, 1, pa); paste(dst, pb, 540, 1030, 1, pa); paste(dst, PAT, 540, 1030, 1, pa)
        return
    lt = t - 1.0; end = SEC["hook"][1] - 1.0
    out = 1 - ease((lt - (end - 0.14)) / 0.14)
    layer = Image.new("RGBA", HOOK_BG.size, (0, 0, 0, 0)); layer.alpha_composite(HOOK_BG)
    ox, oy = 56 + 50, 56 + 40
    for k, (im, dy, t0) in enumerate([(HOOK_L1, 0, 0.05), (HOOK_L2, 80, 0.2), (HOOK_L3, 195, 0.38)]):
        p = ease((lt - t0) / 0.22)
        if p <= 0: continue
        im2 = im.copy(); im2.putalpha(im2.getchannel("A").point(lambda v: int(v * p)))
        layer.alpha_composite(im2, (ox, int(oy + dy + 26 * (1 - p))))
    paste(dst, layer, 540, 1060, back(lt / 0.28) * (1 - 0.1 * (1 - out)), out)


def final(dst, lt, d):
    # recap of the four points
    if lt < 3.5:
        for k, im in enumerate(RECAP):
            t0 = 0.15 + 0.14 * k
            p = ease((lt - t0) / 0.28); q = 1 - ease((lt - 3.2) / 0.25)
            if p > 0: paste(dst, im, 70 - 260 * (1 - p), 900 + 98 * k, 1.0, p * q, anchor="l")
        return
    l2 = lt - 3.5
    layer = Image.new("RGBA", Q_BG.size, (0, 0, 0, 0)); layer.alpha_composite(Q_BG)
    layer.alpha_composite(Q1, ((Q_BG.width - Q1.width) // 2, 56 + 38))
    p = ease((l2 - 0.18) / 0.3)
    if p > 0:
        q2 = Q2.copy(); q2.putalpha(q2.getchannel("A").point(lambda v: int(v * p)))
        layer.alpha_composite(q2, ((Q_BG.width - Q2.width) // 2, int(56 + 120 + 20 * (1 - p))))
    paste(dst, layer, 540, 990, back(l2 / 0.3), ease(l2 / 0.15))
    if lt > 5.5:
        l3 = lt - 5.5
        paste(dst, CTA, 540, 1225, back(l3 / 0.35) * (1 + 0.035 * math.sin(l3 * 5.5)), ease(l3 / 0.15))
    if lt > 7.4:
        l4 = lt - 7.4; a = ease(l4 / 0.4)
        layer = Image.new("RGBA", DISC.size, (0, 0, 0, 0)); layer.alpha_composite(DISC)
        layer.alpha_composite(_dl1, ((DISC.width - _dl1.width) // 2, 14 + 18))
        layer.alpha_composite(_dl2, ((DISC.width - _dl2.width) // 2, 14 + 64))
        paste(dst, layer, 540, 1395, 1.0, a)


def flash(dst, t):
    for a, b, kind, p in SHOTS[1:]:
        if 0 <= t - a < 0.12:
            al = int(150 * (1 - (t - a) / 0.12))
            dst.alpha_composite(Image.new("RGBA", (W, H), (255, 246, 243, al)))
            return


def frame(n, fr):
    t = n / FPS
    dst, info = background(t, fr)
    sec = next(k for k, (a, b) in SEC.items() if a <= t < b) if t < SEC["final"][0] else "final"
    s0, s1 = SEC[sec]; slt = t - s0
    if info["kind"] == "stk": sticker_scene(dst, info, t)
    if info["kind"] == "doc" and info["p"].get("fore"): forehead_marks(dst, info)
    if info["kind"] in ("stk", "ai") and sec != "hook": circle(dst, fr, info["lt"], info["d"])
    flash(dst, t)
    progress(dst, t)
    if sec == "hook": hook(dst, t, info)
    elif sec == "final": final(dst, slt, s1 - s0)
    else:
        card(dst, sec, slt); chip(dst, sec, slt, s1 - s0)
        if sec == "home":
            for a, b, im in HOME_CH:
                if a <= slt < b: paste(dst, im, 540, 1440, back((slt - a) / 0.3), win(slt, a, b, 0.1, 0.12))
    subtitles(dst, t)
    return dst.convert("RGB")


# ---------------------------------------------------------------- audio
SR = 48000


def load_wav(p):
    w = wave.open(p); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    ch = w.getnchannels(); a = a.reshape(-1, ch).mean(1) if ch > 1 else a
    assert w.getframerate() == SR, p
    return a


def audio(path):
    n = int((DUR + 0.2) * SR)
    voice = load_wav(os.path.join(BUILD, "voice.wav"))[:n]
    trk = np.zeros(n, np.float32); trk[:len(voice)] += voice * 1.05
    mus = load_wav(os.path.join(BUILD, "music.wav"))[:n]
    env = np.ones(len(mus), np.float32)
    fo = int(1.2 * SR); env[-fo:] = np.linspace(1, 0, fo)
    trk[:len(mus)] += mus * env * 0.16
    rng = np.random.default_rng(3)

    def put(s, tt, g):
        i = int(max(0, tt) * SR); seg = trk[i:i + len(s)]; seg += s[:len(seg)] * g

    def whoosh(d=0.32):
        m = int(d * SR); x = rng.standard_normal(m).astype(np.float32)
        x = np.convolve(x, np.ones(9) / 9, "same"); e = np.sin(np.linspace(0, np.pi, m)) ** 2
        return x * e

    def pop():
        m = int(0.09 * SR); tt = np.arange(m) / SR
        return np.sin(2 * np.pi * (900 - 5000 * tt) * tt) * np.exp(-tt * 45)

    def tick():
        m = int(0.03 * SR); tt = np.arange(m) / SR
        return np.sin(2 * np.pi * 2400 * tt) * np.exp(-tt * 180)

    for a, b, kind, p in SHOTS[1:]: put(whoosh(), a - 0.08, 0.10)
    for k in range(9): put(tick(), 0.05 + k * 0.065, 0.10)
    for key in ("bio", "botox", "lum", "home"): put(pop(), SEC[key][0] + 0.03, 0.22)
    f0 = SEC["final"][0]
    for k in range(4): put(pop(), f0 + 0.15 + 0.14 * k, 0.15)
    put(pop(), f0 + 3.5, 0.2); put(pop(), f0 + 5.5, 0.25)
    pk = np.max(np.abs(trk)); trk = trk / max(pk, 1e-6) * 0.93 if pk > 0.93 else trk
    st = np.repeat((trk * 32767).astype(np.int16)[:, None], 2, 1)
    w = wave.open(path, "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(st.tobytes()); w.close()


# ---------------------------------------------------------------- render
if __name__ == "__main__":
    mix = os.path.join(BUILD, "mix.wav"); audio(mix)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-i", mix, "-map", "0:v", "-map", "1:a",
                            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                            "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", OUT],
                           stdin=subprocess.PIPE)
    only = [float(x) for x in os.environ.get("PREVIEW", "").split(",") if x]
    for n, fr in enumerate(read_frames(os.path.join(BUILD, "base.mov"), NF)):
        if only:
            if any(abs(n / FPS - x) < 0.5 / FPS for x in only):
                frame(n, fr).save(os.path.join(BUILD, f"prev_{n / FPS:05.2f}.jpg"), quality=88)
            continue
        enc.stdin.write(frame(n, fr).tobytes())
        if n % 60 == 0: print(f"frame {n}/{NF}", flush=True)
    enc.stdin.close(); enc.wait()
    print("done", OUT)
