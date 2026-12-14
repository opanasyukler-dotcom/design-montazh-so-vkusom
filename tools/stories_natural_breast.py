"""6 live stories 9:16: the patient wanted a natural breast and got scared at the first dressing that it is too big.

1 — first dressing IMG_7980, the whole conversation (original sound, no subtitles: two voices, the words are not reliable);
2 — 6 days post-op IMG_2022, the surgeon's speech up to «…избыточный объём» (subtitled);
3 — the rest of her speech: 27 years, nobody ever said the implant is big (subtitled);
4 — what was done: implant close-up IMG_2037 + full-screen ДО/ПОСЛЕ collage, «Я сама против больших имплантов…»;
5 — the ward interview IMG_2027 as a whole (opened on a surgeon shot);
6 — one month IMG_1991 as a whole + the three full-screen ДО/ПОСЛЕ collages, consultation call and a button.
The speech is never cut mid-phrase: only silent pauses are shortened (cuts on the frame grid, inside the pause).
Patient's face is blurred everywhere (anon_natural.py); words: stories_natural_breast_words.json (faster-whisper turbo).
Same look as the earlier dressing series: bold headline bottom-left, thin text, three powder dots, one-word subtitles,
collages full screen with the text over them. Short prepositions / particles never hang at a line end.

usage: python3 stories_natural_breast.py MEDIA_DIR OUT_DIR [story numbers]
MEDIA_DIR: anon2/f7980_anon.mp4 f2022_anon.mp4 f2027_anon.mp4 f1991_anon.mp4, up/c2037.mp4, dl/IMG_2569-2571.JPG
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
FIX = {"отечная": "отёчная", "лежала": "полежала", "приживала": "Переживала", "проснула": "проснулась", "еще": "ещё", "желтат": "Результат"}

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
def audio(n, pieces, total, fo=0.03, fi=0.02):
    """pieces: (file, start, dur, at); every cut in a pause, short fades; padded to `total`"""
    ins, fl = [], []
    for i, (v, a, d, at) in enumerate(pieces):
        ins += ["-ss", f"{a}", "-t", f"{d}", "-i", v]
        fl.append(f"[{i}:a]asetpts=PTS-STARTPTS,afade=in:d={fi},afade=out:st={max(0, d - fo)}:d={fo},adelay={int(at * 1000)}:all=1[a{i}]")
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


def photo(name):
    """full-screen photo (the clinic collages are 1080x1920 already)"""
    return np.asarray(ImageOps.fit(ImageOps.exif_transpose(Image.open(P("dl", name))).convert("RGB"), (W, H), Image.LANCZOS))


def pauses(v, a, b, thr_db, mind):
    """silent stretches (RMS of 20 ms < thr_db for >= mind s) inside [a, b] of the clip's sound"""
    x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{a}", "-t", f"{b - a}", "-i", v, "-ac", "1", "-ar", "16000",
                                      "-f", "s16le", "-"], capture_output=True).stdout, np.int16).astype(np.float32) / 32768
    hop = 320; n = len(x) // hop
    db = 20 * np.log10(np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(1)) + 1e-7)
    q = np.convolve(db, np.ones(3) / 3, "same") < thr_db; out, i = [], 0
    while i < n:
        if q[i]:
            j = i
            while j < n and q[j]: j += 1
            if (j - i) * 0.02 >= mind: out.append((a + i * 0.02, a + j * 0.02))
            i = j
        else: i += 1
    return out


def tighten(v, a, b, thr_db=-50, mind=0.3, keep=0.2, drop=()):
    """[a, b] of the clip without its pauses: each pause shrinks to `keep` s (cut in its middle), `drop` spans removed;
    boundaries on the 30 fps grid -> [(start, end)] source segments"""
    cuts = [(p0 + keep / 2, p1 - keep / 2) for p0, p1 in pauses(v, a, b, thr_db, mind) if p1 - p0 > keep + 0.05] + list(drop)
    segs, t = [], a
    for c0, c1 in sorted(cuts):
        if c0 > t: segs.append((t, c0))
        t = max(t, c1)
    if b > t: segs.append((t, b))
    q = lambda x: round(x * FPS) / FPS
    return [(q(s0), q(s1)) for s0, s1 in segs if q(s1) - q(s0) >= 2 / FPS]


def seq(v, segs, at=0.0):
    """video generator + audio pieces for source segments played back to back from story time `at`"""
    def gen():
        for s0, s1 in segs: yield from frames_video(v, s0, s1 - s0)
    pieces, t = [], at
    for s0, s1 in segs: pieces.append((v, s0, s1 - s0, t)); t += s1 - s0
    return gen(), pieces, t


def retime(ws, segs, at=0.0):
    """subtitle words in source time -> story time over the kept segments (words starting in a cut are dropped)"""
    out, off = [], at
    for s0, s1 in segs:
        for a, b, w in ws:
            if s0 - 0.04 <= a < s1: out.append((a - s0 + off, min(b, s1) - s0 + off, w))
        off += s1 - s0
    return out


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


def render(n, gens, aud, overlays, subs, fade=0.3):
    """overlays: [(t0, t1, RGBA image)], each fading in/out over `fade` s (the first one is on from frame 0)"""
    ovs = [(t0, t1, np.asarray(o).astype(np.float32) / 255) for t0, t1, o in overlays]
    cache = {}
    out = os.path.join(OUT, f"{n:02d}.mp4")
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", aud, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p",
                          "-c:a", "copy", "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    fi, snaps = 0, 0
    for g in gens:
        for fr in g:
            fr = fr.astype(np.float32) / 255
            t = fi / FPS
            for t0, t1, o in ovs:
                k = min(1.0, (t - t0) / fade + (1 if t0 <= 0 else 0), (t1 - t) / fade)
                if k > 0: al = o[..., 3:] * k; fr = fr * (1 - al) + o[..., :3] * al
            for a, b, w in subs:
                if a <= t < b:
                    if w not in cache: cache[w] = word_png(w, SUB_Y)
                    im = cache[w]; k = min(1.0, (t - a) / 0.05 + 0.3)
                    al = im[..., 3:] * k; fr = fr * (1 - al) + im[..., :3] * al
            o = (fr * 255).astype(np.uint8); p.stdin.write(o.tobytes())
            if fi % int(FPS * 4) == int(FPS * 2) and snaps < 8:
                snaps += 1; Image.fromarray(o).save(os.path.join(OUT, f"{n:02d}_frame{snaps}.jpg"), quality=88)
            fi += 1
    p.stdin.close(); p.wait()
    print("done", n, round(fi / FPS, 2), flush=True)


# ------------------------------------------------------------------ stories
V7980, V2022, V2027, V1991 = (P("anon2", f"f{c}_anon.mp4") for c in ("7980", "2022", "2027", "1991"))
V2037 = P("up", "c2037.mp4")
END = 99.0


def st1():
    # the whole first-dressing conversation, from her first words to the surgeon's «Класс!»; only silent pauses shortened
    segs = tighten(V7980, 2.6, 57.3, thr_db=-55, mind=0.3, keep=0.25)
    g, pcs, d = seq(V7980, segs)
    ov, _ = text_block("«ОЙ, А ПОЧЕМУ ГРУДЬ ТАКАЯ БОЛЬШАЯ?»",
                       "Моя пациентка хотела естественную грудь, но на первой перевязке её смутил объём сверху.")
    render(1, [g], audio(1, pcs, d), [(0, END, ov)], [])


def st2():
    # «Добрый день! Хочу вам сегодня показать…» … «…поэтому здесь есть избыточный объём.»
    a, b = 0.62, 55.08
    segs = tighten(V2022, a, b, thr_db=-48, mind=0.22, keep=0.16)
    g, pcs, d = seq(V2022, segs)
    ov, _ = text_block("А ВОТ ПОЧЕМУ СЕЙЧАС ВЕРХ КАЖЕТСЯ ТАКИМ ОБЪЁМНЫМ",
                       "Всего 6 дней после операции. Форма ещё будет меняться.")
    render(2, [g], audio(2, pcs, d + 0.1), [(0, END, ov)], retime(words(K22, a, b, a), segs))


def st3():
    # «И вообще хочу вам сказать, я не приверженец ставить очень большие объёмы…» … «…что имплант будет большой.»
    a, b = 55.08, 80.80
    segs = tighten(V2022, a, b, thr_db=-48, mind=0.22, keep=0.16)
    g, pcs, d = seq(V2022, segs)
    ov, _ = text_block("ЗА 27 ЛЕТ НИ ОДНА ПАЦИЕНТКА НЕ СКАЗАЛА, ЧТО ИМПЛАНТ БОЛЬШОЙ",
                       "Чаще бывает наоборот: сначала «давайте поменьше», а потом «надо было больше».")
    render(3, [g], audio(3, pcs, d + 0.1), [(0, END, ov)], retime(words(K22, a, b, a, first_cap=True), segs))


def st4():
    clip, each, at = 5.5, 7.0, 0.5
    ov, _ = text_block("А ВОТ ЧТО МЫ СДЕЛАЛИ",
                       "Моей пациентке выполнили Т-образную подтяжку груди с увеличением круглыми имплантами 250 мл. "
                       "Задача была скорректировать опущение груди, добавить наполненность и получить естественную форму.")
    # «Я сама против больших имплантов, поэтому всегда за естественность. И здесь грудь будет абсолютно естественная.»
    a, b = 80.80, 87.02
    segs = tighten(V2022, a, b, thr_db=-48, mind=0.22, keep=0.16)
    _, pcs, d = seq(V2022, segs, at)
    total = clip + each - 10 / FPS
    render(4, [xfade(frames_video(V2037, 10.0, clip), frames_stills([photo("IMG_2569.JPG")], each))],
           audio(4, pcs, total, fo=0.3), [(0, END, ov)], retime(words(K22, a, b, a), segs, at))


def st5():
    cut = 2.5                        # open on the surgeon (6 days post-op two-shot), the patient's voice already running
    a, b = 0.0, 18.30                # «Чувствую себя прекрасно…» … «Результат прекрасный.» — as a whole, no cuts
    ov, _ = text_block("А В ПАЛАТЕ У НАС БЫЛО ВОТ ТАКОЕ НАСТРОЕНИЕ",
                       "Личный опыт пациентки. Самочувствие после операции индивидуально.")
    tail = 0.6
    render(5, [frames_video(V2022, 51.8, cut), frames_video(V2027, cut, b - cut + tail)],
           audio(5, [(V2027, a, b - a + 0.15, 0)], b - a + tail, fo=0.15), [(0, END, ov)], words(K27, a, b))


def st6():
    vid, each = 18.7, 3.4
    ov2, _ = text_block("А ТЕПЕРЬ ПОСМОТРИТЕ НА ГРУДЬ ЧЕРЕЗ МЕСЯЦ", "", bottom=1330,
                        extra=cta("Если вы тоже хотите увеличить или подтянуть грудь, но переживаете, что результат будет "
                                  "слишком объёмным, обсудим ваши пожелания и подходящий размер на консультации.",
                                  "Записаться на консультацию"))
    ov1, _ = text_block("А ТЕПЕРЬ ПОСМОТРИТЕ НА ГРУДЬ ЧЕРЕЗ МЕСЯЦ",      # last: subtitles sit above this block
                        "Грудь постепенно принимает новую форму. Через месяц восстановление ещё продолжается.")
    subs = [(0.05, 0.9, "Ручками"), (0.9, 1.48, "поправить"), (1.48, 2.34, "лямочки,"), (2.34, 3.3, "потрогать."),
            (6.3, 7.4, "Красиво!"), (8.66, 9.55, "Ну"), (9.55, 9.84, "что,"), (9.84, 10.44, "стесняетесь"), (10.44, 10.66, "такую"),
            (10.66, 11.3, "красоту?"), (11.3, 11.64, "Приятно"), (11.64, 12.4, "потрогать."), (12.6, 13.5, "Месяц"),
            (13.52, 14.38, "после"), (14.38, 15.52, "увеличения"), (15.52, 15.92, "груди"), (15.92, 17.1, "имплантами.")]
    cols = [photo(f"IMG_{k}.JPG") for k in (2569, 2570, 2571)]
    total = vid + 3 * each - 10 / FPS
    render(6, [xfade(frames_video(V1991, 0, vid), frames_stills(cols, each))],
           audio(6, [(V1991, 0, vid, 0)], total, fo=0.6), [(0, vid - 0.2, ov1), (vid - 0.5, END, ov2)], subs)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for i, fn in [(1, st1), (2, st2), (3, st3), (4, st4), (5, st5), (6, st6)]:
        if not ONLY or i in ONLY: fn()
