"""5 stories 9:16: fitness-trainer patient, anatomical implants + periareolar lift — the whole path.

1, 2 — consultation IMG_5174 (surgeon explains, one continuous take cut in two);
3 — post-op dressing IMG_5219 («Поздравляю вас!»);
4 — ДО/ПОСЛЕ collages (front, three-quarter, profile) with the patient's voice from the interview IMG_3972;
5 — interview IMG_3972 with the IMG_3970 cut-away, CTA button.
Sources are the anonymised videos/photos of anon_patient2.py (head, tattoo blurred, nipple stickers).
Look of the earlier stories: three powder dots, Montserrat bold/light, light black gradients, speaker-labelled subtitles.

usage: python3 stories_breast_fitness.py ANON_DIR OUT_DIR [story numbers]
ANON_DIR: IMG_5174_anon.mp4, IMG_5219_anon.mp4, IMG_3972_anon.mp4, IMG_3970_anon.mp4, copy_*_anon.jpg
"""
import os, sys, subprocess
import numpy as np
from PIL import Image, ImageDraw

SRC, OUT = sys.argv[1:3]
ONLY = {int(a) for a in sys.argv[3:]}
TMP = os.path.join(OUT, ".tmp"); os.makedirs(TMP, exist_ok=True)
_argv = sys.argv; sys.argv = [_argv[0], os.path.join(SRC, "copy_09EE014E_anon.jpg"), TMP]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from surgeon_style import Slide, mont, POWDER, NAVY, WHITE, S  # noqa: E402
sys.argv = _argv

W, H, FPS, X = 1080, 1920, 30, 78
BOLD, THIN = 700, 300
V = lambda n: os.path.join(SRC, f"IMG_{n}_anon.mp4")
COLLAGES = ["copy_09EE014E", "copy_75D3D7FD", "copy_8F3C8127"]    # front, three-quarter, profile: ДО top, ПОСЛЕ bottom


# ------------------------------------------------------------------ text helpers (as in stories_buttock_lipo.py)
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


def headline(sl, text, y=150, size=58, maxw=W - 2 * X):
    dots(sl, y - 40)
    f = mont(size, BOLD)
    for r in wrap(text, f, maxw): sl.text((X, y), r, f, WHITE); y += size * 1.12
    return y


def para(sl, y, text, size=30, w=THIN, col=WHITE, lh=1.3, width=W - 2 * X):
    f = mont(size, w)
    for r in wrap(text, f, width): sl.text((X, y), r, f, col); y += size * lh
    return y


def para_h(text, size=30, w=THIN, lh=1.3, width=W - 2 * X):
    return len(wrap(text, mont(size, w), width)) * size * lh


def blank():
    return Slide(W, H, Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)))


def done(sl):
    return sl.im.resize((W, H), Image.LANCZOS)


def veil(top_end, bot_start, top_a=0.8, bot_a=0.85, bot_full=None):
    ys = np.arange(H, dtype=np.float32)
    top = np.clip(1 - ys / top_end, 0, 1) ** 1.2 * top_a if top_end else 0 * ys
    bf = bot_full or (bot_start + 300)
    bot = np.clip((ys - bot_start) / (bf - bot_start), 0, 1) ** 1.1 * bot_a
    v = np.zeros((H, W, 4), np.uint8); v[..., 3] = (np.maximum(top, bot) * 255)[:, None]
    return Image.fromarray(v, "RGBA")


def with_veil(v):
    sl = blank(); sl.im.alpha_composite(v.resize((W * S, H * S))); sl.d = ImageDraw.Draw(sl.im); return sl


def subtitle_png(who, text, y_bottom):
    """speaker label (powder caps) + phrase (white semibold), block ends at y_bottom"""
    sl = blank(); f = mont(42, 600); rows = wrap(text, f, W - 2 * X)
    y = y_bottom - (34 + len(rows) * 42 * 1.22)
    sl.text((X, y), who.upper(), mont(24, 700), POWDER, spacing=3); y += 34
    for r in rows: sl.text((X, y), r, f, WHITE); y += 42 * 1.22
    return np.asarray(done(sl)).astype(np.float32) / 255


def button(sl, y, text="Записаться на консультацию"):
    fb = mont(38, BOLD); bw = fb.getlength(text) / S
    sl.rrect((W / 2 - bw / 2 - 50, y, W / 2 + bw / 2 + 50, y + 96), 48, POWDER)
    sl.text((W / 2, y + 48), text, fb, NAVY, "mm")


# ------------------------------------------------------------------ rendering
def audio(n, pieces, total=None):
    """pieces: (video, start, dur, at) -> one track, short fades on every piece, loudness-normalised"""
    ins, fl = [], []
    for i, (v, a, d, at) in enumerate(pieces):
        ins += ["-ss", f"{a}", "-t", f"{d}", "-i", v]
        fl.append(f"[{i}:a]asetpts=PTS-STARTPTS,afade=in:d=0.05,afade=out:st={d - 0.1}:d=0.1,adelay={int(at * 1000)}:all=1[a{i}]")
    mix = "".join(f"[a{i}]" for i in range(len(pieces))) + f"amix=inputs={len(pieces)}:normalize=0,loudnorm=I=-15:TP=-1.5" + (f",apad,atrim=0:{total}" if total else "") + "[a]"
    out = os.path.join(TMP, f"a{n}.m4a")
    subprocess.run(["ffmpeg", "-v", "error", "-y"] + ins + ["-filter_complex", ";".join(fl) + ";" + mix, "-map", "[a]",
                    "-c:a", "aac", "-b:a", "192k", out], check=True)
    return out


def frames_video(v, a, d):
    r = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{a}", "-t", f"{d}", "-i", v, "-vf", f"scale={W}:{H},fps={FPS}",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    for _ in range(int(round(d * FPS))):
        buf = r.stdout.read(W * H * 3)
        if len(buf) < W * H * 3: break
        yield np.frombuffer(buf, np.uint8).reshape(H, W, 3)
    r.stdout.close(); r.wait()


def frames_stills(ims, each, xf=0.35):
    """still images, each `each` s, cross-fade xf s"""
    arr = [np.asarray(i.convert("RGB").resize((W, H), Image.LANCZOS)).astype(np.float32) for i in ims]
    n = int(round(each * FPS)); nx = int(round(xf * FPS))
    for k, im in enumerate(arr):
        for j in range(n):
            if k + 1 < len(arr) and j >= n - nx:
                t = (j - (n - nx) + 1) / (nx + 1); yield (im * (1 - t) + arr[k + 1] * t).astype(np.uint8)
            else: yield im.astype(np.uint8)


def render(n, gens, aud, overlay, subs, sub_bottom):
    """gens: frame generators (concatenated); overlay: RGBA 1080x1920 (veils, text); subs: (t0, t1, who, text)"""
    base = np.asarray(overlay).astype(np.float32) / 255
    subimgs = [(a, b, subtitle_png(w, t, sub_bottom)) for a, b, w, t in subs]
    out = os.path.join(OUT, f"{n:02d}.mp4")
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", aud, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p",
                          "-c:a", "copy", "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    fi, snap = 0, set()
    for g in gens:
        for fr in g:
            fr = fr.astype(np.float32) / 255
            fr = fr * (1 - base[..., 3:]) + base[..., :3] * base[..., 3:]
            t = fi / FPS; shown = None
            for a, b, im in subimgs:
                if a <= t < b:
                    k = min(1.0, (t - a) / 0.15, (b - t) / 0.15); al = im[..., 3:] * k
                    fr = fr * (1 - al) + im[..., :3] * al; shown = a
            o = (fr * 255).astype(np.uint8); p.stdin.write(o.tobytes())
            if shown is not None and shown not in snap and t > shown + 0.5:      # one preview frame per subtitle
                snap.add(shown); Image.fromarray(o).save(os.path.join(OUT, f"{n:02d}_frame{len(snap)}.jpg"), quality=90)
            fi += 1
    p.stdin.close(); p.wait()
    print("done", n, round(fi / FPS, 2), flush=True)


def bottom_text(sl, text, bottom=1840):
    y = bottom - para_h(text); para(sl, y, text); return y


# ------------------------------------------------------------------ stories
S1 = (12.40, 23.15)      # IMG_5174: «...пациентка спортсменка ... увеличить проекцию железы»
S2 = (23.15, 36.40)      # IMG_5174: «...выбрали анатомический имплант ... подтяжку вокруг ареолы»


def st1():
    a, b = S1; d = b - a
    sl = with_veil(veil(470, 1230, 0.8, 0.88, 1600))
    headline(sl, "ОНА ФИТНЕС-ТРЕНЕР. НО ТРЕНИРОВКАМИ ВЕРНУТЬ ОБЪЁМ ГРУДИ НЕ ПОЛУЧАЛОСЬ", y=140, size=50)
    yb = bottom_text(sl, "После кормления грудью пациентка хотела восстановить объём и форму.")
    subs = [(0.05, 1.9, "Хирург", "Пациентка спортсменка,"),
            (1.9, 6.6, "Хирург", "у неё очень хорошо развита грудная мышца,"),
            (6.6, d, "Хирург", "а нам нужно ещё увеличить проекцию железы")]
    render(1, [frames_video(V(5174), a, d)], audio(1, [(V(5174), a, d, 0)]), done(sl), subs, yb - 40)


def st2():
    a, b = S2; d = b - a
    sl = with_veil(veil(400, 1230, 0.8, 0.88, 1600))
    headline(sl, "ПОЭТОМУ МЫ ВЫБРАЛИ ВОТ ТАКУЮ КОРРЕКЦИЮ", y=140, size=56)
    yb = bottom_text(sl, "Увеличение груди и уменьшение диаметра ареол.")
    subs = [(0.05, 2.9, "Хирург", "В данном случае мы выбрали анатомический имплант."),
            (2.9, 7.4, "Хирург", "Грудь очень короткая, но мы хотим сделать её пошире,"),
            (7.4, 9.85, "Хирург", "поэтому мы выбираем анатомический имплант."),
            (9.85, d, "Хирург", "И одномоментно сделаем подтяжку вокруг ареолы.")]
    render(2, [frames_video(V(5174), a, d)], audio(2, [(V(5174), a, d, 0)]), done(sl), subs, yb - 40)


def st3():
    d = 16.3
    sl = with_veil(veil(400, 1300, 0.8, 0.88, 1640))
    headline(sl, "А ВОТ НАША ПЕРВАЯ ВСТРЕЧА ПОСЛЕ ОПЕРАЦИИ", y=140, size=56)
    yb = bottom_text(sl, "Операция позади. Впереди восстановление, адаптация тканей и постепенное изменение формы груди.")
    subs = [(6.15, 7.9, "Хирург", "Поздравляю вас!")]
    render(3, [frames_video(V(5219), 0, d)], audio(3, [(V(5219), 0, d, 0)]), done(sl), subs, yb - 40)


def seam_text(sl, title, text):
    """title + text centred on the seam between ДО (top) and ПОСЛЕ (bottom), soft shadow, light dark band"""
    fh, fp = mont(48, BOLD), mont(31, THIN); tw = W - 2 * 100
    rows = [(r, fh, 48) for r in wrap(title, fh, tw)] + [(None, None, 14)] + [(r, fp, 31) for r in wrap(text, fp, tw)]
    hgt = sum(sz * (1.3 if r else 1) for r, _, sz in rows)
    y = 960 - hgt / 2
    for r, f, sz in rows:
        if r is None: y += sz; continue
        sl.glow_text((W / 2, y + sz * 0.65), r, f, WHITE, "mm", blur=7, a=220); y += sz * 1.3
    return hgt


def st4():
    each = 3.6
    ims = [Image.open(os.path.join(SRC, f"{c}_anon.jpg")) for c in COLLAGES]
    title, text = "А ТЕПЕРЬ ПОСМОТРИТЕ НА РЕЗУЛЬТАТ ЧЕРЕЗ 7 МЕСЯЦЕВ", "Посмотрите, как изменилась наполненность груди, её форма и размер ареол."
    sl = blank()
    hgt = sum(48 * 1.3 for _ in wrap(title, mont(48, BOLD), W - 200)) + 14 + para_h(text, 31, THIN, 1.3, W - 200)
    ys = np.arange(H, dtype=np.float32); half = hgt / 2 + 46
    band = np.clip(1 - (np.abs(ys - 960) - half) / 120, 0, 1) ** 1.3 * 0.62
    bot = np.clip((ys - 1420) / 380, 0, 1) ** 1.1 * 0.8
    v = np.zeros((H, W, 4), np.uint8); v[..., 3] = (np.maximum(band, bot) * 255)[:, None]
    sl.im.alpha_composite(Image.fromarray(v, "RGBA").resize((W * S, H * S))); sl.d = ImageDraw.Draw(sl.im)
    seam_text(sl, title, text)
    # patient's voice (IMG_3972 217.30-223.15): «Я очень довольна результатом. Я всегда мечтала о такой красивой груди»
    at, va, vd = 0.6, 217.30, 5.85
    subs = [(at, at + 2.0, "Пациентка", "Я очень довольна результатом."),
            (at + 2.0, at + vd + 0.3, "Пациентка", "Я всегда мечтала о такой красивой груди")]
    render(4, [frames_stills(ims, each)], audio(4, [(V(3972), va, vd, at)], len(ims) * each),
           done(sl), subs, 1800)


def st5():
    # voice: A = IMG_3972 107.55-114.10 «...когда восстановилась, начала проводить тренировки групповые, никаких проблем не было»
    #        B = IMG_3972 65.89-68.40 «То есть сейчас она как своё всё»
    A, B = (107.55, 6.55), (65.89, 2.51)
    gap = 0.35; tb = A[1] + gap
    v1 = 3.0; v2a, v2d = 5.0, 7.0                     # interview first, then the IMG_3970 cut-away (she shows the result)
    sl = with_veil(veil(400, 1060, 0.8, 0.9, 1420))
    headline(sl, "А КАК ТЕПЕРЬ СО СПОРТОМ И ПРИВЫЧНОЙ ЖИЗНЬЮ?", y=140, size=56)
    button(sl, 1730)
    txt = "Если вы тоже хотите увеличить грудь, но переживаете, как операция повлияет на тренировки, обсудим это на консультации."
    yb = bottom_text(sl, txt, 1700)
    subs = [(0.05, 3.3, "Пациентка", "Когда восстановилась, начала проводить групповые тренировки,"),
            (3.3, A[1], "Пациентка", "никаких проблем не было."),
            (tb, tb + B[1] + 0.4, "Пациентка", "Сейчас всё как своё.")]
    render(5, [frames_video(V(3972), A[0], v1), frames_video(V(3970), v2a, v2d)],
           audio(5, [(V(3972), A[0], A[1], 0), (V(3972), B[0], B[1], tb)], v1 + v2d),
           done(sl), subs, yb - 40)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for i, fn in [(1, st1), (2, st2), (3, st3), (4, st4), (5, st5)]:
        if not ONLY or i in ONLY: fn()
