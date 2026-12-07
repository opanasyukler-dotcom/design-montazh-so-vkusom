"""Reels «10 000 пациентов… личный выбор процедур» — v10, in the style of the client's reference montage.

usage: python3 reel_cosmetologist_self_paper.py BUILD_DIR MAT_DIR OUT.mp4
       PREVIEW=1.0,5.0 python3 ... (only saves those frames as jpg into BUILD_DIR)

Same inputs as reel_cosmetologist_self.py (base.mov = take 2 / IMG_1973, voice.wav, voice16.json,
sections.json, ai1080.mp4, sfx_*.wav; MAT_DIR p1..p4.png stickers).

Style taken from the reference (screen recording sent by the client), redrawn in the doctor's brand:
  * light "paper" screens where the video shrinks into a rounded, slightly rotated card, and
    full-screen video scenes in between; the card morphs smoothly from / to the full frame;
  * collages: the doctor card overlapped by the AI clip or a product sticker;
  * italic typography: Montserrat Italic Light for the narrative, Montserrat Italic Bold for
    headings, all lowercase; big numbers with a blurred "ghost" copy;
  * the spoken words are typed in as she says them, with a blinking "_" cursor;
  * one accent word per point sits in a rounded, rotated colour pill.
Brand palette only: #2F0600 #825D4D #C5A29C #C5B0AD #F7DFDD (+ white). No music; sounds from the client's pack.
"""
import sys, os, math, wave, subprocess, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

BUILD, MAT, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _inst(src, wght):
    out = os.path.join(BUILD, f"{os.path.basename(src).split('-')[1]}-w{wght}.ttf")
    if not os.path.exists(out):
        from fontTools.ttLib import TTFont
        from fontTools.varLib.instancer import instantiateVariableFont
        instantiateVariableFont(TTFont(os.path.join(ROOT, "fonts", src)), {"wght": wght}, updateFontNames=True).save(out)
    return out


BOLD = _inst("Montserrat-Italic-VariableFont_wght.ttf", 700)
LIGHT = _inst("Montserrat-Italic-VariableFont_wght.ttf", 300)

W, H, FPS = 1080, 1920, 30
DARK, BROWN, ROSE, MAUVE, BLUSH = (47, 6, 0), (130, 93, 77), (197, 162, 156), (197, 176, 173), (247, 223, 221)
WHITE = (255, 255, 255)
PAPER = (251, 244, 243)
SAFE = dict(x0=70, x1=930, y0=270, y1=1480)      # Instagram Reels safe zone
CX = 500
MAXW = 860

# ---------------------------------------------------------------- timeline
_TL = json.load(open(os.path.join(BUILD, "sections.json")))["sections"]
WORDS = [dict(w=w["w"].strip(), s=w["s"], e=w["e"])
         for seg in json.load(open(os.path.join(BUILD, "voice16.json"))) for w in seg["words"]]
DUR = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                     "-of", "csv=p=0", os.path.join(BUILD, "base.mov")]).decode())
NF = int(DUR * FPS)


def wt(word, after=0.0):
    return next(w["s"] for w in WORDS if w["s"] >= after and w["w"].lower().strip(".,?!«»").startswith(word))


B0, K0, L0, H0, F0 = (_TL[k][0] for k in ("bio", "botox", "lum", "home", "final"))
T_INS = wt("точно") - 0.15
T_CTA = wt("консультац", F0)
T_AI = B0 + 2.8                                   # bio: paper card -> full AI clip

# scene: (start, end, kind, params). kind: full (doctor full screen), paper (doctor in a card), ai (full AI clip)
SC = [
    (0.0, T_INS, "full", dict(z0=1.10, z1=1.0, id="hook")),
    (T_INS, B0, "paper", dict(id="intro", card=(380, 1060, 450, 620, -4))),
    (B0, T_AI, "paper", dict(id="bio", card=(360, 905, 450, 640, -4))),
    (T_AI, K0, "full", dict(z0=1.25, z1=1.5, id="bio_ai")),     # v14: injection insert, then a close-up of her own glowing skin
    (K0, L0, "full", dict(z0=1.0, z1=1.07, id="botox")),
    (L0, H0, "paper", dict(id="lum", card=(360, 905, 450, 640, -4))),
    (H0, F0, "full", dict(z0=1.0, z1=1.06, id="home")),
    (F0, DUR + 1, "full", dict(z0=1.06, z1=1.12, id="final")),        # v11: doctor full screen, slow push in
]
FACE = (520, 520)
MORPH = 0.5
XF = 0.4

# headings, pills (accent word appears when it is said), stickers
HEAD = {"bio": ("01", "биоревитализация"), "botox": ("02", "ботулинотерапия"),
        "lum": ("03", "фототерапия Lumecca"), "home": ("04", "домашний уход")}
PILLS = {"bio_ai": ("сияние кожи", wt("сияла", B0)), "botox": ("по показаниям", wt("показаниям", K0)),
         "lum": ("ровный тон", wt("ровного", L0)), "home": ("строго по показаниям", wt("строго", H0))}

# typed speech: per scene where and how
TYPE = {"intro": dict(y=440, size=62, col=DARK, maxch=90, maxw=820),
        "bio": dict(y=1385, size=48, col=DARK, maxch=34, maxw=820),
        "bio_ai": dict(y=1385, size=52, col=WHITE, maxch=34, maxw=820),
        "botox": dict(y=1385, size=52, col=WHITE, maxch=34, maxw=820),
        "lum": dict(y=1385, size=48, col=DARK, maxch=34, maxw=820),
        "home": dict(y=1385, size=52, col=WHITE, maxch=34, maxw=820)}
FIX = {"бюре": "биоревитализации", "-витализации": "", "халёной.": "холёной", "ботокс,": "ботокс",
       "верхний": "в верхней", "третий": "трети", "люмека,": "Lumecca,", "из": "и"}


def scene_at(t):
    for i, s in enumerate(SC):
        if s[0] <= t < s[1]: return i
    return len(SC) - 1


def build_chunks():
    toks = []
    for w in WORDS:
        x = w["w"].lower(); x = FIX.get(x, x)
        if x == "": continue
        if x.startswith("-") and toks: toks[-1]["w"] += x; continue
        toks.append(dict(w=x.rstrip("."), s=w["s"], e=w["e"], end=x.endswith((".", "?", "!")), sc=SC[scene_at(w["s"] + 0.01)][3]["id"]))
    chunks, cur = [], []
    for k in toks:
        if k["sc"] not in TYPE: continue
        cfg = TYPE[k["sc"]]
        if cur and (cur[-1]["sc"] != k["sc"] or len(" ".join(x["w"] for x in cur + [k])) > cfg["maxch"]
                    or (cfg["maxch"] < 60 and k["s"] - cur[-1]["e"] > 0.5)):
            chunks.append(cur); cur = []
        cur.append(k)
        if k["end"]: chunks.append(cur); cur = []
    if cur: chunks.append(cur)
    out = []
    for i, c in enumerate(chunks):
        sc_end = SC[scene_at(c[0]["s"] + 0.01)][1]
        e = sc_end - 0.05
        if i + 1 < len(chunks) and chunks[i + 1][0]["sc"] == c[0]["sc"]: e = chunks[i + 1][0]["s"] - 0.05
        out.append(dict(a=c[0]["s"] - 0.05, b=e, words=c, sc=c[0]["sc"]))
    return out


CHUNKS = build_chunks()

# ---------------------------------------------------------------- drawing helpers
_fc = {}


def F(p, s):
    if (p, s) not in _fc: _fc[(p, s)] = ImageFont.truetype(p, s)
    return _fc[(p, s)]


def text_img(s, path, size, color):
    f = F(path, size); asc, desc = f.getmetrics()
    im = Image.new("RGBA", (int(f.getlength(s)) + size // 3 + 8, asc + desc + size // 6), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((4, 0), s, font=f, fill=color)
    return im


def fit(s, path, maxw, size, color):
    im = text_img(s, path, size, color)
    while im.width > maxw and size > 20: size -= 2; im = text_img(s, path, size, color)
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


def halo(im): return shadowed(im, blur=8, off=(0, 2), a=0.55, col=(0, 0, 0))


def ghost(im, r=7, a=0.35, off=(10, 8)):
    """blurred duplicate behind the type, like the reference's ghost headlines"""
    pad = r * 3
    out = Image.new("RGBA", (im.width + pad * 2 + off[0], im.height + pad * 2 + off[1]), (0, 0, 0, 0))
    g = Image.new("RGBA", out.size, (0, 0, 0, 0)); g.alpha_composite(im, (pad + off[0], pad + off[1]))
    g = g.filter(ImageFilter.GaussianBlur(r)); g.putalpha(g.getchannel("A").point(lambda v: int(v * a)))
    out.alpha_composite(g); out.alpha_composite(im, (pad, pad))
    return out


def pill(s, size=50, fg=DARK, bg=ROSE, angle=-4, shadow=True):
    t = text_img(s, BOLD, size, fg)
    px, py = 34, 14
    w, h = t.width + px * 2, int(size * 1.25) + py * 2
    b = Image.new("RGBA", (w * 4, h * 4), (0, 0, 0, 0))
    ImageDraw.Draw(b).rounded_rectangle((0, 0, w * 4 - 1, h * 4 - 1), h * 2, fill=bg + (255,))
    b = b.resize((w, h), Image.LANCZOS)
    b.alpha_composite(t, (px - 4, (h - t.height) // 2 + size // 14))
    b = b.rotate(angle, Image.BICUBIC, expand=True)
    return shadowed(b, 14, (0, 8), 0.25) if shadow else b


def paste(dst, img, cx, cy, scale=1.0, alpha=1.0):
    if alpha <= 0.003 or scale <= 0.01: return
    if abs(scale - 1) > 0.002:
        img = img.resize((max(1, int(img.width * scale)), max(1, int(img.height * scale))), Image.BILINEAR)
    if alpha < 0.999:
        img = img.copy(); img.putalpha(img.getchannel("A").point(lambda v: int(v * alpha)))
    x, y = int(cx - img.width / 2), int(cy - img.height / 2)
    x0, y0 = max(0, x), max(0, y); x1, y1 = min(W, x + img.width), min(H, y + img.height)
    if x1 <= x0 or y1 <= y0: return
    dst.alpha_composite(img.crop((x0 - x, y0 - y, x1 - x, y1 - y)), (x0, y0))


def cl(p): return min(max(p, 0.0), 1.0)
def ease(p): p = cl(p); return 1 - (1 - p) ** 3
def inout(p): p = cl(p); return p * p * (3 - 2 * p)
def pop(p, c=1.6): p = cl(p); return 1 + (c + 1) * (p - 1) ** 3 + c * (p - 1) ** 2


def life(t, a, b, fi=0.4, fo=0.3):
    if t < a or t > b: return 0.0
    return min(ease((t - a) / fi), ease((b - t) / fo))


# ---------------------------------------------------------------- assets
print("loading assets", flush=True)


def scaled(im, m):
    s = m / max(im.size); return im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)


STK_RAW = {k: Image.open(os.path.join(MAT, k + ".png")).convert("RGBA") for k in ("p1", "p2", "p3", "p4")}
STK_BIG = shadowed(scaled(STK_RAW["p1"], 470).rotate(6, Image.BICUBIC, expand=True), 24, (0, 18), 0.28)
STK_ICON = {k: shadowed(scaled(im, 250).rotate(a, Image.BICUBIC, expand=True), 14, (0, 10), 0.25)
            for (k, im), a in zip(STK_RAW.items(), (6, 8, -7, 7))}


def read_frames(path, n=None):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    i = 0
    while n is None or i < n:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3: break
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3); i += 1
    p.stdout.close(); p.kill(); p.wait()


AI = [Image.fromarray(f.copy()) for f in read_frames(os.path.join(BUILD, "ai1080.mp4"))]
AIFPS = 24.0

# v13: the doctor's real footage (client's DSCF clips, pre-cut to 1080x1920/30 as BUILD/pr_*.mp4), each used once:
#   1433 the doctor at work (mask), 0547 device procedure from above (light flash), 0263 injection,
#   9237 biorevitalization injection in the hand, 1497 device procedure on the face, 1435 product applied with a brush.
PR = {k: [Image.fromarray(f.copy()) for f in read_frames(os.path.join(BUILD, f"pr_{k}.mp4"))]
      for k in ("0263", "9237", "1497", "1433", "0547", "1435")}
# full-screen inserts (from, to, clip, clip offset). The reel opens on the doctor's face; first cut only after 3 s.
INSERTS = [(3.15, 4.45, "1433", 0.3),                      # «я приняла уже более…» — the doctor at work
           (4.45, 5.60, "0547", 0.4),                      # «…десяти тысяч пациентов» — procedure, light flash
           (T_AI, wt("сияла", B0) - 0.1, "0263", 0.5),     # «с пептидным комплексом» — injection, then the AI glow
           (H0, H0 + 1.9, "1435", 0.5)]                    # «грамотный домашний уход с активами» — product on the skin
DISS = 0.25


def pr_frame(k, sec): return PR[k][min(max(int(sec * FPS), 0), len(PR[k]) - 1)]


def fit_box(w, h, sw=W, sh=H):
    """centred source box of the card's aspect inside a 1080x1920 frame"""
    if w / h > sw / sh: bh = sw * h / w; return (0, (sh - bh) / 2, sw, (sh + bh) / 2)
    bw = sh * w / h; return ((sw - bw) / 2, 0, (sw + bw) / 2, sh)


def side_card(dst, img, lt, d, cx, cy, w, h, ang):
    q = cl((lt - 0.35) / 0.5)
    if q <= 0: return
    sc_ = pop(q, 1.0)
    s = dict(cx=cx, cy=cy + 4 * math.sin(lt * 1.4 + 1), w=w * sc_, h=h * sc_, a=ang, r=CARD_R, box=fit_box(w, h))
    draw_card(dst, img, s, ease(q / 0.4) * ease((d - lt) / 0.3))


def ai_frame(sec): return AI[min(max(int(sec * AIFPS), 0), len(AI) - 1)]


PAPER_IM = Image.new("RGBA", (W, H), PAPER + (255,))
_g = np.clip((np.arange(H) - 480) / 1300, 0, 1) ** 1.15 * 0.82          # black gradient under the text on video
SHADE = Image.new("RGBA", (W, H), (0, 0, 0, 0))
SHADE.putalpha(Image.fromarray((np.repeat(_g[:, None], W, 1) * 255).astype(np.uint8)))

CIRC_D = 300
_m = Image.new("L", (CIRC_D * 4, CIRC_D * 4), 0)
ImageDraw.Draw(_m).ellipse((0, 0, CIRC_D * 4 - 1, CIRC_D * 4 - 1), fill=255)
CMASK = _m.resize((CIRC_D, CIRC_D), Image.LANCZOS)
RING = Image.new("RGBA", (CIRC_D + 16, CIRC_D + 16), (0, 0, 0, 0))
_r = Image.new("L", (RING.width * 4, RING.height * 4), 0)
ImageDraw.Draw(_r).ellipse((0, 0, _r.width - 1, _r.height - 1), fill=255)
RING.paste(BLUSH + (255,), (0, 0), _r.resize(RING.size, Image.LANCZOS))
RING = shadowed(RING, blur=20, off=(0, 12), a=0.32)

# hook (accent on the number), redrawn in the italic style
HK_A = text_img("я приняла более", LIGHT, 58, WHITE)
HK_P = text_img("пациентов", LIGHT, 66, WHITE)
HK_1 = text_img("и вот какие процедуры", BOLD, 62, WHITE)
HK_2 = text_img("я выбираю", BOLD, 62, WHITE)
HK_PILL = pill("для собственного лица", 54, angle=-4)
HK_NUM = {}

# point headings: number with a ghost + name; dark on paper, white on video
HEAD_IM = {}
KIND = {s[3]["id"]: s[2] for s in SC}
for k, (n, name) in HEAD.items():
    on_paper = KIND[k] == "paper"
    col = DARK if on_paper else WHITE
    HEAD_IM[k] = (ghost(text_img(n, BOLD, 120, BROWN if on_paper else ROSE)), fit(name, BOLD, MAXW - 40, 72, col))
PILL_IM = {k: pill(s, 50, angle=(-5 if i % 2 == 0 else 4)) for i, (k, (s, _)) in enumerate(PILLS.items())}

Q1 = halo(text_img("а что из этого", LIGHT, 66, WHITE))
Q2 = halo(ghost(fit("нужно именно вам?", BOLD, MAXW - 40, 84, ROSE)))
CTA_A = halo(text_img("напишите", LIGHT, 58, WHITE))
CTA_P = pill("«консультация»", 64, angle=-4)
CARD_R = 30

# ---------------------------------------------------------------- doctor layer: full frame <-> card
FULL = dict(cx=W / 2, cy=H / 2, w=W, h=H, a=0.0, r=0.0)


def zoom_box(z):
    cw, ch = W / z, H / z
    x0 = min(max(FACE[0] - cw / 2, 0), W - cw); y0 = min(max(FACE[1] - ch / 2, 0), H - ch)
    return (x0, y0, x0 + cw, y0 + ch)


def card_box(w, h, ch=1280):
    cw = ch * w / h
    x0 = min(max(FACE[0] - cw / 2, 0), W - cw); y0 = min(max(FACE[1] - 0.40 * ch, 0), H - ch)
    return (x0, y0, x0 + cw, y0 + ch)


def state(i, lt):
    """where the doctor video sits in scene i at local time lt (None = not shown)"""
    a, b, kind, p = SC[i]
    if kind == "full":
        z = p["z0"] + (p["z1"] - p["z0"]) * inout(lt / (b - a))
        return dict(FULL, box=zoom_box(z))
    if kind == "paper":
        cx, cy, w, h, ang = p["card"]
        bob = 4 * math.sin(lt * 1.6)
        return dict(cx=cx, cy=cy + bob, w=w, h=h, a=ang, r=CARD_R, box=card_box(w, h))
    return None


def lerp_state(s0, s1, k):
    out = {q: s0[q] + (s1[q] - s0[q]) * k for q in ("cx", "cy", "w", "h", "a", "r")}
    out["box"] = tuple(s0["box"][j] + (s1["box"][j] - s0["box"][j]) * k for j in range(4))
    return out


def doc_state(i, lt):
    s = state(i, lt)
    if s is None or i == 0 or lt >= MORPH: return s, 1.0
    prev = state(i - 1, SC[i - 1][1] - SC[i - 1][0])
    if prev is None: return s, 1.0
    k = inout(lt / MORPH)
    return lerp_state(prev, s, k), k


_mask_cache = {}


def round_mask(w, h, r):
    key = (w, h, int(r))
    if key not in _mask_cache:
        m = Image.new("L", (w * 2, h * 2), 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, w * 2 - 1, h * 2 - 1), int(r * 2), fill=255)
        _mask_cache[key] = m.resize((w, h), Image.LANCZOS)
        if len(_mask_cache) > 60: _mask_cache.pop(next(iter(_mask_cache)))
    return _mask_cache[key]


def draw_card(dst, src, s, alpha=1.0, shadow=True):
    w, h = int(round(s["w"])), int(round(s["h"]))
    if w >= W - 1 and abs(s["a"]) < 0.01:
        dst.alpha_composite(src.resize((W, H), Image.BILINEAR, box=s["box"]).convert("RGBA")); return
    im = src.resize((w, h), Image.BILINEAR, box=s["box"]).convert("RGBA")
    if s["r"] > 0.5: im.putalpha(round_mask(w, h, s["r"]))
    if abs(s["a"]) > 0.01: im = im.rotate(s["a"], Image.BILINEAR, expand=True)
    if shadow:
        small = Image.new("RGBA", (im.width // 4 + 30, im.height // 4 + 30), (0, 0, 0, 0))
        a = im.getchannel("A").resize((im.width // 4, im.height // 4))
        sh = Image.new("L", small.size, 0); sh.paste(a, (15, 18))
        sh = sh.filter(ImageFilter.GaussianBlur(7)).point(lambda v: int(v * 0.30)).resize(
            ((im.width // 4 + 30) * 4, (im.height // 4 + 30) * 4), Image.BILINEAR)
        shl = Image.new("RGBA", sh.size, DARK + (0,)); shl.putalpha(sh)
        paste(dst, shl, s["cx"], s["cy"], 1.0, alpha)
    paste(dst, im, s["cx"], s["cy"], 1.0, alpha)


# ---------------------------------------------------------------- typed speech
_wc = {}


def word_img(w, size, col):
    k = (w, size, col)
    if k not in _wc:
        im = text_img(w, LIGHT, size, col)
        _wc[k] = halo(im) if col == WHITE else im
    return _wc[k]


def layout(ch):
    if "lay" in ch: return ch["lay"]
    cfg = TYPE[ch["sc"]]; f = F(LIGHT, cfg["size"]); sp = f.getlength(" ")
    lines, cur, cw = [], [], 0.0
    for w in ch["words"]:
        lw = f.getlength(w["w"])
        if cur and cw + sp + lw > cfg["maxw"]: lines.append((cur, cw)); cur, cw = [], 0.0
        cw = cw + (sp if cur else 0) + lw; cur.append(w)
    lines.append((cur, cw))
    lh = cfg["size"] * 1.28; y0 = cfg["y"] - lh * len(lines) / 2
    pos = []
    for j, (ws, lw) in enumerate(lines):
        x = CX - lw / 2
        for w in ws:
            pos.append((w, x, y0 + lh * j)); x += f.getlength(w["w"]) + sp
    ch["lay"] = (pos, cfg)
    return ch["lay"]


def typed(dst, t):
    for ch in CHUNKS:
        if not (ch["a"] <= t < ch["b"]): continue
        pos, cfg = layout(ch)
        fade_out = ease((ch["b"] - t) / 0.2) if SC[scene_at(t)][1] - ch["b"] < 0.1 else 1.0
        last = None
        for w, x, y in pos:
            if t < w["s"] - 0.04: break
            im = word_img(w["w"], cfg["size"], cfg["col"])
            pad = (im.width - text_img(w["w"], LIGHT, cfg["size"], cfg["col"]).width) // 2 if cfg["col"] == WHITE else 0
            paste(dst, im, x - 4 - pad + im.width / 2, y - pad + im.height / 2, 1.0, fade_out * ease((t - w["s"] + 0.04) / 0.1))
            last = (w, x, y)
        if last and (t * 2.2) % 1 < 0.6:
            w, x, y = last
            cur = word_img("_", cfg["size"], cfg["col"])
            fx = F(LIGHT, cfg["size"]).getlength(w["w"]) + 6
            paste(dst, cur, x + fx + cur.width / 2 - 4, y + cur.height / 2 - (8 if cfg["col"] == WHITE else 0), 1.0, fade_out)
        return


# ---------------------------------------------------------------- scene overlays
def hook(dst, t):
    a = life(t, 0.2, T_INS, 0.45, 0.3)
    if a <= 0: return
    lt = t - 0.2
    paste(dst, halo(HK_A), CX, 770, 1.0, a * ease(lt / 0.4))
    p = ease((lt - 0.15) / 0.8)
    v = 10000 if p >= 1 else int(round(10000 * p / 100) * 100)
    if v not in HK_NUM: HK_NUM[v] = halo(ghost(text_img(f"{v:,}".replace(",", " ") + "+", BOLD, 172, ROSE)))
    paste(dst, HK_NUM[v], CX + 6, 912, 1.06 - 0.06 * ease((lt - 0.15) / 0.6), a * ease((lt - 0.1) / 0.35))
    paste(dst, halo(HK_P), CX, 1058, 1.0, a * ease((lt - 0.5) / 0.4))
    for k, im in enumerate((HK_1, HK_2)):
        q = ease((lt - 0.9 - 0.2 * k) / 0.45)
        paste(dst, halo(im), CX, 1162 + 76 * k + 12 * (1 - q), 1.0, a * q)
    q = cl((lt - 1.5) / 0.45)
    paste(dst, HK_PILL, CX + 10, 1330, pop(q) if q > 0 else 0, a * ease(q / 0.4))


def heading(dst, key, lt, d, y):
    a = life(lt, 0.25, d, 0.45, 0.3)
    if a <= 0: return
    num, name = HEAD_IM[key]
    on_video = KIND[key] != "paper"
    q = ease((lt - 0.25) / 0.5)
    paste(dst, halo(num) if on_video else num, CX, y + 16 * (1 - q), 1.0, a * q)
    q2 = ease((lt - 0.45) / 0.5)
    paste(dst, halo(name) if on_video else name, CX, y + 112 + 16 * (1 - q2), 1.0, a * q2)


def pill_at(dst, key, t, x, y, end):
    s, t0 = PILLS[key]
    q = cl((t - t0) / 0.45)
    if q <= 0: return
    paste(dst, PILL_IM[key], x, y, pop(q), ease(q / 0.4) * ease((end - t) / 0.3))


def sticker(dst, img, x, y, lt, t0, d, glow=False):
    q = cl((lt - t0) / 0.5)
    if q <= 0: return
    a = ease(q / 0.4) * ease((d - lt) / 0.3)
    yy = y + 8 * math.sin(lt * 2.0)
    paste(dst, img, x, yy, pop(q, 1.2), a)
    if glow and lt > t0 + 0.6:
        ph = ((lt - t0 - 0.6) / 1.4) % 1.0; g = max(0.0, 1 - ph / 0.6) ** 2
        if g > 0.01:
            gl = Image.new("RGBA", (W, H), (0, 0, 0, 0)); r = 80 + 150 * (1 - g)
            gx, gy = x + 60, yy - 70
            ImageDraw.Draw(gl).ellipse((gx - r, gy - r, gx + r, gy + r), fill=(255, 250, 240, int(140 * g * a)))
            dst.alpha_composite(gl.filter(ImageFilter.GaussianBlur(45)))


def circle(dst, fr, lt, d, c):
    a = ease((lt - 0.3) / 0.5) * ease((d - lt) / 0.3)
    if a <= 0.01: return
    side = 760; x0, y0 = FACE[0] - side // 2, FACE[1] - side // 2 + 20
    face = fr.resize((CIRC_D, CIRC_D), Image.BILINEAR, box=(x0, y0, x0 + side, y0 + side)).convert("RGBA")
    face.putalpha(CMASK)
    s = 0.92 + 0.08 * ease((lt - 0.3) / 0.5); cy = c[1] + 5 * math.sin(lt * 2.0)
    paste(dst, RING, c[0], cy + 4, s, a); paste(dst, face, c[0], cy, s, a)


_SH = {}


def sheen(dst, lt):
    """«кожа сияла»: one soft diagonal light sweep over her face plus a few twinkles"""
    if lt <= 0: return
    if not _SH:
        band = Image.new("L", (W, H), 0); d = ImageDraw.Draw(band)
        d.polygon([(-200, 0), (60, 0), (-140, H), (-400, H)], fill=150)
        _SH["band"] = band.filter(ImageFilter.GaussianBlur(70))
    x = -300 + 1700 * inout(lt / 1.3)
    if lt < 1.4:
        a = _SH["band"].transform((W, H), Image.AFFINE, (1, 0, -x, 0, 1, 0)).point(lambda v: int(v * 0.55 * ease((1.4 - lt) / 0.4)))
        lay = Image.new("RGBA", (W, H), (255, 246, 240, 0)); lay.putalpha(a); dst.alpha_composite(lay)
    d = ImageDraw.Draw(dst, "RGBA")
    for k, (sx, sy, ph) in enumerate([(330, 640, 0.0), (650, 590, 0.35), (520, 860, 0.7), (720, 800, 1.0)]):
        g = math.sin(cl((lt - ph) / 0.7) * math.pi)
        if g <= 0.02: continue
        r = 26 * g; al = int(230 * g)
        d.polygon([(sx, sy - r), (sx + r * 0.22, sy - r * 0.22), (sx + r, sy), (sx + r * 0.22, sy + r * 0.22),
                   (sx, sy + r), (sx - r * 0.22, sy + r * 0.22), (sx - r, sy), (sx - r * 0.22, sy - r * 0.22)], fill=(255, 250, 245, al))


def overlays(dst, i, t, fr):
    a, b, kind, p = SC[i]; lt, d = t - a, b - a; sid = p["id"]
    if sid == "hook":
        hook(dst, t)
    elif sid == "intro":
        side_card(dst, pr_frame("1497", 1.0 + lt), lt, d, 710, 1000, 380, 540, 6)     # device procedure
    elif sid in ("bio", "lum"):
        heading(dst, sid, lt, d, 345)
        if sid == "bio": side_card(dst, pr_frame("9237", 0.3 + lt), lt, d, 705, 985, 380, 540, 5)   # biorevitalization injection
        else: sticker(dst, STK_BIG, 700, 930, lt, 0.7, d, glow=True)
    elif sid == "bio_ai":
        sheen(dst, t - (wt("сияла", B0) - 0.1))
    elif sid in ("botox", "home"):
        heading(dst, sid, lt, d, 1000)
        sticker(dst, STK_ICON["p3" if sid == "botox" else "p4"], 790, 830, lt, 0.9, d)
    elif sid == "final":
        al = ease((lt - 0.3) / 0.45)
        paste(dst, Q1, CX, 1000 + 14 * (1 - al), 1.0, al)
        al2 = ease((lt - 0.55) / 0.45)
        paste(dst, Q2, CX + 10, 1095 + 14 * (1 - al2), 1.0, al2)
        l3 = t - T_CTA
        if l3 > 0:
            paste(dst, CTA_A, CX, 1235, 1.0, ease(l3 / 0.4))
            q = cl((l3 - 0.2) / 0.45)
            paste(dst, CTA_P, CX + 10, 1340, (pop(q) if q > 0 else 0) * (1 + 0.015 * math.sin(l3 * 3)), ease(q / 0.4))
    if sid in PILLS:
        x, y = {"bio_ai": (440, 1225), "botox": (560, 1225), "lum": (640, 1235), "home": (520, 1225)}[sid]
        pill_at(dst, sid, t, x, y, b)


# ---------------------------------------------------------------- frame
def _ins(t, fr):
    c = next((c for c in INSERTS if c[0] <= t < c[1]), None)
    return (pr_frame(c[2], c[3] + t - c[0]), c) if c else (fr, None)


def insert_src(t, fr):
    """frame source at t: an insert clip or the doctor (fr); short dissolve after each insert boundary"""
    cur, c = _ins(t, fr)
    for b in sorted({x for c_ in INSERTS for x in c_[:2]}):
        if 0 <= t - b < DISS and all(abs(b - sc[0]) > 0.01 for sc in SC):     # scene starts have their own transition
            pc = next((c_ for c_ in INSERTS if c_[0] < b <= c_[1]), None)        # what was on screen before b
            prev = pr_frame(pc[2], pc[3] + t - pc[0]) if pc else fr
            if prev is cur: return cur
            return Image.blend(prev, cur, inout((t - b) / DISS))
    return cur


def render_scene(i, t, fr):
    a, b, kind, p = SC[i]; lt = t - a
    if kind == "ai":
        base = ai_frame(p["start"] + lt * p["speed"]).resize((W, H), Image.BILINEAR, box=zoom_box(1.03 + 0.05 * lt / (b - a)))
        dst = insert_src(t, base).convert("RGBA")
        dst.alpha_composite(SHADE)
    else:
        dst = PAPER_IM.copy()
        s, k = doc_state(i, lt)
        if kind == "full" and i > 0 and SC[i - 1][2] == "full": k = 1.0      # full -> full: no morph, shade stays
        full = kind == "full" and k >= 0.999
        src = insert_src(t, fr)
        draw_card(dst, src, s if src is fr else dict(s, box=(0, 0, W, H)), shadow=not full)
        if kind == "full": dst.alpha_composite(SHADE if k >= 0.999 else Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 0)), SHADE, k))
    overlays(dst, i, t, fr)
    typed(dst, t)
    return dst


def needs_xfade(i):
    if i == 0: return False
    return SC[i][2] == "ai" or SC[i - 1][2] == "ai"


def frame(n, fr):
    t = n / FPS; fr = Image.fromarray(fr)
    i = scene_at(t); lt = t - SC[i][0]
    im = render_scene(i, t, fr)
    if needs_xfade(i) and lt < XF:
        im = Image.blend(render_scene(i - 1, t, fr), im, inout(lt / XF))
    return im.convert("RGB")


# ---------------------------------------------------------------- audio
SR = 48000


def load_wav(p):
    w = wave.open(p); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    a = a.reshape(-1, w.getnchannels()).mean(1); assert w.getframerate() == SR, p
    return a


def mix_audio(path):
    n = int((DUR + 0.2) * SR)
    voice = load_wav(os.path.join(BUILD, "voice.wav"))[:n]
    rms = np.sqrt(np.mean(voice[np.abs(voice) > 0.01] ** 2)); voice = voice * (0.12 / rms)
    trk = np.zeros(n, np.float32); trk[:len(voice)] += voice
    sfx = {k: load_wav(os.path.join(BUILD, f"sfx_{k}.wav")) for k in ("title", "futon", "tictac", "card", "ratchet")}
    sfx = {k: v / max(np.abs(v).max(), 1e-6) for k, v in sfx.items()}

    def put(k, t, g):
        i = int(max(0.0, t) * SR); seg = trk[i:i + len(sfx[k])]; seg += sfx[k][:len(seg)] * g

    put("title", 0.2, 0.32)                     # hook headline
    put("tictac", 0.32, 0.22)                   # 10 000+ counting
    put("card", 1.7, 0.26)                      # «для собственного лица» pill
    for a, b, kind, p in SC[1:]:
        if p["id"] != "final": put("futon", a - 0.12, 0.28)     # card shrink / expand, scene changes
    for s, t0 in PILLS.values(): put("card", t0, 0.26)            # accent pills
    put("ratchet", T_CTA + 0.2, 0.28)           # «консультация»
    pk = np.abs(trk).max(); trk = trk * (0.95 / pk) if pk > 0.95 else trk
    st = np.repeat((trk * 32767).astype(np.int16)[:, None], 2, 1)
    w = wave.open(path, "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(st.tobytes()); w.close()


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
