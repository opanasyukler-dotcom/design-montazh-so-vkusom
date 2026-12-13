"""Carousel 'Блефаропластика может состарить' (1080x1350, 7 slides).

Brand post style (as post_tear_trough): navy, powder Bebas headlines, thin Montserrat, ANNA TVAURI mark.
Slides 3-6 carry a 3D-look sagittal section of the lower lid (tools/bleph_illus.py) that animates:
  3  young -> aged, then the five age changes are labelled one by one
  4  aged -> too much fat removed (the removed fat is outlined, the lid sinks, the trough deepens)
  5  young face: the smooth lid-cheek line is traced, volume and transition labelled
  6  aged -> fat repositioned -> lipofilling -> skin corrected (each step labelled)
Slides 1, 2, 7 are static photos from the operating room (DSC01171, DSC01154, DSC01152).

usage: python3 post_bleph_age.py MATERIALS_DIR OUT_DIR [slide numbers...]
"""
import os, sys, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageOps, ImageFilter

SRC, OUT = sys.argv[1:3]
ONLY = {int(a) for a in sys.argv[3:]}
sys.argv = [sys.argv[0], os.path.join(SRC, "DSC01171.JPG"), OUT]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import surgeon_style as ss  # noqa: E402
from surgeon_style import Slide, bebas, mont, logo, vshade, POWDER, NAVY, DEEP, WHITE, INK, S  # noqa: E402
import bleph_illus as BI  # noqa: E402
import face_xray as FX  # noqa: E402
BI.BG_TOP, BI.BG_BOT = (0.012, 0.055, 0.135), (0.020, 0.105, 0.215)   # studio blue of the face photo

W, H, FPS, TOTAL, HOLD = 1080, 1350, 30, 7, 3.0
os.makedirs(OUT, exist_ok=True)
_cache = {}


def photo(name):
    if name not in _cache:
        _cache[name] = ImageOps.exif_transpose(Image.open(os.path.join(SRC, name))).convert("RGB")
    return _cache[name]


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


def bullets(sl, x, y, items, size=28, w=300, width=900, lh=1.3, gap=6):
    for it in items:
        sl.dot((x + 6, y + size * 0.62), 4.2, POWDER)
        y = para(sl, x + 28, y, it, size, w, WHITE, width - 28, lh) + gap
    return y


def pill(sl, x, y, text, bg, fg, size=23, w=500, anchor="lt", a=235):
    f = mont(size, w); tw = f.getlength(text) / S; ph = size + 22
    if anchor == "mm": x, y = x - (tw + 32) / 2, y - ph / 2
    if anchor == "rt": x = x - (tw + 32)
    sl.rrect((x, y, x + tw + 32, y + ph), ph / 2, bg, a); sl.text((x + 16, y + ph / 2), text, f, fg, "lm")
    return (x, y, x + tw + 32, y + ph)


def swipe(sl, x, y, col=POWDER):
    for i in range(3):
        cx = x + i * 26; sl.poly([(cx, y - 13), (cx + 13, y), (cx, y + 13)], col, 2.4, 255 - i * 60)


def base_navy():
    sl = Slide(W, H); sl.rrect((0, 0, W, H), 0, NAVY); vshade(sl, 0, H, 0.0, 0.5, DEEP); return sl


def chrome(sl, n):
    logo(sl, 84)
    sl.text((W - 80, 1306), f"{n:02d} / {TOTAL:02d}", mont(24, 400), WHITE, "rs", a=170, spacing=2)


def photo_slide(name, cx, cy, zoom=1.0, k=0.3, dark=0.0):
    im = photo(name); s_ = max(W * S / im.width, H * S / im.height) * zoom
    r = im.resize((int(im.width * s_), int(im.height * s_)), Image.LANCZOS)
    x, y = int((r.width - W * S) * cx), int((r.height - H * S) * cy); r = r.crop((x, y, x + W * S, y + H * S))
    a = np.asarray(r).astype(np.float32) / 255
    a = a * (1 - k) + np.float32(NAVY) / 255 * k * (0.4 + 0.6 * a.mean(2, keepdims=True) * 1.5)
    return Slide(W, H, Image.fromarray(np.clip(a * (1 - dark) * 255, 0, 255).astype(np.uint8)))


def save_static(sl, n):
    chrome(sl, n); sl.save(f"{n:02d}.jpg"); print("done", n, flush=True)


def layer(fn):
    sl = Slide(W, H, Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))); fn(sl)
    a = np.asarray(sl.im.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255
    return a


class El:
    """overlay drawn in slide coords that fades in at t0 (and out at t1, if given)"""
    def __init__(self, fn, t0, t1=None, d=0.5):
        self.a = layer(fn); self.t0, self.t1, self.d = t0, t1, d

    def k(self, t):
        k = BI.ease((t - self.t0) / self.d)
        if self.t1 is not None: k *= 1 - BI.ease((t - self.t1) / self.d)
        return k

    def draw(self, fr, t):
        k = self.k(t)
        if k <= 0: return
        al = self.a[..., 3:] * k; fr *= 1 - al; fr += self.a[..., :3] * al


# ------------------------------------------------------------------ illustration card
CARD_W, CARD_H, R = 960, 620, 26


def card_frame(sl, box):
    sl.shadow(box, R, 22, 130)


def card_mask():
    m = Image.new("L", (CARD_W, CARD_H), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, CARD_W - 1, CARD_H - 1), R, fill=255)
    return np.asarray(m).astype(np.float32)[..., None] / 255


FACE_W = 400
ZC, ZR = (650, 310), 250                       # zoom circle (card px)
SEC_C, SEC_R = (720, 500), 255                 # what the zoom circle shows (section scene units)


def sec_view():
    return (SEC_C[0] - SEC_R, SEC_C[1] - SEC_R, SEC_C[0] + SEC_R, SEC_C[1] + SEC_R)


def compose(st):
    """card image: 3D face in profile (left) + zoom circle with the lid section (right), joined by tangent lines"""
    face = FX.render(st, FACE_W, CARD_H)
    sec, A = BI.render(st, sec_view(), 2 * ZR)
    # card backdrop continues the photo's blue studio background (sampled from the face panel's right edge)
    edge = face[:, FACE_W - 6:FACE_W].mean(1)                       # (H,3)
    yy = np.linspace(0, 1, CARD_H, dtype=np.float32)[:, None]
    top, bot = edge[:40].mean(0), edge[-40:].mean(0)
    col = top * (1 - yy) + bot * yy
    xx = np.linspace(0, 1, CARD_W - FACE_W, dtype=np.float32)[None, :, None]
    card = np.empty((CARD_H, CARD_W, 3), np.float32)
    card[:, FACE_W:] = col[:, None] * (1 - 0.35 * xx)
    card[:, :FACE_W] = face
    # feather the seam over the last 30 px of the photo panel, only where the photo shows backdrop (keeps the nose tip)
    f = np.clip((np.arange(FACE_W) - (FACE_W - 30)) / 30, 0, 1).astype(np.float32)[None, :, None]
    bgl = np.clip(1 - np.abs(face - col[:, None]).max(2, keepdims=True) / 0.12, 0, 1)
    f = f * bgl
    card[:, :FACE_W] = face * (1 - f) + col[:, None] * f
    mx, my, mr = FX.MARK(FACE_W)
    # overlay (lines, rings, circle shadow) drawn at 2x
    k = 2; ov = Image.new("RGBA", (CARD_W * k, CARD_H * k), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    c1, c2 = np.float32([mx, my]), np.float32(ZC); dv = c2 - c1; L = np.linalg.norm(dv); base = math.atan2(dv[1], dv[0])
    th = math.acos((mr - ZR) / L)
    for sg in (1, -1):
        n = np.float32([math.cos(base + sg * th), math.sin(base + sg * th)])
        p1, p2 = c1 + mr * n, c2 + ZR * n
        d.line([tuple(p1 * k), tuple(p2 * k)], fill=POWDER + (150,), width=2 * k)
    d.ellipse([(mx - mr) * k, (my - mr) * k, (mx + mr) * k, (my + mr) * k], outline=POWDER + (255,), width=int(2.5 * k))
    ov = np.asarray(ov.resize((CARD_W, CARD_H), Image.LANCZOS)).astype(np.float32) / 255
    card = card * (1 - ov[..., 3:]) + ov[..., :3] * ov[..., 3:]
    # zoom circle: shadow, image, powder ring
    m = Image.new("L", (CARD_W * k, CARD_H * k), 0)
    ImageDraw.Draw(m).ellipse([(ZC[0] - ZR) * k, (ZC[1] - ZR) * k, (ZC[0] + ZR) * k, (ZC[1] + ZR) * k], fill=255)
    m = np.asarray(m.resize((CARD_W, CARD_H), Image.LANCZOS)).astype(np.float32)[..., None] / 255
    sh = np.asarray(Image.fromarray((m[..., 0] * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(14))).astype(np.float32)[..., None] / 255
    card *= 1 - 0.55 * np.roll(sh, 8, 0) * (1 - m)
    big = np.zeros_like(card); x0, y0 = ZC[0] - ZR, ZC[1] - ZR
    big[y0:y0 + 2 * ZR, x0:x0 + 2 * ZR] = sec[:2 * ZR, :2 * ZR]
    card = card * (1 - m) + big * m
    ring = Image.new("RGBA", (CARD_W * k, CARD_H * k), (0, 0, 0, 0))
    ImageDraw.Draw(ring).ellipse([(ZC[0] - ZR) * k, (ZC[1] - ZR) * k, (ZC[0] + ZR) * k, (ZC[1] + ZR) * k], outline=POWDER + (255,), width=3 * k)
    ring = np.asarray(ring.resize((CARD_W, CARD_H), Image.LANCZOS)).astype(np.float32) / 255
    card = card * (1 - ring[..., 3:]) + ring[..., :3] * ring[..., 3:]
    AA = {kk: (v[0] + x0, v[1] + y0) for kk, v in A.items() if kk != "outer"}
    AA["outer"] = A["outer"] + np.float32([x0, y0])
    return np.clip(card, 0, 1), AA


def anchors(state):
    return compose(state)[1]


def label(sl, box, A, key, text, dx, dy, col=WHITE, fg=NAVY):
    """pill at anchor+offset with a thin leader line ending in a dot on the anchor (card px -> slide coords)"""
    ax, ay = A[key][0] + box[0], A[key][1] + box[1]
    px, py = ax + dx, ay + dy
    f = mont(20, 600); tw = f.getlength(text) / S + 32; ph = 42
    x0 = px if dx >= 0 else px - tw
    x0 = min(max(x0, box[0] + 12), box[2] - tw - 12)
    sl.poly([(ax, ay), (x0 if dx >= 0 else x0 + tw, py + ph / 2)], DEEP, 4.6, 120)
    sl.poly([(ax, ay), (x0 if dx >= 0 else x0 + tw, py + ph / 2)], col, 2.2)
    sl.dot((ax, ay), 6.5, DEEP, 140); sl.dot((ax, ay), 5, col)
    pill(sl, x0, py, text, col, fg, 20, 600)


def render_illus(n, sl, box, state_at, els, dur, extra=None):
    """sl: static slide (text etc.); the card shows BI.render(state_at(t)); els: overlays; extra(fr, t): custom drawing"""
    chrome(sl, n); card_frame(sl, box)
    base = np.asarray(sl.im.resize((W, H), Image.LANCZOS).convert("RGB")).astype(np.float32) / 255
    M = card_mask(); cache = {}
    out = os.path.join(OUT, f"{n:02d}.mp4")
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                          "-i", "-", "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p",
                          "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    last = None
    for i in range(int(round((dur + HOLD) * FPS))):
        t = i / FPS; st = state_at(t)
        key = tuple(round(st.get(k, 0.0), 3) for k in ("age", "rem", "rep", "lipo", "exc"))
        if key not in cache:
            if len(cache) > 4: cache.pop(next(iter(cache)))
            cache[key] = compose(st)[0]
        fr = base.copy(); reg = fr[box[1]:box[3], box[0]:box[2]]
        reg[:] = reg * (1 - M) + cache[key] * M
        if extra: extra(fr, t)
        for e in els: e.draw(fr, t)
        last = (np.clip(fr, 0, 1) * 255).astype(np.uint8); p.stdin.write(last.tobytes())
    p.stdin.close(); p.wait()
    Image.fromarray(last).save(os.path.join(OUT, f"{n:02d}_last.jpg"), quality=92)
    print("done", n, flush=True)


def seg(t, a, b): return BI.ease((t - a) / (b - a))


def tag(box, text, t0, t1=None, col=POWDER, fg=NAVY):
    return El(lambda s: pill(s, box[0] + 18, box[1] + 18, text, col, fg, 22, 600), t0, t1, 0.4)


# ------------------------------------------------------------------ slides
def s1():
    sl = photo_slide("DSC01171.JPG", 0.5, 0.18, zoom=1.0, k=0.28)
    vshade(sl, 560, 1150, 0.0, 0.94, DEEP); vshade(sl, 0, 230, 0.55, 0.0, DEEP)
    y = sl.lines((70, 795), ["БЛЕФАРОПЛАСТИКА", "МОЖЕТ СОСТАРИТЬ"], bebas(120), POWDER, lh=0.9)
    y = para(sl, 72, y + 22, "Что важно знать до операции, чтобы не получить обратный эффект", 34, 400, WHITE, 760)
    f = mont(28, 400); sl.text((72, y + 40), "Листайте", f, POWDER); swipe(sl, 72 + f.getlength("Листайте") / S + 24, y + 57)
    save_static(sl, 1)


def s2():
    sl = photo_slide("DSC01154.JPG", 0.5, 0.45, zoom=1.0, k=0.55, dark=0.62); vshade(sl, 0, H, 0.15, 0.55, DEEP)
    y = sl.lines((80, 330), ["КАЗАЛОСЬ БЫ,", "ВСЁ ЛОГИЧНО"], bebas(116), POWDER, lh=0.92)
    y = para(sl, 80, y + 40, "Убрать мешки под глазами, удалить избыток кожи, и лицо будет выглядеть моложе.", 40, 300, WHITE, 900)
    sl.poly([(82, y + 70), (200, y + 70)], POWDER, 2)
    sl.lines((80, y + 104), ["НО ЕСТЬ «НО»"], bebas(124), POWDER)
    save_static(sl, 2)


def card_box(y):
    top = int(min(max(y, 560), 1268 - CARD_H)); return (60, top, 60 + CARD_W, top + CARD_H)


def s3():
    sl = base_navy()
    y = sl.lines((80, 150), ["ЧТО ПРОИСХОДИТ С ОБЛАСТЬЮ", "ВОКРУГ ГЛАЗ С ВОЗРАСТОМ?"], bebas(74), POWDER, lh=0.92)
    y = bullets(sl, 80, y + 14, ["Появляется избыток кожи", "Жировые пакеты могут быть сильно заметны",
                                 "Уменьшается объём окружающих тканей", "Углубляется носослёзная борозда",
                                 "Становятся более выраженными костные контуры"], 27, 300, 920, 1.25, 2)
    y = para(sl, 80, y + 8, "То есть в одной зоне может быть избыток объёма, а буквально рядом — его дефицит.", 27, 600, WHITE, 920)
    box = card_box(y + 24)
    st = lambda t: dict(age=seg(t, 1.0, 3.2))
    A = anchors(dict(age=1.0))
    els = [tag(box, "В МОЛОДОСТИ", 0.0, 1.0), tag(box, "С ВОЗРАСТОМ", 1.5)]
    t0 = 3.5
    for i, (k, txt, dx, dy) in enumerate([("lid_skin", "избыток кожи", 85, -105), ("bulge", "жировые пакеты", 80, -55),
                                         ("cheek", "меньше объёма", 75, -15), ("trough", "носослёзная борозда", 95, -5),
                                         ("rim", "костный край", -30, 125)]):
        els.append(El(lambda s, k=k, txt=txt, dx=dx, dy=dy: label(s, box, A, k, txt, dx, dy), t0 + 0.55 * i))
    render_illus(3, sl, box, st, els, t0 + 0.55 * 5 + 0.5)


def s4():
    sl = base_navy()
    y = sl.lines((80, 150), ["ЧТО БУДЕТ, ЕСЛИ УДАЛИТЬ СЛИШКОМ", "МНОГО ЖИРОВОЙ ТКАНИ?"], bebas(74), POWDER, lh=0.92)
    y = bullets(sl, 80, y + 14, ["Глаза могут выглядеть запавшими", "Углубления под глазами становятся заметнее",
                                 "Костные контуры выглядят более выраженными", "Лицо может приобрести уставший, измождённый вид"],
                27, 300, 920, 1.25, 2)
    y = para(sl, 80, y + 8, "Мешков больше нет, но и желанного эффекта омоложения тоже!", 27, 600, WHITE, 920)
    box = card_box(y + 24)
    st = lambda t: dict(age=1.0, rem=seg(t, 1.6, 3.6))
    A0 = anchors(dict(age=1.0)); A = anchors(dict(age=1.0, rem=1.0))
    outline = A0["outer"]
    def removed(s):
        # where the lid contour was before: dashed powder line
        pts = [(x + box[0], y_ + box[1]) for x, y_ in outline[:110] if math.hypot(x - ZC[0], y_ - ZC[1]) < ZR - 8]
        s.dashed(pts, POWDER, 2.4, 9, 7, 230)
    els = [tag(box, "ДО ОПЕРАЦИИ", 0.0, 1.4), tag(box, "СЛИШКОМ МНОГО УДАЛЁННОГО ЖИРА", 1.8, None, WHITE),
           El(removed, 1.5, None, 0.6)]
    t0 = 3.9
    for i, (k, txt, dx, dy) in enumerate([("lid_skin", "запавший вид", 85, -100), ("trough", "углубление заметнее", 95, -5),
                                         ("rim", "контур кости", -30, 125)]):
        els.append(El(lambda s, k=k, txt=txt, dx=dx, dy=dy: label(s, box, A, k, txt, dx, dy), t0 + 0.6 * i))
    render_illus(4, sl, box, st, els, t0 + 0.6 * 3 + 0.5)


def s5():
    sl = base_navy()
    y = sl.lines((80, 150), ["ПОСМОТРИТЕ НА ЛИЦО", "В МОЛОДОСТИ"], bebas(86), POWDER, lh=0.92)
    y = para(sl, 80, y + 16, "Что характерно для молодой периорбитальной зоны?", 30, 600, WHITE, 920)
    y = para(sl, 80, y + 10, "Достаточный объём мягких тканей, плавные контуры и мягкий переход от нижнего века к щеке.", 30, 300, WHITE, 920)
    y = para(sl, 80, y + 10, "Именно эти особенности важно учитывать при планировании омоложения.", 30, 300, WHITE, 920)
    box = card_box(y + 30)
    A = anchors(dict(age=0.0)); out = A["outer"]
    pts = [(x + box[0] + 6, y_ + box[1]) for x, y_ in out if math.hypot(x - ZC[0], y_ - ZC[1]) < ZR - 8]
    def trace(fr, t):
        e = seg(t, 0.5, 2.3)
        if e <= 0: return
        n = max(2, int(len(pts) * e))
        lay = layer(lambda s: (s.poly(pts[:n], DEEP, 9, 120), s.poly(pts[:n], POWDER, 4.6)))
        al = lay[..., 3:]; fr *= 1 - al; fr += lay[..., :3] * al
    els = [tag(box, "МОЛОДАЯ ПЕРИОРБИТАЛЬНАЯ ЗОНА", 0.0),
           El(lambda s: label(s, box, A, "malar", "достаточный объём", 110, -10), 2.5),
           El(lambda s: label(s, box, A, "trough", "плавный переход", 105, -70), 3.1)]
    render_illus(5, sl, box, lambda t: dict(age=0.0), els, 4.0, extra=trace)


def s6():
    sl = base_navy()
    y = sl.lines((80, 150), ["ПОЭТОМУ Я НЕ ВСЕГДА РЕКОМЕНДУЮ", "УДАЛЯТЬ ЖИРОВЫЕ ПАКЕТЫ"], bebas(74), POWDER, lh=0.92)
    y = para(sl, 80, y + 14, "В зависимости от анатомии пациента мы можем:", 27, 600, WHITE, 920)
    y = bullets(sl, 80, y + 8, ["Сохранить или перераспределить собственные жировые пакеты",
                                "Восполнить утраченный объём с помощью липофилинга", "Скорректировать избыток кожи",
                                "При необходимости сочетать несколько методик"], 27, 300, 920, 1.25, 2)
    box = card_box(y + 24)
    st = lambda t: dict(age=1.0, rep=seg(t, 1.0, 2.4), lipo=seg(t, 3.2, 4.8), exc=seg(t, 5.6, 6.6))
    A1 = anchors(dict(age=1.0, rep=1.0)); A2 = anchors(dict(age=1.0, rep=1.0, lipo=1.0)); A3 = anchors(dict(age=1.0, rep=1.0, lipo=1.0, exc=1.0))
    els = [tag(box, "С ВОЗРАСТОМ", 0.0, 0.9),
           tag(box, "1  ПЕРЕРАСПРЕДЕЛЕНИЕ ЖИРА", 1.0, 3.0), tag(box, "2  ЛИПОФИЛИНГ", 3.2, 5.4), tag(box, "3  КОРРЕКЦИЯ КОЖИ", 5.6, 7.2),
           tag(box, "СОЧЕТАНИЕ МЕТОДИК", 7.4, None, WHITE),
           El(lambda s: label(s, box, A1, "trough", "перераспределённый жир", 90, -30), 2.0),
           El(lambda s: label(s, box, A2, "malar", "восполнен объём", 110, 25), 4.3),
           El(lambda s: label(s, box, A3, "lid_skin", "без избытка кожи", 85, -105), 6.4)]
    render_illus(6, sl, box, st, els, 8.0)


def s7():
    sl = photo_slide("DSC01152.JPG", 0.5, 0.2, zoom=1.0, k=0.35, dark=0.2); vshade(sl, 380, 1000, 0.0, 0.93, DEEP)
    vshade(sl, 0, 220, 0.5, 0.0, DEEP)
    y = para(sl, 80, 640, "Две пациентки могут прийти ко мне с одной и той же жалобой на мешки под глазами, но каждой я предложу свою тактику коррекции.",
             42, 600, WHITE, 920, 1.25)
    sl.poly([(82, y + 40), (200, y + 40)], POWDER, 2)
    y = para(sl, 80, y + 76, "Я оцениваю не только состояние век, но и анатомию лица в целом: качество кожи, положение тканей и распределение объёмов.",
             34, 300, WHITE, 920)
    y = para(sl, 80, y + 26, "Именно в этом заключается мой индивидуальный подход к омоложению.", 34, 600, POWDER, 920)
    save_static(sl, 7)


if __name__ == "__main__":
    os.chdir(OUT)
    for k, f in enumerate([s1, s2, s3, s4, s5, s6, s7], 1):
        if not ONLY or k in ONLY: f()
