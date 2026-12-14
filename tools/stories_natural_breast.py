"""7 live stories 9:16: the patient wanted a natural breast and got scared at the first dressing that it is too big.

1 — first dressing IMG_7980, the whole conversation (subtitles: words re-recognised in short windows, key 7980:subs);
2 — 6 days post-op IMG_2022, the surgeon's speech up to «…избыточный объём» (subtitled);
3 — the rest of her speech: 27 years, nobody ever said the implant is big (subtitled);
4 — ДО: front and side view with short arrows to the problem zones (still);
5 — what was done: implant close-up IMG_2037 + full-screen ДО/ПОСЛЕ collage, «Я сама против больших имплантов…»;
6 — the ward interview IMG_2027 as a whole, its main thought as a quote;
7 — one month IMG_1991 as a whole, silent, no subtitles + the three full-screen ДО/ПОСЛЕ collages, consultation call and a button.
The speech is never cut mid-phrase: only silent pauses are shortened (cuts on the frame grid, inside the pause).
Patient's face is blurred everywhere (anon_natural.py); words: stories_natural_breast_words.json (faster-whisper turbo).
Montserrat bold + thin, one-word subtitles; every story has its own text layout (chat bubble, lead + headline, centred
headline with a looped arrow, top-left block, right-aligned quote, two-level headline, centred end card); collages full screen. Short prepositions / particles never hang at a line end.

usage: python3 stories_natural_breast.py MEDIA_DIR OUT_DIR [story numbers]
MEDIA_DIR: anon2/f7980_anon.mp4 f2022_anon.mp4 f2027_anon.mp4 f1991_anon.mp4, up/c2037.mp4, dl/IMG_2569-2571.JPG
"""
import os, sys, json, math, subprocess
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
FIX = {"отечная": "отёчная", "лежала": "полежала", "приживала": "Переживала", "проснула": "проснулась", "еще": "ещё", "желтат": "Результат", "отек": "отёк", "объема": "объёма"}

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
TXT = 36            # thin text size


def shade(zones):
    """soft black gradients: (y_full, y_clear, alpha) — full darkness at y_full fading to nothing at y_clear"""
    ys = np.arange(H, dtype=np.float32); a = np.zeros(H, np.float32)
    for y0, y1, al in zones: a = np.maximum(a, np.clip((ys - y1) / (y0 - y1), 0, 1) ** 1.5 * al)
    v = np.zeros((H, W, 4), np.uint8); v[..., 3] = (a * 255)[:, None]
    im, _ = canvas(); im.alpha_composite(Image.fromarray(v, "RGBA").resize((W * S, H * S))); return im, ImageDraw.Draw(im)


def lines_h(rows, size, lh): return len(rows) * size * lh


def put(d, rows, f, size, lh, x, y, align="l", col=WHITE, a=255):
    for r in rows:
        tw = f.getlength(r) / S
        xx = x if align == "l" else (x - tw / 2 if align == "c" else x - tw)
        d.text((xx * S, y * S), r, font=f, fill=col + (a,)); y += size * lh
    return y


def curl(d, x, y, L=130, r=30, col=WHITE, w=2.2, side=1):
    """thin hand-drawn arrow with one loop, pointing down, from (x, y)"""
    th = np.linspace(0, 2 * np.pi, 90); c = L / (2 * np.pi) * 0.92
    pts = [((x + side * r * (1 - np.cos(t)) * 0.9) * S, (y + c * t - r * 0.75 * np.sin(t) + L * 0.04 * t / (2 * np.pi)) * S) for t in th]
    d.line(pts, fill=col + (255,), width=int(w * S), joint="curve")
    d.ellipse(((x - 4) * S, (y - 4) * S, (x + 4) * S, (y + 4) * S), fill=col + (255,))
    ex, ey = pts[-1]; px, py = pts[-6]; ang = np.arctan2(ey - py, ex - px); k = 14 * S
    for s_ in (2.6, -2.6):
        d.line([(ex, ey), (ex + k * np.cos(ang + s_), ey + k * np.sin(ang + s_))], fill=col + (255,), width=int(w * S))


def finish(im, sub_y):
    global SUB_Y; SUB_Y = sub_y
    return im.resize((W, H), Image.LANCZOS)


def lay_bubble(quote, small, y=210):
    """the patient's words in a white chat bubble at the top; thin note bottom-left"""
    fb, fp = mont(44, 700), mont(TXT, THIN)
    rows = wrap(quote, fb, 760); bw = max(fb.getlength(r) / S for r in rows) + 92; bh = lines_h(rows, 44, 1.2) + 66
    pr = wrap(small, fp, 640); ph = lines_h(pr, TXT, 1.32)
    bot = 1640                                            # above the Instagram reply bar
    im, d = shade([(0, 520, 0.35), (H, bot - ph - 380, 0.8)])
    x0 = X - 10
    d.rounded_rectangle((x0 * S, y * S, (x0 + bw) * S, (y + bh) * S), 46 * S, fill=WHITE + (242,))
    d.polygon([((x0 + 40) * S, (y + bh - 2) * S), ((x0 + 18) * S, (y + bh + 34) * S), ((x0 + 92) * S, (y + bh - 2) * S)], fill=WHITE + (242,))
    put(d, rows, fb, 44, 1.2, x0 + 46, y + 33, col=NAVY)
    put(d, pr, fp, TXT, 1.32, X, bot - ph)
    return finish(im, bot - ph - 150)


def lay_lead(lead, title, text, bottom=1780, size=54):
    """small thin lead in powder, bold caps headline, thin text — bottom-left"""
    fl, fh, fp = mont(34, THIN), mont(size, BOLD), mont(TXT, THIN)
    lr, hr, pr = wrap(lead.upper(), fl, W - 2 * X), wrap(title, fh, W - 2 * X), wrap(text, fp, 700)
    hgt = lines_h(lr, 34, 1.3) + 12 + lines_h(hr, size, 1.12) + 26 + lines_h(pr, TXT, 1.32)
    top = bottom - hgt
    im, d = shade([(H, top - 380, 0.7)])
    y = put(d, lr, fl, 34, 1.3, X, top, col=POWDER) + 12
    y = put(d, hr, fh, size, 1.12, X, y) + 26
    put(d, pr, fp, TXT, 1.32, X, y)
    return finish(im, top - 90)


def lay_center(title, text, bottom=1790, size=52):
    """centred bold headline, a looped arrow down to the thin text"""
    fh, fp = mont(size, BOLD), mont(TXT, THIN)
    hr, pr = wrap(title, fh, W - 2 * X - 20), wrap(text, fp, 760)
    hgt = lines_h(hr, size, 1.12) + 170 + lines_h(pr, TXT, 1.32)
    top = bottom - hgt
    im, d = shade([(H, top - 380, 0.72)])
    y = put(d, hr, fh, size, 1.12, W / 2, top, "c") + 14
    curl(d, W / 2 - 18, y, 124, 26)
    put(d, pr, fp, TXT, 1.32, W / 2, y + 150, "c")
    return finish(im, top - 90)


def lay_top(title, text, top=150, size=54):
    """headline top-left, thin text under it, darkening from the top"""
    fh, fp = mont(size, BOLD), mont(TXT, THIN)
    hr, pr = wrap(title, fh, W - 2 * X), wrap(text, fp, 820)
    end = top + lines_h(hr, size, 1.12) + 24 + lines_h(pr, TXT, 1.32)
    im, d = shade([(0, end + 360, 0.72)])
    y = put(d, hr, fh, size, 1.12, X, top) + 24
    put(d, pr, fp, TXT, 1.32, X, y)
    return finish(im, 1420)


def lay_quote(quote, caption, bottom=1790, size=56):
    """the main thought of the interview: big right-aligned quote with a powder bar, thin caption"""
    fh, fp = mont(size, BOLD), mont(32, THIN)
    hr, pr = wrap(quote, fh, 820), wrap(caption, fp, 660)
    hgt = lines_h(hr, size, 1.12) + 40 + lines_h(pr, 32, 1.32)
    top = bottom - hgt
    im, d = shade([(H, top - 400, 0.75)])
    xr = W - X
    y = put(d, hr, fh, size, 1.12, xr, top, "r")
    d.rounded_rectangle(((xr - 120) * S, (y + 16) * S, xr * S, (y + 21) * S), 3 * S, fill=POWDER + (255,))
    put(d, pr, fp, 32, 1.32, xr, y + 40, "r", a=235)
    return finish(im, top - 95)


def lay_two(small, big, text, bottom=1790):
    """two-level headline: thin caps line, then a big bold one; thin text — all on one left edge"""
    fs, fb, fp = mont(44, THIN), mont(88, BOLD), mont(TXT, THIN)
    br, pr = wrap(big, fb, W - 2 * X), wrap(text, fp, 700)
    hgt = 58 + lines_h(br, 88, 1.04) + 26 + lines_h(pr, TXT, 1.32)
    top = bottom - hgt
    im, d = shade([(H, top - 380, 0.72)])
    d.text((X * S, top * S), small.upper(), font=fs, fill=WHITE + (255,))
    y = put(d, br, fb, 88, 1.04, X - 4, top + 58) + 26        # -4: the big letters' side bearing, so the edges line up
    put(d, pr, fp, TXT, 1.32, X, y)
    return finish(im, top - 90)


def lay_cta(lead, text, button):
    """end card: darkened photo, centred call, looped arrow to the powder button"""
    fl, fp, fb = mont(46, BOLD), mont(36, THIN), mont(32, 600)
    lr, pr = wrap(lead, fl, W - 2 * X), wrap(text, fp, 820)
    hgt = lines_h(lr, 46, 1.14) + 30 + lines_h(pr, 36, 1.34) + 190 + 84
    top = (H - hgt) / 2
    im, d = canvas(); d.rectangle((0, 0, W * S, H * S), fill=(8, 12, 22, 170))
    y = put(d, lr, fl, 46, 1.14, W / 2, top, "c") + 30
    y = put(d, pr, fp, 36, 1.34, W / 2, y, "c") + 20
    curl(d, W / 2 - 18, y, 130, 26)
    y += 168; tw = fb.getlength(button) / S; bw, bh = tw + 84, 84; x0 = (W - bw) / 2
    d.rounded_rectangle((x0 * S, y * S, (x0 + bw) * S, (y + bh) * S), bh / 2 * S, fill=POWDER + (255,))
    d.text(((W / 2) * S, (y + bh / 2) * S), button, font=fb, fill=NAVY + (255,), anchor="mm")
    return finish(im, SUB_Y)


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


def silence(n, total):
    out = os.path.join(TMP, f"a{n}.m4a")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", f"{total}",
                    "-c:a", "aac", "-b:a", "128k", out], check=True)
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
END = 999.0


def st1():
    # the whole first-dressing conversation, from her first words to the surgeon's «Класс!»; only silent pauses shortened
    segs = tighten(V7980, 2.6, 57.3, thr_db=-55, mind=0.3, keep=0.25)
    g, pcs, d = seq(V7980, segs)
    ov = lay_bubble("ОЙ, А ПОЧЕМУ ГРУДЬ ТАКАЯ БОЛЬШАЯ?",
                    "Моя пациентка хотела естественную грудь, но на первой перевязке её смутил объём сверху.")
    render(1, [g], audio(1, pcs, d), [(0, END, ov)], retime(words("7980:subs", 2.6, 57.3, 2.6), segs))


def st2():
    # «Добрый день! Хочу вам сегодня показать…» … «…поэтому здесь есть избыточный объём.»
    a, b = 0.62, 55.08
    segs = tighten(V2022, a, b, thr_db=-48, mind=0.22, keep=0.16)
    g, pcs, d = seq(V2022, segs)
    ov = lay_lead("всего 6 дней после операции", "А ВОТ ПОЧЕМУ СЕЙЧАС ВЕРХ КАЖЕТСЯ ТАКИМ ОБЪЁМНЫМ",
                  "Форма ещё будет меняться.")
    render(2, [g], audio(2, pcs, d + 0.1), [(0, END, ov)], retime(words(K22, a, b, a), segs))


def st3():
    # «И вообще хочу вам сказать, я не приверженец ставить очень большие объёмы…» … «…что имплант будет большой.»
    a, b = 55.08, 80.80
    segs = tighten(V2022, a, b, thr_db=-48, mind=0.22, keep=0.16)
    g, pcs, d = seq(V2022, segs)
    ov = lay_center("ЗА 27 ЛЕТ НИ ОДНА ПАЦИЕНТКА НЕ СКАЗАЛА, ЧТО ИМПЛАНТ БОЛЬШОЙ",
                    "Чаще бывает наоборот: сначала «давайте поменьше», а потом «надо было больше».")
    render(3, [g], audio(3, pcs, d + 0.1), [(0, END, ov)], retime(words(K22, a, b, a, first_cap=True), segs))


# ---- ДО: front and side view of the clinic collages (lower halves), short arrows next to the words, thin Montserrat
def arrow(d, a0, a1, w=2.4, head=13):
    d.line([(a0[0] * S, a0[1] * S), (a1[0] * S, a1[1] * S)], fill=WHITE + (255,), width=int(w * S))
    ang = math.atan2(a1[1] - a0[1], a1[0] - a0[0])
    d.polygon([(a1[0] * S, a1[1] * S)] + [((a1[0] - head * math.cos(ang + s_)) * S, (a1[1] - head * math.sin(ang + s_)) * S)
                                          for s_ in (0.42, -0.42)], fill=WHITE + (255,))


def label(im, xy, rows, f, size, align="l"):
    """thin white words over a soft dark glow (no outline)"""
    sh = Image.new("L", im.size, 0); ds = ImageDraw.Draw(sh)
    for d_ in (ds, None):
        y = xy[1]
        for r in rows:
            tw = f.getlength(r) / S; x = xy[0] if align == "l" else xy[0] - tw
            if d_ is ds: ds.text((x * S, y * S), r, font=f, fill=210)
            else: ImageDraw.Draw(im).text((x * S, y * S), r, font=f, fill=WHITE + (255,))
            y += size * 1.25
        if d_ is ds:
            sh = sh.filter(ImageFilter.GaussianBlur(12 * S)); dark = Image.new("RGBA", im.size, (0, 0, 0, 0)); dark.putalpha(sh)
            im.alpha_composite(dark)


FRONT_Y, SIDE_Y, FRONT_H = 250, 1070, 820     # the ДО halves of the collages: front (to the waist) over the side view
MARKS = [  # zone x, y on the slide, label lines, direction from the zone to the label
    (330, FRONT_Y + 400, ["грудь", "опущена"], -1, 0.35),
    (740, FRONT_Y + 240, ["мало", "объёма", "сверху"], 1, -0.6),
    (690, SIDE_Y + 280, ["пустой", "верхний склон"], 1, -0.5),
    (790, SIDE_Y + 425, ["сосок смотрит вниз"], 0.1, 1),
]


def st4():
    front = Image.fromarray(photo("IMG_2569.JPG")).crop((0, 960, W, 960 + FRONT_H))
    side = Image.fromarray(photo("IMG_2571.JPG")).crop((0, 960, W, 960 + H - SIDE_Y))
    bg = tuple(int(v) for v in np.median(np.asarray(front)[:40, :60].reshape(-1, 3), 0))     # the studio black
    im = Image.new("RGB", (W, H), (0, 0, 0)); im.paste(front, (0, FRONT_Y)); im.paste(side, (0, SIDE_Y))
    ys = np.arange(H, dtype=np.float32)                   # the join: both photos dissolve into the studio black
    a_ = np.maximum(np.clip(1 - np.abs(ys - SIDE_Y) / 70, 0, 1), np.clip(1 - (ys - FRONT_Y) / 70, 0, 1)) ** 1.2
    xs = np.arange(W, dtype=np.float32)               # and into black at the sides (the clinic photos have lighter edges)
    sv = np.clip(np.maximum(160 - xs, xs - (W - 160)) / 160, 0, 1) ** 1.3
    k_ = np.maximum(a_[:, None], sv[None, :] * 0.95)[..., None]
    im = Image.fromarray((np.asarray(im) * (1 - k_)).astype(np.uint8))
    im = im.convert("RGBA")
    ov, d = shade([(0, FRONT_Y + 260, 0.9), (H, H - 330, 0.8)])
    im = im.resize((W * S, H * S), Image.LANCZOS); im.alpha_composite(ov); d = ImageDraw.Draw(im)
    fh, fl, fp, fs = mont(56, BOLD), mont(34, THIN), mont(32, THIN), mont(30, THIN)
    d.text((X * S, 92 * S), "ДО ОПЕРАЦИИ", font=fl, fill=POWDER + (255,))
    put(d, wrap("ЧТО НАС НЕ УСТРАИВАЛО", fh, W - 2 * X), fh, 56, 1.12, X, 140)
    for lab, y in (("спереди", FRONT_Y + 24), ("сбоку", SIDE_Y + 24)):
        d.text(((W - X) * S, y * S), lab, font=fs, fill=WHITE + (170,), anchor="ra")
    f = mont(34, THIN)
    for zx, zy, rows, dx, dy in MARKS:          # short arrow ending just before the zone, words next to its start
        n = math.hypot(dx, dy); ux, uy = dx / n, dy / n
        a0, a1 = (zx + ux * 80, zy + uy * 80), (zx + ux * 12, zy + uy * 12)
        tw = max(f.getlength(r) / S for r in rows); th = 34 * 1.25 * len(rows)
        if abs(dy) > abs(dx):            # words under (over) the arrow, centred on it
            lx = min(max(a0[0] - tw / 2, X), W - X - tw)
            label(im, (lx, a0[1] + 12 if dy > 0 else a0[1] - 12 - th), rows, f, 34, "l")
        else:
            lx = a0[0] + 14 if dx > 0 else a0[0] - 14
            lx = min(lx, W - X - tw) if dx > 0 else max(lx, X + tw)
            label(im, (lx, a0[1] - th / 2 + 2), rows, f, 34, "l" if dx > 0 else "r")
        d = ImageDraw.Draw(im)
        arrow(d, a0, a1)
    rows = wrap("Грудь опустилась и потеряла наполненность сверху. Одного импланта здесь мало — нужна была ещё и подтяжка.", fp, W - 2 * X)
    put(d, rows, fp, 32, 1.32, X, H - 80 - lines_h(rows, 32, 1.32))
    out = im.resize((W, H), Image.LANCZOS).convert("RGB")
    out.save(os.path.join(OUT, "04.jpg"), quality=94)
    # the same slide as a 7 s silent story clip
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", os.path.join(OUT, "04.jpg"), "-f", "lavfi", "-i",
                    "anullsrc=r=48000:cl=stereo", "-t", "7", "-r", str(FPS), "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-shortest", "-movflags", "+faststart", os.path.join(OUT, "04.mp4")], check=True)
    print("done 4", flush=True)


def st5():
    clip, each, at = 8.0, 6.0, 0.6
    ov = lay_top("А ВОТ ЧТО МЫ СДЕЛАЛИ",
                 "Моей пациентке выполнили Т-образную подтяжку груди с увеличением круглыми имплантами 250 мл. "
                 "Задача была скорректировать опущение груди, добавить наполненность и получить естественную форму.")
    sub_y = SUB_Y
    # «Я сама против больших имплантов, поэтому всегда за естественность. И здесь грудь будет абсолютно естественная.»
    a, b = 80.80, 87.02
    segs = tighten(V2022, a, b, thr_db=-48, mind=0.22, keep=0.16)
    _, pcs, d = seq(V2022, segs, at)
    total = clip + each - 10 / FPS
    globals()["SUB_Y"] = sub_y
    render(5, [xfade(frames_video(V2037, 10.0, clip), frames_stills([photo("IMG_2569.JPG")], each))],
           audio(5, pcs, total, fo=0.3), [(0, clip - 0.1, ov)], retime(words(K22, a, b, a), segs, at))


def st6():
    # the ward interview as a whole: «Чувствую себя прекрасно…» … «…почему я не сделала это раньше.»
    ov = lay_quote("«Я ХОТЕЛА КРАСИВУЮ, КРУГЛУЮ, НАТУРАЛЬНУЮ ГРУДЬ»",
                   "Личный опыт пациентки. Самочувствие после операции индивидуально.")
    dur = 50.48
    render(6, [frames_video(V2027, 0, dur)], audio(6, [(V2027, 0, dur, 0)], dur, fo=0.3), [(0, END, ov)], words(K27, 0, dur))


def st7():
    vid, each = 18.7, 3.4
    card = lay_cta("Хотите естественную грудь?",
                   "Если вы тоже хотите увеличить или подтянуть грудь, но переживаете, что результат будет слишком объёмным, "
                   "обсудим ваши пожелания и подходящий размер на консультации.", "Записаться на консультацию")
    ov = lay_two("а теперь посмотрите", "ЧЕРЕЗ МЕСЯЦ",
                 "Грудь постепенно принимает новую форму. Восстановление ещё продолжается.")
    cols = [photo(f"IMG_{k}.JPG") for k in (2569, 2570, 2571)]
    soft = np.asarray(Image.fromarray(cols[0]).filter(ImageFilter.GaussianBlur(18)))
    t_end = vid + 3 * each - 10 / FPS
    render(7, [xfade(frames_video(V1991, 0, vid), frames_stills(cols + [soft], each, xf=0.6))],
           silence(7, t_end + each), [(0, vid - 0.2, ov), (t_end - 0.4, END, card)], [])


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for i, fn in [(1, st1), (2, st2), (3, st3), (4, st4), (5, st5), (6, st6), (7, st7)]:
        if not ONLY or i in ONLY: fn()
