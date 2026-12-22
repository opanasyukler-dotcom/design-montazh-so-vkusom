"""5 live stories + a closing slide 9:16 «Минус 48 кг: абдоминопластика fleur-de-lis» (Drive folder 1wdIM49CzNAEmiNA2HznZQ0Es2ih__czd), almost all on
the surgeon's own speech: the examination (IMG_4496 / IMG_4498), the operating room (IMG_4531 / IMG_4532), the turntable (IMG_4494).

The patient's chin at the top edge of IMG_4498 is blurred in every frame (the surgeon is not); IMG_4494 is cropped below the neck;
her nipples carry the clinic's stickers; in the operating room her face is under the drapes.
Speech: pauses shrunk, service lines and false takes cut out, one fixed gain; every text static from the first frame, inside
Instagram's safe area (y 270–1600).
1 — «Похудела на 48 кг»: the surgeon's voice (IMG_4496) over her hands on the skin (IMG_4498) and the front view (IMG_4494),
    then «вот у нас достаточно большой лоскут» in sync; pills «−48 кг», «1,5 года»;
2 — why one incision is not enough: IMG_4498 in sync (her gestures: horizontal and vertical pull), caption about fleur-de-lis;
3 — «И на этом наша работа не закончится»: the lower body lift and fat to the buttocks, IMG_4498 in sync (back view);
4 — the operating room: the whole IMG_4531 take in sync, with a 2.7 s cut to IMG_4532 (she shakes the flap) under the same voice;
5 — the second stage (arms, legs, implants): IMG_4498 in sync, one clip;
7 (04_subtitles_only.mp4) — story 4 without the headline, subtitles only;
6 — the bridge to other weight-loss stories: the operating room through the open door (IMG_8056, the operating field blurred), silent video.
Headlines at the bottom (off the body), the surgeon's words as subtitles one at a time above them; coughs, «а», «э»,
false starts cut out (found as voiced stretches without words: ASR with a filler prompt + the energy envelope).

usage: python3 stories_flr.py DL_DIR OUT_DIR [story numbers]
(DL_DIR: IMG_4494/4496/4498/4531/4532.MP4; its parent: fill.json, fill2.json — faster-whisper words of a_IMG_*.wav)
"""
import os, sys, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SRC, OUT = sys.argv[1:3]
ONLY = {int(a) for a in sys.argv[3:]}
TMP = os.path.join(OUT, ".tmp"); os.makedirs(TMP, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))
P = lambda n: os.path.join(SRC, f"IMG_{n}.MP4") if os.path.exists(os.path.join(SRC, f"IMG_{n}.MP4")) else os.path.join(SRC, f"IMG_{n}.mp4")
sys.path.insert(0, HERE)
_argv = sys.argv; sys.argv = [_argv[0], os.path.join(HERE, "..", "assets", "brand_sticker.png"), TMP]
from surgeon_style import mont, POWDER, WHITE, NAVY, S  # noqa: E402
sys.argv = _argv

W, H, FPS, X = 1080, 1920, 30, 78
BOLD, THIN, TXT, SMALL = 700, 300, 42, 34
TOP, BOT = 270, 1600
GLUE = {"не", "ни", "и", "а", "но", "в", "во", "с", "со", "к", "ко", "о", "об", "у", "на", "по", "за", "от", "до", "из", "без",
        "для", "под", "над", "при", "про", "что", "как", "или", "то", "же", "бы", "ли", "я", "мы", "её"}


# ------------------------------------------------------------------ text
def wrap(text, f, width):
    rows = []
    for para in text.split("\n"):
        line = ""
        for w in para.split():
            t = (line + " " + w).strip()
            if f.getlength(t) / S <= width: line = t
            else: rows.append(line); line = w
        rows.append(line)
    for r in rows:
        if f.getlength(r) / S > width: print("WIDE:", r)
        if r.split() and r.split()[-1].lower().strip(",.«»") in GLUE: print("DANGLING:", r)
    return rows


def lines_h(rows, size, lh): return len(rows) * size * lh


def canvas():
    im = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)); return im, ImageDraw.Draw(im)


def shade(im, box, alpha, blur=110):
    m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).rectangle(box, fill=int(255 * alpha))
    m = m.filter(ImageFilter.GaussianBlur(blur)).resize((W * S, H * S))
    sh = Image.new("RGBA", (W * S, H * S), (8, 10, 18, 0)); sh.putalpha(m)
    im.alpha_composite(sh)


def put(d, rows, f, size, lh, x, y, align="l", col=WHITE):
    for r in rows:
        tw = f.getlength(r) / S
        xx = x if align == "l" else (x - tw / 2 if align == "c" else x - tw)
        d.text((xx * S, y * S), r, font=f, fill=col + (255,)); y += size * lh
    return y


def pill(d, x, y, txt, anchor="l", size=30):
    ft = mont(size, BOLD); tw = ft.getlength(txt) / S; pw, ph = tw + 52, size + 30
    x0 = x if anchor == "l" else (x - pw / 2 if anchor == "c" else x - pw)
    d.rounded_rectangle((x0 * S, y * S, (x0 + pw) * S, (y + ph) * S), ph / 2 * S, fill=POWDER + (255,))
    d.text(((x0 + pw / 2) * S, (y + ph / 2) * S), txt, font=ft, fill=NAVY + (255,), anchor="mm")
    return x0 + pw


def done(im): return im.resize((W, H), Image.LANCZOS)


# ------------------------------------------------------------------ media
CHIN = np.clip(np.minimum((170 - np.arange(H))[:, None] / 50, (760 - np.arange(W))[None, :] / 60), 0, 1)[..., None].astype(np.float32)


FIELD = {"c": None}


def field(fr):
    """IMG_8056: the operating field (the body on the table and the blood) blurred: an ellipse around the red gauze,
    found in every frame (the camera moves a little) and smoothed"""
    reg = fr[820:1120, 280:820].astype(np.int16)
    m = (reg[..., 0] > 140) & (reg[..., 1] < 95) & (reg[..., 2] < 100)
    if m.sum() > 60:
        ys, xs = np.nonzero(m); c = np.array([xs.mean() + 280, ys.mean() + 820])
        FIELD["c"] = c if FIELD["c"] is None else FIELD["c"] * 0.7 + c * 0.3
    if FIELD["c"] is None: FIELD["c"] = np.array([510.0, 940.0])
    cx, cy = FIELD["c"]; cx -= 30; cy -= 5                                  # the gauze and the bit of skin left of it
    x0, y0, x1, y1 = int(cx - 220), int(cy - 120), int(cx + 220), int(cy + 120)
    x0, y0 = max(0, x0), max(0, y0)
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    d = np.sqrt(((xx - cx) / 125) ** 2 + ((yy - cy) / 52) ** 2)
    k = np.clip((1.3 - d) / 0.3, 0, 1)[..., None]
    part = fr[y0:y1, x0:x1]
    b = np.asarray(Image.fromarray(part).filter(ImageFilter.GaussianBlur(24))).astype(np.float32)
    g = b.mean(-1, keepdims=True); b = b * 0.45 + g * 0.55                  # the red washed out too
    fr = fr.copy(); fr[y0:y1, x0:x1] = (b * k + part.astype(np.float32) * (1 - k)).astype(np.uint8)
    return fr


def anon(name, fr):
    """IMG_4498: the patient's chin at the top-left edge blurred (the surgeon, on the right, stays); IMG_8056: the operating field"""
    if name == "8056": return field(fr)
    if name != "4498": return fr
    band = fr[:200].copy()
    b = np.asarray(Image.fromarray(band).filter(ImageFilter.GaussianBlur(28))).astype(np.float32)
    m = CHIN[:200]
    fr = fr.copy(); fr[:200] = (b * m + band.astype(np.float32) * (1 - m)).astype(np.uint8)
    return fr


CROP = {"4494": "crop=600:1067:60:200,"}           # the turntable: from the shoulders down (no face)


def frames(name, a, d):
    vf = f"{CROP.get(name, '')}scale={W}:{H}:flags=lanczos,fps={FPS}"
    r = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{a}", "-t", f"{d + 0.3}", "-i", P(name), "-vf", vf,
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    last = None
    for _ in range(int(round(d * FPS))):
        buf = r.stdout.read(W * H * 3)
        if len(buf) < W * H * 3:
            if last is None: break
            yield last; continue
        last = anon(name, np.frombuffer(buf, np.uint8).reshape(H, W, 3)); yield last
    r.stdout.close(); r.wait()


def pcm(name, a, d, sr=48000):
    return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{a}", "-t", f"{d}", "-i", P(name), "-ac", "2", "-ar", str(sr),
                                         "-f", "f32le", "-"], capture_output=True).stdout, np.float32).reshape(-1, 2).copy()


def pauses(name, a, b, thr_db=-42, mind=0.22):
    x = pcm(name, a, b - a, 16000).mean(1); hop = 320; n = len(x) // hop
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


def tighten(name, a, b, keep=0.30, drop=()):
    """[a, b] of `name` without its long pauses (each kept at `keep` s, natural breathing) and without the `drop` spans
    -> [(name, s0, s1)] on the 30 fps grid"""
    cuts = [(p0 + keep / 2, p1 - keep / 2) for p0, p1 in pauses(name, a, b) if p1 - p0 > keep + 0.1] + list(drop)
    segs, t = [], a
    for c0, c1 in sorted(cuts):
        c0, c1 = max(a, c0), min(b, c1)
        if c0 > t: segs.append((t, c0))
        t = max(t, c1)
    if b > t: segs.append((t, b))
    q = lambda x: round(x * FPS) / FPS
    return [(name, q(s0), q(s1)) for s0, s1 in segs if q(s1) - q(s0) >= 2 / FPS]


def dur(segs): return sum(s1 - s0 for _, s0, s1 in segs)


def speech(n, segs, fo=0.4, gain_db=-1.5):
    sr = 48000; parts = []
    for name, s0, s1 in segs:
        k = int(round((s1 - s0) * sr)); x = pcm(name, s0, s1 - s0)[:k]
        if len(x) < k: x = np.pad(x, ((0, k - len(x)), (0, 0)))
        f = int(0.01 * sr); x[:f] *= np.linspace(0, 1, f)[:, None]; x[-f:] *= np.linspace(1, 0, f)[:, None]
        parts.append(x)
    x = np.concatenate(parts); x *= 10 ** (gain_db / 20) / max(1e-4, np.abs(x).max())
    g = int(fo * sr); x[-g:] *= np.linspace(1, 0, g)[:, None]
    raw = os.path.join(TMP, f"a{n}.f32"); x.astype(np.float32).tofile(raw)
    out = os.path.join(TMP, f"a{n}.m4a")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", "48000", "-ac", "2", "-i", raw, "-c:a", "aac", "-b:a", "192k", out],
                   check=True)
    return out


def sync(segs):
    for name, s0, s1 in segs: yield from frames(name, s0, s1 - s0)


def broll(parts, total):
    """[(name, start)] played one after another for `total` s; each part runs until the next one's turn (last gets the rest)"""
    left = total
    for i, (name, a, d) in enumerate(parts):
        d = left if i == len(parts) - 1 else min(d, left); left -= d
        yield from frames(name, a, d)


# ------------------------------------------------------------------ subtitles: the surgeon's real words, one at a time
FIX = {"еще": "ещё", "все": "всё", "соберем": "соберём", "найдем": "найдём", "объем": "объём", "нее": "неё", "упирать": "убирать",
       "флёрдейлист": "флёр-де-лис", "флёр-де-лиз": "флёр-де-лис", "килограмм": "кг", "обдоминопластику": "абдоминопластику"}


def _load():
    import json
    out = {}
    for fn in ("fill.json", "fill2.json"):
        for spec, ws in json.load(open(os.path.join(SRC, "..", fn))).items():
            key = spec.split("_")[2].split(".")[0]; a, b = map(float, spec.split(":")[1:])
            prev = [w for w in out.get(key, []) if not (a <= w[0] < b)] if fn == "fill2.json" else out.get(key, [])
            merged = []
            for st, en, w in ws:
                w = w.strip()
                if merged and w.startswith("-"): merged[-1] = (merged[-1][0], en, merged[-1][2] + w)
                else: merged.append((st, en, w))
            out[key] = sorted(prev + merged)
    return out


WORDS = _load()


def words_in(segs):
    """the words spoken inside the kept segments -> [(t0, t1, word)] in story time (each stays until the next one)"""
    out, off = [], 0.0
    for name, s0, s1 in segs:
        for st, en, w in WORDS[name]:
            if s0 - 0.04 <= st < s1:
                bare = w.strip(".,?!").lower(); tail = w[len(w.rstrip(".,?!")):]
                if bare in FIX: w = FIX[bare] + tail
                out.append([st - s0 + off, min(en, s1) - s0 + off, w.strip(",.")])
        off += s1 - s0
    for i, o in enumerate(out):
        nxt = out[i + 1][0] if i + 1 < len(out) else o[1] + 0.4
        o[1] = min(nxt, o[1] + 0.45)
    if out: out[0][2] = out[0][2][0].upper() + out[0][2][1:]
    return [tuple(o) for o in out]


def word_png(w, cy, size=58):
    f = mont(size, THIN); cx = W / 2
    sh = Image.new("L", (W * S, H * S), 0); ImageDraw.Draw(sh).text((cx * S, cy * S), w, font=f, fill=255, anchor="mm")
    sh = Image.fromarray(np.maximum(np.asarray(sh.filter(ImageFilter.GaussianBlur(3 * S))) * 0.8,
                                    np.asarray(sh.filter(ImageFilter.GaussianBlur(10 * S))) * 0.9).astype(np.uint8))
    im = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)); im.putalpha(sh)
    ImageDraw.Draw(im).text((cx * S, cy * S), w, font=f, fill=WHITE + (255,), anchor="mm")
    return np.asarray(im.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255


def render(n, gen, aud, overlay, subs=(), sub_y=1100, name=None, fade=None):
    """fade=(t0, t1): the overlay fades out between t0 and t1 s (the subtitles stay)"""
    o = np.asarray(overlay).astype(np.float32) / 255; al0 = o[..., 3:]; rgb0 = o[..., :3] * 255 * al0
    cache = {}
    out = os.path.join(OUT, name or f"{n:02d}.mp4")
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", aud, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p",
                          "-c:a", "copy", "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    fi = snaps = 0
    for fr in gen:
        t = fi / FPS; k = 1.0 if not fade else float(np.clip((fade[1] - t) / (fade[1] - fade[0]), 0, 1))
        f = fr.astype(np.float32) * (1 - al0 * k) + rgb0 * k if k > 0 else fr.astype(np.float32)
        for a, b, w in subs:
            if a <= t < b:
                if w not in cache: cache[w] = word_png(w, sub_y)
                im = cache[w]; k = min(1.0, (t - a) / 0.05 + 0.3); m = im[..., 3:] * k
                f = f * (1 - m) + im[..., :3] * 255 * m
        f = f.clip(0, 255).astype(np.uint8); p.stdin.write(f.tobytes())
        if fi % (FPS * 3) == FPS and snaps < 12:
            snaps += 1; Image.fromarray(f).save(os.path.join(OUT, (name or f"{n:02d}.mp4")[:-4] + f"_frame{snaps}.jpg"), quality=86)
        fi += 1
    p.stdin.close(); p.wait()
    print("done", n, round(fi / FPS, 2), flush=True)


def bottom(headline, align="l", size=50, foot=None, pills=()):
    """the bottom block, from BOT up: the caption (thin), the pills, the headline; the subtitles go above it.
    Returns (overlay, subtitle centre y)"""
    im, dr = canvas(); fh, fp = mont(size, BOLD), mont(38, THIN); xa = X if align == "l" else W / 2
    y = BOT
    if foot:
        fr = wrap(foot, fp, W - 2 * X); y -= lines_h(fr, 38, 1.32); fy = y; y -= 22
    if pills: y -= 58; py = y; y -= 22
    hr = wrap(headline, fh, W - 2 * X); y -= lines_h(hr, size, 1.12); hy = y
    shade(im, (-100, hy - 170, W + 100, BOT + 140), 0.66)
    put(dr, hr, fh, size, 1.12, xa, hy, align)
    if pills:
        x = X
        for t in pills: x = pill(dr, x, py, t) + 16
    if foot: put(dr, fr, fp, 38, 1.32, xa, fy, align)
    return done(im), hy - 80


# ------------------------------------------------------------------ stories
def st1():
    voice = tighten("4496", 0.95, 9.80)                                     # «Пациентка похудела … руках, ногах.» (without «и всё»)
    lap = tighten("4498", 1.90, 4.40)                                       # «Вот у нас достаточно большой лоскут.»
    ov, sy = bottom("ПОХУДЕЛА НА 48 КГ.\nА ЧТО ТЕПЕРЬ ДЕЛАТЬ\nС КОЖЕЙ?", size=60, pills=("−48 КГ", "1,5 ГОДА"))

    def gen():
        yield from broll([("4498", 50.6, 5.1), ("4494", 19.4, 9)], dur(voice))
        yield from sync(lap)
    render(1, gen(), speech(1, voice + lap), ov, words_in(voice + lap), sy)


def st2():
    segs = tighten("4498", 4.40, 18.55)                                    # «Мы сегодня делаем … не хватит.»
    ov, sy = bottom("ПОЧЕМУ ЗДЕСЬ ОДНОГО\nРАЗРЕЗА НЕДОСТАТОЧНО?", "c", 52,
                    "Fleur-de-lis. Абдоминопластика\nс горизонтальным и вертикальным рубцом")
    render(2, sync(segs), speech(2, segs), ov, words_in(segs), sy)


def st3():
    segs = tighten("4498", 18.55, 36.45, drop=[(21.0, 23.95)])             # without the cough and «Прошу прощения»
    ov, sy = bottom("И НА ЭТОМ НАША РАБОТА\nНЕ ЗАКОНЧИТСЯ", "l", 52,
                    "Вместе с коррекцией живота планируем\nподтянуть нижнюю часть туловища\nи добавить объём ягодицам\nсобственной жировой тканью")
    render(3, sync(segs), speech(3, segs), ov, words_in(segs), sy)


def st4(clean=False):
    """the whole operating-room clip (the second take, from «Сегодня у нас» to «Результатами обязательно поделимся»),
    without the false start «следующим…» before «следующим этапом»; a 2.7 s cut to IMG_4532 under the same voice"""
    segs = tighten("4531", 15.0, 46.4, drop=[(41.73, 42.76)])
    cut0, cut1 = 20.85, 23.55                                              # «Смотрите, какой обвисший лоскут у неё» -> IMG_4532

    def gen():
        for name, s0, s1 in segs:
            for t0, t1, src in [(s0, min(s1, cut0), None), (max(s0, cut0), min(s1, cut1), "4532"), (max(s0, cut1), s1, None)]:
                if t1 - t0 < 1 / FPS: continue
                if src: yield from frames("4532", 2.0 + (t0 - cut0), t1 - t0)
                else: yield from frames(name, t0, t1 - t0)
    if clean:                                                              # the same cut, subtitles only (no headline)
        render(4, gen(), speech(4, segs), Image.new("RGBA", (W, H), (0, 0, 0, 0)), words_in(segs), 1420, "04_subtitles_only.mp4")
        return
    ov, sy = bottom("А ВОТ МЫ УЖЕ\nВ ОПЕРАЦИОННОЙ", "l", 56)
    render(4, gen(), speech(4, segs), ov, words_in(segs), sy)


def st5():
    segs = tighten("4498", 58.10, 63.7)                                    # «На втором этапе мы уже будем делать … имплантами.»
    ov, sy = bottom("А ГРУДЬ, РУКИ\nИ НОГИ?", "c", 56,
                    "Сейчас первый этап. Объём последующих\nопераций определяем по восстановлению\nи состоянию пациентки")
    render(5, sync(segs), speech(5, segs), ov, words_in(segs), sy)


def silence(n, total):
    out = os.path.join(TMP, f"a{n}.m4a")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", f"{total}",
                    "-c:a", "aac", "-b:a", "128k", out], check=True)
    return out


def st6():
    """the bridge to other weight-loss stories: the operating room through the open door (IMG_8056, sent in chat), silent;
    the text at the bottom over the floor, a light shade only"""
    d = 10.0
    im, dr = canvas(); fh, fp = mont(50, BOLD), mont(TXT, THIN)
    hr = wrap("СКОРО ПОКАЖУ РЕЗУЛЬТАТ\nПОСЛЕ ОПЕРАЦИИ,", fh, W - 2 * X)
    pr = wrap("а пока поделюсь другими работами,\nгде пациентки тоже прошли\nпуть снижения веса", fp, W - 2 * X)
    lr = wrap("Листайте дальше", fp, W - 2 * X)
    top = BOT - lines_h(hr, 50, 1.12) - 24 - lines_h(pr, TXT, 1.32) - 22 - lines_h(lr, TXT, 1.32)
    shade(im, (-100, top - 60, W + 100, BOT + 160), 0.5, 90)
    y = put(dr, hr, fh, 50, 1.12, X, top) + 24
    y = put(dr, pr, fp, TXT, 1.32, X, y) + 22
    put(dr, lr, fp, TXT, 1.32, X, y, col=POWDER)
    render(6, frames("8056", 0.0, d), silence(6, d), done(im))


if __name__ == "__main__":
    for n, f in [(1, st1), (2, st2), (3, st3), (4, st4), (5, st5), (6, st6), (7, lambda: st4(clean=True))]:
        if not ONLY or n in ONLY: f()
