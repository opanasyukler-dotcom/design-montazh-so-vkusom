"""8 stories 9:16 «Пациентка, абдоминопластика — больше года спустя» (Drive folder 11aXAzmszOmdnSb89xkx98M9gv-2VtWCP, second batch).

Every clip with the patient is anonymised first (anon_olga.py: head blurred from the crown to the neck; her nipples carry the clinic's
stickers already). Speech has its pauses, hesitations and filler sounds cut out (cuts only inside silence, see tighten()), at one
fixed gain (no loudness levelling, so the room stays quiet); subtitles are her / the surgeon's real words, one at a time.
All text stays inside Instagram's safe area (y 270–1600) and off the face and the abdomen.
1 — the interview's opening (the surgeon off-screen, then the patient introduces herself; her name is cut out): headline + text + a drawn sparkle at the bottom;
2 — ДО: the surgeon's examination (o0191) with her own words: ДО pill + the first text at the top, the diagnosis at the bottom;
3 — ПОСЛЕ on the turntable (o4375) with the same turn of the ДО (o3082) in a circle bottom-right; what was done, at the top;
4 — «Что изменилось в жизни за этот год?»: the question and her key line over the sweater, subtitles over the knees;
5 — «Оправдал ли результат ожидания спустя год?»: question + her line at the bottom, right-aligned;
6 — other cities: the surgeon's text over the sweater, her words smaller at the bottom when she says them;
7 — the most interesting question: the headline, then the dialogue line by line as it is spoken (no word subtitles);
8 — ПОСЛЕ on the turntable, silent: the call at the top, the powder «Записаться» button at the bottom.

usage: python3 stories_olga.py MEDIA_DIR OUT_DIR [story numbers]
MEDIA_DIR: anon/o4383.mp4 o0191.mp4 o4375.mp4 o3082.mp4 (1080x1920 30 fps), words.json (faster-whisper words of a_IMG_*.wav)
"""
import os, sys, json, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SRC, OUT = sys.argv[1:3]
ONLY = {int(a) for a in sys.argv[3:]}
TMP = os.path.join(OUT, ".tmp"); os.makedirs(TMP, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))
P = lambda *a: os.path.join(SRC, *a)
sys.path.insert(0, HERE)
_argv = sys.argv; sys.argv = [_argv[0], os.path.join(HERE, "..", "assets", "brand_sticker.png"), TMP]
from surgeon_style import mont, POWDER, WHITE, NAVY, S  # noqa: E402
sys.argv = _argv

W, H, FPS, X = 1080, 1920, 30, 78
BOLD, THIN, TXT, SMALL = 700, 300, 42, 36
TOP, BOT = 270, 1600                 # Instagram's profile bar / reply bar cover the rest

VI, VE, VA, VD = P("anon", "o4383.mp4"), P("anon", "o0191.mp4"), P("anon", "o4375.mp4"), P("anon", "o3082.mp4")

# ------------------------------------------------------------------ words
FIX = {"ушеванием": "ушиванием", "преображенный": "преображённый", "еще": "ещё", "все": "всё", "легкость": "лёгкость",
       "самоотражению": "своему отражению", "превзошел": "превзошёл", "обдоминную": "абдоминопластику", "кушаем": "ушьём",
       "ослабо": "особо", "тренажерном": "тренажёрном", "подкупила": "подкупило"}


def _merge(ws):
    """ASR splits «наконец -то», «онлайн -консультация», «ослабо -жировых»: glue such tails to the word before"""
    out = []
    for s, e, w in ws:
        if out and w.startswith("-"):
            if out[-1][2] == "ослабо": out.append((s, e, w[1:]))           # «особо жировых» was heard as one word
            else: out[-1] = (out[-1][0], e, out[-1][2] + w)
        elif out and out[-1][2] == "обдоминную" and w.startswith("пластику"): out[-1] = (out[-1][0], e, "обдоминную" + w[8:])
        else: out.append((s, e, w))
    return out


WORDS = {k.split("_")[-1].split(".")[0]: _merge(v) for k, v in json.load(open(P("words.json"))).items()}
WORDS["4383"] = [(s, e, "счастлива." if (w == "счастливы." and s > 103.5) else w) for s, e, w in WORDS["4383"]]


def words(key, a, b, first_cap=True, drop=()):
    """ASR words spoken in [a, b) source s -> [(s, e, word)] in source time, spelling fixed; each stays until the next one"""
    raw = [(s, e, w) for s, e, w in WORDS[key] if a - 0.05 <= s < b and not any(d0 <= s < d1 for d0, d1 in drop)]
    out = []
    for i, (s, e, w) in enumerate(raw):
        bare = w.strip(".,?!«»").lower(); tail = w[len(w.rstrip(".,?!")):]
        if bare in FIX: w = FIX[bare] + tail
        if bare == "обдоминную": w = "абдоминопластику,"
        w = w.strip(",«»")
        if i == 0 and first_cap: w = w[0].upper() + w[1:]
        nxt = raw[i + 1][0] if i + 1 < len(raw) else e + 0.35
        out.append((s, min(nxt, e + 0.45), w))
    return out


# ------------------------------------------------------------------ text
GLUE = {"не", "ни", "и", "а", "но", "в", "во", "с", "со", "к", "ко", "о", "об", "у", "на", "по", "за", "от", "до", "из", "без",
        "для", "под", "над", "при", "про", "что", "как", "или", "то", "же", "бы", "ли", "я", "мы", "её", "моя", "мой", "эту", "этим"}


def wrap(text, f, width):
    """lines by meaning (\n) — a line that is too wide or ends on a short word is reported"""
    rows = text.split("\n")
    for r in rows:
        if f.getlength(r) / S > width: print("WIDE:", r, round(f.getlength(r) / S), ">", width)
        if len(rows) > 1 and r.split()[-1].lower().strip(",.«(") in GLUE and r is not rows[-1]: print("DANGLING:", r)
    return rows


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


def pill(d, x, y, txt, anchor="l", size=30):
    ft = mont(size, BOLD); tw = ft.getlength(txt) / S; pw, ph = tw + 52, size + 28
    x0 = x if anchor == "l" else (x - pw / 2 if anchor == "c" else x - pw)
    d.rounded_rectangle((x0 * S, y * S, (x0 + pw) * S, (y + ph) * S), ph / 2 * S, fill=POWDER + (255,))
    d.text(((x0 + pw / 2) * S, (y + ph / 2) * S), txt, font=ft, fill=NAVY + (255,), anchor="mm")
    return y + ph


def bar(d, x, y, align="l", L=120):
    x0 = x if align == "l" else (x - L / 2 if align == "c" else x - L)
    d.rounded_rectangle((x0 * S, y * S, (x0 + L) * S, (y + 5) * S), 3 * S, fill=POWDER + (255,))


def sparkle(d, cx, cy, r, col=POWDER):
    """a drawn four-point sparkle (instead of the ✨ emoji): concave star + a small one beside it"""
    for (x, y, rr) in [(cx, cy, r), (cx + r * 1.05, cy - r * 0.95, r * 0.42)]:
        pts = []
        for k in range(64):
            a = 2 * np.pi * k / 64; c, s = np.cos(a), np.sin(a)
            rad = rr * (abs(c) ** (2 / 0.55) + abs(s) ** (2 / 0.55)) ** (-0.55 / 2) * 0.32 + rr * 0.68 * max(abs(c), abs(s)) ** 18
            pts.append(((x + rad * c) * S, (y + rad * s) * S))
        d.polygon(pts, fill=col + (255,))


def done(im): return im.resize((W, H), Image.LANCZOS)


def word_png(w, cy, cx=W / 2, size=54):
    f = mont(size, 300)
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


def pcm(v, a, d, sr=48000):
    return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{a}", "-t", f"{d}", "-i", v, "-ac", "2", "-ar", str(sr),
                                         "-f", "f32le", "-"], capture_output=True).stdout, np.float32).reshape(-1, 2).copy()


def pauses(v, a, b, thr_db=-44, mind=0.22):
    """silent stretches (RMS of 20 ms < thr_db for >= mind s) inside [a, b]"""
    x = pcm(v, a, b - a, 16000).mean(1); hop = 320; n = len(x) // hop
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


def tighten(v, a, b, keep=0.14, drop=()):
    """[a, b] without its pauses (each shrinks to `keep` s, cut in its middle) and without the `drop` spans (hesitations,
    filler sounds, false starts — each set between two pauses) -> [(s0, s1)] source segments on the 30 fps grid"""
    cuts = [(p0 + keep / 2, p1 - keep / 2) for p0, p1 in pauses(v, a, b) if p1 - p0 > keep + 0.04] + [tuple(x) for x in drop if x[1] > a and x[0] < b]
    segs, t = [], a
    for c0, c1 in sorted(cuts):
        c0, c1 = max(a, c0), min(b, c1)
        if c0 > t: segs.append((t, c0))
        t = max(t, c1)
    if b > t: segs.append((t, b))
    q = lambda x: round(x * FPS) / FPS
    return [(q(s0), q(s1)) for s0, s1 in segs if q(s1) - q(s0) >= 2 / FPS]


def seq(v, segs):
    for s0, s1 in segs: yield from frames_video(v, s0, s1 - s0)


def dur(segs): return sum(s1 - s0 for s0, s1 in segs)


def retime(ws, segs, at=0.0):
    """words in source time -> story time over the kept segments (a word that starts in a cut is dropped)"""
    out, off = [], at
    for s0, s1 in segs:
        for a, b, w in ws:
            if s0 - 0.04 <= a < s1: out.append((a - s0 + off, min(b, s1) - s0 + off, w))
        off += s1 - s0
    return out


def to_story(t, segs):
    """source time -> story time over the kept segments"""
    off = 0.0
    for s0, s1 in segs:
        if t < s1: return off + max(0.0, t - s0)
        off += s1 - s0
    return off


def speech(n, v, segs, fo=0.35, gain_db=-1.5):
    """the kept segments back to back (8 ms fades at every join), one fixed gain, a gentle fade-out only at the very end"""
    sr = 48000; parts = []
    for s0, s1 in segs:
        x = pcm(v, s0, s1 - s0)[:int(round((s1 - s0) * sr))]
        if len(x) < int(round((s1 - s0) * sr)): x = np.pad(x, ((0, int(round((s1 - s0) * sr)) - len(x)), (0, 0)))
        f = int(0.008 * sr); x[:f] *= np.linspace(0, 1, f)[:, None]; x[-f:] *= np.linspace(1, 0, f)[:, None]
        parts.append(x)
    x = np.concatenate(parts)
    x *= 10 ** (gain_db / 20) / max(1e-4, np.abs(x).max())
    g = int(fo * sr); x[-g:] *= np.linspace(1, 0, g)[:, None]
    raw = os.path.join(TMP, f"a{n}.f32"); x.astype(np.float32).tofile(raw)
    out = os.path.join(TMP, f"a{n}.m4a")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", "48000", "-ac", "2", "-i", raw, "-c:a", "aac", "-b:a", "192k", out],
                   check=True)
    return out


def silence(n, total):
    out = os.path.join(TMP, f"a{n}.m4a")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", f"{total}",
                    "-c:a", "aac", "-b:a", "128k", out], check=True)
    return out


def render(n, gen, aud, overlays, subs=(), sub_xy=(W / 2, 960), fade=0.3, frame_fn=None):
    """overlays: [(t0, t1, RGBA image)] fading in/out over `fade` s (on from frame 0 when t0 <= 0); subs: [(t0, t1, word)];
    frame_fn(frame, t) may draw on the frame first (the ДО circle)"""
    ovs = [(t0, t1, np.asarray(o).astype(np.float32) / 255) for t0, t1, o in overlays]
    cache = {}
    out = os.path.join(OUT, f"{n:02d}.mp4")
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", aud, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p",
                          "-c:a", "copy", "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    fi, snaps = 0, 0
    for fr in gen:
        t = fi / FPS
        if frame_fn: fr = frame_fn(fr, t)
        fr = fr.astype(np.float32) / 255
        for t0, t1, o in ovs:
            k = min(1.0, (t - t0) / fade + (1 if t0 <= 0 else 0), (t1 - t) / fade)
            if k > 0: al = o[..., 3:] * k; fr = fr * (1 - al) + o[..., :3] * al
        for a, b, w, *yy in subs:
            if a <= t < b:
                cy = yy[0] if yy else sub_xy[1]
                if (w, cy) not in cache: cache[(w, cy)] = word_png(w, cy, sub_xy[0])
                im = cache[(w, cy)]; k = min(1.0, (t - a) / 0.05 + 0.3)
                al = im[..., 3:] * k; fr = fr * (1 - al) + im[..., :3] * al
        o = (fr * 255).astype(np.uint8); p.stdin.write(o.tobytes())
        if fi % (FPS * 3) == FPS and snaps < 9:
            snaps += 1; Image.fromarray(o).save(os.path.join(OUT, f"{n:02d}_frame{snaps}.jpg"), quality=88)
        fi += 1
    p.stdin.close(); p.wait()
    print("done", n, round(fi / FPS, 2), flush=True)


# ------------------------------------------------------------------ stories
# hesitations / filler sounds inside her speech, found by ear-equivalent: ASR with a filler prompt + the energy envelope
DROP_I = json.load(open(P("drop_4383.json"))) if os.path.exists(P("drop_4383.json")) else []
DROP_E = json.load(open(P("drop_0191.json"))) if os.path.exists(P("drop_0191.json")) else []
SUB_LOW = 1040          # interview subtitles over her hands / lap (the face ends at ~600)


def interview(n, a, b, drop=()):
    segs = tighten(VI, a, b, drop=list(DROP_I) + list(drop))
    ws = retime(words("4383", a, b, drop=drop), segs)
    return segs, ws


def st1():
    segs, ws = interview(1, 0.95, 19.6, drop=[(11.7667, 12.9)])   # without «меня зовут Ольга»
    im, dr = canvas(); fh, fp = mont(50, BOLD), mont(TXT, THIN)
    hr = wrap("ЧТО ГОВОРЯТ ПАЦИЕНТКИ\nОБ ОПЕРАЦИИ, КОГДА ПРОШЛО\nУЖЕ БОЛЬШЕ ГОДА?", fh, W - 2 * X)
    pr = wrap("Когда давно позади реабилитация,\nа изменения во внешности\nстали привычными?", fp, W - 2 * X)
    lr = wrap("Сегодня у нас есть возможность узнать", fp, W - 2 * X)
    hgt = lines_h(hr, 50, 1.12) + 26 + lines_h(pr, TXT, 1.32) + 24 + lines_h(lr, TXT, 1.32)
    top = BOT - hgt
    shade(im, (-100, top - 110, W + 100, BOT + 120), 0.62)
    y = put(dr, hr, fh, 50, 1.12, W / 2, top, "c") + 26
    y = put(dr, pr, fp, TXT, 1.32, W / 2, y, "c") + 24
    tw = fp.getlength(lr[0]) / S
    put(dr, lr, fp, TXT, 1.32, W / 2 - 34, y, "c", col=POWDER)
    sparkle(dr, W / 2 - 34 + tw / 2 + 40, y + 22, 22)
    render(1, seq(VI, segs), speech(1, VI, segs), [(0, 99, done(im))], ws, (W / 2, SUB_LOW - 90))


def st2():
    segs = tighten(VE, 0.0, 20.3, drop=DROP_E)
    ws = retime(words("0191", 0, 20.3), segs)
    fh, fp = mont(52, BOLD), mont(TXT, THIN)
    a_im, da = canvas()                                     # the first half: at the top, over the blurred chin and the chest
    hr = wrap("1 ГОД И 1,5 МЕСЯЦА\nНАЗАД", fh, W - 2 * X)
    pr = wrap("ко мне приехала моя пациентка\nиз другого города", fp, W - 2 * X)
    bot = TOP + 58 + 24 + lines_h(hr, 52, 1.12) + 14 + lines_h(pr, TXT, 1.32)
    shade(a_im, (-100, TOP - 160, W + 100, bot + 60), 0.6)
    y = pill(da, X, TOP, "ДО") + 24
    y = put(da, hr, fh, 52, 1.12, X, y) + 14
    put(da, pr, fp, TXT, 1.32, X, y)
    b_im, db = canvas()                                     # the second half: the diagnosis top-left (the surgeon's face is
    pr = wrap("Выраженный диастаз,\nпупочная грыжа\nи практически полное\nотсутствие лишних\nжировых отложений.", fp, 600)
    y_end = TOP + 58 + 24 + lines_h(pr, TXT, 1.32)          # on the right by then), the conclusion at the bottom, over the stockings
    shade(b_im, (-100, TOP - 160, 660, y_end + 60), 0.6)
    y = pill(db, X, TOP, "ДО") + 24
    put(db, pr, fp, TXT, 1.32, X, y)
    fb = mont(46, BOLD)
    hr = wrap("ТОТ САМЫЙ СЛУЧАЙ,\nКОГДА ПОХУДЕНИЕ НЕ РЕШИТ\nПРОБЛЕМУ С ВЫСТУПАЮЩИМ\nЖИВОТОМ", fb, W - 2 * X)
    top = BOT - lines_h(hr, 46, 1.12)
    shade(b_im, (-100, top - 90, W + 100, BOT + 120), 0.6)
    put(db, hr, fb, 46, 1.12, X, top)
    tc = to_story(7.2, segs)                                # after «…жировых отложений нет»
    subs = [(a, b, w, top - 80) for a, b, w in ws]    # over the thighs, under the abdomen
    render(2, seq(VE, segs), speech(2, VE, segs), [(0, tc, done(a_im)), (tc - 0.1, 99, done(b_im))], subs)


CIRC = 400                                                # the ДО circle, bottom-right
CX, CY = W - X - CIRC // 2 + 20, BOT - CIRC // 2 - 10


def circle_frames(a, b, n, map_fn):
    """ДО crops (chest to the hips) for story frames 0..n-1 at source times map_fn(t)"""
    raw = list(frames_video(VD, a, b - a)); out = []
    sz = 640; x0, y0 = 500 - sz // 2, 760 - sz // 2
    for i in range(n):
        k = min(len(raw) - 1, max(0, int(round((map_fn(i / FPS) - a) * FPS))))
        c = Image.fromarray(raw[k][y0:y0 + sz, x0:x0 + sz]).resize((CIRC, CIRC), Image.LANCZOS)
        out.append(np.asarray(c).astype(np.float32))
    return out


def circle_mask():
    m = Image.new("L", (CIRC * S, CIRC * S), 0); ImageDraw.Draw(m).ellipse((0, 0, CIRC * S - 1, CIRC * S - 1), fill=255)
    return np.asarray(m.resize((CIRC, CIRC), Image.LANCZOS)).astype(np.float32)[..., None] / 255


def st3():
    a, b = 3.0, 20.0; d = b - a; n = int(round(d * FPS))
    k = (29.5 - 15.0) / (19.5 - 3.0)                       # the ДО turntable turns a little slower: back 15 s ↔ 3 s, front 29.5 ↔ 19.5
    circ = circle_frames(14.6, 30.4, n, lambda t: 15.0 + t * k)
    m = circle_mask(); ring = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)); dr = ImageDraw.Draw(ring)
    r = CIRC / 2 + 6
    dr.ellipse(((CX - r) * S, (CY - r) * S, (CX + r) * S, (CY + r) * S), outline=POWDER + (255,), width=6 * S)
    pill(dr, CX, CY - r - 30, "ДО", "c")
    ring = np.asarray(ring.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255
    sh = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)); shade(sh, (CX - r - 30, CY - r - 60, CX + r + 30, CY + r + 30), 0.35, 40)
    sh = np.asarray(sh.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255

    def put_circle(fr, t):
        i = min(n - 1, int(round(t * FPS))); fr = fr.astype(np.float32)
        fr = fr * (1 - sh[..., 3:])
        y0, x0 = CY - CIRC // 2, CX - CIRC // 2
        fr[y0:y0 + CIRC, x0:x0 + CIRC] = fr[y0:y0 + CIRC, x0:x0 + CIRC] * (1 - m) + circ[i] * m
        al = ring[..., 3:]; fr = fr * (1 - al) + ring[..., :3] * 255 * al
        return fr.clip(0, 255).astype(np.uint8)

    fp, fh = mont(TXT, THIN), mont(52, BOLD)
    a_im, da = canvas()                                    # at the top, over the chest — the abdomen stays clear
    pr = wrap("Выполнили абдоминопластику\nс ушиванием диастаза,\nустранением пупочной грыжи\nи липосакцией.", fp, W - 2 * X)
    y_end = TOP + 58 + 24 + lines_h(pr, TXT, 1.32)
    shade(a_im, (-100, TOP - 160, W + 100, y_end + 60), 0.6)
    y = pill(da, X, TOP, "ПОСЛЕ") + 24
    put(da, pr, fp, TXT, 1.32, X, y)
    b_im, db = canvas()
    hr = wrap("А СЕГОДНЯ ПАЦИЕНТКА\nПРИЕХАЛА КО МНЕ\nНА ОСМОТР", fh, W - 2 * X)
    y_end = TOP + 58 + 24 + lines_h(hr, 52, 1.12)
    shade(b_im, (-100, TOP - 160, W + 100, y_end + 60), 0.6)
    y = pill(db, W - X, TOP, "ПОСЛЕ", "r") + 24
    put(db, hr, fh, 52, 1.12, W - X, y, "r")
    tc = 8.0
    render(3, frames_video(VA, a, d), silence(3, d), [(0, tc, done(a_im)), (tc - 0.1, 99, done(b_im))], frame_fn=put_circle)


def st4():
    a, b = 20.2, 42.4
    segs, ws = interview(4, a, b)
    im, dr = canvas(); fq, fp = mont(46, BOLD), mont(TXT, THIN)
    qr = wrap("ЧТО ИЗМЕНИЛОСЬ\nВ ЖИЗНИ ЗА ЭТОТ ГОД?", fq, W - 2 * X)
    pr = wrap("«В первую очередь появилась\nуверенность в себе, стала видеть\nсвой преображённый, красивый образ»", fp, W - 2 * X)
    top = 660                                               # over the sweater, under the face
    hgt = lines_h(qr, 46, 1.12) + 46 + lines_h(pr, TXT, 1.32)
    shade(im, (-100, top - 80, W + 100, top + hgt + 70), 0.55)
    y = put(dr, qr, fq, 46, 1.12, X, top) + 20
    bar(dr, X, y); y += 26
    put(dr, pr, fp, TXT, 1.32, X, y)
    sub_y = 1470
    bot = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)); shade(bot, (-100, sub_y - 70, W + 100, sub_y + 70), 0.35, 60)
    im.alpha_composite(bot)
    render(4, seq(VI, segs), speech(4, VI, segs), [(0, 99, done(im))], ws, (W / 2, sub_y))


def st5():
    a, b = 42.8, 67.4
    segs, ws = interview(5, a, b)
    im, dr = canvas(); fq, fp = mont(46, BOLD), mont(TXT, THIN)
    qr = wrap("ОПРАВДАЛ ЛИ РЕЗУЛЬТАТ\nОЖИДАНИЯ СПУСТЯ ГОД?", fq, W - 2 * X)
    pr = wrap("«Получился даже лучше, чем можно\nбыло предполагать. И сейчас наконец-то\nрада своему отражению в зеркале»", fp, W - 2 * X)
    hgt = lines_h(qr, 46, 1.12) + 46 + lines_h(pr, TXT, 1.32); top = BOT - hgt
    shade(im, (-100, top - 110, W + 100, BOT + 120), 0.62)
    y = put(dr, qr, fq, 46, 1.12, W - X, top, "r") + 20
    bar(dr, W - X, y, "r"); y += 26
    put(dr, pr, fp, TXT, 1.32, W - X, y, "r")
    render(5, seq(VI, segs), speech(5, VI, segs), [(0, 99, done(im))], ws, (W / 2, top - 120))


def st6():
    a, b = 67.5, 92.45
    segs, ws = interview(6, a, b)
    fp, fs = mont(TXT, THIN), mont(SMALL, THIN)
    a_im, da = canvas()                                     # the surgeon's words over the sweater
    pr = wrap("Знаю, что многие из вас живут\nв других городах и переживают,\nкак организовать операцию в Москве.", fp, W - 2 * X)
    qr = wrap("Поэтому попросила пациентку\nподелиться своим опытом", mont(44, BOLD), W - 2 * X)
    top = 650; hgt = lines_h(pr, TXT, 1.32) + 24 + lines_h(qr, 44, 1.14)
    shade(a_im, (-100, top - 80, W + 100, top + hgt + 70), 0.55)
    y = put(da, pr, fp, TXT, 1.32, X, top) + 24
    put(da, [r.upper() for r in qr], mont(44, BOLD), 44, 1.14, X, y)
    b_im, db = canvas()                                     # her words, smaller, at the bottom when she says them
    br = wrap("«В первую очередь очень подкупило,\nчто была онлайн-консультация.\nС доктором обсудили все вопросы»", fs, W - 2 * X)
    btop = BOT - lines_h(br, SMALL, 1.34) - 50
    shade(b_im, (-100, btop - 90, W + 100, BOT + 120), 0.55)
    db.text((X * S, btop * S), "ПАЦИЕНТКА", font=mont(26, BOLD), fill=POWDER + (255,));
    put(db, br, fs, SMALL, 1.34, X, btop + 50)
    t_on = to_story(72.9, segs)                              # «…в первую очередь очень подкупило»
    render(6, seq(VI, segs), speech(6, VI, segs), [(0, 99, done(a_im)), (t_on, 99, done(b_im))], ws, (W / 2, 1180))


def st7():
    a, b = 92.55, 104.45
    segs = tighten(VI, a, b, drop=DROP_I)
    fh, fp = mont(46, BOLD), mont(TXT, THIN)
    h_im, dh = canvas()
    hr = wrap("ПОЖАЛУЙ, САМЫЙ ИНТЕРЕСНЫЙ\nВОПРОС, КОТОРЫЙ ХОТЕЛОСЬ\nЗАДАТЬ ПАЦИЕНТКЕ\nСПУСТЯ СТОЛЬКО ВРЕМЕНИ:", fh, W - 2 * X)
    top = 650; hgt = lines_h(hr, 46, 1.12)
    shade(h_im, (-100, top - 80, W + 100, top + hgt + 70), 0.55)
    put(dh, hr, fh, 46, 1.12, X, top)
    # the dialogue line by line as it is spoken, at the bottom
    lines = [(92.6, "— А вы помните ту версию себя\nещё до операции?", POWDER),
             (96.38, "— Да, ту версию себя помню, но хорошо,\nчто она осталась в прошлом.", WHITE),
             (99.68, "Сейчас у меня красивая, новая,\nуверенная версия себя.", WHITE),
             (102.8, "— Вы счастливы?", POWDER), (103.52, "— Да, счастлива.", WHITE)]
    pages = [[0, 1], [1, 2], [3, 4]]                        # what is on screen together
    ovs = []
    sizes = {}
    for pi, page in enumerate(pages):
        for upto in range(len(page)):
            im, d_ = canvas(); rows = []
            for li in page[:upto + 1]:
                rows.append((wrap(lines[li][1], fp, W - 2 * X), lines[li][2]))
            hgt = sum(lines_h(r, TXT, 1.32) for r, _ in rows) + 22 * (len(rows) - 1)
            top_b = BOT - hgt
            shade(im, (-100, top_b - 90, W + 100, BOT + 120), 0.6)
            y = top_b
            for r, col in rows: y = put(d_, r, fp, TXT, 1.32, X, y, col=col) + 22
            t0 = to_story(lines[page[upto]][0], segs)
            nxt = page[upto + 1] if upto + 1 < len(page) else (pages[pi + 1][0] if pi + 1 < len(pages) else None)
            t1 = to_story(lines[nxt][0], segs) if nxt is not None else 99
            ovs.append((t0 if (pi or upto) else 0, t1, done(im)))
    t_h = to_story(96.38, segs)
    render(7, seq(VI, segs), speech(7, VI, segs, fo=0.5), [(0, t_h, done(h_im))] + ovs, fade=0.18)


def st8():
    a, b = 17.0, 27.0; d = b - a
    im, dr = canvas(); fp, fb = mont(46, THIN), mont(44, 600)
    pr = wrap("Записаться можно как на личную\nконсультацию в Москве,\nтак и на онлайн-консультацию\nиз любого города, как это\nкогда-то сделала моя пациентка", fp, W - 2 * X)
    hgt = lines_h(pr, 46, 1.3)
    shade(im, (-100, TOP - 160, W + 100, TOP + hgt + 60), 0.7)
    put(dr, pr, fp, 46, 1.3, W / 2, TOP, "c")
    btn = "ЗАПИСАТЬСЯ"; tw = fb.getlength(btn) / S; bw, bh = tw + 180, 124; x0 = (W - bw) / 2; y0 = BOT - bh - 20
    shade(im, (x0 - 60, y0 - 40, x0 + bw + 60, y0 + bh + 40), 0.35, 50)
    dr.rounded_rectangle((x0 * S, y0 * S, (x0 + bw) * S, (y0 + bh) * S), bh / 2 * S, fill=POWDER + (255,))
    dr.text((W / 2 * S, (y0 + bh / 2) * S), btn, font=fb, fill=NAVY + (255,), anchor="mm")
    render(8, frames_video(VA, a, d), silence(8, d), [(0, 99, done(im))])


for n, f in [(1, st1), (2, st2), (3, st3), (4, st4), (5, st5), (6, st6), (7, st7), (8, st8)]:
    if not ONLY or n in ONLY: f()
