"""4 stories 9:16 'Пупок не по центру' (abdominoplasty after a previous liposuction).

Look of the earlier stories: three powder dots, classic Montserrat bold/thin, static text straight on the
footage with light top/bottom gradients; the surgeon's own voice is kept, cut in pauses.

Before/after pairs: ДО = frames of the rotation video IMG_3634, ПОСЛЕ = photos IMG_1161 / 3543 / 3545.
Both are aligned the same way: the nipple sticker is the anchor, the torso height (sticker -> top of the
underwear) sets the scale, front pairs are also levelled by the two stickers; background removed to black.

usage: python3 stories_navel.py SRC_DIR OUT_DIR [story numbers...]
"""
import os, sys, subprocess, tempfile, math
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageOps, ImageFilter

SRC, OUT = sys.argv[1:3]
ONLY = {int(a) for a in sys.argv[3:]}
TMP = tempfile.mkdtemp()
sys.argv = [sys.argv[0], os.path.join(SRC, "IMG_1161.JPG"), TMP]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from surgeon_style import Slide, mont, POWDER, NAVY, DEEP, WHITE, S  # noqa: E402

W, H, FPS, X = 1080, 1920, 30, 78
BOLD, THIN = 700, 300
PAIRS = [("анфас", 20.0, "IMG_1161.JPG"), ("профиль", 13.0, "IMG_3545.JPG"), ("три четверти", 16.3, "IMG_3543.JPG")]


# ------------------------------------------------------------------ text
def wrap(text, f, width):
    out, line = [], ""
    for w in text.split():
        t = (line + " " + w).strip()
        if f.getlength(t) / S <= width or not line: line = t
        else: out.append(line); line = w
    return out + [line]


def para(sl, x, y, text, size, w, col=WHITE, width=W - 2 * X, lh=1.25):
    f = mont(size, w); rows = wrap(text, f, width)
    for i, r in enumerate(rows): sl.text((x, y + i * size * lh), r, f, col)
    return y + len(rows) * size * lh


def head_text(sl, rows, size=70, y=230):
    while max(mont(size, BOLD).getlength(r) / S for r in rows) > W - 2 * X - 10: size -= 2
    lh = int(size * 1.1)
    for i in range(3):
        cx = X + 6 + i * 24; sl.d.ellipse(((cx - 6) * S, (y - 66) * S, (cx + 6) * S, (y - 54) * S), fill=POWDER + (255,))
    for i, r in enumerate(rows): sl.text((X, y + i * lh), r, mont(size, BOLD), WHITE)
    return y + len(rows) * lh


def bottom(sl, items, y_end=1640):
    """items: (text, weight, size, colour) stacked so the block ends at y_end"""
    rows = []
    for t, w, size, col in items:
        f = mont(size, w); rows.append([(r, f, size, col) for r in wrap(t, f, W - 2 * X)])
    hgt = sum(len(r) * s * 1.25 for r, (_, _, s, _) in zip(rows, [r_[0] for r_ in rows])) + 16 * (len(rows) - 1)
    y = y_end - hgt
    for blk in rows:
        for r, f, size, col in blk: sl.text((X, y), r, f, col); y += size * 1.25
        y += 16


def veil(top_end=820, bot_start=1080, top_a=0.6, bot_a=0.82, base=0.1):
    ys = np.arange(H, dtype=np.float32)
    top = np.clip(1 - ys / top_end, 0, 1) ** 1.3 * top_a
    bot = np.clip((ys - bot_start) / (1700 - bot_start), 0, 1) ** 1.1 * bot_a
    a = base + (1 - base) * np.maximum(top, bot)
    arr = np.zeros((H, W, 4), np.uint8); arr[..., :3] = DEEP; arr[..., 3] = (np.clip(a, 0, 1) * 255)[:, None]
    return Image.fromarray(arr, "RGBA")


def overlay_png(fn, path, v=None):
    sl = Slide(W, H, Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))); fn(sl)
    im = sl.im.resize((W, H), Image.LANCZOS)
    base = v if v is not None else veil(); base.alpha_composite(im); base.save(path)


# ------------------------------------------------------------------ anonymisation
# hand-marked every 0.5 s on the source (720x1280): patient's face = fixed blur zone over the area her head moves in,
# nipples = brand sticker following the keyframes (interpolated between them, only while the nipple is in the shot)
STICKER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "brand_sticker.png")
NA = [(11.1, 484, 542), (11.6, 426, 542), (14.1, 421, 542), (14.6, 416, 537), (15.6, 426, 537), (16.1, 416, 537), (16.6, 383, 537),
      (17.1, 403, 537), (17.6, 413, 537), (18.1, 413, 535), (18.6, 396, 535), (19.1, 406, 535), (19.6, 396, 535), (20.1, 386, 535),
      (20.6, 383, 535), (21.1, 368, 532), (22.6, 368, 532), (23.1, 365, 532), (23.6, 381, 532), (24.1, 391, 532), (24.5, 395, 532)]
NB_L = [(8.8, 88, 378), (9.3, 136, 378), (9.8, 76, 398), (10.3, 48, 378), (10.8, 91, 391), (11.3, 93, 398), (11.8, 86, 398),
        (12.3, 93, 383), (12.8, 108, 378), (13.3, 121, 365), (13.6, 121, 365)]
NB_R = [(8.8, 252, 373), (9.3, 249, 373), (9.8, 262, 365), (10.3, 265, 360), (10.8, 260, 360), (11.3, 270, 365), (11.8, 270, 365),
        (12.3, 262, 335), (12.8, 280, 335), (13.3, 297, 328), (13.6, 297, 328)]
NC = [(3.8, 418, 549), (4.5, 416, 549), (5.0, 421, 537), (5.5, 438, 549), (6.0, 438, 549), (6.5, 436, 559), (6.75, 436, 559)]
ND_L = [(18.1, 131, 373), (18.6, 262, 398)]
ND_R = [(18.1, 315, 328), (18.6, 350, 315), (19.1, 360, 302), (19.6, 358, 315), (20.1, 350, 328), (20.6, 340, 302), (21.1, 300, 302),
        (21.6, 340, 302), (22.1, 363, 328), (22.6, 360, 353), (23.1, 333, 353), (23.6, 280, 328), (24.1, 169, 391), (24.5, 169, 391)]
# IMG_3643 is the only shot with bare nipples (everywhere else the patient wears her own blue stickers);
# keyed from the first frame
NE = [(0.5, 335, 454), (0.75, 329, 454), (1.0, 330, 425), (1.25, 327, 424), (1.5, 325, 435), (1.75, 330, 439), (2.0, 331, 439),
      (2.25, 333, 435), (2.5, 334, 435), (2.75, 335, 431), (3.0, 329, 428), (3.5, 328, 439), (4.0, 320, 439), (4.5, 331, 444),
      (5.0, 331, 439), (5.5, 354, 439), (6.0, 356, 439), (6.5, 360, 450), (7.0, 360, 465), (7.5, 356, 460), (8.0, 355, 470),
      (8.5, 355, 476), (9.0, 356, 476)]   # from the very first frame (0.25 s steps where the hand moves)
CLEAN = {  # key: (file, from, to, objects) — stickers only on bare nipples (shot E); her own stickers stay untouched
    "A": ("IMG_3642.MP4", 11.1, 24.5, [("face_static", 350, 40, 300, 320)]),
    "B": ("IMG_3641.MP4", 8.8, 13.6, []),
    "C": ("IMG_3642.MP4", 2.0, 6.75, [("face_static", 340, 30, 320, 240)]),
    "D": ("IMG_3641.MP4", 18.1, 24.5, []),
    "E": ("IMG_3643.MP4", 0.5, 9.0, [("face_static", 170, 30, 320, 240), ("nipple_keys", NE, 0, 64, 64)]),
}


def cleaned(key):
    from anonymize_clip import clean
    f, a, b, objs = CLEAN[key]
    objs = [(k, [(t - a, x, y) for t, x, y in o1], o2, o3, o4) if k == "nipple_keys" else (k, o1, o2, o3, o4) for k, o1, o2, o3, o4 in objs]
    out = os.path.join(TMP, f"clean_{key}.mp4")
    if not os.path.exists(out): clean(os.path.join(SRC, f), a, b, objs, out, STICKER)
    return out


# ------------------------------------------------------------------ video stories
def clip(fn, a, b, path, speed=1.0):
    """fn may be a CLEAN key: then the anonymised clip is used, times stay in source seconds"""
    d = (b - a) / speed
    if fn in CLEAN: src, a, b = cleaned(fn), a - CLEAN[fn][1], b - CLEAN[fn][1]
    else: src = os.path.join(SRC, fn)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a}", "-t", f"{b - a}", "-i", src,
                    "-vf", f"setpts=(PTS-STARTPTS)/{speed},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},setsar=1",
                    "-an", "-t", f"{d}", "-c:v", "libx264", "-crf", "15", "-preset", "fast", "-pix_fmt", "yuv420p", path], check=True)
    return d


def video_story(n, shots, audio, ov_fn):
    """shots: (file, from, to); audio: (file, from, to) — the surgeon's phrase, cut in pauses"""
    parts = []
    for j, (f, a, b) in enumerate(shots):
        p = os.path.join(TMP, f"v{n}_{j}.mp4"); clip(f, a, b, p); parts.append(p)
    ov = os.path.join(TMP, f"ov{n}.png"); overlay_png(ov_fn, ov)
    af, aa, ab = audio; dur = ab - aa; k = len(parts)
    fc = "".join(f"[{i}:v]" for i in range(k)) + f"concat=n={k}:v=1:a=0[cv];[cv][{k}:v]overlay=0:0,format=yuv420p,trim=duration={dur}[v];" \
         f"[{k + 1}:a]afade=in:d=0.05,afade=out:st={dur - 0.3}:d=0.3,aresample=48000[a]"
    out = os.path.join(OUT, f"{n:02d}.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y"] + sum((["-i", p] for p in parts), []) + ["-loop", "1", "-i", ov,
                    "-ss", f"{aa}", "-t", f"{dur}", "-i", os.path.join(SRC, af), "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
                    "-t", f"{dur}", "-r", str(FPS), "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", out], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{dur / 2}", "-i", out, "-frames:v", "1", "-q:v", "2",
                    os.path.join(OUT, f"{n:02d}_frame.jpg")], check=True)
    print("done", n, round(dur, 2), flush=True)


def st1():
    video_story(1, [("A", 11.1, 24.5)], ("IMG_3642.MP4", 11.1, 24.5),
                lambda sl: (head_text(sl, ["А ВЫ ЗНАЛИ, ЧТО ПУПОК", "МОЖЕТ БЫТЬ РАСПОЛОЖЕН", "НЕ ПО ЦЕНТРУ?"]),
                            bottom(sl, [("И это не единственная особенность, которую мы учитывали при планировании операции.", THIN, 38, WHITE)])))


def st2():
    video_story(2, [("B", 8.8, 13.6), ("C", 2.0, 6.75)], ("IMG_3641.MP4", 8.8, 18.35),   # ends in the pause after «полностью»
                lambda sl: (head_text(sl, ["МОЯ ПАЦИЕНТКА УЖЕ ДЕЛАЛА", "ЛИПОСАКЦИЮ ЖИВОТА…"]),
                            para(sl, X, 420, "Но после неё остались небольшие неровности.", 40, THIN, WHITE),
                            bottom(sl, [("Поэтому мы запланировали абдоминопластику.", BOLD, 40, WHITE)])))


def st3():
    video_story(3, [("D", 18.1, 24.5), ("E", 0.5, 9.0)], ("IMG_3641.MP4", 18.1, 33.0),
                lambda sl: (head_text(sl, ["А ЗАОДНО МЫ ПОРАБОТАЛИ", "И НАД ФОРМОЙ ГРУДИ"]),
                            bottom(sl, [("Выполнили подтяжку с липофилингом, чтобы добавить наполненность и скорректировать небольшую асимметрию.", BOLD, 36, WHITE),
                                        ("Также сделали абдоминопластику и липосакцию боков и спины.", THIN, 36, WHITE)])))


# ------------------------------------------------------------------ before / after pairs
_seg = None


def body_mask(img):
    global _seg
    from rembg import remove, new_session
    if _seg is None: _seg = new_session("u2net_human_seg")
    m = np.asarray(remove(Image.fromarray(img), session=_seg, only_mask=True, post_process_mask=True)) > 128
    return m


def stickers(img, m):
    hsv = cv2.cvtColor(img, cv2.COLOR_RGB2HSV)
    b = cv2.inRange(hsv, (100, 60, 20), (135, 255, 200)) > 0
    b &= m; b = cv2.morphologyEx(b.astype(np.uint8), cv2.MORPH_OPEN, np.ones((7, 7), np.uint8))
    n, lab, st, cen = cv2.connectedComponentsWithStats(b)
    area = img.shape[0] * img.shape[1]
    c = [cen[i] for i in range(1, n) if area * 2e-5 < st[i, 4] < area * 3e-3 and st[i, 2] < 3 * st[i, 3] and st[i, 3] < 3 * st[i, 2]]
    return sorted(c, key=lambda p: p[0])


def waist_y(img, m, y0):
    """first row below the stickers where the black underwear starts inside the body"""
    g = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
    for y in range(int(y0) + 40, img.shape[0]):
        row = m[y]
        if row.sum() < 50: continue
        if ((g[y] < 55) & row).sum() / row.sum() > 0.35: return y
    return None


def load_before(t):
    p = os.path.join(TMP, f"b{t}.png")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t}", "-i", os.path.join(SRC, "IMG_3634.MOV"), "-frames:v", "1", p], check=True)
    return np.asarray(Image.open(p).convert("RGB"))


def load_after(f):
    return np.asarray(ImageOps.exif_transpose(Image.open(os.path.join(SRC, f))).convert("RGB"))


def aligned(img, w, h, anchor=(0.5, 0.36), torso=0.30):
    """background -> black, sticker at anchor, sticker->underwear distance = torso*h, front levelled"""
    m = body_mask(img); st = stickers(img, m)
    if not st: raise RuntimeError("no sticker")
    if len(st) >= 2:
        (x1, y1), (x2, y2) = st[0], st[-1]; ang = math.degrees(math.atan2(y2 - y1, x2 - x1)); ax, ay = (x1 + x2) / 2, (y1 + y2) / 2
    else:
        (ax, ay), ang = st[0], 0.0
    wy = waist_y(img, m, ay) or (ay + img.shape[0] * 0.18)
    k = torso * h / (wy - ay)
    if len(st) < 2:   # single sticker (side views): centre the body at that row instead of the sticker
        xs = np.nonzero(m[int(ay)])[0]; ax = (xs.min() + xs.max()) / 2 if len(xs) else ax
    M = cv2.getRotationMatrix2D((float(ax), float(ay)), float(ang), float(k))
    M[0, 2] += anchor[0] * w - ax; M[1, 2] += anchor[1] * h - ay
    a = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.5)[..., None]
    out = cv2.warpAffine((img * a).astype(np.uint8), M, (w, h), flags=cv2.INTER_AREA, borderValue=(0, 0, 0))
    return Image.fromarray(out)


# hand-marked anchors (source px): nipple-sticker point used as the anchor, plus the anchor x position in the card.
# Scale comes from the front pair (nipple line -> crotch: ДО 1090 px, ПОСЛЕ 842 px) and is reused for profile and 3/4,
# because both sessions were shot from a fixed distance.
KB = 0.317; KA = KB * 1090 / 842
ANCH = {19.0: ((1195, 1378), 0.50), 20.0: ((1098, 1448), 0.50), 13.0: ((1558, 1314), 0.62), 16.3: ((1218, 1410), 0.52),
        "IMG_1161.JPG": ((723, 728), 0.50), "IMG_3545.JPG": ((1046, 660), 0.62), "IMG_3543.JPG": ((787, 728), 0.52)}


# ДО front = the frame where she stands straight (IMG_3634 at 20 s): stickers levelled (-3.6 deg), and her
# nipple->crotch here is 1132 px instead of 1090, so the scale is corrected to keep the body the same size
LEVEL = {}
KFIX = {20.0: 1090 / 1132}


# front pair is matched by the SHOULDERS (studio rule): shoulder line level, same width, same height, centred
SHOULDER = {20.0: ((465, 759), (1625, 745)), "IMG_1161.JPG": ((354, 342), (1195, 350))}
SH_W, SH_Y = 402, 40


def placed(img, key, k, w, h, ay_frac=0.30):
    if key in SHOULDER:
        m = body_mask(img); (x1, y1), (x2, y2) = SHOULDER[key]
        ang = math.degrees(math.atan2(y2 - y1, x2 - x1)); kk = SH_W / math.hypot(x2 - x1, y2 - y1)
        cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
        M = cv2.getRotationMatrix2D((float(cx), float(cy)), float(ang), float(kk)); M[0, 2] += w / 2 - cx; M[1, 2] += SH_Y - cy
        a = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.5)[..., None]
        return Image.fromarray(cv2.warpAffine((img * a).astype(np.uint8), M, (w, h), flags=cv2.INTER_AREA, borderValue=(0, 0, 0)))
    m = body_mask(img); (ax, ay), fx = ANCH[key]
    k *= KFIX.get(key, 1.0)
    M = cv2.getRotationMatrix2D((float(ax), float(ay)), float(LEVEL.get(key, 0.0)), float(k))
    M[0, 2] += fx * w - ax; M[1, 2] += ay_frac * h - ay
    a = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.5)[..., None]
    return Image.fromarray(cv2.warpAffine((img * a).astype(np.uint8), M, (w, h), flags=cv2.INTER_AREA, borderValue=(0, 0, 0)))


def pair_image(t, f, w, h, gap=16):
    cw = (w - gap) // 2
    b, a = placed(load_before(t), t, KB * h / 910, cw, h), placed(load_after(f), f, KA * h / 910, cw, h)
    im = Image.new("RGB", (w, h), (0, 0, 0)); im.paste(b, (0, 0)); im.paste(a, (cw + gap, 0))
    return im, cw, gap


def pill(sl, x, y, text, bg, fg, size=26):
    f = mont(size, 600); tw = f.getlength(text) / S; ph = size + 22
    sl.rrect((x, y, x + tw + 32, y + ph), ph / 2, bg, 235); sl.text((x + 16, y + ph / 2), text, f, fg, "lm")


BEBAS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "skills/montage-svg-typography/Шрифты/Коллекция шрифтов/BebasNeueCyrillic.ttf")
HALF = 960
KC_B = 0.36; KC_A = KC_B * 1090 / 842     # same body size ДО / ПОСЛЕ (scale from the front pair)


def collage(t, f, caption, pill_y=40):
    """the usual ДО/ПОСЛЕ collage: ПОСЛЕ on top, ДО below, neck to knees, black background, caption on the seam"""
    from PIL import ImageFont
    a = placed(load_after(f), f, KC_A, W, HALF, 0.24); b = placed(load_before(t), t, KC_B, W, HALF, 0.24)
    fr = np.concatenate([np.asarray(a), np.asarray(b)], 0).astype(np.float32)
    y = np.arange(H, dtype=np.float32)[:, None, None] % HALF
    fr *= np.clip((y - 20) / 30, 0, 1) * np.clip((HALF - 20 - y) / 30, 0, 1)     # soft cut under the chin / at the knees
    fr[HALF - 3:HALF + 3] = (34, 34, 44)
    im = Image.fromarray(np.clip(fr, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    def pill_b(x, y_, txt, col):
        fnt = ImageFont.truetype(BEBAS, 60); tw = fnt.getlength(txt); hh = 66; ww = int(tw + 60)
        d.rounded_rectangle((x, y_, x + ww, y_ + hh), radius=hh // 2, fill=col)
        d.text((x + ww / 2, y_ + hh / 2 + 2), txt, font=fnt, fill=(28, 24, 40), anchor="mm")
    pill_b(54, pill_y, "ПОСЛЕ", (233, 214, 242)); pill_b(54, HALF + 72, "ДО", (232, 212, 206))
    if caption:
        fnt = ImageFont.truetype(BEBAS, 84); tw = fnt.getlength(caption)
        arr = np.asarray(im).astype(np.float32)
        lay = Image.new("L", (W, H), 0); ImageDraw.Draw(lay).text((W / 2, HALF + 2), caption, font=fnt, fill=255, anchor="mm")
        tt = np.asarray(lay).astype(np.float32) / 255
        sh = np.clip(cv2.GaussianBlur(cv2.dilate(tt, np.ones((9, 9), np.uint8)), (0, 0), 10) * 1.6, 0, 1)[..., None]
        arr = arr * (1 - sh); arr[HALF - 3:HALF + 3, int(W / 2 - tw / 2 - 26):int(W / 2 + tw / 2 + 26)] = 0
        arr = arr * (1 - tt[..., None]) + 255 * tt[..., None]; im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    return im


def st4():
    """collages ПОСЛЕ/ДО (2.5 s each) then the abdomen close-up; the text is on screen from the first frame,
    placed only at the top (over the neck) and the bottom (over the shins) so chest and abdomen stay clear"""
    cols = [np.asarray(collage(t, f, None, pill_y=200)).astype(np.float32) / 255 for n, t, f in PAIRS]
    for (n, t, f) in PAIRS:
        collage(t, f, None).save(os.path.join(OUT, f"collage_{n.replace(' ', '_')}.jpg"), quality=94)
    def ov(sl):
        head_text(sl, ["А ВОТ И НАШ РЕЗУЛЬТАТ"], 70, y=100)
        sl.d.rectangle((0, 0, 1, 1), fill=(0, 0, 0, 0))
        bottom(sl, [("Посмотрите на контур живота, талию и форму груди.", BOLD, 34, WHITE)], 1830)
    ovp = os.path.join(TMP, "ov4.png")
    ys = np.arange(H, dtype=np.float32)
    g = np.maximum(np.clip(1 - ys / 200, 0, 1) * 0.75, np.clip((ys - 1690) / 230, 0, 1) * 0.8)
    v = np.zeros((H, W, 4), np.uint8); v[..., :3] = DEEP; v[..., 3] = (g * 255)[:, None]
    overlay_png(ov, ovp, Image.fromarray(v, "RGBA"))
    ovl = np.asarray(Image.open(ovp)).astype(np.float32) / 255
    raw = os.path.join(TMP, "cu.raw")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(SRC, "IMG_3556.MP4"), "-vf",
                    f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS}", "-an", "-f", "rawvideo", "-pix_fmt", "rgb24", raw], check=True)
    cuf = np.fromfile(raw, np.uint8); ncu = len(cuf) // (W * H * 3); cuf = cuf[: ncu * W * H * 3].reshape(ncu, H, W, 3)
    out = os.path.join(OUT, "04.mp4")
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    def put(fr): p.stdin.write((np.clip(fr * (1 - ovl[..., 3:]) + ovl[..., :3] * ovl[..., 3:], 0, 1) * 255).astype(np.uint8).tobytes())
    prev = None
    for c in cols:
        for j in range(int(2.5 * FPS)):
            t = j / FPS; fr = c.copy()
            if prev is not None and t < 0.35: cut = int(W * t / 0.35); fr[:, cut:] = prev[:, cut:]
            put(fr)
        prev = c
    for j in range(ncu): put(cuf[j].astype(np.float32) / 255)
    for _ in range(int(1.0 * FPS)): put(cuf[-1].astype(np.float32) / 255)
    p.stdin.close(); p.wait(); os.remove(raw)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "0.5", "-i", out, "-frames:v", "1", "-q:v", "2", os.path.join(OUT, "04_frame.jpg")], check=True)
    print("done 4", flush=True)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for i, fn in enumerate([st1, st2, st3, st4], 1):   # the consultation story was dropped
        if not ONLY or i in ONLY: fn()
