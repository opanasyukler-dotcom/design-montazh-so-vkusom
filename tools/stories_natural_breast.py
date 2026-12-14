"""5 live stories 9:16: the patient wanted a natural breast and got scared at the first dressing that it is too big.

1 — first dressing IMG_7980 (original sound, no subtitles: the exact words there are not reliable);
2 — 6 days post-op IMG_2022: the surgeon shows the upper pole (two pieces of her speech, subtitled);
3 — what was done: implant close-up IMG_2037 + ДО/ПОСЛЕ collage, the surgeon's line from IMG_2022;
4 — the ward interview IMG_2027 (opened on a surgeon shot so it does not start on the blurred face);
5 — one month IMG_1991 + the three ДО/ПОСЛЕ collages, consultation call and a button.
Patient's face is blurred everywhere (anon_natural.py); words: stories_natural_breast_words.json (faster-whisper turbo).
Same look as the earlier dressing series: bold headline bottom-left, thin text, three powder dots, one-word subtitles.
Short prepositions / particles never hang at a line end.

usage: python3 stories_natural_breast.py MEDIA_DIR OUT_DIR [story numbers]
MEDIA_DIR: anon/c7980_anon.mp4 c2022a_anon.mp4 c2022b_anon.mp4 c1991_anon.mp4, up/c2027.mp4 c2037.mp4, dl/IMG_2022.MOV, dl/*.JPG
"""
import os, sys, json, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

SRC, OUT = sys.argv[1:3]
ONLY = {int(a) for a in sys.argv[3:]}
TMP = os.path.join(OUT, ".tmp"); os.makedirs(TMP, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))
_argv = sys.argv; sys.argv = [_argv[0], os.path.join(SRC, "dl", "IMG_2569.JPG"), TMP]
sys.path.insert(0, HERE)
from surgeon_style import mont, POWDER, WHITE, NAVY, DEEP, S  # noqa: E402
sys.argv = _argv

W, H, FPS, X = 1080, 1920, 30, 78
BOLD, THIN = 700, 300
P = lambda *a: os.path.join(SRC, *a)
WORDS = json.load(open(os.path.join(HERE, "stories_natural_breast_words.json")))
K22, K27 = "2022:0:88.6", "2027:0:50.5"
FIX = {"отечная": "отёчная", "лежала": "полежала", "приживала": "Переживала", "проснула": "проснулась", "еще": "ещё"}

# ------------------------------------------------------------------ text
GLUE = {"не", "ни", "и", "а", "но", "в", "во", "с", "со", "к", "ко", "о", "об", "у", "на", "по", "за", "от", "до", "из", "без",
        "для", "под", "над", "при", "про", "что", "как", "или", "то", "же", "бы", "ли", "я", "мы", "её", "ее", "моя", "мой"}


def tokens(text):
    out = []
    for w in text.split():
        if out and (w in ("—", "–") or out[-1].split()[-1].lower().strip("«(") in GLUE): out[-1] += " " + w
        else: out.append(w)
    return out


def wrap(text, f, width):
    out, line = [], ""
    for w in tokens(text):
        t = (line + " " + w).strip()
        if f.getlength(t) / S <= width or not line: line = t
        else: out.append(line); line = w
    return out + [line]


def canvas():
    im = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)); return im, ImageDraw.Draw(im)


SUB_Y = 960


def text_block(title, text, bottom=1690, size=52, extra=None):
    """three dots, bold caps headline, thin text under it, bottom-left; soft black gradient behind -> RGBA 1080x1920
    extra(d, y) may draw more below (call + button); returns (image, top of the block)"""
    fh, fp = mont(size, BOLD), mont(31, THIN)
    hr, pr = wrap(title, fh, W - 2 * X), wrap(text, fp, W - 2 * X) if text else []
    hgt = 40 + len(hr) * size * 1.12 + (22 + len(pr) * 31 * 1.32 if pr else 0)
    top = bottom - hgt
    global SUB_Y; SUB_Y = top - 70
    ys = np.arange(H, dtype=np.float32)
    a = np.clip((ys - (top - 330)) / 520, 0, 1) ** 1.6 * 0.66
    v = np.zeros((H, W, 4), np.uint8); v[..., 3] = (a * 255)[:, None]
    im, d = canvas(); im.alpha_composite(Image.fromarray(v, "RGBA").resize((W * S, H * S))); d = ImageDraw.Draw(im)
    for i in range(3):
        cx = X + 6 + i * 24; d.ellipse(((cx - 6) * S, top * S, (cx + 6) * S, (top + 12) * S), fill=POWDER + (255,))
    y = top + 40
    for r in hr: d.text((X * S, y * S), r, font=fh, fill=WHITE + (255,)); y += size * 1.12
    y += 22
    for r in pr: d.text((X * S, y * S), r, font=fp, fill=WHITE + (255,)); y += 31 * 1.32
    if extra: extra(d, y)
    return im.resize((W, H), Image.LANCZOS), top


def cta(text, button):
    """consultation call (thin) + powder button under the text block"""
    def f(d, y):
        fp = mont(29, THIN); y += 30
        for r in wrap(text, fp, W - 2 * X): d.text((X * S, y * S), r, font=fp, fill=WHITE + (235,)); y += 29 * 1.32
        y += 26; fb = mont(32, 600); tw = fb.getlength(button) / S; bw, bh = tw + 84, 82
        x0 = (W - bw) / 2
        d.rounded_rectangle((x0 * S, y * S, (x0 + bw) * S, (y + bh) * S), bh / 2 * S, fill=POWDER + (255,))
        d.text(((W / 2) * S, (y + bh / 2) * S), button, font=fb, fill=NAVY + (255,), anchor="mm")
    return f


def word_png(w, cy=960):
    f = mont(54, 300)
    sh = Image.new("L", (W * S, H * S), 0); ImageDraw.Draw(sh).text((W / 2 * S, cy * S), w, font=f, fill=255, anchor="mm")
    sh = Image.fromarray(np.maximum(np.asarray(sh.filter(ImageFilter.GaussianBlur(3 * S))) * 0.8,
                                    np.asarray(sh.filter(ImageFilter.GaussianBlur(10 * S))) * 0.9).astype(np.uint8))
    im = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)); im.putalpha(sh)
    ImageDraw.Draw(im).text((W / 2 * S, cy * S), w, font=f, fill=WHITE + (255,), anchor="mm")
    return np.asarray(im.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255


def words(key, a, b, at=0.0, first_cap=False):
    """ASR words spoken in [a, b) source s -> [(t0, t1, word)] in story time"""
    raw = [(s, e, w) for s, e, w in WORDS[key] if a - 0.05 <= s < b]
    out = []
    for i, (s, e, w) in enumerate(raw):
        bare = w.strip(".,?!«»").lower(); tail = w[len(w.rstrip(".,?!")):]
        w = (FIX[bare] + tail) if bare in FIX else w
        w = w.strip(",«»")
        if i == 0 and first_cap: w = w[0].upper() + w[1:]
        nxt = raw[i + 1][0] if i + 1 < len(raw) else min(e + 0.35, b)
        out.append((max(s, a) - a + at, min(nxt, e + 0.45, b) - a + at, w))
    return out


# ------------------------------------------------------------------ media
def audio(n, pieces, total, fo=0.12):
    """pieces: (file, start, dur, at); every cut in a pause, short fades; padded to `total`"""
    ins, fl = [], []
    for i, (v, a, d, at) in enumerate(pieces):
        ins += ["-ss", f"{a}", "-t", f"{d}", "-i", v]
        fl.append(f"[{i}:a]asetpts=PTS-STARTPTS,afade=in:d=0.04,afade=out:st={max(0, d - fo)}:d={fo},adelay={int(at * 1000)}:all=1[a{i}]")
    mix = "".join(f"[a{i}]" for i in range(len(pieces))) + \
        f"amix=inputs={len(pieces)}:normalize=0,loudnorm=I=-15:TP=-1.5,apad,atrim=0:{total}[a]"
    out = os.path.join(TMP, f"a{n}.m4a")
    subprocess.run(["ffmpeg", "-v", "error", "-y"] + ins + ["-filter_complex", ";".join(fl) + ";" + mix, "-map", "[a]",
                    "-c:a", "aac", "-b:a", "192k", out], check=True)
    return out


def frames_video(v, a, d):
    r = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{a}", "-t", f"{d + 0.2}", "-i", v, "-vf",
                          f"scale={W}:{H}:flags=lanczos,fps={FPS}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    last = None
    for _ in range(int(round(d * FPS))):
        buf = r.stdout.read(W * H * 3)
        if len(buf) < W * H * 3:
            if last is None: break
            yield last; continue
        last = np.frombuffer(buf, np.uint8).reshape(H, W, 3); yield last
    r.stdout.close(); r.wait()


def collage_frame(name, area_bottom):
    """ДО/ПОСЛЕ collage (ПОСЛЕ on top, ДО below) fitted above the text block on a dark navy backdrop with pills"""
    im = ImageOps.exif_transpose(Image.open(P("dl", name))).convert("RGB")
    bg = im.resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(40))
    bg = Image.blend(bg, Image.new("RGB", (W, H), DEEP), 0.78)
    top = 70; hh = int(area_bottom - top); ww = int(im.width * hh / im.height)
    x0 = (W - ww) // 2
    fr = bg.copy(); fr.paste(im.resize((ww, hh), Image.LANCZOS), (x0, top))
    d = ImageDraw.Draw(fr, "RGBA"); f = mont(30 // S, 700)      # drawn at 1x here (mont sizes are in S-scaled px)
    for lab, y in (("ПОСЛЕ", top + 18), ("ДО", top + hh // 2 + 18)):
        tw = f.getlength(lab)
        d.rounded_rectangle((x0 + 18, y, x0 + 18 + tw + 40, y + 54), 27, fill=POWDER + (240,))
        d.text((x0 + 38, y + 27), lab, font=f, fill=NAVY, anchor="lm")
    d.line([(x0, top + hh // 2), (x0 + ww, top + hh // 2)], fill=WHITE + (160,), width=2)
    return np.asarray(fr)


def frames_stills(ims, each, xf=0.4):
    arr = [im.astype(np.float32) for im in ims]
    n = int(round(each * FPS)); nx = int(round(xf * FPS))
    for k, im in enumerate(arr):
        for j in range(n):
            if k + 1 < len(arr) and j >= n - nx:
                t = (j - (n - nx) + 1) / (nx + 1); yield (im * (1 - t) + arr[k + 1] * t).astype(np.uint8)
            else: yield im.astype(np.uint8)


def xfade(g1, g2, n=10):
    """second generator fades in over the last n frames of the first (soft cut between scenes)"""
    buf = []
    for fr in g1:
        buf.append(fr)
        if len(buf) > n: yield buf.pop(0)
    for i, fr in enumerate(g2):
        if buf:
            k = (i + 1) / (n + 1)
            yield (buf.pop(0).astype(np.float32) * (1 - k) + fr.astype(np.float32) * k).astype(np.uint8)
        else: yield fr


def render(n, gens, aud, overlay, subs):
    base = np.asarray(overlay).astype(np.float32) / 255
    cache = {}
    out = os.path.join(OUT, f"{n:02d}.mp4")
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", aud, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p",
                          "-c:a", "copy", "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    fi, snaps = 0, 0
    for g in gens:
        for fr in g:
            fr = fr.astype(np.float32) / 255
            fr = fr * (1 - base[..., 3:]) + base[..., :3] * base[..., 3:]
            t = fi / FPS
            for a, b, w in subs:
                if a <= t < b:
                    if w not in cache: cache[w] = word_png(w, SUB_Y)
                    im = cache[w]; k = min(1.0, (t - a) / 0.05 + 0.3)
                    al = im[..., 3:] * k; fr = fr * (1 - al) + im[..., :3] * al
            o = (fr * 255).astype(np.uint8); p.stdin.write(o.tobytes())
            if fi % int(FPS * 3) == int(FPS * 1.5) and snaps < 6:
                snaps += 1; Image.fromarray(o).save(os.path.join(OUT, f"{n:02d}_frame{snaps}.jpg"), quality=88)
            fi += 1
    p.stdin.close(); p.wait()
    print("done", n, round(fi / FPS, 2), flush=True)


# ------------------------------------------------------------------ stories
V7980, V22A, V22B, V1991 = (P("anon", f"{c}_anon.mp4") for c in ("c7980", "c2022a", "c2022b", "c1991"))
V2027, V2037, A2022 = P("up", "c2027.mp4"), P("up", "c2037.mp4"), P("dl", "IMG_2022.MOV")


def st1():
    a, b = 0.4, 19.6                 # she walks in, opens the top: «они сейчас большие…» — the surgeon: «…сейчас отёк»
    ov, _ = text_block("«ОЙ, А ПОЧЕМУ ГРУДЬ ТАКАЯ БОЛЬШАЯ?»",
                       "Моя пациентка хотела естественную грудь, но на первой перевязке её смутил объём сверху.")
    render(1, [frames_video(V7980, a, b - a)], audio(1, [(V7980, a, b - a, 0)], b - a, fo=0.5), ov, [])


def st2():
    # «Пациентка очень переживает … хотела естественную грудь.» / «здесь отёчная мышца, ещё ткани не пришли в норму…»
    A, B = (15.20, 20.84), (50.12, 55.10)
    o22a, o22b = 14.6, 49.4          # start of the anonymised cuts in IMG_2022 time
    da, db = A[1] - A[0], B[1] - B[0]
    ov, _ = text_block("А ВОТ ПОЧЕМУ СЕЙЧАС ВЕРХ КАЖЕТСЯ ТАКИМ ОБЪЁМНЫМ",
                       "Всего 6 дней после операции. Форма ещё будет меняться.")
    subs = words(K22, *A) + words(K22, B[0], B[1], da, first_cap=True)
    render(2, [frames_video(V22A, A[0] - o22a, da), frames_video(V22B, B[0] - o22b, db)],
           audio(2, [(A2022, A[0], da, 0), (A2022, B[0], db, da)], da + db, fo=0.25), ov, subs)


def st3():
    clip, each = 5.5, 7.0
    ov, top = text_block("А ВОТ ЧТО МЫ СДЕЛАЛИ",
                         "Моей пациентке выполнили Т-образную подтяжку груди с увеличением круглыми имплантами 250 мл. "
                         "Задача была скорректировать опущение груди, добавить наполненность и получить естественную форму.")
    # «Я сама против больших имплантов, … всегда за естественность.» («поэтому» 82.84-83.42 cut out, in pauses)
    A, B, at = (80.68, 82.84), (83.42, 84.62), 0.6
    da, db = A[1] - A[0], B[1] - B[0]
    subs = words(K22, *A, at) + words(K22, B[0], B[1], at + da)
    col = collage_frame("IMG_2569.JPG", top - 60)
    render(3, [xfade(frames_video(V2037, 10.0, clip), frames_stills([col], each))],
           audio(3, [(A2022, A[0], da, at), (A2022, B[0], db, at + da)], clip + each - 10 / FPS, fo=0.3), ov, subs)


def st4():
    cut = 2.5                        # open on the surgeon (6 days post-op two-shot), the patient's voice already running
    A, B = (0.0, 4.22), (9.60, 11.47)
    da, db = A[1] - A[0], B[1] - B[0]
    ov, _ = text_block("А В ПАЛАТЕ У НАС БЫЛО ВОТ ТАКОЕ НАСТРОЕНИЕ",
                       "Личный опыт пациентки. Самочувствие после операции индивидуально.")
    subs = words(K27, *A) + words(K27, B[0], B[1], da)
    tail = 0.8
    render(4, [frames_video(V22B, 2.4, cut), frames_video(V2027, cut, da - cut), frames_video(V2027, B[0], db + tail)],
           audio(4, [(V2027, A[0], da, 0), (V2027, B[0], db, da)], da + db + tail), ov, subs)


def st5():
    vid, each = 9.45, 3.2
    ov, top = text_block("А ТЕПЕРЬ ПОСМОТРИТЕ НА ГРУДЬ ЧЕРЕЗ МЕСЯЦ",
                         "Грудь постепенно принимает новую форму. Через месяц восстановление ещё продолжается.", bottom=1350,
                         extra=cta("Если вы тоже хотите увеличить или подтянуть грудь, но переживаете, что результат будет "
                                   "слишком объёмным, обсудим ваши пожелания и подходящий размер на консультации.",
                                   "Записаться на консультацию"))
    subs = [(0.05, 0.9, "Ручками"), (0.9, 1.48, "поправить"), (1.48, 2.34, "лямочки,"), (2.34, 3.3, "потрогать."),
            (6.25, 7.3, "Красиво!"), (7.45, 8.7, "Что стесняетесь?")]
    cols = [collage_frame(n, top - 60) for n in ("IMG_2569.JPG", "IMG_2570.JPG", "IMG_2571.JPG")]
    render(5, [xfade(frames_video(V1991, 0, vid), frames_stills(cols, each))],
           audio(5, [(V1991, 0, vid, 0)], vid + 3 * each - 10 / FPS, fo=0.6), ov, subs)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for i, fn in [(1, st1), (2, st2), (3, st3), (4, st4), (5, st5)]:
        if not ONLY or i in ONLY: fn()
