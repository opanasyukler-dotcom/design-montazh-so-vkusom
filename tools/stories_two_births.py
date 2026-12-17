"""5 live stories 9:16 «после вторых родов»: breast augmentation with implants + lipofilling of the buttocks, 4.5 months.

1 — straight from the operating room: IMG_6395 (buttocks) + IMG_6382 (marked breast, stickered) (silent): «СПОРТОМ ЭТИ ЯМКИ УБРАТЬ НЕ ПОЛУЧАЛОСЬ…»;
2 — НАШЕ ДО: IMG_6358 (lifting the breast) + IMG_6359 (back) + ДО photos side / three-quarter, her voice about her body;
3 — how she decided: on the operating table ДО (IMG_6382, 3 s) -> ПОСЛЕ (IMG_6418), then the interview; her voice throughout;
4 — the result: three ДО/ПОСЛЕ collages (front, three-quarter, back) as always — ПОСЛЕ on top, ДО below, neck to knees,
    black background — sliding in, the patient's voice;
5 — what she feared most: interview alternating with ПОСЛЕ photos (body from the neck), ends on the last photo.
6 — the whole interview IMG_1616 (face blurred, its own sound, subtitles only) — a separate deliverable.
Voice: only silent pauses are shortened (cuts inside the pause, on the frame grid); one-word subtitles of her real words.
Face blurred in the interview, tattoos smoothed out (anon_births.py); collages are cut at the neck (no face).
Words: stories_two_births_words.json (faster-whisper turbo). Montserrat bold + thin, every story its own text layout.

usage: [NOTEXT=1] python3 stories_two_births.py MEDIA_DIR OUT_DIR [story numbers]   (NOTEXT=1: subtitles only, no other text)
MEDIA_DIR: anon/f1616_anon.mp4 f6358_anon.mp4 f6359_anon.mp4, up/f6382.mp4 f6395.mp4 f6418.mp4, im/IMG_xxxx.jpg (HEIC converted)
"""
import os, sys, json, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

SRC, OUT = sys.argv[1:3]
ONLY = {int(a) for a in sys.argv[3:]}
TMP = os.path.join(OUT, ".tmp"); os.makedirs(TMP, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))
_argv = sys.argv; sys.argv = [_argv[0], os.path.join(SRC, "im", "IMG_1590.jpg"), TMP]
sys.path.insert(0, HERE)
from surgeon_style import mont, POWDER, WHITE, NAVY, DEEP, S  # noqa: E402
sys.argv = _argv


W, H, FPS, X = 1080, 1920, 30, 78
BOLD, THIN = 700, 300
P = lambda *a: os.path.join(SRC, *a)
WORDS = json.load(open(os.path.join(HERE, "stories_two_births_words.json")))
FIX = {"попадом": "попой", "этим": "этой", "еще": "ещё", "объемчика": "объёмчика", "яменьки": "ямочки", "прием": "приём", "все": "всё"}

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
NOTEXT = os.environ.get("NOTEXT") == "1"   # NOTEXT=1: the same stories without any text but the subtitles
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
        d.text((xx * S, y * S), r, font=f, fill=col + (a,) if isinstance(col, tuple) else col); y += size * lh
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
    im, d = shade([(0, 520, 0.35)] + ([(H, bot - ph - 380, 0.8)] if small else []))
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
    """centred bold headline, centred thin text right under it"""
    fh, fp = mont(size, BOLD), mont(TXT, THIN)
    hr, pr = wrap(title, fh, W - 2 * X - 20), wrap(text, fp, 760)
    hgt = lines_h(hr, size, 1.12) + 170 + lines_h(pr, TXT, 1.32)
    top = bottom - hgt                       # the headline stays where it was, the thin text takes the arrow's place
    im, d = shade([(H, top - 380, 0.72)])
    y = put(d, hr, fh, size, 1.12, W / 2, top, "c") + 30
    put(d, pr, fp, TXT, 1.32, W / 2, y, "c")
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
        fo_ = min(fo if i == len(pieces) - 1 else 0.03, d / 2)        # the long fade-out only at the very end
        fl.append(f"[{i}:a]asetpts=PTS-STARTPTS,afade=in:d={fi},afade=out:st={max(0, d - fo_)}:d={fo_},adelay={int(at * 1000)}:all=1[a{i}]")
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
    if NOTEXT: overlays = []                       # the clean version: no headlines, labels or notes, subtitles stay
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


# ------------------------------------------------------------------ this series
def _merge(ws):
    """ASR splits «где -то», «4 ,5»: glue such tails to the word before"""
    out = []
    for s, e, w in ws:
        if out and (w.startswith("-") or w.startswith(",") and w[1:2].isdigit()): out[-1] = (out[-1][0], e, out[-1][2] + w)
        else: out.append((s, e, w))
    return out


WORDS = {k: _merge(v) for k, v in WORDS.items()}
KI = "1616"
V16, V58, V59 = P("anon", "f1616_anon.mp4"), P("anon", "f6358_anon.mp4"), P("anon", "f6359_anon.mp4")
V82, V95, V18 = P("anon", "f6382_anon.mp4"), P("up", "f6395.mp4"), P("up", "f6418.mp4")   # 6382: first 4.2 s, nipples stickered
from anon_births import blur_spot  # noqa: E402


def img(name):
    return np.asarray(Image.open(P("im", name + ".jpg")).convert("RGB")).copy()


def lay_split(title, text, size=58):
    """bold headline top-left, thin text bottom-left (light shades at both ends)"""
    fh, fp = mont(size, BOLD), mont(TXT, THIN)
    hr, pr = wrap(title, fh, W - 2 * X), wrap(text, fp, 820)
    ph = lines_h(pr, TXT, 1.32); bot = 1760
    im, d = shade([(0, 150 + lines_h(hr, size, 1.12) + 300, 0.75), (H, bot - ph - 360, 0.8)])
    put(d, hr, fh, size, 1.12, X, 150)
    put(d, pr, fp, TXT, 1.32, X, bot - ph)
    return finish(im, bot - ph - 120)


def lay_tag(tag, title, size=58, sub_y=1560):
    """powder pill with a short tag, bold headline under it — top-left; subtitles low"""
    ft, fh = mont(30, BOLD), mont(size, BOLD)
    hr = wrap(title, fh, W - 2 * X)
    im, d = shade([(0, 150 + 70 + lines_h(hr, size, 1.12) + 300, 0.75), (H, sub_y - 300, 0.6)])
    tw = ft.getlength(tag) / S; ph = 58
    d.rounded_rectangle((X * S, 140 * S, (X + tw + 52) * S, (140 + ph) * S), ph / 2 * S, fill=POWDER + (255,))
    d.text(((X + 26) * S, (140 + ph / 2) * S), tag, font=ft, fill=NAVY + (255,), anchor="lm")
    put(d, hr, fh, size, 1.12, X, 140 + ph + 26)
    return finish(im, sub_y)


def lay_stack(small, big, bottom=1780, size=56):
    """centred two-level headline at the bottom: thin caps line, bold lines under it"""
    fs, fb = mont(46, THIN), mont(size, BOLD)
    sr, br = wrap(small, fs, W - 2 * X), wrap(big, fb, W - 2 * X - 20)
    hgt = lines_h(sr, 46, 1.2) + 10 + lines_h(br, size, 1.12)
    top = bottom - hgt
    im, d = shade([(H, top - 420, 0.78)])
    y = put(d, sr, fs, 46, 1.2, W / 2, top, "c") + 10
    put(d, br, fb, size, 1.12, W / 2, y, "c")
    return finish(im, top - 100)


def lay_note(text, bot=1640):
    """thin note bottom-left over a light bottom shade (same place as lay_bubble's note)"""
    fp = mont(TXT, THIN); pr = wrap(text, fp, 640); ph = lines_h(pr, TXT, 1.32)
    im, d = shade([(H, bot - ph - 380, 0.8)])
    put(d, pr, fp, TXT, 1.32, X, bot - ph)
    return finish(im, bot - ph - 150)


def cta_overlay(text, button, bottom=1700):
    """bottom-left call + powder button over a bottom shade (no full-screen veil)"""
    fp, fb = mont(TXT, THIN), mont(32, 600)
    pr = wrap(text, fp, W - 2 * X); ph = lines_h(pr, TXT, 1.32); bh = 84
    top = bottom - bh - 34 - ph
    im, d = shade([(H, top - 380, 0.85)])
    y = put(d, pr, fp, TXT, 1.32, X, top) + 34
    tw = fb.getlength(button) / S; bw = tw + 84
    d.rounded_rectangle((X * S, y * S, (X + bw) * S, (y + bh) * S), bh / 2 * S, fill=POWDER + (255,))
    d.text(((X + bw / 2) * S, (y + bh / 2) * S), button, font=fb, fill=NAVY + (255,), anchor="mm")
    return im.resize((W, H), Image.LANCZOS)


def stills_zoom(im, dur, z0=1.0, z1=1.05):
    """a photo with a slow push-in"""
    n = int(round(dur * FPS)); base = Image.fromarray(im)
    for i in range(n):
        z = z0 + (z1 - z0) * i / max(1, n - 1); cw, ch = W / z, H / z
        yield np.asarray(base.resize((W, H), Image.BILINEAR, box=((W - cw) / 2, 0, (W + cw) / 2, ch)))


def compose(base, inserts, xf=8):
    """base frames with inserts [(t0, t1, gen)] laid over them (cross-fades of xf frames at both ends of every insert)"""
    act = []; ins = sorted(inserts, key=lambda x: x[0])
    for i, fr in enumerate(base):
        t = i / FPS
        while ins and ins[0][0] <= t: a, b, g = ins.pop(0); act.append((a, b, g))
        out = fr.astype(np.float32)
        for a, b, g in list(act):
            if t >= b: act.remove((a, b, g)); continue
            f2 = next(g, None)
            if f2 is None: continue
            k = min(1.0, (t - a) * FPS / xf + 1 / xf, (b - t) * FPS / xf)
            out = out * (1 - k) + f2.astype(np.float32) * k
        yield out.astype(np.uint8)


def voice(segs, at=0.0):
    """the interview's sound over the kept segments, from story time `at`"""
    pieces, t = [], at
    for s0, s1 in segs: pieces.append((V16, s0, s1 - s0, t)); t += s1 - s0
    return pieces, t


def sub(a, b, segs, at=0.0, first_cap=True):
    """one-word subtitles of her real words over the kept segments"""
    return retime(words(KI, a, b, a, first_cap=first_cap), segs, at)


def st1():
    # the operating room: buttocks with the marking (IMG_6395), then the marked breast (IMG_6382, stickers on)
    d1, d2 = 7.3, 3.7
    ov = lay_split("СПОРТОМ ЭТИ ЯМКИ УБРАТЬ НЕ ПОЛУЧАЛОСЬ…",
                   "Моя пациентка много лет хотела изменить форму ягодиц. А после вторых родов её стала беспокоить ещё и форма груди. "
                   "Сегодня покажу, что у нас получилось.")
    gen = xfade(frames_video(V95, 0, d1), frames_video(V82, 0.2, d2))
    render(1, [gen], silence(1, d1 + d2 - 10 / FPS), [(0, END, ov)], [])


def st2():
    # «После вторых родов, конечно, качество тела совершенно другое стало. Грудь немножечко потеряла форму. И всегда меня
    #  беспокоила попа. У меня были такие ямочки глубокие.» … «Очень хотела видеться в зеркале вот такую, какую я раньше
    #  видела, с красивой грудью. А вот с этой проблемой с попой — это вообще мечта была.» … «И не спорт, ничего не помогло.»
    parts = [(14.45, 29.45), (143.70, 152.92), (157.12, 159.90)]       # every cut inside a pause; «…ничего не помогло. То есть вот» whole
    segs = []
    for a_, b_ in parts: segs += tighten(V16, a_, b_, thr_db=-45, mind=0.25, keep=0.18)
    at = 0.3
    pieces, d = voice(segs, at); total = d + 0.6
    subs = []
    for a_, b_ in parts:
        sg = [x for x in segs if a_ - 0.01 <= x[0] < b_]
        off = at + sum(s1 - s0 for s0, s1 in segs if s0 < sg[0][0])
        subs += retime(words(KI, a_, b_, a_, first_cap=True), sg, off)
    ov = lay_tag("НАШЕ ДО", "ПОСЛЕ ВТОРЫХ РОДОВ ТЕЛО ИЗМЕНИЛОСЬ")
    front, back = 9.0, 7.0
    rest = total - front - back + 2 * 10 / FPS
    side = full_after("IMG_6339", 120, 1180, 2100)               # ДО photos, the body from the neck
    quarter = full_after("IMG_6332", 230, 1100, 2100)
    gen = xfade(xfade(xfade(frames_video(V58, 0.0, front), frames_video(V59, 1.5, back)),
                      stills_zoom(side, rest / 2 + 5 / FPS)), stills_zoom(quarter, rest / 2 + 5 / FPS))
    render(2, [gen], audio(2, pieces, total, fo=0.12), [(0, END, ov)], subs)


def st3():
    # «…наткнулась на страничку Анны Романовны, смотрела, наверное, где-то полгода, потом записалась на приём, на консультацию…
    #  …и через неделю я уже пришла на операцию.»
    a, b = 36.55, 66.72
    segs = tighten(V16, a, b, thr_db=-45, mind=0.25, keep=0.18)
    at = 0.5
    pieces, d = voice(segs, at); total = d + 0.4
    ov = lay_stack("год думала.", "А ПОТОМ ЗАПИСАЛАСЬ НА ОПЕРАЦИЮ ЗА НЕДЕЛЮ")
    base, _, _ = seq(V16, [(segs[0][0] - at, segs[0][0])] + segs + [(segs[-1][1], segs[-1][1] + 0.4)])
    # only the interview (no operating-table footage)
    render(3, [base], audio(3, pieces, total, fo=0.3), [(0, END, ov)], sub(a, b, segs, at))


def tag_png(txt):
    """a powder ДО / ПОСЛЕ pill, top-left"""
    im, d = canvas(); label(d, X, 140, txt); return im.resize((W, H), Image.LANCZOS)


# ---- ДО/ПОСЛЕ collages as always: ПОСЛЕ on top, ДО below, 960 px each, neck at the top, knees at the bottom, black background
HALF, NECK_Y, KNEE_Y = 960, 25, 935
NECK = {"IMG_6325": (983, 242), "IMG_1590": (795, 205), "IMG_6332": (907, 230), "IMG_1593": (769, 590),
        "IMG_6344": (1134, 340), "IMG_1599": (769, 256)}
KNEE = {"IMG_6325": 3165, "IMG_1590": 1890, "IMG_6332": 3250, "IMG_1593": 2140, "IMG_6344": 3375, "IMG_1599": 2000}
SPOTS = {"IMG_6339": [(700, 390, 120)], "IMG_6332": [(1595, 505, 60)], "IMG_6325": [(1637, 472, 62)], "IMG_1590": [(1068, 266, 40)], "IMG_6344": [(1462, 693, 225)], "IMG_1599": [(978, 340, 112)]}
_seg = None


def body(name):
    """photo with tattoos smoothed out and the studio (wall, floor) turned black"""
    global _seg
    p = os.path.join(TMP, f"body_{name}.png")
    if os.path.exists(p): return np.asarray(Image.open(p).convert("RGB"))
    im = img(name)
    from rembg import remove, new_session
    if _seg is None: _seg = new_session("u2net_human_seg")
    m = np.asarray(remove(Image.fromarray(im), session=_seg, only_mask=True, post_process_mask=True)).astype(np.float32) / 255
    import cv2
    m = cv2.GaussianBlur(np.clip((m - 0.3) / 0.4, 0, 1), (0, 0), 1.5)[..., None]
    out = im.copy()
    for x, y, r in SPOTS.get(name, []):
        for _ in range(2): blur_spot(out, x, y, r)
    out = (out * m).astype(np.uint8)
    Image.fromarray(out).save(p); return out


def half(name):
    import cv2
    (nx, ny), ky = NECK[name], KNEE[name]; s = (KNEE_Y - NECK_Y) / (ky - ny)
    M = np.float32([[s, 0, W / 2 - s * nx], [0, s, NECK_Y - s * ny]])
    out = cv2.warpAffine(body(name).astype(np.float32), M, (W, HALF), flags=cv2.INTER_AREA, borderValue=(0, 0, 0))
    y = np.arange(HALF, dtype=np.float32)[:, None, None]
    m = np.clip((y - NECK_Y) / 22 + 0.5, 0, 1) * np.clip((HALF - 8 - y) / 22 + 0.5, 0, 1)      # soft cut at the neck and the knees
    return (out * m).astype(np.uint8)


PAIRS = [("IMG_1590", "IMG_6325"), ("IMG_1593", "IMG_6332"), ("IMG_1599", "IMG_6344")]    # (ПОСЛЕ, ДО)


def label(d, x, y, txt):
    f = mont(28, BOLD); tw = f.getlength(txt) / S; h = 50
    d.rounded_rectangle((x * S, y * S, (x + tw + 40) * S, (y + h) * S), h / 2 * S, fill=POWDER + (235,))
    d.text(((x + 20 + tw / 2) * S, (y + h / 2) * S), txt, font=f, fill=NAVY + (255,), anchor="mm")


def collage_layers():
    """labels ДО / ПОСЛЕ, the headline and the text on the seam, the small note at the bottom"""
    im, d = canvas()
    label(d, X, 40, "ПОСЛЕ")
    fh, fp = mont(52, BOLD), mont(TXT, THIN); tw = W - 2 * 100
    hr = wrap("4,5 МЕСЯЦА ПОСЛЕ ОПЕРАЦИИ", fh, tw)
    pr = wrap("Выполнили увеличение груди имплантами и липофилинг ягодиц собственной жировой тканью.", fp, tw)
    hgt = lines_h(hr, 52, 1.12) + 16 + lines_h(pr, TXT, 1.3)
    gl = Image.new("L", (W * S, H * S), 0); dg = ImageDraw.Draw(gl)        # soft shadow under the letters only, no band
    y = put(dg, hr, fh, 52, 1.12, W / 2, HALF - hgt / 2, "c", col=255) + 16
    put(dg, pr, fp, TXT, 1.3, W / 2, y, "c", col=255)
    gl = gl.filter(ImageFilter.GaussianBlur(14 * S)).point(lambda v: min(255, int(v * 1.6)))
    dark = Image.new("RGBA", gl.size, (0, 0, 0, 0)); dark.putalpha(gl); im.alpha_composite(dark); d = ImageDraw.Draw(im)
    y = put(d, hr, fh, 52, 1.12, W / 2, HALF - hgt / 2, "c") + 16
    put(d, pr, fp, TXT, 1.3, W / 2, y, "c")
    label(d, X, HALF + hgt / 2 + 46, "ДО")                  # under the seam text, on the ДО half
    fs = mont(26, THIN)
    d.text((W / 2 * S, 1872 * S), "Результат ещё может меняться по мере восстановления.", font=fs, fill=WHITE + (215,), anchor="mm")
    return finish(im, 1745)


def collage_frames(each, xf=0.4):
    """each collage: the halves slide in (ПОСЛЕ from the right, ДО from the left) with a slow push-in; cross-fades between"""
    cols = [(half(a_), half(b_)) for a_, b_ in PAIRS]
    for k, (top, bot) in enumerate(cols):
        Image.fromarray(np.concatenate([top, bot], 0)).save(os.path.join(OUT, f"collage_{k + 1}.jpg"), quality=94)
    n, nx, ns = int(round(each * FPS)), int(round(xf * FPS)), int(round(0.45 * FPS))
    def frame(k, j):
        top, bot = cols[k]; e = 1 - (1 - min(1.0, j / ns)) ** 3                 # ease-out slide
        z = 1 + 0.035 * j / n
        fr = np.zeros((H, W, 3), np.uint8)
        for half_im, y0, sgn in ((top, 0, 1), (bot, HALF, -1)):
            hi = Image.fromarray(half_im); cw, ch = W / z, HALF / z
            hi = np.asarray(hi.resize((W, HALF), Image.BILINEAR, box=((W - cw) / 2, (HALF - ch) / 2, (W + cw) / 2, (HALF + ch) / 2)))
            dx = int(round(sgn * (1 - e) * W * 0.35))
            sl = np.zeros_like(hi)
            if dx >= 0: sl[:, dx:] = hi[:, :W - dx]
            else: sl[:, :W + dx] = hi[:, -dx:]
            fr[y0:y0 + HALF] = (sl.astype(np.float32) * (0.25 + 0.75 * e)).astype(np.uint8)
        return fr
    for k in range(len(cols)):
        for j in range(n):
            if k + 1 < len(cols) and j >= n - nx:
                t = (j - (n - nx) + 1) / (nx + 1)
                yield (frame(k, j).astype(np.float32) * (1 - t) + frame(k + 1, 0).astype(np.float32) * t).astype(np.uint8)
            elif k > 0 and j < nx: continue
            else: yield frame(k, j)


def st4():
    # «Мне очень нравится сейчас грудь, как я хотела.» … «мне вот как раз хотелось сверху объёмчика, он как раз присутствует.
    #  Муж тоже всё смотрит, не нарадуется.»
    parts = [(111.10, 136.25)]          # her whole answer about the result, up to «В общем, я не пожалела» (ends in the pause)
    segs = []
    for a_, b_ in parts: segs += tighten(V16, a_, b_, thr_db=-45, mind=0.25, keep=0.18)
    at = 0.6
    pieces, d = voice(segs, at)
    each = max(4.6, (d + 1.2 + 0.8) / 3); total = 3 * each - 2 * 0.4
    subs = []
    for a_, b_ in parts:
        sg = [s for s in segs if a_ - 0.01 <= s[0] < b_]
        off = at + sum(s1 - s0 for s0, s1 in segs if s0 < sg[0][0])
        subs += retime([(s, e, w) for s, e, w in words(KI, a_, b_, a_, first_cap=(a_ == parts[0][0]))], sg, off)
    render(4, [collage_frames(each)], audio(4, pieces, max(total, d + 0.4), fo=0.3), [(0, END, collage_layers())], subs)


def full_after(name, top_y, x_c, width):
    """a ПОСЛЕ photo full screen: cut just under the chin, `width` source px wide around x_c"""
    im = Image.fromarray(img(name)); s = W / width; hgt = H / s
    for x, y, r in SPOTS.get(name, []):
        a = np.asarray(im).copy(); blur_spot(a, x, y, r); blur_spot(a, x, y, r); im = Image.fromarray(a)
    fr = np.asarray(im.resize((W, H), Image.LANCZOS, box=(x_c - width / 2, top_y, x_c + width / 2, top_y + hgt))).astype(np.float32)
    ys = np.arange(H, dtype=np.float32)[:, None, None]
    return (fr * np.clip(ys / 40, 0, 1) ** 1.2).astype(np.uint8)                # a touch of black over the cut at the neck


def st5():
    # «Было страшно, очень страшно. Это вообще первая операция у меня какая-либо была.»
    # «Первые дни, конечно, вот этот страх, страшно, думаю: а надо было? а надо было? А потом, как я всё, легче встала, говорю:
    #  да, конечно, надо было. И, конечно, не пожалела.»
    parts = [(72.00, 76.55), (101.00, 110.95)]
    segs = []
    for a_, b_ in parts: segs += tighten(V16, a_, b_, thr_db=-45, mind=0.25, keep=0.18)
    at = 0.4
    pieces, d = voice(segs, at)
    end = 3.0; total = d + end
    ov = lay_bubble("А ЗНАЕТЕ, ЧЕГО ОНА БОЯЛАСЬ БОЛЬШЕ ВСЕГО?", "")
    note = lay_note("Это личный опыт моей пациентки. Реабилитация у всех проходит по-разному.")
    subs = []
    for a_, b_ in parts:
        sg = [s for s in segs if a_ - 0.01 <= s[0] < b_]
        off = at + sum(s1 - s0 for s0, s1 in segs if s0 < sg[0][0])
        subs += retime([(s, e, w) for s, e, w in words(KI, a_, b_, a_, first_cap=True)], sg, off)
    base, _, _ = seq(V16, [(segs[0][0] - at, segs[0][0])] + segs + [(segs[-1][1], segs[-1][1] + end + 0.5)])
    p1 = full_after("IMG_1590", 150, 795, 1180)               # top edge just under the chin: the body from the neck
    p2 = full_after("IMG_1593", 470, 790, 1180)
    p3 = full_after("IMG_1599", 170, 769, 1150)
    t1 = at + sum(s1 - s0 for s0, s1 in segs if s0 < parts[1][0])          # where the second thought starts
    ins = [(t1 - 0.2, t1 + 3.4, stills_zoom(p1, 3.8)),
           (t1 + 6.6, d + 0.2, stills_zoom(p2, d - t1 - 6.2)),
           (d + 0.2, total + 0.5, stills_zoom(p3, end + 0.5, 1.0, 1.04))]
    # the question bubble goes before the first ПОСЛЕ photo, so it never covers the result
    render(5, [compose(base, ins)], audio(5, pieces, total, fo=0.3),
           [(0, END, note), (0, t1 - 0.3, ov)], subs)


def st6():
    """the whole interview IMG_1616: face blurred, original sound as it is, one-word subtitles over the jeans (no other text)"""
    global SUB_Y
    d = int(float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", V16],
                                 capture_output=True, text=True).stdout) * FPS) / FPS
    SUB_Y = 1500
    render(6, [frames_video(V16, 0, d)], audio(6, [(V16, 0, d, 0)], d, fo=0.5), [], words(KI, 0, d, 0, first_cap=True))


END = 1e9

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for i, fn in [(1, st1), (2, st2), (3, st3), (4, st4), (5, st5), (6, st6)]:
        if not ONLY or i in ONLY: fn()
