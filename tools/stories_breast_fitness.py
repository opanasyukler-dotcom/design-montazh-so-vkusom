"""6 stories 9:16: fitness-trainer patient, anatomical implants + periareolar lift — the whole path.

1    — consultation IMG_5174 from the start up to «...увеличить проекцию железы» (the surgeon's whole speech is kept,
       only split at pauses);
2, 3 — the rest of the same take: the plan, split by meaning (implant + lift / round high breast + smaller areolas);
4    — post-op dressing IMG_5219 («Поздравляю вас!»);
5    — ДО/ПОСЛЕ collages (front, three-quarter, profile) with the patient's voice from the interview IMG_3972;
6    — interview IMG_3972 with the IMG_3970 cut-away; room left for the link sticker.
Sources are the anonymised videos/photos of anon_patient2.py (head, tattoo blurred, nipple stickers).

Look: headline bottom-left with the text under it, light black gradient only at the bottom, three powder dots;
subtitles one word at a time, Montserrat, centred, soft shadow (word timings: stories_breast_fitness_words.json,
faster-whisper large-v3-turbo). Every cut sits in a pause, with short fades.

usage: python3 stories_breast_fitness.py ANON_DIR OUT_DIR [story numbers]
ANON_DIR: IMG_5174_anon.mp4, IMG_5219_anon.mp4, IMG_3972_anon.mp4, IMG_3970_anon.mp4, copy_*_anon.jpg
"""
import os, sys, json, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SRC, OUT = sys.argv[1:3]
ONLY = {int(a) for a in sys.argv[3:]}
TMP = os.path.join(OUT, ".tmp"); os.makedirs(TMP, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))
_argv = sys.argv; sys.argv = [_argv[0], os.path.join(SRC, "copy_09EE014E_anon.jpg"), TMP]
sys.path.insert(0, HERE)
from surgeon_style import mont, POWDER, WHITE, S  # noqa: E402
sys.argv = _argv

W, H, FPS, X = 1080, 1920, 30, 78
BOLD, THIN = 700, 300
V = lambda n: os.path.join(SRC, f"IMG_{n}_anon.mp4")
COLLAGES = ["copy_09EE014E", "copy_75D3D7FD", "copy_8F3C8127"]    # front, three-quarter, profile: ДО top, ПОСЛЕ bottom
WORDS = json.load(open(os.path.join(HERE, "stories_breast_fitness_words.json")))
FIX = {"моментно": None, "одно": "одномоментно", "кориолы": "ареолы", "реолы": "ареолы", "развитая": "развита"}


# ------------------------------------------------------------------ text
def wrap(text, f, width):
    out, line = [], ""
    for w in text.split():
        t = (line + " " + w).strip()
        if f.getlength(t) / S <= width or not line: line = t
        else: out.append(line); line = w
    return out + [line]


def canvas():
    im = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)); return im, ImageDraw.Draw(im)


def text_block(title, text, bottom=1690, size=52):
    """three dots, headline (bold caps) and the text under it, bottom-left; light black gradient behind -> RGBA 1080x1920"""
    fh, fp = mont(size, BOLD), mont(31, THIN)
    hr, pr = wrap(title, fh, W - 2 * X), wrap(text, fp, W - 2 * X) if text else []
    hgt = 40 + len(hr) * size * 1.12 + (22 + len(pr) * 31 * 1.32 if pr else 0)
    top = bottom - hgt
    global SUB_Y; SUB_Y = top - 70                            # subtitles sit just above the text block
    ys = np.arange(H, dtype=np.float32)                      # soft gradient: starts well above the text, no edge
    a = np.clip((ys - (top - 330)) / 520, 0, 1) ** 1.6 * 0.62
    v = np.zeros((H, W, 4), np.uint8); v[..., 3] = (a * 255)[:, None]
    im, d = canvas(); im.alpha_composite(Image.fromarray(v, "RGBA").resize((W * S, H * S))); d = ImageDraw.Draw(im)
    for i in range(3):
        cx = X + 6 + i * 24; d.ellipse(((cx - 6) * S, (top + 6 - 6) * S, (cx + 6) * S, (top + 6 + 6) * S), fill=POWDER + (255,))
    y = top + 40
    for r in hr: d.text((X * S, y * S), r, font=fh, fill=WHITE + (255,)); y += size * 1.12
    y += 22
    for r in pr: d.text((X * S, y * S), r, font=fp, fill=WHITE + (255,)); y += 31 * 1.32
    return im.resize((W, H), Image.LANCZOS)


SUB_Y = 960


def word_png(w, cy=960):
    """one subtitle word, centred, thin Montserrat, soft dark shadow (tight + wide) so the thin strokes stay readable"""
    f = mont(54, 300)
    sh = Image.new("L", (W * S, H * S), 0); ImageDraw.Draw(sh).text((W / 2 * S, cy * S), w, font=f, fill=255, anchor="mm")
    sh = Image.fromarray(np.maximum(np.asarray(sh.filter(ImageFilter.GaussianBlur(3 * S))) * 0.8,
                                    np.asarray(sh.filter(ImageFilter.GaussianBlur(10 * S))) * 0.9).astype(np.uint8))
    im = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)); im.putalpha(sh)
    ImageDraw.Draw(im).text((W / 2 * S, cy * S), w, font=f, fill=WHITE + (255,), anchor="mm")
    return np.asarray(im.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255


def words(key, a, b, at=0.0):
    """words of the ASR chunk `key` spoken in [a, b) source s -> [(t0, t1, word)] in story time (shifted by at)"""
    raw = [(s, e, w) for s, e, w in WORDS[key] if a - 0.05 <= s < b]
    out = []
    for i, (s, e, w) in enumerate(raw):
        bare = w.strip(".,?!«»").lower(); tail = "?" if w.endswith("?") else ("!" if w.endswith("!") else "")
        if bare in FIX:
            if FIX[bare] is None: continue
            w = FIX[bare] + tail
        else:
            w = w.strip(".,«»")
        nxt = raw[i + 1][0] if i + 1 < len(raw) else min(e + 0.35, b)
        out.append((s - a + at, min(nxt, e + 0.45, b) - a + at, w))
    return out


# ------------------------------------------------------------------ rendering
def audio(n, pieces, total, fo=0.12):
    """pieces: (video, start, dur, at); short fades, every cut in a pause; padded to `total`"""
    ins, fl = [], []
    for i, (v, a, d, at) in enumerate(pieces):
        ins += ["-ss", f"{a}", "-t", f"{d}", "-i", v]
        fl.append(f"[{i}:a]asetpts=PTS-STARTPTS,afade=in:d=0.04,afade=out:st={d - fo}:d={fo},adelay={int(at * 1000)}:all=1[a{i}]")
    mix = "".join(f"[a{i}]" for i in range(len(pieces))) + \
        f"amix=inputs={len(pieces)}:normalize=0,loudnorm=I=-15:TP=-1.5,apad,atrim=0:{total}[a]"
    out = os.path.join(TMP, f"a{n}.m4a")
    subprocess.run(["ffmpeg", "-v", "error", "-y"] + ins + ["-filter_complex", ";".join(fl) + ";" + mix, "-map", "[a]",
                    "-c:a", "aac", "-b:a", "192k", out], check=True)
    return out


def frames_video(v, a, d):
    r = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{a}", "-t", f"{d}", "-i", v, "-vf", f"scale={W}:{H},fps={FPS}",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    last = None
    for _ in range(int(round(d * FPS))):
        buf = r.stdout.read(W * H * 3)
        if len(buf) < W * H * 3:
            if last is None: break
            yield last; continue                               # hold the last frame if the source runs out
        last = np.frombuffer(buf, np.uint8).reshape(H, W, 3); yield last
    r.stdout.close(); r.wait()


def frames_stills(ims, each, xf=0.4):
    arr = [np.asarray(i.convert("RGB").resize((W, H), Image.LANCZOS)).astype(np.float32) for i in ims]
    n = int(round(each * FPS)); nx = int(round(xf * FPS))
    for k, im in enumerate(arr):
        for j in range(n):
            if k + 1 < len(arr) and j >= n - nx:
                t = (j - (n - nx) + 1) / (nx + 1); yield (im * (1 - t) + arr[k + 1] * t).astype(np.uint8)
            else: yield im.astype(np.uint8)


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
            if fi % int(FPS * 4) == int(FPS * 1.5) and snaps < 4:
                snaps += 1; Image.fromarray(o).save(os.path.join(OUT, f"{n:02d}_frame{snaps}.jpg"), quality=90)
            fi += 1
    p.stdin.close(); p.wait()
    print("done", n, round(fi / FPS, 2), flush=True)


# ------------------------------------------------------------------ stories
K74, K72a, K72b, K72c = "5174:0:61.33", "3972:63:70", "3972:105:116", "3972:215:224"
CUT1, CUT2, END = 23.16, 36.47, 61.2       # IMG_5174 cut points (pauses / quietest spots between words)


def video_story(n, v, a, b, title, text, key):
    d = b - a
    render(n, [frames_video(V(v), a, d)], audio(n, [(V(v), a, d, 0)], d), text_block(title, text), words(key, a, b))


def st1():
    video_story(1, 5174, 0.0, CUT1, "ПАЦИЕНТКА ФИТНЕС-ТРЕНЕР. НО ТРЕНИРОВКАМИ ВЕРНУТЬ ОБЪЁМ ГРУДИ НЕ ПОЛУЧАЛОСЬ",
                "После кормления грудью пациентка хотела восстановить объём и форму.", K74)


def st2():
    video_story(2, 5174, CUT1, CUT2, "ПОЭТОМУ МЫ ВЫБРАЛИ АНАТОМИЧЕСКИЕ ИМПЛАНТЫ",
                "Анатомические импланты и подтяжка вокруг ареолы за одну операцию.", K74)


def keep_story(n, v, key, keep, title, text):
    """story from several kept pieces of one clip (every cut in a pause); keep = [(a, b, sub_b)], sub_b limits subtitles"""
    vids, auds, subs, at = [], [], [], 0.0
    for a, b, sb in keep:
        vids.append(frames_video(V(v), a, b - a)); auds.append((V(v), a, b - a, at))
        for s0, e0, w in words(key, a - 0.5, sb or b):
            mid = (s0 + e0) / 2 + a - 0.5                       # words() returns times relative to its `a`
            if a <= mid < (sb or b):
                subs.append((max(s0 + a - 0.5, a) - a + at, min(e0 + a - 0.5, b) - a + at, w))
        at += b - a
    render(n, vids, audio(n, auds, at), text_block(title, text), subs)


def st3():
    # cut out: «все, эээ, ну как вам сказать,» 39.10-41.30, «а» 43.38-43.66, long «ааа» 44.40-45.60, «амм, таким образом» 47.70-49.01
    keep = [(CUT2, 39.10, 38.9), (41.30, 43.38, None), (43.66, 44.40, None), (45.60, 47.70, None), (49.01, END, None)]
    keep_story(3, 5174, K74, keep, "ГРУДЬ СТАНЕТ ОКРУГЛОЙ И БОЛЕЕ ВЫСОКОЙ", "Увеличение груди и уменьшение диаметра ареол.")


def st4():
    # the recording itself stops 0.45 s into a new phrase (15.9-16.36): end in the pause before it, with a soft fade
    d = 15.75
    subs = [(6.2, 6.62, "Поздравляю"), (6.62, 7.3, "вас!")]
    render(4, [frames_video(V(5219), 0, d)], audio(4, [(V(5219), 0, d, 0)], d, fo=0.8),
           text_block("А ВОТ НАША ПЕРВАЯ ВСТРЕЧА ПОСЛЕ ОПЕРАЦИИ",
                      "Операция позади. Впереди восстановление, адаптация тканей и постепенное изменение формы груди."), subs)


def st5():
    each = 3.6
    ims = [Image.open(os.path.join(SRC, f"{c}_anon.jpg")) for c in COLLAGES]
    va, vb, at = 217.15, 222.9, 0.6            # «Я очень довольна результатом. Я всегда мечтала о такой красивой груди»
    render(5, [frames_stills(ims, each)], audio(5, [(V(3972), va, vb - va, at)], len(ims) * each),
           text_block("А ТЕПЕРЬ ПОСМОТРИТЕ НА РЕЗУЛЬТАТ ЧЕРЕЗ 7 МЕСЯЦЕВ",
                      "Посмотрите, как изменилась наполненность груди, её форма и размер ареол."),
           [(a + at - va, b + at - va, w) for a, b, w in P3972])


# hand-checked words of IMG_3972 217.2-222.8 (ASR heard «довольны» and dropped «о»)
P3972 = [(217.28, 217.68, "Я"), (217.68, 218.22, "очень"), (218.22, 218.76, "довольна"), (218.76, 219.3, "результатом."),
         (219.3, 219.56, "Я"), (219.56, 219.92, "всегда"), (219.92, 220.3, "мечтала"), (220.3, 220.54, "о"),
         (220.54, 221.70, "такой"), (221.70, 222.34, "красивой"), (222.34, 222.85, "груди")]


def st6():
    A, B = (107.55, 114.10), (66.12, 68.40)    # «...когда восстановилась ... никаких проблем с этим не было» / «сейчас она как своё всё»
    gap = 0.4; tb = (A[1] - A[0]) + gap
    v1, v2a, v2d = 3.0, 5.0, 7.0               # interview first, then the IMG_3970 cut-away (she shows the result)
    subs = words(K72b, *A) + words(K72a, B[0], B[1], tb)
    render(6, [frames_video(V(3972), A[0], v1), frames_video(V(3970), v2a, v2d)],
           audio(6, [(V(3972), A[0], A[1] - A[0], 0), (V(3972), B[0], B[1] - B[0], tb)], v1 + v2d),
           text_block("А КАК ТЕПЕРЬ СО СПОРТОМ И ПРИВЫЧНОЙ ЖИЗНЬЮ?",
                      "Если вы тоже хотите увеличить грудь, но переживаете, как операция повлияет на тренировки, "
                      "обсудим это на консультации.", bottom=1440), subs)   # 1480-1700 left free for the link sticker


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for i, fn in [(1, st1), (2, st2), (3, st3), (4, st4), (5, st5), (6, st6)]:
        if not ONLY or i in ONLY: fn()
