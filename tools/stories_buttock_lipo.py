"""5 stories 9:16 «Новая попа» (liposuction of back/flanks/arms/saddlebags + lipofilling of the buttocks).

1, 4, 5 — the first-dressing video IMG_0900 (surgeon's and patient's own voices kept, cut in pauses, subtitles);
2 — ДО photos (back + 3/4) with arrows on the problem zones; 3 — ДО/ПОСЛЕ collages (back + profile).
Patient's face blurred (hand-keyed oval), bare nipples covered with the brand sticker (nipple + areola only).
Look of the earlier stories: three powder dots, Montserrat bold/light, static text, light DEEP gradients.

usage: python3 stories_buttock_lipo.py SRC_DIR OUT_DIR [story numbers...]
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
FACE_WH, NIP_D = (250, 360), 52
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
        if kind == "face_keys":     # oval visible only while the face is in the shot
            o.append(("face_keys_vis", k, 0, *FACE_WH))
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
    render_video(4, ["4"], done(sl), subs, 1640)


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
    render_video(5, ["5"], done(sl), subs, 1660)


# ------------------------------------------------------------------ photo stories
_seg = None


def body_mask(img):
    global _seg
    from rembg import remove, new_session
    if _seg is None: _seg = new_session("u2net_human_seg")
    return np.asarray(remove(Image.fromarray(img), session=_seg, only_mask=True, post_process_mask=True)) > 128


def photo(name):
    return np.asarray(Image.open(os.path.join(SRC, "jpg", name + ".jpg")).convert("RGB")).copy()


def blur_face(img, cx, cy, rx, ry):
    from anonymize_clip import blur_ellipse
    bgr = img[..., ::-1].copy(); blur_ellipse(bgr, cx, cy, rx, ry, pixel=True); return bgr[..., ::-1].copy()


def sticker_on(img, cx, cy, d):
    from anonymize_clip import put_sticker
    bgr = img[..., ::-1].copy(); put_sticker(bgr, cx, cy, d, {}, STICKER); return bgr[..., ::-1].copy()


# hand-marked (photo px): shoulder points for the shoulder-to-shoulder alignment, faces and bare nipples
SHOULDERS = {"IMG_0740": ((472, 1000), (1760, 1000)), "IMG_3134": ((520, 520), (1744, 520))}
PROFILE_ANCHOR = {"IMG_0732": (1000, 860), "IMG_3133": (892, 600)}     # top of the shoulder (profile)
FACES = {"IMG_0732": (1330, 380, 190, 260), "IMG_3133": (1140, 260, 180, 250)}
NIPPLES = {"IMG_0732": [(1640, 1380, 120)], "IMG_3133": [(1480, 1048, 110)]}
K_AFTER = (1760 - 472) / (1744 - 520)   # the after-session photos are shot a little further away


def prepared(name, cut=True):
    img = photo(name)
    if name in FACES: img = blur_face(img, *FACES[name])
    for cx, cy, d in NIPPLES.get(name, []): img = sticker_on(img, cx, cy, d)
    if cut:
        a = cv2.GaussianBlur(body_mask(img).astype(np.float32), (0, 0), 2)[..., None]
        img = (img * a).astype(np.uint8)
    return img


def place(img, M, w, h):
    return Image.fromarray(cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_AREA, borderValue=(0, 0, 0)))


def shoulder_fit(name, img, w, h, sw, sy):
    """shoulders level, shoulder width = sw, shoulder line at y = sy, centred"""
    (x1, y1), (x2, y2) = SHOULDERS[name]
    ang = math.degrees(math.atan2(y2 - y1, x2 - x1)); k = sw / math.hypot(x2 - x1, y2 - y1)
    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
    M = cv2.getRotationMatrix2D((float(cx), float(cy)), float(ang), float(k)); M[0, 2] += w / 2 - cx; M[1, 2] += sy - cy
    return place(img, M, w, h), M


def anchor_fit(name, img, w, h, k, ax, ay):
    x, y = PROFILE_ANCHOR[name]
    M = np.float32([[k, 0, ax - k * x], [0, k, ay - k * y]])
    return place(img, M, w, h), M


def pill_b(d, x, y, txt, col, size=46):
    fnt = ImageFont.truetype(BEBAS, size); tw = fnt.getlength(txt); hh = int(size * 1.1); ww = int(tw + 44)
    d.rounded_rectangle((x, y, x + ww, y + hh), radius=hh // 2, fill=col)
    d.text((x + ww / 2, y + hh / 2 + 2), txt, font=fnt, fill=(28, 24, 40), anchor="mm")


def static_story(n, im):
    jp = os.path.join(OUT, f"{n:02d}.jpg"); im.convert("RGB").save(jp, quality=95)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", jp, "-t", "15", "-r", str(FPS), "-c:v", "libx264", "-crf", "17",
                    "-pix_fmt", "yuv420p", "-tune", "stillimage", "-movflags", "+faststart", os.path.join(OUT, f"{n:02d}.mp4")], check=True)
    print("done", n, flush=True)


# arrows on the ДО photos: (target x, y in photo px, label, side the arrow comes from)
ARROWS = {
    "IMG_0740": [(420, 1330, "руки", "l"), (760, 1700, "бока", "l"), (660, 2290, "впадины", "l"), (610, 2600, "«ушки»", "l"),
                 (1380, 1330, "спина", "r"), (1720, 2290, "впадины", "r")],
    "IMG_0742": [(1590, 1330, "руки", "r"), (1190, 1760, "бока", "l"), (1430, 2330, "впадины", "r"), (1470, 2640, "«ушки»", "r")],
}


def arrows(sl, M, ox, oy, items, cw):
    f = mont(24, 600)
    for x, y, lab, side in items:
        tx, ty = M[0, 0] * x + M[0, 1] * y + M[0, 2] + ox, M[1, 0] * x + M[1, 1] * y + M[1, 2] + oy
        dx = -1 if side == "l" else 1
        sx, sy = tx + dx * 74, ty - 34
        sx = min(max(sx, ox + 10), ox + cw - 10)                # arrow starts inside its photo
        sl.poly([(sx, sy), (tx - dx * 6, ty - 3)], POWDER, w=3)
        sl.head([(sx, sy), (tx - dx * 6, ty - 3)], POWDER, w=3, size=14, filled=True)
        tw = f.getlength(lab) / S
        lx = sx - tw - 6 if dx < 0 else sx + 6
        lx = min(max(lx, ox + 12), ox + cw - 12 - tw)          # label stays inside its photo
        sl.rrect((lx - 8, sy - 30, lx + tw + 8, sy - 2), 12, DEEP, a=170)
        sl.text((lx, sy - 16), lab, f, WHITE, anchor="lm")


def st2():
    cw, ch, gap, top = 492, 900, 16, 250
    base = Image.new("RGBA", (W, H), DEEP + (255,))
    xs = [(W - 2 * cw - gap) // 2, (W - 2 * cw - gap) // 2 + cw + gap]
    k = 0.265
    Ms = {}
    for (name, cx_src), x0 in zip([("IMG_0740", 1116), ("IMG_0742", 1330)], xs):
        img = prepared(name, cut=False)
        M = np.float32([[k, 0, cw / 2 - k * cx_src], [0, k, 30 - k * 640]])
        base.paste(place(img, M, cw, ch), (x0, top)); Ms[name] = (M, x0)
    sl = Slide(W, H, base.resize((W * S, H * S), Image.LANCZOS))
    for name, (M, x0) in Ms.items(): arrows(sl, M, x0, top, ARROWS[name], cw)
    d = ImageDraw.Draw(sl.im)
    headline(sl, "А ВОТ НАШЕ ДО", y=150, size=64)
    y = top + ch + 56
    for t in ["У моей пациентки были выраженные впадины в области ягодиц, не хватало округлости и объёма в отдельных зонах.",
              "Также имелись локальные жировые отложения в области спины, боков, рук и «ушек» на бёдрах.",
              "Хотелось сделать переход от талии к ягодицам более плавным, а сами ягодицы округлее."]:
        y = para(sl, y, t, 33, THIN) + 22
    print("st2 text ends", int(y))
    static_story(2, done(sl))


def st3():
    cw, ch, gx, gy, top = 516, 600, 16, 16, 240
    x0s = [(W - 2 * cw - gx) // 2, (W - 2 * cw - gx) // 2 + cw + gx]
    sw = 270
    k_b = sw / math.hypot(1760 - 472, 0)
    cells = {}
    # back pair: shoulders level, same width, same height
    cells[("after", 0)] = shoulder_fit("IMG_3134", prepared("IMG_3134"), cw, ch, sw, 115)[0]
    cells[("before", 0)] = shoulder_fit("IMG_0740", prepared("IMG_0740"), cw, ch, sw, 115)[0]
    # profile pair: same scale as the back pair of its session, anchored at the top of the shoulder
    cells[("before", 1)] = anchor_fit("IMG_0732", prepared("IMG_0732"), cw, ch, k_b, cw * 0.46, 115)[0]
    cells[("after", 1)] = anchor_fit("IMG_3133", prepared("IMG_3133"), cw, ch, k_b * K_AFTER, cw * 0.46, 115)[0]
    base = Image.new("RGBA", (W, H), DEEP + (255,))
    for r, row in enumerate(["after", "before"]):
        for c in range(2):
            cell = np.asarray(cells[(row, c)]).astype(np.float32)
            yy = np.arange(ch, dtype=np.float32)[:, None, None]
            cell *= np.clip((ch - yy) / 40, 0, 1)            # soft fade at the knees
            base.paste(Image.fromarray(cell.astype(np.uint8)), (x0s[c], top + r * (ch + gy)))
    d = ImageDraw.Draw(base)
    pill_b(d, x0s[0] + 16, top + 16, "ПОСЛЕ", (233, 214, 242)); pill_b(d, x0s[0] + 16, top + ch + gy + 16, "ДО", (232, 212, 206))
    sl = Slide(W, H, base.resize((W * S, H * S), Image.LANCZOS))
    headline(sl, "А ВОТ НАШЕ ПОСЛЕ", y=140, size=64)
    y = top + 2 * ch + gy + 40
    for t, w_ in [("Выполнили липосакцию спины, боков, рук и области «галифе».", 600),
                  ("Полученную жировую ткань использовали для липофилинга ягодиц.", 600),
                  ("В результате добавили объём в зонах впадин, сформировали более округлый контур ягодиц и подчеркнули переход от талии к бёдрам.", THIN)]:
        y = para(sl, y, t, 28, w_) + 12
    print("st3 text ends", int(y))
    static_story(3, done(sl))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for i, fn in [(1, st1), (2, st2), (3, st3), (4, st4), (5, st5)]:
        if not ONLY or i in ONLY: fn()
