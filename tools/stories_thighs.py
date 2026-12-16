"""4 stories 9:16 «коррекция бёдер и ягодиц» (Drive folder 1qI-bAadBqlwcIBZmB1KsxJDI5m-13Mqc).

All text stays inside Instagram's safe area (y 270–1600: the profile bar on top and the reply bar at the bottom cover the rest).
1 — first dressing, live dialogue: IMG_2668 whole (anonymised by anon_thighs.py: head blurred from the crown to the neck,
    nipple under the brand sticker, pubic area blurred), original sound, one-word subtitles of the real words; the note says what was done
    (lipofilling of the buttocks + inner thigh lift);
    headline in a narrow column top-left (beside the head, off the body), subtitles and a small note over the shins;
2 — ДО: IMG_2627 (straight back), IMG_2634 (three-quarter back) and IMG_2636 (profile), each full-screen 9:16 with the whole body in frame;
    headline and text bottom-left, the second text bottom-right — over the shins, off the hips and thighs;
3 — ready-made ДО/ПОСЛЕ collages (back, three-quarter, profile), 960 wide on black: centred headline, the thin text
    changes with the angle, ДО / ПОСЛЕ pills above the halves, the bodies right under them;
4 — the result in motion: IMG_3742 22.0–38.4 s (she turns on the stand), silent (asked), headline and note at the bottom over the shins;
    ends on the live video, no CTA.
Text never lies over the face or the buttocks/thighs; no ellipses or "typing dots".

usage: python3 stories_thighs.py MEDIA_DIR OUT_DIR [story numbers]
MEDIA_DIR: anon/f2668.mp4, up/IMG_3742.mp4 (1080x1920 30 fps), im/IMG_2634.jpg IMG_2636.jpg c_817.jpg c_9BF.jpg c_D1C.jpg
"""
import os, sys, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SRC, OUT = sys.argv[1:3]
ONLY = {int(a) for a in sys.argv[3:]}
TMP = os.path.join(OUT, ".tmp"); os.makedirs(TMP, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))
P = lambda *a: os.path.join(SRC, *a)
_argv = sys.argv; sys.argv = [_argv[0], P("im", "IMG_2634.jpg"), TMP]
sys.path.insert(0, HERE)
from surgeon_style import mont, POWDER, WHITE, NAVY, S  # noqa: E402
sys.argv = _argv

W, H, FPS, X = 1080, 1920, 30, 78
BOLD, THIN, TXT = 700, 300, 42

# ------------------------------------------------------------------ text
GLUE = {"не", "ни", "и", "а", "но", "в", "во", "с", "со", "к", "ко", "о", "об", "у", "на", "по", "за", "от", "до", "из", "без",
        "для", "под", "над", "при", "про", "что", "как", "или", "то", "же", "бы", "ли", "я", "мы", "её", "моя", "мой", "эту", "этим"}


def tokens(text):
    out = []
    for w in text.split():
        if out and (w in ("—", "–") or out[-1].split()[-1].lower().strip("«(") in GLUE): out[-1] += " " + w
        else: out.append(w)
    return out


def wrap(text, f, width):
    """lines by meaning when the text has them (\n), else greedy; a hand-set line that is too wide is reported"""
    if "\n" in text:
        rows = text.split("\n")
        for r in rows:
            if f.getlength(r) / S > width: print("WIDE:", r, round(f.getlength(r) / S), ">", width)
        return rows
    out, line = [], ""
    for w in tokens(text):
        t = (line + " " + w).strip()
        if f.getlength(t) / S <= width or not line: line = t
        else: out.append(line); line = w
    return out + [line]


def lines_h(rows, size, lh): return len(rows) * size * lh


def canvas():
    im = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)); return im, ImageDraw.Draw(im)


def shade(im, box, alpha, blur=110):
    """soft dark patch behind a text block: box (x0, y0, x1, y1), gaussian-feathered"""
    m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).rounded_rectangle(box, 60, fill=int(255 * alpha))
    m = m.filter(ImageFilter.GaussianBlur(blur))
    v = Image.new("RGBA", (W, H), (0, 0, 0, 0)); v.putalpha(m)
    im.alpha_composite(v.resize((W * S, H * S), Image.LANCZOS))


def put(d, rows, f, size, lh, x, y, align="l", col=WHITE, a=255):
    for r in rows:
        tw = f.getlength(r) / S
        xx = x if align == "l" else (x - tw / 2 if align == "c" else x - tw)
        d.text((xx * S, y * S), r, font=f, fill=col + (a,)); y += size * lh
    return y


def pill(d, x, y, txt, anchor="l"):
    ft = mont(30, BOLD); tw = ft.getlength(txt) / S; pw, ph = tw + 52, 58
    x0 = x if anchor == "l" else x - pw / 2
    d.rounded_rectangle((x0 * S, y * S, (x0 + pw) * S, (y + ph) * S), ph / 2 * S, fill=POWDER + (255,))
    d.text(((x0 + pw / 2) * S, (y + ph / 2) * S), txt, font=ft, fill=NAVY + (255,), anchor="mm")


def done(im): return im.resize((W, H), Image.LANCZOS)


def word_png(w, cy, cx=W / 2):
    f = mont(54, 300)
    sh = Image.new("L", (W * S, H * S), 0); ImageDraw.Draw(sh).text((cx * S, cy * S), w, font=f, fill=255, anchor="mm")
    sh = Image.fromarray(np.maximum(np.asarray(sh.filter(ImageFilter.GaussianBlur(3 * S))) * 0.8,
                                    np.asarray(sh.filter(ImageFilter.GaussianBlur(10 * S))) * 0.9).astype(np.uint8))
    im = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)); im.putalpha(sh)
    ImageDraw.Draw(im).text((cx * S, cy * S), w, font=f, fill=WHITE + (255,), anchor="mm")
    return np.asarray(im.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255


# ------------------------------------------------------------------ media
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


def sound(n, v, a, d, mute=(), tone=None, fo=0.3):
    """the clip's own sound [a, a+d] with one fixed gain (speech peaks at -1.5 dB; no dynamic levelling, so the room
    stays quiet); `mute` spans (source s) are replaced by the room tone of the same clip from `tone` s on, 40 ms crossfades"""
    rd = lambda s0, dd: np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{s0}", "-t", f"{dd}", "-i", v, "-ac", "2",
                                                      "-ar", "48000", "-f", "f32le", "-"], capture_output=True).stdout,
                                       np.float32).reshape(-1, 2).copy()
    x = rd(a, d); sr = 48000
    for m0, m1 in mute:
        i0, i1 = int((m0 - a) * sr), int((m1 - a) * sr); r = rd(tone, m1 - m0)[:i1 - i0]
        if len(r) < i1 - i0: r = np.pad(r, ((0, i1 - i0 - len(r)), (0, 0)))
        k = np.zeros((i1 - i0, 1), np.float32); f = int(0.04 * sr)          # 1 = keep the clip, 0 = room tone
        k[:f, 0] = np.linspace(1, 0, f); k[-f:, 0] = np.linspace(0, 1, f)
        x[i0:i1] = x[i0:i1] * k + r * (1 - k)
    x *= 10 ** (-1.5 / 20) / max(1e-4, np.abs(x).max())
    f = int(0.03 * sr); x[:f] *= np.linspace(0, 1, f)[:, None]; g = int(fo * sr); x[-g:] *= np.linspace(1, 0, g)[:, None]
    wav = os.path.join(TMP, f"a{n}.f32"); x.astype(np.float32).tofile(wav)
    out = os.path.join(TMP, f"a{n}.m4a")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", "48000", "-ac", "2", "-i", wav, "-c:a", "aac", "-b:a", "192k", out],
                   check=True)
    return out


def silence(n, total):
    out = os.path.join(TMP, f"a{n}.m4a")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", f"{total}",
                    "-c:a", "aac", "-b:a", "128k", out], check=True)
    return out


def render(n, gen, aud, overlays, subs=(), sub_xy=(W / 2, 960), fade=0.3):
    """overlays: [(t0, t1, RGBA image)], fading in/out over `fade` s (on from frame 0 when t0 <= 0); subs: [(t0, t1, word)]"""
    ovs = [(t0, t1, np.asarray(o).astype(np.float32) / 255) for t0, t1, o in overlays]
    cache = {}
    out = os.path.join(OUT, f"{n:02d}.mp4")
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", aud, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p",
                          "-c:a", "copy", "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    fi, snaps = 0, 0
    for fr in gen:
        fr = fr.astype(np.float32) / 255; t = fi / FPS
        for t0, t1, o in ovs:
            k = min(1.0, (t - t0) / fade + (1 if t0 <= 0 else 0), (t1 - t) / fade)
            if k > 0: al = o[..., 3:] * k; fr = fr * (1 - al) + o[..., :3] * al
        for a, b, w in subs:
            if a <= t < b:
                if w not in cache: cache[w] = word_png(w, sub_xy[1], sub_xy[0])
                im = cache[w]; k = min(1.0, (t - a) / 0.05 + 0.3)
                al = im[..., 3:] * k; fr = fr * (1 - al) + im[..., :3] * al
        o = (fr * 255).astype(np.uint8); p.stdin.write(o.tobytes())
        if fi % (FPS * 3) == FPS and snaps < 8:
            snaps += 1; Image.fromarray(o).save(os.path.join(OUT, f"{n:02d}_frame{snaps}.jpg"), quality=88)
        fi += 1
    p.stdin.close(); p.wait()
    print("done", n, round(fi / FPS, 2), flush=True)


def subs_from(words, a=0.0, at=0.0):
    """[(start, end, word)] in source time -> story time; each word stays until the next one (max +0.45 s)"""
    out = []
    for i, (s, e, w) in enumerate(words):
        nxt = words[i + 1][0] if i + 1 < len(words) else e + 0.35
        out.append((s - a + at, min(nxt, e + 0.45) - a + at, w))
    return out


def ease(x): return 0.5 - 0.5 * np.cos(np.pi * min(1.0, max(0.0, x)))


def zoomed(im, z):
    """push-in by factor z around the centre"""
    if z <= 1.0001: return im
    h, w = im.shape[:2]; cw, ch = w / z, h / z; x0, y0 = (w - cw) / 2, (h - ch) / 2
    return np.asarray(Image.fromarray(im).resize((w, h), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch)))


def stills(plates, xf=0.6, z=0.035):
    """plates: [(RGB image, seconds)] — each with a slow push-in, cross-fading into the next over `xf` s"""
    nx = int(round(xf * FPS))
    for k, (im, sec) in enumerate(plates):
        n = int(round(sec * FPS))
        for j in range(n):
            a = zoomed(im, 1 + z * j / n)
            if k + 1 < len(plates) and j >= n - nx:
                t = ease((j - (n - nx) + 1) / (nx + 1)); b = zoomed(plates[k + 1][0], 1)
                yield (a.astype(np.float32) * (1 - t) + b.astype(np.float32) * t).astype(np.uint8)
            else: yield a


def img(name): return Image.open(P("im", name + ".jpg")).convert("RGB")


def place(name, y, w=W, fade_top=160, fade_bot=220, fade_side=90):
    """a 3:4 photo `w` px wide, centred, on a canvas of its own wall colour, at height `y`; soft edges into the canvas"""
    h = w * 4 // 3; x = (W - w) // 2
    ph = np.asarray(img(name).resize((w, h), Image.LANCZOS)).astype(np.float32)
    wall = np.median(ph[:40].reshape(-1, 3), 0)
    cv = np.tile(wall, (H, W, 1)).astype(np.float32)
    ys = np.arange(h, dtype=np.float32)[:, None, None]; xs = np.arange(w, dtype=np.float32)[None, :, None]
    a = np.ones((h, w, 1), np.float32)
    if y > 0: a = np.minimum(a, np.clip(ys / fade_top, 0, 1))
    if y + h < H: a = np.minimum(a, np.clip((h - ys) / fade_bot, 0, 1))
    if w < W: a = np.minimum(a, np.clip(np.minimum(xs, w - xs) / fade_side, 0, 1))
    y0, y1 = max(0, y), min(H, y + h)
    sl = cv[y0:y1, x:x + w]
    cv[y0:y1, x:x + w] = sl * (1 - a[y0 - y:y1 - y]) + ph[y0 - y:y1 - y] * a[y0 - y:y1 - y]
    return cv.astype(np.uint8)


# Instagram covers the top ~250 px (profile bar) and the bottom ~300 px (reply bar): every text stays between these lines
TOP, BOT = 270, 1600


# ------------------------------------------------------------------ stories
def st1():
    v = P("anon", "f2668.mp4"); d = round(8.898 * FPS) / FPS
    im, dr = canvas()
    fh, fn = mont(48, BOLD), mont(36, THIN)
    hr = wrap("НУ ЧТО, ТЕПЕРЬ\nМОЖНО И НЕМНОГО\nПОЗАВИДОВАТЬ\nЭТИМ ФОРМАМ?", fh, 560)
    hb = TOP + lines_h(hr, 48, 1.12)
    shade(im, (0, TOP - 120, 640, hb + 80), 0.42)
    put(dr, hr, fh, 48, 1.12, X, TOP)
    nr = wrap("Первая перевязка после операции:\nлипофилинг ягодиц и подтяжка\nвнутренней поверхности бёдер.", fn, 760); ny = BOT - lines_h(nr, 36, 1.3)
    shade(im, (0, ny - 200, W, BOT + 120), 0.5)
    put(dr, nr, fn, 36, 1.3, X, ny, a=240)
    # her and the surgeon's real words (faster-whisper; the last line as the clinic heard it)
    ws = [(0.72, 1.26, "Попа"), (1.26, 1.46, "стала"), (1.46, 2.56, "покрасивше,"), (2.56, 2.9, "да?"),
          (2.98, 3.32, "Это"), (3.32, 3.6, "вообще"), (3.6, 3.9, "не то"), (3.9, 4.4, "слово."),
          (4.6, 4.88, "Вон"), (4.88, 5.16, "какая"), (5.16, 5.72, "попочка"), (5.72, 6.38, "хорошенькая."),
          (6.4, 6.6, "Судя"), (6.6, 6.92, "по всему,"), (6.92, 7.45, "на пляж!"), (7.62, 8.0, "Да.")]
    render(1, frames_video(v, 0, d), sound(1, v, 0, d), [(0, 99, done(im))], subs_from(ws), (W / 2, ny - 70))


def full(name, cx):
    """full-screen 9:16 crop of a 3:4 portrait photo (full height), centred on the body at source x `cx`"""
    im = img(name); w, h = im.size; cw = h * 9 // 16; x0 = int(min(max(0, cx - cw / 2), w - cw))
    return np.asarray(im.crop((x0, 0, x0 + cw, h)).resize((W, H), Image.LANCZOS))


def st2():
    fh, fp = mont(60, BOLD), mont(TXT, THIN)
    hr = wrap("А ВОТ С ЧЕГО\nМЫ НАЧИНАЛИ", fh, W - 2 * X)
    pa = wrap("Обратите внимание на область «галифе»,\nбоковую линию бёдер и форму ягодиц.", fp, W - 2 * X)
    hgt = 82 + lines_h(hr, 60, 1.1) + 22 + lines_h(pa, TXT, 1.32)
    top = BOT - hgt                                            # over the shins and the socks, off the hips and thighs
    a_im, d = canvas()
    shade(a_im, (-100, top - 90, W + 100, BOT + 60), 0.6)
    pill(d, X, top, "ДО")
    y = put(d, hr, fh, 60, 1.1, X, top + 82) + 22
    put(d, pa, fp, TXT, 1.32, X, y)
    b_im, d = canvas()
    pill(d, X, TOP, "ДО")
    pr = wrap("Именно с этими зонами мы работали,\nчтобы получить более плавные контуры.", fp, W - 2 * X)
    top = BOT - 30 - lines_h(pr, TXT, 1.32)
    shade(b_im, (-100, top - 80, W + 100, BOT + 60), 0.6)
    d.rounded_rectangle(((W - X - 120) * S, top * S, (W - X) * S, (top + 5) * S), 3 * S, fill=POWDER + (255,))
    put(d, pr, fp, TXT, 1.32, W - X, top + 30, "r")
    # full-screen 9:16, the whole body in frame: straight back, three-quarter, profile
    A0, A, B = full("IMG_2627", 1600), full("IMG_2634", 1315), full("IMG_2636", 1512)
    secs = [4.6, 4.0, 4.6]; t1 = secs[0] + secs[1]
    render(2, stills([(A0, secs[0]), (A, secs[1]), (B, secs[2])]), silence(2, sum(secs)),
           [(0, t1 - 0.2, done(a_im)), (t1 - 0.3, 99, done(b_im))])


CW = 960                                               # collage width; back / three-quarter have their own black on top
OWN_TOP = {"c_817": 280, "c_9BF": 275, "c_D1C": 0}     # px of that black at 960 wide


def st3():
    names = ["c_817", "c_9BF", "c_D1C"]; secs = [4.2, 4.2, 5.2]; total = sum(secs)
    base, d = canvas(); fh, fp = mont(56, BOLD), mont(TXT, THIN)
    y = put(d, wrap("А ТЕПЕРЬ ПОСМОТРИТЕ\nНА ЭТУ РАЗНИЦУ", fh, W - 2 * X), fh, 56, 1.12, W / 2, TOP, "c")
    t_a, da = canvas(); t_b, db = canvas()
    ya = put(da, wrap("Посмотрите, как изменились\nочертания бёдер и ягодиц.", fp, W - 2 * X), fp, TXT, 1.32, W / 2, y + 18, "c")
    yb = put(db, wrap("Особенно заметен переход\nот талии к бёдрам\nи округлость ягодиц в профиль.", fp, W - 2 * X), fp, TXT, 1.32, W / 2, y + 18, "c")
    py = max(ya, yb) + 22; x0 = (W - CW) // 2
    pill(d, x0 + CW / 4, py, "ДО", "c"); pill(d, x0 + CW * 3 / 4, py, "ПОСЛЕ", "c")
    body_top = int(py + 58 + 18)                        # the bodies start right under the pills
    plates = []
    for nm in names:
        cv = np.zeros((H, W, 3), np.uint8); yy = body_top - OWN_TOP[nm]; ch = CW * 4 // 3
        c = np.asarray(img(nm).resize((CW, ch), Image.LANCZOS)); c0 = max(0, -yy); c1 = min(ch, H - yy)
        cv[max(0, yy):yy + c1, x0:x0 + CW] = c[c0:c1]; plates.append(cv)
    tc = secs[0] + secs[1]
    render(3, stills(list(zip(plates, secs)), xf=0.5, z=0.025), silence(3, total),
           [(0, 99, done(base)), (0, tc - 0.15, done(t_a)), (tc - 0.25, 99, done(t_b))])


def st4():
    v = P("up", "IMG_3742.mp4"); a, b = 22.0, 38.4; d = round((b - a) * FPS) / FPS
    im, dr = canvas(); fh, fn = mont(54, BOLD), mont(36, THIN)
    hr = wrap("КОГДА РЕЗУЛЬТАТ\nХОЧЕТСЯ РАССМОТРЕТЬ\nСО ВСЕХ СТОРОН", fh, W - 2 * X)
    nr = wrap("Показываю результат коррекции\nбёдер и ягодиц в движении.", fn, W - 2 * X)
    # headline and note at the bottom, over the shins (off the buttocks and thighs)
    top = BOT - lines_h(hr, 54, 1.12) - 20 - lines_h(nr, 36, 1.3)
    shade(im, (-100, top - 80, W + 100, BOT + 120), 0.6)
    y = put(dr, hr, fh, 54, 1.12, X, top) + 20
    put(dr, nr, fn, 36, 1.3, X, y, a=240)
    ws = [(30.9, 30.98, "Всё"), (30.98, 31.76, "прекрасно,"), (31.76, 32.04, "у вас"), (32.04, 32.5, "вообще"), (32.5, 34.56, "фигура"),
          (34.58, 34.94, "просто"), (34.94, 35.6, "пушка!"), (35.62, 35.78, "У вас"), (35.78, 36.02, "ещё"), (36.02, 36.52, "талия"),
          (36.52, 36.76, "такая"), (36.76, 37.5, "узкая.")]
    del ws                                                   # no sound in this story (asked), so no subtitles of the speech
    render(4, frames_video(v, a, d), silence(4, d), [(0, 99, done(im))])


for n, f in [(1, st1), (2, st2), (3, st3), (4, st4)]:
    if not ONLY or n in ONLY: f()
