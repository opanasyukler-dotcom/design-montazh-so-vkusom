"""Full (uncut) videos of the buttock-lipofilling patient: whole head blurred, brand stickers on the nipples + areolas,
groin blurred where the underwear is down, subtitles for all the speech.

usage: python3 full_videos_buttock.py SRC_DIR OUT_DIR [0900 0901] [--check]
SRC_DIR holds px/IMG_0900.mp4 and px/IMG_0901.mp4 (1080x1920 30 fps proxies of the .mov files).
--anon: anonymised picture only, no subtitles (IMG_<v>_anon.mp4, the source the cut stories are made from)
--check: no render, writes check_<v>.jpg sheets with the head / sticker / groin outlines every 0.25 s.

All positions are hand-marked from 1:1 zooms of the proxy (source px, source seconds).
"""
import os, sys, subprocess, numpy as np, cv2
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from anonymize_clip import blur_head, blur_ellipse, put_sticker       # noqa: E402
_argv = sys.argv[:]          # surgeon_style reads a photo + out dir from argv at import
sys.argv = [_argv[0], os.path.join(_argv[1], "jpg", "IMG_0740.jpg"), os.path.join(_argv[2], ".tmp")]
os.makedirs(sys.argv[2], exist_ok=True)
from surgeon_style import Slide, mont, POWDER, WHITE, S              # noqa: E402
sys.argv = _argv

W, H, FPS, X = 1080, 1920, 30, 78
STICKER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "brand_sticker.png")

# ---------------------------------------------------------------- IMG_0900 (108 s)
# head tracks: face centres (t, x, y); the oval is shifted up from the face to take the whole head with the hair
H00 = [
    [(0.0, 1040, 640), (0.3, 1045, 640), (0.5, 1060, 640)],
    [(4.5, 1060, 470), (5.0, 1000, 470), (6.0, 1030, 480), (7.0, 1010, 630), (8.0, 1000, 670), (9.0, 990, 710), (9.25, 960, 720),
     (10.0, 990, 670), (11.0, 970, 670), (12.0, 990, 600), (12.85, 971, 622), (13.25, 980, 622), (13.75, 1013, 633),
     (14.25, 1027, 600), (14.75, 1058, 589), (15.2, 1085, 580), (15.5, 1100, 580)],
    [(24.6, 1040, 470), (25.0, 1040, 470), (26.0, 1050, 480), (26.2, 1075, 480), (26.5, 1060, 500), (26.75, 1030, 550),
     (27.0, 990, 560), (27.25, 925, 560), (27.5, 890, 560), (27.75, 915, 562), (28.0, 910, 550), (28.25, 942, 537),
     (28.5, 975, 500), (28.75, 1045, 400), (29.0, 1090, 380)],
    [(32.9, 1000, 520), (33.25, 990, 522), (33.75, 999, 511), (34.25, 958, 522), (34.75, 822, 489), (35.25, 765, 511),
     (35.75, 755, 533), (36.25, 753, 544), (36.75, 784, 556), (37.25, 804, 567), (37.75, 902, 567), (38.25, 1011, 600),
     (38.6, 1080, 600), (38.9, 1100, 600)],
    [(48.8, 1060, 560), (49.0, 1047, 567), (49.5, 1030, 533), (50.0, 1030, 533), (50.5, 1047, 500), (50.8, 1080, 500)],
]
# nipple tracks (re-aimed on 180 px crops centred on each key); between keys the point follows the picture by optical flow
N00 = [
    [(0.0, 931, 1080), (0.25, 981, 1091), (0.3, 990, 1093)],
    [(2.1, 1016, 1070), (2.25, 1014, 1049), (2.5, 1008, 1027), (2.75, 1007, 1007), (3.0, 1068, 964), (3.25, 1056, 963),
     (3.5, 1043, 967), (3.75, 1060, 982), (4.0, 961, 943), (4.25, 903, 892), (4.5, 892, 835), (4.75, 872, 785), (5.0, 851, 745),
     (5.25, 869, 785), (5.5, 854, 795), (5.75, 861, 835), (6.0, 876, 855), (6.25, 878, 890), (6.5, 870, 920), (6.75, 864, 955),
     (7.0, 865, 960), (7.25, 864, 990), (7.5, 859, 990), (7.75, 850, 1020), (8.0, 841, 1020), (8.25, 845, 1030), (8.5, 846, 1025),
     (8.75, 845, 1050), (9.0, 831, 1050), (9.25, 829, 1035), (9.5, 825, 1040), (9.75, 805, 1040), (10.0, 814, 1030),
     (10.25, 799, 1010), (10.5, 796, 1018), (10.75, 796, 1005), (11.0, 796, 1002), (11.25, 804, 1000), (11.5, 810, 990),
     (11.75, 806, 985), (12.0, 809, 965), (12.25, 811, 950), (12.5, 820, 965), (12.75, 825, 960), (13.0, 845, 955),
     (13.25, 865, 950), (13.5, 875, 940), (13.75, 895, 940), (14.2, 903, 925), (14.4, 923, 925), (14.9, 958, 945),
     (15.4, 975, 935), (15.9, 994, 953), (16.4, 979, 959), (16.9, 967, 980), (17.4, 965, 950), (17.9, 974, 928),
     (18.4, 953, 954), (18.9, 1004, 994), (19.2, 1018, 1005)],
    [(27.1, 813, 1082), (27.25, 775, 1077), (27.5, 748, 1089), (27.75, 745, 1100), (28.0, 754, 1117), (28.25, 776, 1122),
     (28.5, 830, 1117), (28.75, 928, 1064), (29.0, 1018, 1027)],
    [(37.05, 785, 1112), (37.3, 780, 1135), (37.5, 790, 1140), (37.75, 820, 1150), (38.0, 860, 1150), (38.25, 905, 1147),
     (38.5, 955, 1140), (38.75, 1010, 1150), (38.9, 1046, 1160), (39.0, 1073, 1150), (39.1, 1095, 1150)],
    [(48.9, 1022, 1092), (49.5, 948, 1080), (50.0, 944, 1090), (50.5, 975, 1123), (50.8, 1025, 1138)],
]
# while the breast is seen in profile the nipple sits on the silhouette edge: the sticker is moved this far into the
# breast (+x, she faces left) so it lies on the skin and still covers the nipple + areola. (track, from, to)
PROFILE00 = [(0, 0.0, 0.3), (1, 3.9, 19.2), (2, 27.1, 29.0), (3, 37.0, 39.1), (4, 48.9, 50.8)]
# ---------------------------------------------------------------- IMG_0901 (34.4 s)
# head tracks: head centres
H01 = [
    [(0, 548, 270), (1, 688, 520), (2, 928, 548), (3, 1000, 600), (4, 1030, 640), (5, 1040, 660), (6, 1030, 660),
     (7, 1030, 720), (8, 980, 660), (9, 880, 560), (10, 912, 632), (11, 1000, 660), (11.5, 1060, 660), (12.0, 1100, 640),
     (12.5, 1060, 600), (13, 940, 580), (14, 910, 660), (15, 870, 720), (16, 780, 700), (17, 750, 660), (18, 760, 560),
     (19, 780, 520), (20, 800, 480), (21, 760, 520), (22, 690, 570), (23, 700, 480), (24, 670, 500), (25, 690, 320),
     (26, 680, 250), (27, 690, 200), (28, 700, 220), (29, 680, 220), (30, 850, 200), (31, 850, 200), (32, 850, 200),
     (33, 830, 380), (34, 630, 400), (34.4, 600, 410)],
]
N01 = [
    [(32.25, 535, 728), (32.5, 538, 758), (32.75, 530, 808), (33.0, 527, 842), (33.25, 510, 880), (33.5, 462, 900),
     (33.65, 442, 913), (33.8, 435, 919), (34.0, 438, 970), (34.15, 444, 964), (34.3, 425, 975), (34.4, 420, 976)],
    [(34.1, 355, 955), (34.15, 340, 955), (34.3, 275, 962), (34.4, 262, 962)],
]
PROFILE01 = [(0, 32.2, 34.02)]
G01 = [[(33.95, 420, 1730), (34.1, 445, 1730), (34.3, 500, 1760), (34.4, 510, 1765)]]

VID = {
    "0900": dict(heads=H00, head_kind="face", nips=N00, groin=[], oval=(490, 730), off=(30, -75), profile=PROFILE00),
    "0901": dict(heads=H01, head_kind="centre", nips=N01, groin=G01, oval=(420, 560), off=(0, 0), profile=PROFILE01),
}
NIP_D = 64
INWARD = 18

# ---------------------------------------------------------------- subtitles (source seconds)
SUR, PAT = "Хирург", "Пациентка"
SUBS = {
    "0900": [
        (0.74, 3.84, SUR, "Немножко объём уйдёт, потому что мы сюда больше объёма добавили."),
        (3.84, 7.63, SUR, "Сюда мы добавляли только верх,"),
        (7.63, 11.09, SUR, "а сюда ещё добавляли нижнюю часть,"),
        (11.09, 14.2, SUR, "чтобы сделать округлее."),
        (14.2, 17.3, SUR, "Вот эти «ушки», видите, уже хорошо."),
        (17.3, 21.07, SUR, "А бока пока ещё нет."),
        (21.07, 24.52, SUR, "Руки будут ещё меньше. И вот тут всё будет ещё меньше."),
        (24.52, 25.84, SUR, "Но попа очень красивая!"),
        (25.84, 27.4, SUR, "Вы видели свою попу?"),
        (30.46, 33.24, SUR, "Вы сами себя видели?"),
        (33.38, 35.0, PAT, "Нет, ещё не видела."),
        (35.11, 39.03, PAT, "Она никогда не была красивой."),
        (39.3, 40.6, PAT, "С детства."),
        (40.6, 43.04, SUR, "Так что всё у нас хорошо."),
        (43.04, 46.48, SUR, "Сейчас главное — одеваться, чтобы всё заживало."),
        (46.48, 51.31, PAT, "А швы? Что нельзя делать?"),
        (51.31, 56.18, SUR, "Всё будем говорить поэтапно. Сейчас не буду грузить вас информацией."),
        (56.18, 60.82, SUR, "Пока вы ничего не делаете. Неделю вообще дома."),
        (61.06, 67.12, SUR, "Дома — чтобы ничего не разошлось, прям активно физически не заниматься."),
        (67.12, 71.19, SUR, "Никого не бить, полы не мыть."),
        (71.19, 74.0, SUR, "В бытовых вопросах не надо очень активно."),
        (74.0, 77.58, SUR, "А так, в принципе, готовить что-нибудь можете."),
        (77.58, 81.3, SUR, "Могу написать справку для мужа, что вам ничего нельзя."),
        (81.3, 84.0, PAT, "У меня там 17-летняя барышня."),
        (84.0, 85.9, SUR, "А, ну барышня тогда поможет."),
        (85.9, 91.22, SUR, "Не надо очень много ходить, но и просто лежать в лёжку тоже не нужно."),
        (91.22, 96.49, SUR, "Нагружать себя, делать из себя героиню тоже не нужно."),
        (96.49, 102.01, SUR, "Понятно, что вчера у нас была многочасовая операция."),
    ],
    "0901": [
        (0.26, 4.31, SUR, "Синяки мажем «Лиотоном» с «Вольтареном»."),
        (4.31, 7.15, SUR, "Очень плотная ткань была, мне пришлось её разбивать."),
        (7.15, 9.19, SUR, "Потому что вот эти вмятины —"),
        (9.19, 13.94, SUR, "они же не просто вмятины, они прям плотные."),
        (13.94, 16.26, SUR, "Это всё пришлось разбивать."),
        (16.26, 19.48, SUR, "Поэтому здесь синяки, и по-другому никак."),
        (21.16, 23.88, SUR, "На крестец нужно приложить."),
        (25.3, 30.42, SUR, "Можно заказать прямо сегодня. А сюда пока приложить."),
    ],
}


def flow_paths(gray, tracks):
    """per-frame positions for every track: forward LK from each key and backward LK from the next key, blended linearly
    (so the point follows camera pans / body moves between hand-marked keys and still lands exactly on every key).
    gray: list of half-res frames. returns list of dict frame -> (x, y) in full-res px"""
    lk = dict(winSize=(31, 31), maxLevel=3, criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 30, 0.01))
    out = []
    for keys in tracks:
        P = {}
        fk = [(int(round(t * FPS)), x, y) for t, x, y in keys]
        fk = [(min(f, len(gray) - 1), x, y) for f, x, y in fk]
        for (f0, x0, y0), (f1, x1, y1) in zip(fk, fk[1:]):
            n = f1 - f0
            if n <= 0: continue
            fw = [np.array([x0, y0], np.float32) / 2]
            for f in range(f0, f1):
                p, st, _ = cv2.calcOpticalFlowPyrLK(gray[f], gray[f + 1], fw[-1].reshape(1, 1, 2), None, **lk)
                fw.append(p.reshape(2) if st[0][0] else fw[-1])
            bw = [np.array([x1, y1], np.float32) / 2]
            for f in range(f1, f0, -1):
                p, st, _ = cv2.calcOpticalFlowPyrLK(gray[f], gray[f - 1], bw[-1].reshape(1, 1, 2), None, **lk)
                bw.append(p.reshape(2) if st[0][0] else bw[-1])
            bw = bw[::-1]
            for i in range(n + 1):
                w = i / n; q = (1 - w) * fw[i] + w * bw[i]
                # if the two flows disagree a lot (lost track), fall back to the straight line between the keys
                if np.hypot(*(fw[i] - bw[i])) > 60:
                    q = np.array([x0 + (x1 - x0) * w, y0 + (y1 - y0) * w], np.float32) / 2
                P[f0 + i] = (float(q[0]) * 2, float(q[1]) * 2)
        if len(fk) == 1: P[fk[0][0]] = (fk[0][1], fk[0][2])
        out.append(P)
    return out


def interp(keys, t):
    if not (keys[0][0] - 0.02 <= t <= keys[-1][0] + 0.02): return None
    ts = [k[0] for k in keys]
    return float(np.interp(t, ts, [k[1] for k in keys])), float(np.interp(t, ts, [k[2] for k in keys]))


def wrap(text, f, width):
    out, cur = [], ""
    for w in text.split():
        c = (cur + " " + w).strip()
        if f.getlength(c) / S <= width or not cur: cur = c
        else: out.append(cur); cur = w
    if cur: out.append(cur)
    return out


def subtitle_png(who, text, y_bottom=1700):
    sl = Slide(W, H, Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))); f = mont(42, 600); rows = wrap(text, f, W - 2 * X)
    y = y_bottom - (34 + len(rows) * 42 * 1.22)
    sl.text((X, y), who.upper(), mont(24, 700), POWDER, spacing=3); y += 34
    for r in rows: sl.text((X, y), r, f, WHITE); y += 42 * 1.22
    return np.asarray(sl.im.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255


def veil():
    ys = np.arange(H, dtype=np.float32)
    a = np.clip((ys - 1250) / 500, 0, 1) ** 1.1 * 0.75
    v = np.zeros((H, W, 4), np.float32); v[..., 3] = a[:, None]
    return v


def anonymise(fr, v, n, cache, paths):
    """fr: BGR uint8 (in place); n: frame index; paths: dict kind -> list of frame->(x, y)"""
    c = VID[v]; ow, oh = c["oval"]; dx, dy = c["off"]
    for P in paths["groin"]:
        if n in P: blur_ellipse(fr, P[n][0], P[n][1], 150, 120, pixel=True)
    for P in paths["heads"]:
        if n in P: blur_head(fr, P[n][0] + dx, P[n][1] + dy, ow / 2, oh / 2)
    t = n / FPS
    for i, P in enumerate(paths["nips"]):
        if n in P:
            sx = INWARD if any(j == i and a <= t <= b for j, a, b in c["profile"]) else 0
            put_sticker(fr, P[n][0] + sx, P[n][1], NIP_D, cache, STICKER)


def all_paths(v, src):
    r = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-vf", f"scale={W // 2}:{H // 2},fps={FPS}", "-f", "rawvideo",
                          "-pix_fmt", "gray", "-"], stdout=subprocess.PIPE)
    gray = []
    while True:
        b = r.stdout.read(W * H // 4)
        if len(b) < W * H // 4: break
        gray.append(np.frombuffer(b, np.uint8).reshape(H // 2, W // 2))
    r.wait(); c = VID[v]
    return {k: flow_paths(gray, c[k]) for k in ("heads", "nips", "groin")}


def check(v, src, out):
    c = VID[v]; dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src],
                                           capture_output=True, text=True).stdout)
    ts = np.arange(0, dur - 0.05, 0.25); cells = []
    ts = [t for t in ts if any(interp(k, t) for k in c["heads"] + c["nips"] + c["groin"])]
    for t in ts:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", src, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                             capture_output=True).stdout[:W * H * 3]
        im = Image.frombytes("RGB", (W, H), raw); d = ImageDraw.Draw(im)
        ow, oh = c["oval"]; dx, dy = c["off"]
        for h in c["heads"]:
            p = interp(h, t)
            if p: d.ellipse((p[0] + dx - ow / 2, p[1] + dy - oh / 2, p[0] + dx + ow / 2, p[1] + dy + oh / 2), outline=(255, 0, 0), width=8)
        for n in c["nips"]:
            p = interp(n, t)
            if p: d.ellipse((p[0] - NIP_D / 2, p[1] - NIP_D / 2, p[0] + NIP_D / 2, p[1] + NIP_D / 2), outline=(0, 255, 0), width=5)
        for g in c["groin"]:
            p = interp(g, t)
            if p: d.ellipse((p[0] - 150, p[1] - 120, p[0] + 150, p[1] + 120), outline=(255, 0, 255), width=6)
        im = im.resize((216, 384)); d = ImageDraw.Draw(im); d.rectangle((0, 0, 44, 14), fill="black"); d.text((2, 1), f"{t:.2f}", fill="yellow")
        cells.append(im)
    cols = 16; rows = (len(cells) + cols - 1) // cols
    sh = Image.new("RGB", (cols * 216, rows * 384))
    for i, im in enumerate(cells): sh.paste(im, ((i % cols) * 216, (i // cols) * 384))
    sh.save(out, quality=85); print("check", out, len(cells))


def render(v, src, out):
    a = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src], capture_output=True, text=True)
    dur = float(a.stdout)
    anon = "--anon" in sys.argv      # anonymised picture only (no veil, no subtitles): the source for the cut stories
    base = veil() * (0 if anon else 1); subs = [] if anon else [(s, e, subtitle_png(w, t)) for s, e, w, t in SUBS[v]]
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", src, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p",
                          "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    r = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-vf", f"scale={W}:{H},fps={FPS}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                         stdout=subprocess.PIPE)
    cache = {}; n = 0; paths = all_paths(v, src); print(v, "paths ready", flush=True)
    while True:
        buf = r.stdout.read(W * H * 3)
        if len(buf) < W * H * 3: break
        t = n / FPS
        fr = np.frombuffer(buf, np.uint8).reshape(H, W, 3).copy()
        anonymise(fr, v, n, cache, paths)
        f = fr.astype(np.float32) / 255
        f = f * (1 - base[..., 3:])
        for s, e, im in subs:
            if s <= t < e:
                k = min(1.0, (t - s) / 0.15, (e - t) / 0.15)
                al = im[..., 3:] * k; f = f * (1 - al) + im[..., 2::-1] * al
        p.stdin.write((f * 255).astype(np.uint8).tobytes()); n += 1
        if n % 300 == 0: print(v, f"{t:.1f}/{dur:.1f}", flush=True)
    r.stdout.close(); r.wait(); p.stdin.close(); p.wait()
    print("done", out, flush=True)


if __name__ == "__main__":
    SRC, OUT = sys.argv[1], sys.argv[2]
    args = [x for x in sys.argv[3:] if not x.startswith("--")] or ["0900", "0901"]
    os.makedirs(OUT, exist_ok=True)
    for v in args:
        src = os.path.join(SRC, "px", f"IMG_{v}.mp4")
        if "--check" in sys.argv: check(v, src, os.path.join(OUT, f"check_{v}.jpg"))
        else: render(v, src, os.path.join(OUT, f"IMG_{v}_{'anon' if '--anon' in sys.argv else 'full'}.mp4"))
