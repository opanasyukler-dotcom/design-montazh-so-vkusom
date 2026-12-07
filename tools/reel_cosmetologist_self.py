"""Reels «10 000 пациентов. Что я делаю собственному лицу?» — личный выбор врача-косметолога.

usage: python3 reel_cosmetologist_self.py BUILD_DIR MAT_DIR OUT.mp4
       PREVIEW=1.0,5.0 python3 ... (only saves those frames as jpg into BUILD_DIR)

BUILD_DIR: base.mov (take 2 = IMG_1973 cut by reel_cosmetologist_self_cut.py, 1.1x, 1080x1920/30),
           voice.wav (its audio), voice16.json (Whisper words of base.mov), sections.json,
           ai1080.mp4 (the AI clip scaled to 1080x1920)
MAT_DIR:   p1.png (Lumecca), p2.png (peptides), p3.png (vial + syringe), p4.png (home care),
Brand palette: #2F0600 #825D4D #C5A29C #C5B0AD #F7DFDD.
Fonts (v7): Montserrat Bold (headings, numbers) and Montserrat Light (second font, subtitles),
cut from fonts/Montserrat-VariableFont_wght.ttf.

Sounds (v3): sfx_*.wav in BUILD_DIR, cut from the client's sound pack (10.5 s mp4):
  title 0+0.58 s (the pack's headline reveal), futon 1.22+0.80 s, tictac 1.98+1.05, card 2.98+0.95, roll 3.98+1.30, ratchet 5.22+1.25.
  futon = soft cuts to the inserts, tictac = the 10 000+ counter, card = point cards and the
  final question, roll = the four-point recap, ratchet = the «КОНСУЛЬТАЦИЯ» button.

v5 (feedback): synced to the real words of take 2 (IMG_1973); all text white without
highlights, brand colour only on headings, a soft shade on the lower picture keeps it readable.

v2 (feedback): opens on the doctor's face, voice only (no music, no transition sounds),
calm pacing — one insert per point, soft crossfades, no punch zooms or flashes, text held
long enough to read, everything inside the Instagram Reels safe zone (SAFE below).
"""
import sys, os, math, wave, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from fontTools.ttLib import TTFont

BUILD, MAT, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# fonts: Montserrat Bold for headings and numbers, Montserrat Light for everything else (subtitles too).
# Static instances are cut from the repo's variable Montserrat once and cached in BUILD_DIR.
def _montserrat(wght):
    out = os.path.join(BUILD, f"Montserrat-w{wght}.ttf")
    if not os.path.exists(out):
        from fontTools.ttLib import TTFont as _TT
        from fontTools.varLib.instancer import instantiateVariableFont
        instantiateVariableFont(_TT(os.path.join(ROOT, "fonts", "Montserrat-VariableFont_wght.ttf")),
                                {"wght": wght}, updateFontNames=True).save(out)
    return out


NYGHT = _montserrat(700)      # main font: bold (name kept from the earlier serif version)
NEXA = _montserrat(300)       # second font + subtitles: light
FORUM = os.path.join(ROOT, "fonts", "Forum-Regular.ttf")

W, H, FPS = 1080, 1920, 30
DARK, BROWN, ROSE, MAUVE, BLUSH = (47, 6, 0), (130, 93, 77), (197, 162, 156), (197, 176, 173), (247, 223, 221)
WHITE = (255, 255, 255)

# Instagram Reels UI: header on top, caption + buttons at the bottom, action icons on the right.
SAFE = dict(x0=70, x1=930, y0=270, y1=1480)
CX = (SAFE["x0"] + SAFE["x1"]) // 2          # 500: horizontal centre of the safe zone
MAXW = SAFE["x1"] - SAFE["x0"]               # 860

# ---------------------------------------------------------------- timeline (word-level transcript)
# BUILD_DIR/sections.json: reel start/end of every phrase; BUILD_DIR/voice16.json: Whisper words of base.mov
import json
_TL = json.load(open(os.path.join(BUILD, "sections.json")))["sections"]
WORDS = [dict(w=w["w"].strip(), s=w["s"], e=w["e"])
         for seg in json.load(open(os.path.join(BUILD, "voice16.json"))) for w in seg["words"]]
DUR = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                     "-of", "csv=p=0", os.path.join(BUILD, "base.mov")]).decode())
NF = int(DUR * FPS)


def wt(word, after=0.0):
    """reel time where a spoken word starts"""
    return next(w["s"] for w in WORDS if w["s"] >= after and w["w"].lower().strip(".,?!«»").startswith(word))


SEC = {"hook": (0.0, _TL["bio"][0]), "bio": tuple(_TL["bio"][:2]), "botox": tuple(_TL["botox"][:2]),
       "lum": tuple(_TL["lum"][:2]), "home": tuple(_TL["home"][:2]), "final": (_TL["final"][0], DUR)}
T10K = wt("десяти")                       # «…более десяти тысяч пациентов»
T_INS = wt("точно") - 0.15                # «и точно знаю, какие процедуры тебе нужны»
T_CTA = wt("консультац", SEC["final"][0])
T_FORE = wt("верхн")
ITEMS = [("01", "bio", "БИОРЕВИТАЛИЗАЦИЯ", "Качество кожи", "p2"),
         ("02", "botox", "БОТУЛИНОТЕРАПИЯ", "Мимические морщины", "p3"),
         ("03", "lum", "ФОТОТЕРАПИЯ LUMECCA", "Пигментация и сосуды", "p1"),
         ("04", "home", "ДОМАШНИЙ УХОД", "Ежедневный уход", "p4")]
FACE = (520, 520)
FORE = (470, 430)
XF = 0.4                                  # crossfade length
CARD_T = {"bio": 2.8, "botox": 99, "lum": 2.6, "home": 99}   # card time on the doctor (99 = whole point)


def shots():
    b0, k0, l0, h0, f0 = (SEC[k][0] for k in ("bio", "botox", "lum", "home", "final"))
    return [(0.0, T_INS, "doc", dict(z0=1.10, z1=1.0, c=FACE)),
            (T_INS, b0, "ai", dict(start=0.0, speed=2.0 / (b0 - T_INS))),          # needle -> skin layers
            (b0, b0 + CARD_T["bio"], "doc", dict(z0=1.0, z1=1.08, c=FACE)),
            (b0 + CARD_T["bio"], k0, "ai", dict(start=2.0, speed=1.0)),           # drops -> collagen -> glowing face
            (k0, l0, "doc", dict(z0=1.0, z1=1.08, c=FACE)),
            (l0, l0 + CARD_T["lum"], "doc", dict(z0=1.0, z1=1.08, c=FACE)),
            (l0 + CARD_T["lum"], h0, "stk", dict(img="p1", flash=True)),
            (h0, f0, "doc", dict(z0=1.0, z1=1.08, c=FACE)),
            (f0, DUR + 1, "doc", dict(z0=1.08, z1=1.0, c=FACE))]


SHOTS = shots()

# subtitles from the real words; spelling fixed where Whisper misheard
FIX = {"бюре": "биоревитализации", "-витализации": "", "халёной.": "холёной.", "Ботокс,": "Ботокс",
       "верхний": "в верхней", "третий": "трети", "люмека,": "Lumecca,", "из": "и",
       "консультации,": "«консультация»,", "десяти": "10 000", "тысяч": ""}


def build_subs():
    toks = []
    for w in WORDS:
        t = FIX.get(w["w"], w["w"])
        if t == "": toks[-1]["e"] = w["e"]; continue
        if t.startswith("-") and toks: toks[-1]["w"] += t; toks[-1]["e"] = w["e"]; continue
        toks.append(dict(w=t, s=w["s"], e=w["e"]))
    chunks, cur = [], []
    for k in toks:
        if cur and (len(" ".join(x["w"] for x in cur + [k])) > 26 or k["s"] - cur[-1]["e"] > 0.45):
            chunks.append(cur); cur = []
        cur.append(k)
        if k["w"][-1] in ".?!": chunks.append(cur); cur = []
    if cur: chunks.append(cur)
    out = []
    for i, c in enumerate(chunks):
        a = c[0]["s"]; e = c[-1]["e"] + 0.25
        if i + 1 < len(chunks): e = min(max(e, chunks[i + 1][0]["s"] - 0.02), chunks[i + 1][0]["s"] - 0.02)
        out.append((a, e, " ".join(x["w"] for x in c).rstrip(".")))
    return out


SUBT = build_subs()

# ---------------------------------------------------------------- drawing helpers
CMAP = {p: set(TTFont(p).getBestCmap()) for p in (NEXA, NYGHT, FORUM)}
_fc = {}


def F(p, s):
    if (p, s) not in _fc: _fc[(p, s)] = ImageFont.truetype(p, s)
    return _fc[(p, s)]


def text_img(s, path, size, color, track=0):
    sw = 0
    f = F(path, size); fb = F(FORUM, size)
    asc, desc = f.getmetrics(); h = asc + desc + size // 6
    if track == 0 and all(ord(c) in CMAP[path] or c == " " for c in s):
        im = Image.new("RGBA", (int(f.getlength(s)) + 8, h), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((4, 0), s, font=f, fill=color, stroke_width=sw, stroke_fill=color)
        return im
    parts, x = [], 0.0
    for c in s:
        fo = f if (ord(c) in CMAP[path] or c == " ") else fb
        parts.append((x, c, fo)); x += fo.getlength(c) + track
    im = Image.new("RGBA", (int(x - track) + 8, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for x0, c, fo in parts: d.text((x0 + 4, 0), c, font=fo, fill=color, stroke_width=sw, stroke_fill=color)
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


def pill(s, size=40, fg=DARK, bg=BLUSH, alpha=235, padx=34, pady=16, path=NEXA, track=1, maxw=MAXW):
    t = fit_text(s, path, maxw - padx * 2, size, fg, track)
    b = rounded(t.width + padx * 2, t.height + pady * 2 - size // 6, (t.height + pady * 2) // 2, bg, alpha)
    b.alpha_composite(t, (padx, pady - 2))
    return b


def halo(im, r=8, k=0.55):
    """no highlight behind text: just a faint soft shadow so white type holds on the light footage"""
    return shadowed(im, blur=r, off=(0, 2), a=k)


def plain(s, size=40, fg=WHITE, path=NEXA, track=1, maxw=MAXW):
    return halo(fit_text(s, path, maxw, size, fg, track))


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


def fade(im, a):
    if a >= 0.999: return im
    im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * a))); return im


def cl(p): return min(max(p, 0.0), 1.0)
def ease(p): p = cl(p); return 1 - (1 - p) ** 3
def inout(p): p = cl(p); return p * p * (3 - 2 * p)
def soft(p, c=0.8): p = cl(p); return 1 + (c + 1) * (p - 1) ** 3 + c * (p - 1) ** 2   # gentle overshoot


def life(t, a, b, fi=0.45, fo=0.35):
    """0..1 visibility of an element shown from a to b with soft fade in/out."""
    if t < a or t > b: return 0.0
    return min(ease((t - a) / fi), ease((b - t) / fo))


# ---------------------------------------------------------------- assets
print("loading assets", flush=True)
STK_RAW = {k: Image.open(os.path.join(MAT, k + ".png")).convert("RGBA") for k in ("p1", "p2", "p3", "p4")}


def scaled(im, m):
    s = m / max(im.size); return im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)


STK = {k: shadowed(scaled(im, 640), 26, (0, 24), 0.30) for k, im in STK_RAW.items()}
STK_ICON = {k: shadowed(scaled(im, 250), 14, (0, 10), 0.22) for k, im in STK_RAW.items()}


def read_frames(path, n=None):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    i = 0
    while n is None or i < n:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3: break
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3); i += 1
    p.stdout.close(); p.kill(); p.wait()


AI = [f.copy() for f in read_frames(os.path.join(BUILD, "ai1080.mp4"))]
AIFPS = 24.0

yy = np.linspace(0, 1, H)[:, None, None]
grad = (np.array(BLUSH)[None, None, :] * (1 - yy) + np.array(MAUVE)[None, None, :] * yy).repeat(W, 1)
STKBG = Image.fromarray(grad.astype(np.uint8)).convert("RGBA")
_d = ImageDraw.Draw(STKBG, "RGBA")
for (cx, cy, r, a) in [(170, 420, 260, 70), (930, 760, 330, 60), (260, 1500, 380, 55), (880, 1700, 220, 70)]:
    _d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=ROSE + (a,))
STKBG = STKBG.filter(ImageFilter.GaussianBlur(40)).convert("RGB")

CIRC_D = 320
_m = Image.new("L", (CIRC_D * 4, CIRC_D * 4), 0)
ImageDraw.Draw(_m).ellipse((0, 0, CIRC_D * 4 - 1, CIRC_D * 4 - 1), fill=255)
CMASK = _m.resize((CIRC_D, CIRC_D), Image.LANCZOS)
RING = Image.new("RGBA", (CIRC_D + 20, CIRC_D + 20), (0, 0, 0, 0))
_r = Image.new("L", (RING.width * 4, RING.height * 4), 0)
ImageDraw.Draw(_r).ellipse((0, 0, _r.width - 1, _r.height - 1), fill=255)
RING.paste(BLUSH + (255,), (0, 0), _r.resize(RING.size, Image.LANCZOS))
RING = shadowed(RING, blur=20, off=(0, 12), a=0.32)
CIRC_C = (SAFE["x1"] - CIRC_D // 2 - 20, 1135)        # right edge stays inside the safe zone

# point cards: number + name + label, product sticker in the corner
CARD_W, CARD_H = MAXW, 380
CARD_BG = Image.new("RGBA", (CARD_W + 104, CARD_H + 104), (0, 0, 0, 0))
CARDS, CHIPS = {}, {}
for num, key, name, label, stk in ITEMS:
    CARDS[key] = (text_img(num, NYGHT, 150, ROSE), text_img("/ 04", NEXA, 40, WHITE, 2),
                  fit_text(name, NYGHT, CARD_W - 90, 84, BLUSH), text_img(label, NEXA, 48, WHITE, 1), STK_ICON[stk])
    CHIPS[key] = plain(f"{num}  ·  {name}", 32, WHITE, track=2)
CARD_CY = 1010

HOOK_BG = Image.new("RGBA", (CARD_W + 104, 440 + 104), (0, 0, 0, 0))
HOOK_L1 = fit_text("Я ПРИНЯЛА БОЛЕЕ 10 000 ПАЦИЕНТОВ.", NEXA, CARD_W - 60, 44, WHITE)
PAT = halo(text_img("ПАЦИЕНТОВ", NEXA, 64, WHITE, 12))
_hl = ("И ВОТ КАКИЕ ПРОЦЕДУРЫ", "Я ВЫБИРАЮ ДЛЯ", "СОБСТВЕННОГО ЛИЦА")
_hs = next(z for z in range(74, 20, -2) if all(text_img(l, NYGHT, z, BLUSH).width <= CARD_W - 60 for l in _hl))
HOOK_HEAD = [text_img(l, NYGHT, _hs, BLUSH) for l in _hl]

Q_BG = Image.new("RGBA", (CARD_W + 104, 260 + 104), (0, 0, 0, 0))
Q1 = fit_text("А ЧТО ИЗ ЭТОГО", NEXA, CARD_W - 100, 60, WHITE, 6)
Q2 = fit_text("НУЖНО ИМЕННО ВАМ?", NYGHT, CARD_W - 100, 90, BLUSH)
CTA = plain("Напишите «КОНСУЛЬТАЦИЯ»", 56, WHITE, track=1)
SUB_Y = 1400
_sc = {}


def sub_img(s):
    if s not in _sc: _sc[s] = plain(s, 54, track=0)
    return _sc[s]


# ---------------------------------------------------------------- backgrounds
def zoom(fr, z, c):
    if z <= 1.0005: return Image.fromarray(fr), (0, 0, 1)
    cw, ch = W / z, H / z
    x0 = min(max(c[0] - cw / 2, 0), W - cw); y0 = min(max(c[1] - ch / 2, 0), H - ch)
    return Image.fromarray(fr).resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch)), (x0, y0, z)


def shot_at(t):
    for i, s in enumerate(SHOTS):
        if s[0] <= t < s[1]: return i
    return len(SHOTS) - 1


def render_shot(i, t, fr):
    a, b, kind, p = SHOTS[i]
    lt, d = t - a, b - a
    info = dict(kind=kind, lt=lt, d=d, p=p)
    if kind == "doc":
        z = p["z0"] + (p["z1"] - p["z0"]) * inout(lt / d)
        im, info["geo"] = zoom(fr, z, p["c"])
    elif kind == "ai":
        k = min(max(int((p["start"] + lt * p["speed"]) * AIFPS), 0), len(AI) - 1)
        arr = np.ascontiguousarray(AI[k][:, ::-1]) if p.get("mirror") else AI[k]
        im, _ = zoom(arr, 1.03 + 0.06 * lt / d, (W / 2, H / 2))
    else:
        im = STKBG.copy()
    im = im.convert("RGBA")
    if kind == "stk": sticker_scene(im, info)
    if kind == "doc" and p.get("fore"): forehead_marks(im, info)
    return im, info


def background(t, fr):
    i = shot_at(t)
    im, info = render_shot(i, t, fr)
    lt = t - SHOTS[i][0]
    if i > 0 and lt < XF:                       # soft crossfade from the previous shot
        prev, _ = render_shot(i - 1, t, fr)
        im = Image.blend(prev, im, inout(lt / XF))
    return im, info


def circle(dst, fr, info):
    lt, d = info["lt"], info["d"]
    a = ease((lt - 0.2) / 0.5) * ease((d - lt - 0.05) / 0.3)
    if a <= 0.01: return
    side = 760
    x0, y0 = FACE[0] - side // 2, FACE[1] - side // 2 + 20
    face = Image.fromarray(fr).resize((CIRC_D, CIRC_D), Image.BILINEAR, box=(x0, y0, x0 + side, y0 + side)).convert("RGBA")
    face.putalpha(CMASK)
    s = 0.92 + 0.08 * ease((lt - 0.2) / 0.5)
    cx, cy = CIRC_C[0], CIRC_C[1] + 5 * math.sin(lt * 2.0)
    paste(dst, RING, cx, cy + 4, s, a); paste(dst, face, cx, cy, s, a)


def sticker_scene(dst, info):
    lt, p = info["lt"], info["p"]
    img = STK[p["img"]]
    a = ease(lt / 0.5)
    s = 0.94 + 0.06 * ease(lt / 0.7) + 0.012 * math.sin(lt * 2.2)
    cy = 700 + 10 * math.sin(lt * 2.0)
    paste(dst, img, CX, cy, s, a)
    if p.get("flash") and lt > 0.6:
        ph = ((lt - 0.6) / 1.4) % 1.0; g = max(0.0, 1 - ph / 0.6) ** 2   # one soft glow every 1.4 s
        if g > 0.01:
            gl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            gx = CX + (0.72 - 0.5) * img.width * s; gy = cy + (0.36 - 0.5) * img.height * s
            r = 90 + 160 * (1 - g)
            ImageDraw.Draw(gl).ellipse((gx - r, gy - r, gx + r, gy + r), fill=(255, 250, 240, int(150 * g)))
            dst.alpha_composite(gl.filter(ImageFilter.GaussianBlur(50)))


def forehead_marks(dst, info):
    lt = info["lt"] - (T_FORE - SEC["botox"][0])
    if lt <= 0: return
    x0, y0, z = info["geo"]
    def sc(x, y): return ((x - x0) * z, (y - y0) * z)
    d = ImageDraw.Draw(dst, "RGBA")
    pr = ease(lt / 0.8); al = int(220 * ease((info["d"] - info["lt"]) / 0.3))
    for k, yv in enumerate([372, 394, 416]):
        pts = []
        for j in range(30):
            u = j / 29
            if u > pr: break
            pts.append(sc(405 + 135 * u, yv + 3 * math.sin(u * math.pi * 2 + k)))
        if len(pts) > 1: d.line(pts, fill=BLUSH + (al,), width=6, joint="curve")


# ---------------------------------------------------------------- overlays
def progress(dst, t):
    if t < SEC["bio"][0]: return
    d = ImageDraw.Draw(dst, "RGBA")
    w, g = 140, 14; x = CX - (4 * w + 3 * g) / 2
    a = int(255 * ease((t - SEC["bio"][0]) / 0.5))
    for _, key, *_ in ITEMS:
        s0, s1 = SEC[key]; f = cl((t - s0) / (s1 - s0))
        d.rounded_rectangle((x, 286, x + w, 295), 5, fill=(255, 255, 255, int(a * 0.65)))
        if f > 0: d.rounded_rectangle((x, 286, x + max(9, w * f), 295), 5, fill=DARK + (a,))
        x += w + g


def card(dst, key, lt):
    a = life(lt, 0.0, min(CARD_T[key], SEC[key][1] - SEC[key][0]), 0.45, 0.35)
    if a <= 0: return
    num, of, nm, lb, icon = CARDS[key]
    layer = Image.new("RGBA", CARD_BG.size, (0, 0, 0, 0)); layer.alpha_composite(CARD_BG)
    ox, oy = 52 + 44, 52 + 24
    layer.alpha_composite(fade(num, ease((lt - 0.1) / 0.4)), (ox, oy))
    layer.alpha_composite(fade(of, ease((lt - 0.2) / 0.4)), (ox + num.width + 8, oy + 98))
    layer.alpha_composite(fade(nm, ease((lt - 0.3) / 0.5)), (ox, oy + 170))
    layer.alpha_composite(fade(lb, ease((lt - 0.55) / 0.5)), (ox + 4, oy + 270))
    paste(dst, halo(layer), CX, CARD_CY + 24 * (1 - ease(lt / 0.5)), 1.0, a)
    ia = a * ease((lt - 0.4) / 0.5)          # product sticker floats at the card's top-right corner
    paste(dst, icon, SAFE["x1"] - 140, CARD_CY - CARD_H / 2 + 20 + 6 * math.sin(lt * 2.2), 1.0, ia)


def chip(dst, key, lt, d):
    if CARD_T[key] >= d: return
    a = life(lt, CARD_T[key] - 0.1, d, 0.4, 0.3)
    paste(dst, CHIPS[key], CX, 336, 1.0, a)


def subtitles(dst, t):
    for a, b, s in SUBT:
        if a <= t < b:
            paste(dst, sub_img(s), CX, SUB_Y, 1.0, ease((t - a) / 0.12))
            return


def hook(dst, t):
    # 1) the question, while she says «Какие процедуры я делаю себе…»
    a = life(t, 0.2, T10K - 0.15, 0.45, 0.35)
    if a > 0:
        lt = t - 0.2
        layer = Image.new("RGBA", HOOK_BG.size, (0, 0, 0, 0))
        ox, oy = 52 + 48, 52 + 70
        layer.alpha_composite(fade(HOOK_L1, ease(lt / 0.4)), (ox + 4, oy))
        for k, im in enumerate(HOOK_HEAD):
            layer.alpha_composite(fade(im, ease((lt - 0.3 - 0.25 * k) / 0.5)), (ox, oy + 72 + 92 * k))
        paste(dst, halo(layer), CX, CARD_CY + 24 * (1 - ease(lt / 0.5)), 1.0, a)
    # 2) big 10 000+ on «…более десяти тысяч пациентов»
    a = life(t, T10K - 0.05, T_INS, 0.3, 0.3)
    if a > 0:
        lt = t - T10K
        v = 10000 if lt > 0.6 else int(round(10000 * ease(lt / 0.6) / 100) * 100)
        num = halo(text_img(f"{v:,}".replace(",", " ") + ("+" if v >= 10000 else ""), NYGHT, 230, ROSE))
        paste(dst, num, CX, 960, 1.0, a)
        paste(dst, PAT, CX, 1120, 1.0, a * ease((lt - 0.3) / 0.4))


def final(dst, lt, d):
    layer = Image.new("RGBA", Q_BG.size, (0, 0, 0, 0))
    layer.alpha_composite(Q1, ((Q_BG.width - Q1.width) // 2, 52 + 36))
    layer.alpha_composite(fade(Q2, ease((lt - 0.3) / 0.5)), ((Q_BG.width - Q2.width) // 2, 52 + 116))
    paste(dst, halo(layer), CX, 930 + 20 * (1 - ease(lt / 0.5)), 1.0, ease(lt / 0.45))
    l3 = lt - (T_CTA - SEC["final"][0])
    if l3 > 0:
        paste(dst, CTA, CX, 1150, 1.0 + 0.015 * math.sin(l3 * 3.0), ease(l3 / 0.45))


_g = np.clip((np.arange(H) - 480) / 1300, 0, 1) ** 1.15 * 0.82     # long black gradient, 0 at y=480 -> 82 % at the bottom
SHADE = Image.new("RGBA", (W, H), (0, 0, 0, 0))
SHADE.putalpha(Image.fromarray((np.repeat(_g[:, None], W, 1) * 255).astype(np.uint8)))


def frame(n, fr):
    t = n / FPS
    dst, info = background(t, fr)
    dst.alpha_composite(SHADE)
    sec = next((k for k, (a, b) in SEC.items() if a <= t < b), "final")
    s0, s1 = SEC[sec]; slt = t - s0
    if info["kind"] in ("stk", "ai"): circle(dst, fr, info)
    progress(dst, t)
    if sec == "hook": hook(dst, t)
    elif sec == "final": final(dst, slt, s1 - s0)
    else:
        card(dst, sec, slt); chip(dst, sec, slt, s1 - s0)
    subtitles(dst, t)
    return dst.convert("RGB")


# ---------------------------------------------------------------- audio: voice + client sounds
SR = 48000


def load_wav(p):
    w = wave.open(p); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    a = a.reshape(-1, w.getnchannels()).mean(1); assert w.getframerate() == SR, p
    return a


def mix_audio(path):
    n = int((DUR + 0.2) * SR)
    voice = load_wav(os.path.join(BUILD, "voice.wav"))[:n]
    rms = np.sqrt(np.mean(voice[np.abs(voice) > 0.01] ** 2)); voice = voice * (0.12 / rms)   # voice ~ -18 dBFS rms
    trk = np.zeros(n, np.float32); trk[:len(voice)] += voice
    sfx = {k: load_wav(os.path.join(BUILD, f"sfx_{k}.wav")) for k in ("title", "futon", "tictac", "card", "roll", "ratchet")}
    sfx = {k: v / max(np.abs(v).max(), 1e-6) for k, v in sfx.items()}          # peak-normalise each sound

    def put(k, t, g):
        i = int(max(0.0, t) * SR); seg = trk[i:i + len(sfx[k])]; seg += sfx[k][:len(seg)] * g

    put("title", 0.2, 0.32)                                        # hook headline appears
    put("tictac", T10K - 0.05, 0.22)                              # 10 000+ counter
    for _, key, *_ in ITEMS: put("card", SEC[key][0], 0.30)       # point cards
    put("card", SEC["final"][0], 0.30)                             # «А что из этого нужно именно вам?»
    for a, b, kind, p in SHOTS[1:]:
        if kind != "doc": put("futon", a - 0.15, 0.30)             # soft cuts to the inserts
    put("ratchet", T_CTA, 0.28)                                    # «Напишите КОНСУЛЬТАЦИЯ»
    pk = np.abs(trk).max(); trk = trk * (0.95 / pk) if pk > 0.95 else trk
    st = np.repeat((trk * 32767).astype(np.int16)[:, None], 2, 1)
    w = wave.open(path, "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(st.tobytes()); w.close()


# ---------------------------------------------------------------- render
if __name__ == "__main__":
    only = [float(x) for x in os.environ.get("PREVIEW", "").split(",") if x]
    enc = None
    if not only:
        mix = os.path.join(BUILD, "mix.wav"); mix_audio(mix)
        enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                                "-r", str(FPS), "-i", "-", "-i", mix, "-map", "0:v", "-map", "1:a",
                                "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                                "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", "-c:a", "aac", "-b:a", "192k",
                                "-shortest", "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
    for n, fr in enumerate(read_frames(os.path.join(BUILD, "base.mov"), NF)):
        if only:
            if any(abs(n / FPS - x) < 0.5 / FPS for x in only):
                frame(n, fr).save(os.path.join(BUILD, f"prev_{n / FPS:05.2f}.jpg"), quality=88)
            continue
        enc.stdin.write(frame(n, fr).tobytes())
        if n % 120 == 0: print(f"frame {n}/{NF}", flush=True)
    if enc: enc.stdin.close(); enc.wait()
    print("done", OUT)
