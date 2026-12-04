"""5 stories 9:16 'Пупок не по центру' (abdominoplasty after a previous liposuction).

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
PAIRS = [("анфас", 19.0, "IMG_1161.JPG"), ("профиль", 13.0, "IMG_3545.JPG"), ("три четверти", 16.3, "IMG_3543.JPG")]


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
        cx = X + 6 + i * 24; sl.d.ellipse(((cx - 6) * S, 164 * S, (cx + 6) * S, 176 * S), fill=POWDER + (255,))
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


# ------------------------------------------------------------------ video stories
def clip(fn, a, b, path, speed=1.0):
    d = (b - a) / speed
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a}", "-t", f"{b - a}", "-i", os.path.join(SRC, fn),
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
         f"[{k + 1}:a]afade=in:d=0.05,afade=out:st={dur - 0.12}:d=0.12,aresample=48000[a]"
    out = os.path.join(OUT, f"{n:02d}.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y"] + sum((["-i", p] for p in parts), []) + ["-loop", "1", "-i", ov,
                    "-ss", f"{aa}", "-t", f"{dur}", "-i", os.path.join(SRC, af), "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
                    "-t", f"{dur}", "-r", str(FPS), "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", out], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{dur / 2}", "-i", out, "-frames:v", "1", "-q:v", "2",
                    os.path.join(OUT, f"{n:02d}_frame.jpg")], check=True)
    print("done", n, round(dur, 2), flush=True)


def st1():
    video_story(1, [("IMG_3642.MP4", 11.1, 24.5)], ("IMG_3642.MP4", 11.1, 24.5),
                lambda sl: (head_text(sl, ["А ВЫ ЗНАЛИ, ЧТО ПУПОК", "МОЖЕТ БЫТЬ РАСПОЛОЖЕН", "НЕ ПО ЦЕНТРУ?"]),
                            bottom(sl, [("И это не единственная особенность, которую мы учитывали при планировании операции.", THIN, 38, WHITE)])))


def st2():
    video_story(2, [("IMG_3641.MP4", 8.8, 13.6), ("IMG_3642.MP4", 2.0, 6.6)], ("IMG_3641.MP4", 8.8, 18.1),
                lambda sl: (head_text(sl, ["МОЯ ПАЦИЕНТКА УЖЕ ДЕЛАЛА", "ЛИПОСАКЦИЮ ЖИВОТА…"]),
                            para(sl, X, 420, "Но после неё остались небольшие неровности.", 40, THIN, WHITE),
                            bottom(sl, [("Поэтому мы запланировали абдоминопластику.", BOLD, 40, WHITE)])))


def st3():
    video_story(3, [("IMG_3641.MP4", 18.1, 24.5), ("IMG_3643.MP4", 0.5, 9.0)], ("IMG_3641.MP4", 18.1, 33.0),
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
ANCH = {19.0: ((1195, 1378), 0.50), 13.0: ((1558, 1314), 0.62), 16.3: ((1218, 1410), 0.52),
        "IMG_1161.JPG": ((723, 728), 0.50), "IMG_3545.JPG": ((1046, 660), 0.62), "IMG_3543.JPG": ((787, 728), 0.52)}


def placed(img, key, k, w, h, ay_frac=0.30):
    m = body_mask(img); (ax, ay), fx = ANCH[key]
    M = np.float32([[k, 0, fx * w - k * ax], [0, k, ay_frac * h - k * ay]])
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


def st4():
    top, bot = 470, 1380; ph = bot - top
    frames = []
    for name, t, f in PAIRS:
        im, cw, gap = pair_image(t, f, W, ph)
        frames.append((name, im, cw, gap))
    def ov(sl):
        head_text(sl, ["А ВОТ И НАШ РЕЗУЛЬТАТ"], 80)
        para(sl, X, 340, "Посмотрите на контур живота, талию и форму груди.", 36, THIN, WHITE)
        bottom(sl, [("Для сравнения используем одинаковые ракурсы ДО и ПОСЛЕ.", BOLD, 34, WHITE),
                    ("Рубцы и ткани продолжают восстанавливаться.", 400, 30, POWDER)], 1700)
    ovp = os.path.join(TMP, "ov4.png"); overlay_png(ov, ovp, veil(0.0001, 1300, 0, 0.0, base=0.0))
    ovl = np.asarray(Image.open(ovp)).astype(np.float32) / 255
    labels = []
    for name, im, cw, gap in frames:
        L = Slide(W, H, Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)))
        pill(L, 16, top + 16, "ДО", NAVY, WHITE); pill(L, cw + gap + 16, top + 16, "ПОСЛЕ", POWDER, NAVY)
        L.text((W / 2, bot - 40), name, mont(26, 500), WHITE, "mm", a=220)
        labels.append(np.asarray(L.im.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255)
    # close-up of the abdomen after (IMG_3556), slowed slightly
    cu = os.path.join(TMP, "cu.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(SRC, "IMG_3556.MP4"), "-vf",
                    f"scale={W}:{ph}:force_original_aspect_ratio=increase,crop={W}:{ph},fps={FPS}", "-an", "-f", "rawvideo", "-pix_fmt", "rgb24", cu + ".raw"], check=True)
    raw = np.fromfile(cu + ".raw", np.uint8); ncu = len(raw) // (W * ph * 3); cuf = raw[: ncu * W * ph * 3].reshape(ncu, ph, W, 3)
    seq = []
    for i, (name, im, cw, gap) in enumerate(frames):
        A = np.asarray(im).astype(np.float32) / 255
        seq += [("pair", i, A, j / FPS) for j in range(int(2.4 * FPS))]
    seq += [("cu", None, None, j / FPS) for j in range(ncu)]
    out = os.path.join(OUT, "04.mp4")
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out],
                         stdin=subprocess.PIPE)
    bg = np.zeros((H, W, 3), np.float32); bg[:] = np.float32(NAVY) / 255 * 0.6
    prev = None; mid = None
    for kind, i, A, t in seq:
        fr = bg.copy()
        if kind == "pair":
            img = A.copy()
            if prev is not None and t < 0.35:          # quick wipe from the previous angle
                cut = int(W * (t / 0.35)); img[:, cut:] = prev[:, cut:]
            fr[top:bot] = img
            L = labels[i]; fr = fr * (1 - L[..., 3:]) + L[..., :3] * L[..., 3:]
            if t >= 2.4 - 1 / FPS: prev = A
        else:
            idx = min(int(t * FPS), ncu - 1); fr[top:bot] = cuf[idx].astype(np.float32) / 255
            if mid is None: mid = fr.copy()
        fr = fr * (1 - ovl[..., 3:]) + ovl[..., :3] * ovl[..., 3:]
        p.stdin.write((np.clip(fr, 0, 1) * 255).astype(np.uint8).tobytes())
    p.stdin.close(); p.wait(); os.remove(cu + ".raw")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "1.2", "-i", out, "-frames:v", "1", "-q:v", "2", os.path.join(OUT, "04_frame.jpg")], check=True)
    print("done 4", flush=True)


def st5():
    im, cw, gap = pair_image(PAIRS[1][1], PAIRS[1][2], W, H - 200)
    base = Image.new("RGB", (W, H), (0, 0, 0)); base.paste(im, (0, 100))
    base = Image.fromarray((np.asarray(base).astype(np.float32) * 0.55).astype(np.uint8)).convert("RGBA")
    base.alpha_composite(veil(900, 1000, 0.7, 0.9, base=0.1))
    sl = Slide(W, H, base.resize((W * S, H * S)))
    head_text(sl, ["А ЕСЛИ МЕНЯ ТОЖЕ", "НЕ УСТРАИВАЕТ РЕЗУЛЬТАТ", "ПРЕДЫДУЩЕЙ ЛИПОСАКЦИИ?"])
    pill(sl, 30, 560, "ДО", NAVY, WHITE); pill(sl, cw + gap + 30, 560, "ПОСЛЕ", POWDER, NAVY)
    y = 1180
    y = para(sl, X, y, "Даже если операция уже была, можно обсудить варианты повторной коррекции.", 36, BOLD, WHITE)
    y = para(sl, X, y + 16, "На консультации я оценю состояние тканей, разберу, почему могли остаться неровности, и расскажу, что можно сделать в вашем случае.", 32, THIN, WHITE)
    y = para(sl, X, y + 16, "Обсудим также стоимость и восстановление.", 32, THIN, WHITE)
    bt = "Записаться на консультацию"; fb = mont(38, BOLD); bw = fb.getlength(bt) / S; by = y + 40
    sl.rrect((W / 2 - bw / 2 - 50, by, W / 2 + bw / 2 + 50, by + 96), 48, POWDER); sl.text((W / 2, by + 48), bt, fb, NAVY, "mm")
    sl.im.resize((W, H), Image.LANCZOS).convert("RGB").save(os.path.join(OUT, "05.jpg"), quality=95)
    print("done 5", flush=True)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for i, fn in enumerate([st1, st2, st3, st4, st5], 1):
        if not ONLY or i in ONLY: fn()
