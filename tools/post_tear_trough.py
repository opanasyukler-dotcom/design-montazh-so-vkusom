"""Carousel 'Мешки под глазами или дефицит объёма?' (1080x1350, 8 slides).

Brand post style: navy, powder Bebas headlines, thin Montserrat, ANNA TVAURI mark.
All text and layout are on screen from the first frame; only the visual explanation animates
(contours draw, zones pulse, the after photo wipes in) and then stays. Slides without a visual
explanation are static JPGs.

Patient: ДО = robe photos (IMG_1827-1829), ПОСЛЕ = tee photos (IMG_1824-1826).
Eye bands are aligned by the pupils (similarity transform), so ДО and ПОСЛЕ match 1:1.

usage: python3 post_tear_trough.py MATERIALS_DIR OUT_DIR [slide numbers...]
"""
import os, sys, math, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageOps, ImageFilter

SRC, OUT = sys.argv[1:3]
ONLY = {int(a) for a in sys.argv[3:]}
sys.argv = [sys.argv[0], os.path.join(SRC, "IMG_1828.JPG"), OUT]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import surgeon_style as ss  # noqa: E402
from surgeon_style import Slide, bebas, mont, logo, vshade, POWDER, NAVY, DEEP, WHITE, INK, S  # noqa: E402

W, H, FPS, TOTAL, HOLD = 1080, 1350, 30, 8, 3.0
BEFORE, AFTER, SURGEON = "IMG_1828.JPG", "IMG_1826.JPG", "DSC00891.JPG"
# pupils (source px) and the tear-trough / bulge landmarks of each eye (source px)
PUP = {BEFORE: ((822, 1612), (1175, 1612)), AFTER: ((885, 1410), (1181, 1397))}
TROUGH_B = {"L": [(900, 1645), (885, 1690), (858, 1722), (815, 1738), (770, 1735)], "R": [(1097, 1645), (1112, 1690), (1139, 1722), (1182, 1738), (1227, 1735)]}
BULGE_B = {"L": (838, 1676, 70, 32), "R": (1160, 1676, 70, 32)}
TROUGH_A = {"L": [(950, 1438), (938, 1475), (915, 1502), (879, 1516), (841, 1513)], "R": [(1116, 1425), (1128, 1462), (1151, 1489), (1187, 1503), (1225, 1500)]}
_cache = {}


def photo(name):
    if name not in _cache:
        im = ImageOps.exif_transpose(Image.open(os.path.join(SRC, name))).convert("RGB")
        _cache[name] = im
    return _cache[name]


# ------------------------------------------------------------------ eye bands
def sim(p1, p2, q1, q2):
    """similarity transform taking p1->q1, p2->q2 (2x3)"""
    p1, p2, q1, q2 = map(np.float64, (p1, p2, q1, q2))
    dp, dq = p2 - p1, q2 - q1
    s = np.linalg.norm(dq) / np.linalg.norm(dp); a = math.atan2(dq[1], dq[0]) - math.atan2(dp[1], dp[0])
    c, si = s * math.cos(a), s * math.sin(a)
    M = np.array([[c, -si, 0], [si, c, 0]]); M[:, 2] = q1 - M[:, :2] @ p1
    return M


def band(name, w, h, pl, pr, ss_=1):
    """crop w x h where the pupils land on pl / pr (band coordinates)"""
    M = sim(*PUP[name], pl, pr)
    img = cv2.warpAffine(np.asarray(photo(name)), M * np.array([[ss_], [ss_]]), (w * ss_, h * ss_), flags=cv2.INTER_LANCZOS4)
    return Image.fromarray(img), M


def apply(M, pts, box):
    return [(box[0] + M[0, 0] * x + M[0, 1] * y + M[0, 2], box[1] + M[1, 0] * x + M[1, 1] * y + M[1, 2]) for x, y in pts]


# ------------------------------------------------------------------ animation
class El:
    def __init__(self, rgba, t0=0.0, kind="fade", d=0.6, pulse=False):
        bb = rgba.getbbox() or (0, 0, 1, 1)
        self.x, self.y = bb[0], bb[1]
        a = np.asarray(rgba.crop(bb)).astype(np.float32) / 255
        self.rgb = a[..., :3] * a[..., 3:]; self.a = a[..., 3:]
        self.t0, self.kind, self.d, self.pulse = t0, kind, d, pulse

    def draw(self, fr, t):
        p = (t - self.t0) / self.d
        if p <= 0: return
        e = 1 - (1 - min(p, 1)) ** 3; rgb, a, x, y, k = self.rgb, self.a, self.x, self.y, 1.0
        if self.kind == "fade": k = e
        elif self.kind == "wipe": cut = max(1, int(a.shape[1] * e)); rgb, a = rgb[:, :cut], a[:, :cut]
        elif self.kind == "down": cut = max(1, int(a.shape[0] * e)); rgb, a = rgb[:cut], a[:cut]
        elif self.kind == "wipe_r":   # right-to-left reveal
            cut = max(1, int(a.shape[1] * e)); rgb, a = rgb[:, -cut:], a[:, -cut:]; x += self.a.shape[1] - cut
        if self.pulse and 0 < t - self.t0 - self.d < 3.2:
            k *= 0.7 + 0.3 * math.cos((t - self.t0 - self.d) * 2 * math.pi / 1.6)
        h, w = a.shape[:2]
        x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
        if x1 <= x0 or y1 <= y0: return
        s_ = (slice(y0 - y, y1 - y), slice(x0 - x, x1 - x)); d = fr[y0:y1, x0:x1]
        d *= 1 - a[s_] * k; d += rgb[s_] * k


def layer(fn):
    sl = Slide(W, H, Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))); fn(sl)
    return sl.im.resize((W, H), Image.LANCZOS)


def E(fn, t0, kind="fade", d=0.7, pulse=False):
    return El(layer(fn), t0, kind, d, pulse)


def base_navy():
    sl = Slide(W, H); sl.rrect((0, 0, W, H), 0, NAVY); vshade(sl, 0, H, 0.0, 0.5, DEEP); return sl


def chrome(sl, n):
    logo(sl, 84)
    sl.text((W - 80, 1306), f"{n:02d} / {TOTAL:02d}", mont(24, 400), WHITE, "rs", a=170, spacing=2)


def save_static(sl, n):
    chrome(sl, n); sl.save(f"{n:02d}.jpg"); print("done", n, flush=True)


def render(n, sl, els, dur):
    """sl already holds EVERYTHING static (text, photos); els are only the visual explanation"""
    chrome(sl, n)
    base = np.asarray(sl.im.resize((W, H), Image.LANCZOS).convert("RGB")).astype(np.float32) / 255
    dur = max(dur, max(e.t0 + e.d + (3.2 if e.pulse else 0) for e in els)) + HOLD
    out = os.path.join(OUT, f"{n:02d}.mp4")
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                          "-i", "-", "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p",
                          "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    last = None
    for i in range(int(dur * FPS)):
        fr = base.copy(); t = i / FPS
        for e in els: e.draw(fr, t)
        last = (np.clip(fr, 0, 1) * 255).astype(np.uint8); p.stdin.write(last.tobytes())
    p.stdin.close(); p.wait()
    Image.fromarray(last).save(os.path.join(OUT, f"{n:02d}_last.jpg"), quality=92)
    print("done", n, flush=True)


# ------------------------------------------------------------------ drawing helpers
def wrap(text, f, width):
    out, line = [], ""
    for w in text.split():
        t = (line + " " + w).strip()
        if f.getlength(t) / S <= width or not line: line = t
        else: out.append(line); line = w
    return out + [line]


def para(sl, x, y, text, size=30, w=300, col=WHITE, width=920, lh=1.32, anchor="la"):
    f = mont(size, w); rows = wrap(text, f, width)
    for i, r in enumerate(rows): sl.text((x, y + i * size * lh), r, f, col, anchor)
    return y + len(rows) * size * lh


def card(sl, im, box, r=24):
    x0, y0, x1, y1 = [int(v) for v in box]; w, h = (x1 - x0) * S, (y1 - y0) * S
    m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), radius=r * S, fill=255)
    sl.shadow(box, r, 20, 120); sl.im.paste(im.resize((w, h), Image.LANCZOS), (x0 * S, y0 * S), m)


def pill(sl, x, y, text, bg, fg, size=23, w=500, anchor="lt"):
    f = mont(size, w); tw = f.getlength(text) / S; ph = size + 22
    if anchor == "mm": x, y = x - (tw + 32) / 2, y - ph / 2
    sl.rrect((x, y, x + tw + 32, y + ph), ph / 2, bg, 235); sl.text((x + 16, y + ph / 2), text, f, fg, "lm")


def smooth(pts, n=60):
    p = np.float32(pts); p = np.vstack([p[0], p, p[-1]]); out = []
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        for t in np.linspace(0, 1, max(2, n // (len(p) - 3)), endpoint=False):
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(p[-2]); return np.float32(out)


def stroke(sl, pts, col, w=3, dashed=False):
    p = smooth(pts)
    if dashed: sl.dashed(p, DEEP, w + 3, 10, 8, 110); sl.dashed(p, col, w, 10, 8, 255)
    else: sl.poly(p, DEEP, w + 3, 110); sl.poly(p, col, w)


def arrow_to(sl, a, b, col, bend=0.2, w=2.6):
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    path = ss.bez(a, (mx - (b[1] - a[1]) * bend, my + (b[0] - a[0]) * bend), b, n=40)[:-3]
    sl.poly(path, DEEP, w + 3.4, 110); sl.head(path, DEEP, w + 3.4, 16, 110); sl.poly(path, col, w); sl.head(path, col, w, 15)


def ellipse(sl, cx, cy, rx, ry, col, w=2.4, dashed=True):
    t = np.linspace(0, 2 * np.pi, 90); pts = np.stack([cx + rx * np.cos(t), cy + ry * np.sin(t)], 1)
    if dashed: sl.dashed(pts, DEEP, w + 3, 8, 7, 110); sl.dashed(pts, col, w, 8, 7, 255)
    else: sl.poly(pts, col, w)


def glow_band(sl, pts, col, width=26, a=150):
    g = Image.new("RGBA", sl.im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(g)
    p = smooth(pts); d.line([(x * S, y * S) for x, y in p], fill=col + (a,), width=int(width * S), joint="curve")
    sl.im.alpha_composite(g.filter(ImageFilter.GaussianBlur(8 * S)))


def swipe(sl, x, y, col=POWDER):
    for i in range(3):
        cx = x + i * 26; sl.poly([(cx, y - 13), (cx + 13, y), (cx, y + 13)], col, 2.4, 255 - i * 60)


def heart(sl, cx, cy, r, col=POWDER):
    t = np.linspace(0, 2 * np.pi, 120)
    xs = 16 * np.sin(t) ** 3; ys = -(13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t))
    sl.d.polygon([((cx + x * r / 16) * S, (cy + y * r / 16) * S) for x, y in zip(xs, ys)], fill=col + (255,))


def photo_bg(name, cx, cy, zoom=1.0, k=0.35, dark=0.25):
    im = photo(name); s = max(W * S / im.width, H * S / im.height) * zoom
    r = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    x, y = int((r.width - W * S) * cx), int((r.height - H * S) * cy); r = r.crop((x, y, x + W * S, y + H * S))
    a = np.asarray(r).astype(np.float32) / 255
    a = a * (1 - k) + np.float32(NAVY) / 255 * k * (0.4 + 0.6 * a.mean(2, keepdims=True) * 1.5)
    return Slide(W, H, Image.fromarray(np.clip(a * (1 - dark) * 255, 0, 255).astype(np.uint8)))


# ------------------------------------------------------------------ slides
def s1():
    sl = photo_bg(BEFORE, 0.5, 0.38, zoom=1.0, k=0.25, dark=0.1)
    vshade(sl, 0, 240, 0.6, 0.0, DEEP); vshade(sl, 700, 1120, 0.0, 0.94, DEEP)
    y = sl.lines((80, 800), ["ВЫ ДУМАЕТЕ, ЧТО У ВАС", "МЕШКИ ПОД ГЛАЗАМИ"], bebas(92), POWDER, lh=0.92)
    y = para(sl, 80, y + 12, "и поможет только блефаропластика", 36, 300, WHITE)
    y = para(sl, 80, y + 22, "А что, если вам, наоборот, не хватает объёма?", 36, 600, WHITE)
    sl.text((80, y + 30), "Листайте", mont(28, 400), POWDER); swipe(sl, 80 + mont(28, 400).getlength("Листайте") / S + 24, y + 47)
    save_static(sl, 1)


def bubble(sl, box, text, f, side):
    x0, y0, x1, y1 = box; r = 36
    sl.shadow(box, r, 14, 80); sl.rrect(box, r, POWDER, 245)
    tx = x0 + 44 if side == "l" else x1 - 44
    tail = [(tx - 6, y1 - 20), (tx + (-30 if side == "l" else 30), y1 + 16), (tx + (22 if side == "l" else -22), y1 - 4)]
    sl.d.polygon([(px * S, py * S) for px, py in tail], fill=POWDER + (245,))
    sl.text(((x0 + x1) / 2, (y0 + y1) / 2), text, f, INK, "mm")


def s2():
    sl = base_navy(); f = mont(38, 500)
    bubble(sl, (80, 200, 640, 300), "«Ты не выспалась?»", f, "l")
    bubble(sl, (400, 350, 1000, 450), "«У тебя всё хорошо?»", f, "r")
    bubble(sl, (80, 500, 820, 600), "«Ты какая-то уставшая сегодня»", f, "l")
    y = para(sl, 80, 720, "А вы прекрасно себя чувствуете, спите по 8 часов и совершенно не понимаете, почему лицо говорит об обратном.",
             36, 300, WHITE, 920)
    sl.poly([(82, y + 40), (200, y + 40)], POWDER, 2)
    sl.lines((80, y + 70), ["ЗНАКОМО?"], bebas(110), POWDER)
    save_static(sl, 2)


def eye_card(sl, name, box, pl, pr):
    bw, bh = box[2] - box[0], box[3] - box[1]
    im, M = band(name, bw * S, bh * S, (pl[0] * S, pl[1] * S), (pr[0] * S, pr[1] * S))
    card(sl, im, box)
    Mb = M.copy(); Mb /= S   # band px (supersampled) -> slide units
    return lambda pts: apply(Mb, pts, box)


def s3():
    sl = base_navy()
    y = sl.lines((80, 150), ["ВЫ ВИДИТЕ МЕШКИ ПОД ГЛАЗАМИ,", "А Я МОГУ УВИДЕТЬ", "ДЕФИЦИТ ОБЪЁМА"], bebas(84), POWDER, lh=0.92)
    y = para(sl, 80, y + 18, "Посмотрите внимательно на область под нижним веком.", 31, 500, WHITE)
    y = para(sl, 80, y + 10, "Иногда дело не столько в выпуклости, сколько в углублении рядом с ней, выраженной носослёзной борозде.",
             31, 300, WHITE)
    box = (60, int(y + 34), 1020, 1262)
    mp = eye_card(sl, BEFORE, box, (290, 150), (670, 150))
    pill(sl, box[0] + 16, box[1] + 16, "ДО", NAVY, WHITE, 24, 600)
    els = []
    def bulges(s):
        for k in ("L", "R"):
            cx, cy, rx, ry = BULGE_B[k]; (px, py), = mp([(cx, cy)]); sc = 380 / 353
            ellipse(s, px, py, rx * sc, ry * sc, WHITE)
        (lx, ly), = mp([BULGE_B["L"][:2]]); pill(s, lx - 230, ly - 150, "выпуклость", WHITE, NAVY, 22, 600)
        arrow_to(s, (lx - 120, ly - 100), (lx - 40, ly - 30), WHITE, 0.15)
    els.append(E(bulges, 0.6, "fade", 0.7))
    def trough(s):
        for k in ("L", "R"): stroke(s, mp(TROUGH_B[k]), POWDER, 4)
    els.append(E(trough, 1.8, "down", 1.2))
    def tlabel(s):
        (x, y_), = mp([TROUGH_B["R"][-1]]); pill(s, x - 120, y_ + 70, "носослёзная борозда", POWDER, NAVY, 22, 600)
        arrow_to(s, (x - 20, y_ + 70), (x - 6, y_ + 12), POWDER, -0.2)
    els.append(E(tlabel, 2.9, "fade", 0.6))
    render(3, sl, els, 5.0)


def s4():
    sl = base_navy()
    y = para(sl, 80, 160, "Из-за недостатка мягких тканей образуется тень, на фоне которой соседние ткани визуально кажутся более выпуклыми.",
             34, 300, WHITE, 920)
    y = para(sl, 80, y + 18, "Именно это может создавать эффект мешков под глазами.", 34, 600, POWDER, 920)
    box = (60, int(y + 40), 1020, 1262)
    # one eye, large: the left eye of the photo
    mp = eye_card(sl, BEFORE, box, (520, 210), (1260, 210))
    pill(sl, box[0] + 16, box[1] + 16, "ДО", NAVY, WHITE, 24, 600)
    els = []
    els.append(E(lambda s: glow_band(s, mp(TROUGH_B["L"]), DEEP, 24, 85), 0.6, "fade", 0.8, pulse=True))
    def shadow_lbl(s):
        (x, y_), = mp([TROUGH_B["L"][-1]]); pill(s, x - 60, y_ + 90, "тень от углубления", WHITE, NAVY, 23, 600)
        arrow_to(s, (x + 40, y_ + 90), (x + 30, y_ + 18), WHITE, 0.2)
    els.append(E(shadow_lbl, 1.2, "fade", 0.6))
    def bulge_lbl(s):
        cx, cy, rx, ry = BULGE_B["L"]; (px, py), = mp([(cx, cy)]); sc = 740 / 353
        ellipse(s, px, py - 6, rx * sc, ry * sc, POWDER)
        pill(s, px + 140, py - 170, "кажется выпуклым", POWDER, NAVY, 23, 600)
        arrow_to(s, (px + 190, py - 125), (px + 90, py - 40), POWDER, -0.2)
    els.append(E(bulge_lbl, 2.4, "fade", 0.7))
    render(4, sl, els, 5.0)


def profile(sl, ox, oy, kind, col=WHITE, w=4):
    """side view of the lower lid -> cheek: 'hernia' bulges out, 'hollow' dips in (x grows to the face front)"""
    ys = np.linspace(0, 360, 60)
    if kind == "hernia": xs = 60 * np.exp(-((ys - 110) / 55) ** 2)
    elif kind == "hollow": xs = -55 * np.exp(-((ys - 150) / 45) ** 2)
    elif kind == "deeper": xs = -95 * np.exp(-((ys - 140) / 55) ** 2)
    else: xs = np.zeros_like(ys)
    xs = xs + 25 * np.sin(ys / 360 * np.pi)          # cheek curve
    return [(ox + x, oy + y) for x, y in zip(xs, ys)]


def eye_icon(sl, cx, cy, col=WHITE):
    t = np.linspace(-1, 1, 40)
    sl.poly([(cx - 70 + 70 * (1 + v), cy - 26 * (1 - v * v)) for v in t], col, 2.4)
    sl.poly([(cx - 70 + 70 * (1 + v), cy + 18 * (1 - v * v)) for v in t], col, 2.4)
    sl.circle((cx, cy - 2), 15, col, 2.4)


def s5():
    sl = base_navy()
    y = sl.lines((80, 150), ["ВНЕШНЕ ПОХОЖИ,", "НО КОРРЕКЦИЯ СОВЕРШЕННО РАЗНАЯ"], bebas(80), POWDER, lh=0.92)
    cols = [(80, "Настоящие жировые грыжи", "Есть избыток выступающей жировой ткани, который создаёт выпуклость под нижним веком.", "hernia"),
            (560, "Так называемые ложные мешки", "Есть дефицит объёма, выраженное углубление и тень, которые создают впечатление припухлости.", "hollow")]
    top = int(y + 40)
    for x, t1, t2, kind in cols:
        sl.rrect((x - 10, top, x + 450, top + 560), 26, WHITE, 14, outline=POWDER, w=1.2)
        eye_icon(sl, x + 220, top + 70)
        sl.poly(profile(sl, x + 140, top + 120, "flat"), WHITE, 1.6, 90)   # faint reference line
        para(sl, x + 10, top + 600, t1, 30, 600, POWDER, 430)
        para(sl, x + 10, top + 600 + 90, t2, 26, 300, WHITE, 430, 1.3)
    els = []
    def draw_profiles(s):
        for x, _, _, kind in cols:
            p = profile(s, x + 140, top + 120, kind); stroke(s, p, POWDER, 4)
    els.append(E(draw_profiles, 0.5, "down", 1.4))
    def fills(s):
        g = Image.new("RGBA", s.im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(g)
        for x, _, _, kind in cols:
            p = profile(s, x + 140, top + 120, kind); flat = profile(s, x + 140, top + 120, "flat")
            colr = (247, 196, 208, 200) if kind == "hernia" else (5, 12, 24, 210)
            d.polygon([(px * S, py * S) for px, py in p] + [(px * S, py * S) for px, py in flat[::-1]], fill=colr)
        s.im.alpha_composite(g.filter(ImageFilter.GaussianBlur(2 * S)))
        pill(s, 80 + 260, top + 200, "избыток", POWDER, NAVY, 22, 600)
        pill(s, 560 + 250, top + 250, "углубление и тень", WHITE, NAVY, 22, 600)
    els.append(E(fills, 2.0, "fade", 0.8, pulse=True))
    para(sl, 80, 1190, "А иногда у одной пациентки сочетаются обе особенности.", 30, 500, WHITE)
    render(5, sl, els, 5.0)


def s6():
    sl = base_navy()
    y = sl.lines((80, 150), ["ПРЕДСТАВЬТЕ, ЧТО МЫ УБЕРЁМ ЖИР", "ТАМ, ГДЕ ЕГО И ТАК", "НЕ ХВАТАЕТ"], bebas(80), POWDER, lh=0.92)
    y = para(sl, 80, y + 18, "Вместо более свежего взгляда мы рискуем получить ещё более выраженные углубления под глазами.", 31, 600, WHITE)
    top = int(y + 30); ox = 300
    sl.rrect((80, top, 1000, top + 470), 26, WHITE, 14, outline=POWDER, w=1.2)
    eye_icon(sl, ox + 80, top + 60)
    sl.text((620, top + 60), "сейчас", mont(26, 400), WHITE)
    sl.poly([(570, top + 72), (605, top + 72)], WHITE, 3)
    stroke(sl, profile(sl, ox, top + 100, "hollow"), WHITE, 3)
    els = []
    def after_removal(s):
        stroke(s, profile(s, ox, top + 100, "deeper"), (240, 120, 130), 4, dashed=True)
        s.text((620, top + 110), "после удаления жира", mont(26, 400), (240, 140, 150))
        s.dashed([(570, top + 122), (605, top + 122)], (240, 120, 130), 3, 8, 6)
        g = Image.new("RGBA", s.im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(g)
        p1 = profile(s, ox, top + 100, "hollow"); p2 = profile(s, ox, top + 100, "deeper")
        d.polygon([(x * S, y_ * S) for x, y_ in p1] + [(x * S, y_ * S) for x, y_ in p2[::-1]], fill=(240, 120, 130, 120))
        s.im.alpha_composite(g)
        pill(s, 470, top + 300, "углубление стало глубже", (240, 140, 150), NAVY, 22, 600)
    els.append(E(after_removal, 0.8, "down", 1.4, pulse=True))
    para(sl, 80, top + 500, "Когда вы приходите ко мне с запросом на нижнюю блефаропластику, я прежде всего разбираюсь, что именно создаёт эффект уставшего взгляда.",
         29, 300, WHITE)
    render(6, sl, els, 5.0)


def s7():
    sl = base_navy()
    y = sl.lines((80, 150), ["И ЗДЕСЬ НАМ МОЖЕТ ПОМОЧЬ", "ЛИПОФИЛИНГ"], bebas(86), POWDER, lh=0.92)
    y = para(sl, 80, y + 16, "С помощью вашей собственной жировой ткани мы можем восполнить недостающий объём и сделать переход от нижнего века к щеке более плавным.",
             28, 300, WHITE)
    y = para(sl, 80, y + 8, "В зависимости от анатомии лица это может быть самостоятельная коррекция или дополнение к блефаропластике.",
             28, 500, WHITE)
    top = int(y + 26); hh = (1262 - top - 18) // 2
    bb = (60, top, 1020, top + hh); ab = (60, top + hh + 18, 1020, top + 2 * hh + 18)
    pl, pr = (290, hh * 0.42), (670, hh * 0.42)
    mb = eye_card(sl, BEFORE, bb, pl, pr)
    pill(sl, bb[0] + 16, bb[1] + 16, "ДО", NAVY, WHITE, 24, 600)
    ma_im, Ma = band(AFTER, (ab[2] - ab[0]) * S, (ab[3] - ab[1]) * S, (pl[0] * S, pl[1] * S), (pr[0] * S, pr[1] * S))
    Ma = Ma / S; ma = lambda pts: apply(Ma, pts, ab)
    els = []
    els.append(E(lambda s: [stroke(s, mb(TROUGH_B[k]), WHITE, 3, dashed=True) for k in ("L", "R")], 0.5, "down", 1.0))
    def b_lbl(s):
        (x, y_), = mb([TROUGH_B["R"][-1]]); pill(s, x + 40, y_ - 10, "борозда", WHITE, NAVY, 22, 600)
        arrow_to(s, (x + 40, y_ + 12), (x + 6, y_ + 4), WHITE, 0)
    els.append(E(b_lbl, 1.3, "fade", 0.5))
    def after_card(s):
        card(s, ma_im, ab); pill(s, ab[0] + 16, ab[1] + 16, "ПОСЛЕ", POWDER, NAVY, 24, 600)
    els.append(E(after_card, 2.2, "wipe", 1.0))
    els.append(E(lambda s: [stroke(s, ma(TROUGH_A[k]), POWDER, 3) for k in ("L", "R")], 3.3, "fade", 0.8, pulse=True))
    def a_lbl(s):
        (x, y_), = ma([TROUGH_A["R"][-1]]); pill(s, x + 40, y_ - 10, "плавный переход", POWDER, NAVY, 22, 600)
        arrow_to(s, (x + 40, y_ + 12), (x + 6, y_ + 4), POWDER, 0)
    els.append(E(a_lbl, 3.9, "fade", 0.5))
    render(7, sl, els, 6.0)


def s8():
    sl = photo_bg(SURGEON, 0.5, 0.25, zoom=1.0, k=0.5, dark=0.45)
    vshade(sl, 0, H, 0.35, 0.85, DEEP)
    y = para(sl, 80, 260, "Я рекомендую приходить на консультацию не с названием конкретной операции, а с тем, что именно вас беспокоит.",
             38, 600, WHITE, 920)
    sl.poly([(82, y + 34), (200, y + 34)], POWDER, 2)
    f = mont(34, 300); rows = wrap("А подобрать подходящий метод коррекции — уже моя задача как пластического хирурга.", f, 900)
    for i, r in enumerate(rows): sl.text((80, y + 64 + i * 46), r, f, WHITE)
    heart(sl, 80 + f.getlength(rows[-1]) / S + 28, y + 64 + (len(rows) - 1) * 46 + 22, 15)
    y = y + 64 + len(rows) * 46 + 50
    box = (60, y, 1020, y + 170); sl.shadow(box, 28, 18, 100); sl.rrect(box, 28, WHITE, 22, outline=POWDER, w=1.2)
    para(sl, 100, y + 34, "Больше о возможностях собственной жировой ткани рассказываю в актуальном", 28, 300, WHITE, 880)
    sl.text((100, y + 112), "«ЛИПОФИЛИНГ»", bebas(48), POWDER)
    save_static(sl, 8)


SLIDES = [s1, s2, s3, s4, s5, s6, s7, s8]

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for i, fn in enumerate(SLIDES, 1):
        if not ONLY or i in ONLY: fn()
