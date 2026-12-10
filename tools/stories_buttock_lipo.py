"""5 stories 9:16 «Новая попа» (liposuction of back/flanks/arms/saddlebags + lipofilling of the buttocks).

1, 6, 7 — the first-dressing video IMG_0900 (surgeon's and patient's own voices kept, cut in pauses, subtitles);
2, 3 — ДО front / back with short arrows on the problem zones; 4, 5 — ДО/ПОСЛЕ collages (back, profile), one per slide.
Patient's whole head blurred down to the neck (strong, feathered), bare nipples covered with the brand sticker (nipple + areola).
Look of the earlier stories: three powder dots, Montserrat bold/light, static text, light DEEP gradients.

usage: python3 stories_buttock_lipo.py SRC_DIR OUT_DIR [story numbers: 1 2 3 4(=4+5) 6 7]
SRC_DIR holds px/IMG_0900.mp4 (1080x1920 30 fps proxy of IMG_0900.mov) and jpg/IMG_xxxx.jpg (HEIC converted).
"""
import os, sys, subprocess, math
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

SRC, OUT = sys.argv[1:3]
ONLY = {int(a) for a in sys.argv[3:]}
TMP = os.path.join(OUT, ".tmp"); os.makedirs(TMP, exist_ok=True)
VID = os.path.join(SRC, "px", "IMG_0900.mp4")
sys.argv = [sys.argv[0], os.path.join(SRC, "jpg", "IMG_0740.jpg"), TMP]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from surgeon_style import Slide, mont, POWDER, NAVY, DEEP, WHITE, INK, S  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STICKER = os.path.join(ROOT, "assets", "brand_sticker.png")
BEBAS = os.path.join(ROOT, "skills/montage-svg-typography/Шрифты/Коллекция шрифтов/BebasNeueCyrillic.ttf")
W, H, FPS, X = 1080, 1920, 30, 78
BOLD, THIN = 700, 300

# ------------------------------------------------------------------ anonymisation (proxy px, source seconds)
FACE_1A = [(26.2, 1075, 480), (26.5, 1060, 500), (26.75, 1030, 550), (27.0, 990, 560), (27.25, 925, 560), (27.5, 890, 560)]
NIP_1A = []   # side-back view: the nipple never faces the camera here
FACE_1B = [(32.9, 1000, 520), (33.25, 990, 522), (33.75, 999, 511), (34.25, 958, 522), (34.75, 822, 489), (35.25, 765, 511),
           (35.75, 755, 533), (36.25, 753, 544), (36.75, 784, 556), (37.25, 804, 567), (37.75, 902, 567), (38.25, 1011, 600),
           (38.6, 1080, 600)]
NIP_1B = [(37.05, 785, 1112), (37.3, 780, 1135), (37.5, 790, 1140), (37.75, 820, 1150), (38.0, 860, 1150), (38.25, 905, 1147),
          (38.5, 955, 1140), (38.75, 1010, 1150), (38.9, 1046, 1160)]   # before 37.05 the nipple is behind the surgeon
FACE_4 = [(12.85, 971, 622), (13.25, 980, 622), (13.75, 1013, 633), (14.25, 1027, 600), (14.75, 1058, 589), (15.2, 1085, 580)]
NIP_4 = [(14.2, 935, 950), (14.4, 943, 960), (14.9, 959, 965), (15.4, 985, 950), (15.9, 1004, 945), (16.4, 991, 950),
         (16.9, 981, 1000), (17.4, 969, 943), (17.9, 977, 921), (18.4, 989, 929), (18.9, 1009, 986), (19.2, 1030, 1000)]
NIP_D = 52
HEAD = {"1a": (30, -75, 490, 730), "1b": (30, -75, 490, 730), "4": (20, -60, 410, 600)}   # face key -> head oval: dx, dy, w, h
CLEAN = {
    "1a": (23.97, 27.40, [("face_keys", FACE_1A), ("nipple_keys", NIP_1A)]),
    "1b": (32.15, 38.90, [("face_keys", FACE_1B), ("nipple_keys", NIP_1B)]),
    "4": (12.85, 23.28, [("face_keys", FACE_4), ("nipple_keys", NIP_4)]),
    "5": (77.55, 85.60, []),
}


def cleaned(key):
    from anonymize_clip import clean
    a, b, objs = CLEAN[key]
    out = os.path.join(TMP, f"clean_{key}.mp4")
    if os.path.exists(out): return out
    o = []
    for kind, keys in objs:
        if not keys: continue
        k = [(t - a, x, y) for t, x, y in keys]
        if kind == "face_keys":     # whole head to the neck, only while she is in the shot
            dx, dy, hw, hh = HEAD[key]
            o.append(("head_keys_vis", [(t, x + dx, y + dy) for t, x, y in k], 0, hw, hh))
        else:
            o.append(("nipple_keys", k, 0, NIP_D, NIP_D))
    if o: clean(VID, a, b, o, out, STICKER)
    else:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a}", "-t", f"{b - a}", "-i", VID, "-c:v", "libx264", "-crf", "14",
                        "-preset", "fast", "-c:a", "aac", "-b:a", "192k", out], check=True)
    return out


# ------------------------------------------------------------------ text helpers
def wrap(text, f, width):
    out, line = [], ""
    for w in text.split():
        t = (line + " " + w).strip()
        if f.getlength(t) / S <= width or not line: line = t
        else: out.append(line); line = w
    return out + [line]


def dots(sl, y):
    for i in range(3):
        cx = X + 6 + i * 24; sl.d.ellipse(((cx - 6) * S, (y - 6) * S, (cx + 6) * S, (y + 6) * S), fill=POWDER + (255,))


def headline(sl, text, y=150, size=62, maxw=W - 2 * X):
    dots(sl, y - 40)
    f = mont(size, BOLD); rows = wrap(text, f, maxw)
    for r in rows: sl.text((X, y), r, f, WHITE); y += size * 1.1
    return y


def para(sl, y, text, size=30, w=THIN, col=WHITE, lh=1.3, width=W - 2 * X):
    f = mont(size, w)
    for r in wrap(text, f, width): sl.text((X, y), r, f, col); y += size * lh
    return y


def para_h(text, size=30, w=THIN, lh=1.3, width=W - 2 * X):
    return len(wrap(text, mont(size, w), width)) * size * lh


def blank():
    sl = Slide(W, H, Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))); return sl


def done(sl):
    return sl.im.resize((W, H), Image.LANCZOS)


def veil(top_end, bot_start, top_a=0.8, bot_a=0.85, bot_full=None):
    ys = np.arange(H, dtype=np.float32)
    top = np.clip(1 - ys / top_end, 0, 1) ** 1.2 * top_a if top_end else 0 * ys
    bf = bot_full or (bot_start + 300)
    bot = np.clip((ys - bot_start) / (bf - bot_start), 0, 1) ** 1.1 * bot_a
    a = np.maximum(top, bot)
    v = np.zeros((H, W, 4), np.uint8); v[..., :3] = DEEP; v[..., 3] = (a * 255)[:, None]
    return Image.fromarray(v, "RGBA")


def arrow_next(sl, x, y, col=POWDER, n=3):
    """>>> : three chevrons"""
    for i in range(n):
        cx = x + i * 22
        sl.poly([(cx, y - 11), (cx + 11, y), (cx, y + 11)], col, w=3.2, a=255 - i * 60)


def subtitle_png(who, text, y_bottom):
    """speaker label (powder caps) + phrase (white semibold), block ends at y_bottom"""
    sl = blank(); f = mont(42, 600); rows = wrap(text, f, W - 2 * X)
    h = 34 + len(rows) * 42 * 1.22
    y = y_bottom - h
    sl.text((X, y), who.upper(), mont(24, 700), POWDER, spacing=3)
    y += 34
    for r in rows: sl.text((X, y), r, f, WHITE); y += 42 * 1.22
    return np.asarray(done(sl)).astype(np.float32) / 255


# ------------------------------------------------------------------ video stories
def render_video(n, parts, base_png, subs, sub_bottom):
    """parts: CLEAN keys (concatenated, 0.06 s audio cross-fade at each joint); subs: (t0, t1, who, text) in story seconds"""
    clips = [cleaned(k) for k in parts]
    durs = [CLEAN[k][1] - CLEAN[k][0] for k in parts]
    total = sum(durs)
    # audio: concat with short fades at the joints, gentle loudness normalisation
    fa = []
    for i, d in enumerate(durs):
        fa.append(f"[{i}:a]atrim=0:{d},asetpts=PTS-STARTPTS,afade=in:d=0.06,afade=out:st={d - 0.12}:d=0.12[a{i}]")
    fc = ";".join(fa) + ";" + "".join(f"[a{i}]" for i in range(len(durs))) + f"concat=n={len(durs)}:v=0:a=1,loudnorm=I=-15:TP=-1.5[a]"
    wav = os.path.join(TMP, f"a{n}.m4a")
    subprocess.run(["ffmpeg", "-v", "error", "-y"] + sum((["-i", c] for c in clips), []) + ["-filter_complex", fc, "-map", "[a]",
                    "-c:a", "aac", "-b:a", "192k", wav], check=True)
    base = np.asarray(base_png).astype(np.float32) / 255
    subimgs = [(a, b, subtitle_png(w, t, sub_bottom)) for a, b, w, t in subs]
    out = os.path.join(OUT, f"{n:02d}.mp4")
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p",
                          "-c:a", "copy", "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    t0 = 0.0; fi = 0
    for c, d in zip(clips, durs):
        r = subprocess.Popen(["ffmpeg", "-v", "error", "-i", c, "-t", f"{d}", "-vf", f"scale={W}:{H},fps={FPS}", "-f", "rawvideo",
                              "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        nfr = int(round(d * FPS))
        for j in range(nfr):
            buf = r.stdout.read(W * H * 3)
            if len(buf) < W * H * 3: break
            fr = np.frombuffer(buf, np.uint8).reshape(H, W, 3).astype(np.float32) / 255
            fr = fr * (1 - base[..., 3:]) + base[..., :3] * base[..., 3:]
            t = fi / FPS
            for a, b, im in subimgs:
                if a <= t < b:
                    k = min(1.0, (t - a) / 0.15, (b - t) / 0.15)
                    al = im[..., 3:] * k; fr = fr * (1 - al) + im[..., :3] * al
            p.stdin.write((fr * 255).astype(np.uint8).tobytes()); fi += 1
            if j == nfr // 2 and c == clips[0]: Image.fromarray((fr * 255).astype(np.uint8)).save(os.path.join(OUT, f"{n:02d}_frame.jpg"), quality=92)
        r.stdout.close(); r.wait()
    p.stdin.close(); p.wait()
    print("done", n, round(total, 2), flush=True)


def st1():
    sl = blank()
    sl.im.alpha_composite(veil(420, 1250, 0.78, 0.88, 1600).resize((W * S, H * S)))
    sl.d = ImageDraw.Draw(sl.im)
    headline(sl, "ВЫ УЖЕ ВИДЕЛИ СВОЮ НОВУЮ ПОПУ?", y=130, size=60)
    f = mont(32, 600); sl.text((X, 1800), "А теперь покажу, что мы делали", f, WHITE, anchor="lm")
    arrow_next(sl, X + f.getlength("А теперь покажу, что мы делали") / S + 26, 1800)
    d1 = CLEAN["1a"][1] - CLEAN["1a"][0]
    subs = [(0.05, 1.85, "Хирург", "Но попа очень красивая!"),
            (1.85, d1, "Хирург", "Вы видели свою попу?"),
            (d1 + 0.05, d1 + 2.45, "Пациентка", "Нет, ещё не видела"),
            (d1 + 2.45, d1 + 5.15, "Пациентка", "Она никогда не была красивой."),
            (d1 + 5.15, d1 + 6.75, "Пациентка", "С детства")]
    render_video(1, ["1a", "1b"], done(sl), subs, 1720)


def st4():
    sl = blank()
    sl.im.alpha_composite(veil(470, 1200, 0.8, 0.88, 1550).resize((W * S, H * S)))
    sl.d = ImageDraw.Draw(sl.im)
    headline(sl, "А НА СЛЕДУЮЩИЙ ДЕНЬ УЖЕ ОБСУЖДАЛИ РЕЗУЛЬТАТ", y=130, size=56)
    txt = "На первом осмотре ещё сохранялись отёки и синяки. Фигура продолжит меняться по мере восстановления."
    para(sl, 1840 - para_h(txt), txt)
    a = CLEAN["4"][0]
    subs = [(14.0 - a, 17.3 - a, "Хирург", "Вот эти «ушки», видите, уже хорошо"),
            (17.3 - a, 20.8 - a, "Хирург", "А бока пока ещё нет"),
            (20.8 - a, 23.28 - a, "Хирург", "Руки будут ещё меньше")]
    render_video(6, ["4"], done(sl), subs, 1640)


def st5():
    sl = blank()
    sl.im.alpha_composite(veil(470, 1200, 0.8, 0.88, 1550).resize((W * S, H * S)))
    sl.d = ImageDraw.Draw(sl.im)
    headline(sl, "КРАСОТУ НАВЕЛИ. ТЕПЕРЬ ГЛАВНОЕ НЕ ГЕРОЙСТВОВАТЬ!", y=130, size=56)
    txt = "После операции важно дать организму восстановиться и соблюдать рекомендации хирурга."
    para(sl, 1840 - para_h(txt), txt)
    a = CLEAN["5"][0]
    subs = [(77.65 - a, 81.3 - a, "Хирург", "Могу написать справку для мужа, что вам ничего нельзя"),
            (81.3 - a, 84.0 - a, "Пациентка", "У меня там 17-летняя барышня"),
            (84.0 - a, 85.6 - a, "Хирург", "А, ну барышня тогда поможет")]
    render_video(7, ["5"], done(sl), subs, 1660)


# ------------------------------------------------------------------ photo stories
_seg = None


def body_mask(img):
    global _seg
    from rembg import remove, new_session
    if _seg is None: _seg = new_session("u2net_human_seg")
    return np.asarray(remove(Image.fromarray(img), session=_seg, only_mask=True, post_process_mask=True)) > 128


def photo(name):
    return np.asarray(Image.open(os.path.join(SRC, "jpg", name + ".jpg")).convert("RGB")).copy()


# hand-marked (photo px). Heads: centre + radii of the whole head down to the neck; nipples: bare ones only
HEADS = {"IMG_0716": (1060, 220, 380, 420), "IMG_0732": (1110, 300, 470, 470), "IMG_3133": (930, 260, 450, 400)}
NIPPLES = {"IMG_0732": [(1640, 1380, 120)], "IMG_3133": [(1480, 1048, 110)]}
# back pair: tops of the shoulders from the body mask (first body row at neck-centre ± 0.17 x neck->knee).
# Studio rule: shoulder line level and at the same height. The scale comes from neck -> knee (narrowest neck row ->
# knee row), because after liposuction of the arms and back her shoulders are genuinely ~11 % narrower: equal
# shoulder width would blow the ПОСЛЕ body up.
SHOULDERS = {"IMG_0740": ((639, 703), (1615, 694)), "IMG_3134": ((638, 479), (1556, 445))}
NECK_KNEE = {"IMG_0740": 500 - 3375, "IMG_3134": 300 - 3000}
# profile pair: jugular notch (front base of the neck); scale = the back pair's scale of the same session
NOTCH = {"IMG_0732": (1200, 940), "IMG_3133": (1100, 730)}


def prepared(name, cut=True):
    from anonymize_clip import blur_head, put_sticker
    bgr = photo(name)[..., ::-1].copy()
    if name in HEADS: blur_head(bgr, *HEADS[name])
    for cx, cy, d in NIPPLES.get(name, []): put_sticker(bgr, cx, cy, d, {}, STICKER)
    img = bgr[..., ::-1].copy()
    if cut:
        a = cv2.GaussianBlur(body_mask(img).astype(np.float32), (0, 0), 2)[..., None]
        img = (img * a).astype(np.uint8)
    return img


def place(img, M, w, h):
    return Image.fromarray(cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_AREA, borderValue=(0, 0, 0)))


def static_story(n, im):
    jp = os.path.join(OUT, f"{n:02d}.jpg"); im.convert("RGB").save(jp, quality=95)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", jp, "-t", "15", "-r", str(FPS), "-c:v", "libx264", "-crf", "17",
                    "-pix_fmt", "yuv420p", "-tune", "stillimage", "-movflags", "+faststart", os.path.join(OUT, f"{n:02d}.mp4")], check=True)
    print("done", n, flush=True)


# ---- ДО slides: short arrows next to (not out of) the words, thin Montserrat
# (target x, y in photo px, label, direction of the label from the target: dx, dy)
ZONES = {
    "IMG_0716": [(380, 1330, "руки", -1, -1), (1760, 1330, "руки", 1, -1), (610, 1880, "бока", -1, -1), (1640, 1880, "бока", 1, -1),
                 (590, 2420, "впадины", -1, 0), (1720, 2420, "впадины", 1, 0), (560, 2760, "«ушки»", -1, 1), (1745, 2770, "«ушки»", 1, 1)],
    "IMG_0740": [(452, 1330, "руки", -1, -1), (1852, 1320, "руки", 1, -1), (1452, 1690, "спина", 1, -1), (700, 1760, "бока", -1, -1),
                 (640, 2290, "впадины", -1, 0), (1712, 2290, "впадины", 1, 0), (595, 2640, "«ушки»", -1, 1), (1735, 2640, "«ушки»", 1, 1)],
}


def zone_marks(sl, M, ox, oy, items):
    f = mont(30, THIN)
    for x, y, lab, dx, dy in items:
        tx, ty = M[0, 0] * x + M[0, 2] + ox, M[1, 1] * y + M[1, 2] + oy
        n = math.hypot(dx, dy * 0.6); ux, uy = dx / n, dy * 0.6 / n
        a0 = (tx + ux * 64, ty + uy * 64); a1 = (tx + ux * 10, ty + uy * 10)      # short arrow, ends just before the zone
        sl.poly([a0, a1], WHITE, w=2.4); sl.head([a0, a1], WHITE, w=2.4, size=13, filled=True)
        tw = f.getlength(lab) / S
        lx = a0[0] + ux * 14 - (tw if dx < 0 else 0) if dx else a0[0] - tw / 2
        ly = a0[1] + uy * 14
        lx = min(max(lx, 14), W - 14 - tw)
        # soft shadow under the thin letters, no outline
        sh = Image.new("L", (W * S, H * S), 0); ImageDraw.Draw(sh).text((lx * S, ly * S), lab, font=f, fill=200, anchor="lm")
        sh = sh.filter(__import__("PIL.ImageFilter", fromlist=["x"]).GaussianBlur(10))
        dark = Image.new("RGBA", sh.size, DEEP + (0,)); dark.putalpha(sh)
        sl.im.alpha_composite(dark); sl.d = ImageDraw.Draw(sl.im)
        sl.text((lx, ly), lab, f, WHITE, anchor="lm")


def before_slide(n, name, cx_src, k, top, y_src, title, texts):
    ph_h = H - top
    img = prepared(name, cut=False)
    M = np.float32([[k, 0, W / 2 - k * cx_src], [0, k, -k * y_src]])
    ph = np.asarray(place(img, M, W, ph_h)).astype(np.float32)
    base = np.zeros((H, W, 3), np.float32); base[:] = DEEP; base[top:] = ph
    ys = np.arange(H, dtype=np.float32)
    fade_top = np.clip((ys - top) / 120, 0, 1)                      # photo melts into the navy header
    base = base * fade_top[:, None, None] + np.float32(DEEP) * (1 - fade_top[:, None, None])
    im = Image.fromarray(base.astype(np.uint8)).convert("RGBA")
    th = sum(para_h(t, 30, THIN) + 14 for t in texts)
    im.alpha_composite(veil(0, H - th - 260, 0, 0.9, H - th - 40))
    sl = Slide(W, H, im.resize((W * S, H * S), Image.LANCZOS))
    zone_marks(sl, M, 0, top, ZONES[name])
    if title: headline(sl, title, y=130, size=64)
    else: dots(sl, 110)
    y = H - 60 - th
    for t in texts: y = para(sl, y, t, 30, THIN) + 14
    static_story(n, done(sl))


def st2():
    before_slide(2, "IMG_0716", 1134, 0.476, 230, 460, "А ВОТ НАШЕ ДО",
                 ["У моей пациентки были выраженные впадины в области ягодиц, не хватало округлости и объёма в отдельных зонах."])


def st3():
    before_slide(3, "IMG_0740", 1134, 0.476, 150, 420, None,
                 ["Также имелись локальные жировые отложения в области спины, боков, рук и «ушек» на бёдрах.",
                  "Хотелось сделать переход от талии к ягодицам более плавным, а сами ягодицы округлее."])


# ---- ДО/ПОСЛЕ collages as always: ПОСЛЕ on top, ДО below, 960 px each, black background, shoulders aligned
HALF, BODY, SH_Y = 960, 870, 150      # neck -> knee = 870 px in the collage


def half_back(name):
    (x1, y1), (x2, y2) = SHOULDERS[name]
    ang = math.degrees(math.atan2(y2 - y1, x2 - x1)); k = BODY / abs(NECK_KNEE[name])
    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
    M = cv2.getRotationMatrix2D((float(cx), float(cy)), float(ang), float(k)); M[0, 2] += W / 2 - cx; M[1, 2] += SH_Y - cy
    return place(prepared(name), M, W, HALF), k


def half_profile(name, k, ax=560):
    x, y = NOTCH[name]
    M = np.float32([[k, 0, ax - k * x], [0, k, SH_Y + 30 - k * y]])
    return place(prepared(name), M, W, HALF)


def collage_img(top_im, bot_im):
    fr = np.concatenate([np.asarray(top_im), np.asarray(bot_im)], 0).astype(np.float32)
    y = np.arange(H, dtype=np.float32)[:, None, None] % HALF
    fr *= np.clip(y / 40, 0, 1) * np.clip((HALF - y) / 40, 0, 1)        # soft cut at the chin / at the knees
    return Image.fromarray(np.clip(fr, 0, 255).astype(np.uint8))


def collage_story(n, im, title, texts):
    th = sum(para_h(t, 28, w_) + 10 for t, w_ in texts)
    v = veil(240 if title else 0, H - th - 200, 0.85 if title else 0, 0.9, H - th - 30)
    im = im.convert("RGBA"); im.alpha_composite(v)
    sl = Slide(W, H, im.resize((W * S, H * S), Image.LANCZOS))
    if title: headline(sl, title, y=100, size=60)
    y = H - 50 - th
    for t, w_ in texts: y = para(sl, y, t, 28, w_) + 10
    static_story(n, done(sl))


def st_collages():
    after_b, k_a = half_back("IMG_3134"); before_b, k_b = half_back("IMG_0740")
    back = collage_img(after_b, before_b); back.save(os.path.join(OUT, "collage_back.jpg"), quality=94)
    side = collage_img(half_profile("IMG_3133", k_a), half_profile("IMG_0732", k_b)); side.save(os.path.join(OUT, "collage_profile.jpg"), quality=94)
    collage_story(4, back, "А ВОТ НАШЕ ПОСЛЕ",
                  [("Выполнили липосакцию спины, боков, рук и области «галифе». Полученную жировую ткань использовали для липофилинга ягодиц.", THIN)])
    collage_story(5, side, None,
                  [("В результате добавили объём в зонах впадин, сформировали более округлый контур ягодиц и подчеркнули переход от талии к бёдрам.", THIN)])


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for i, fn in [(1, st1), (2, st2), (3, st3), (4, st_collages), (6, st4), (7, st5)]:
        if not ONLY or i in ONLY: fn()
