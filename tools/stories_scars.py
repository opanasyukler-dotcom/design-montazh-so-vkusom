"""7 stories 9:16 «Рубцы после операций» (Drive folder 1ud9321045lnPxv9CpaBhlpaMr780ZQhz «Рубцы» + photos sent in chat).

1 — cover: the surgeon in the operating room (IMG_9779); the patient's question in the message bubble (IMG_3133.png) + the answer;
2 — abdominoplasty: front (IMG_4379) and side (IMG_4381) edge-to-edge bands cropped to the scar, the text between them, close-up IMG_3144 in a circle;
3 — abdominoplasty, the scar: the video (IMG_4380, slowed) on top, the close-up (IMG_3144) below, the ДО (IMG_3083) in a circle
    on the seam, «ПОСЛЕ · 1 год и 1,5 месяца»;
4 — implants: IMG_4112 full-screen (nipple under the brand sticker), the text and the term at the bottom;
5 — T-shaped breast lift + implants: video IMG_7832 (chin at the top blurred), the operation pill at the top, the text at the bottom;
6 — brachioplasty ДО / ПОСЛЕ: ПОСЛЕ on top (IMG_3121, then the scar IMG_3122 with a pan, her ear/cheek blurred), ДО marking below;
7 — her review without the chat background: the key line as the headline, the rest of her words under it (from IMG_3129).
All text inside Instagram's safe area (y 270–1600), off the scars; static from the first frame; no sound.
1, 2, 4 and 7 are photos (NN.jpg); 3, 5 and 6 are videos (NN.mp4).

usage: python3 stories_scars.py DL_DIR OUT_DIR [story numbers]
"""
import os, sys, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

SRC, OUT = sys.argv[1:3]
ONLY = {int(a) for a in sys.argv[3:]}
TMP = os.path.join(OUT, ".tmp"); os.makedirs(TMP, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))
P = lambda *a: os.path.join(SRC, *a)
sys.path.insert(0, HERE)
STICKER = os.path.join(HERE, "..", "assets", "brand_sticker.png")
_argv = sys.argv; sys.argv = [_argv[0], STICKER, TMP]
from surgeon_style import mont, POWDER, WHITE, NAVY, S  # noqa: E402
sys.argv = _argv

W, H, FPS, X = 1080, 1920, 30, 78
BOLD, THIN, TXT = 700, 300, 42
TOP, BOT = 270, 1600
BG = (16, 20, 30)
GLUE = {"не", "ни", "и", "а", "но", "в", "во", "с", "со", "к", "ко", "о", "об", "у", "на", "по", "за", "от", "до", "из", "без",
        "для", "под", "над", "при", "про", "что", "как", "или", "то", "же", "бы", "ли", "я", "мы", "её"}


def wrap(text, f, width):
    rows = text.split("\n")
    for r in rows:
        if f.getlength(r) / S > width: print("WIDE:", r, round(f.getlength(r) / S), ">", width)
        if r is not rows[-1] and r.split()[-1].lower().strip(",.«(") in GLUE: print("DANGLING:", r)
    return rows


def lines_h(rows, size, lh): return len(rows) * size * lh


def canvas():
    im = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)); return im, ImageDraw.Draw(im)


def shade(im, box, alpha, blur=110):
    m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).rounded_rectangle(box, 60, fill=int(255 * alpha))
    m = m.filter(ImageFilter.GaussianBlur(blur))
    v = Image.new("RGBA", (W, H), (0, 0, 0, 0)); v.putalpha(m)
    im.alpha_composite(v.resize((W * S, H * S), Image.LANCZOS))


def put(d, rows, f, size, lh, x, y, align="l", col=WHITE):
    for r in rows:
        tw = f.getlength(r) / S
        xx = x if align == "l" else (x - tw / 2 if align == "c" else x - tw)
        d.text((xx * S, y * S), r, font=f, fill=col + (255,)); y += size * lh
    return y


def pill(d, x, y, txt, anchor="l", size=28):
    ft = mont(size, BOLD); tw = ft.getlength(txt) / S; pw, ph = tw + 52, size + 30
    x0 = x if anchor == "l" else (x - pw / 2 if anchor == "c" else x - pw)
    d.rounded_rectangle((x0 * S, y * S, (x0 + pw) * S, (y + ph) * S), ph / 2 * S, fill=POWDER + (255,))
    d.text(((x0 + pw / 2) * S, (y + ph / 2) * S), txt, font=ft, fill=NAVY + (255,), anchor="mm")
    return y + ph


def done(im): return im.resize((W, H), Image.LANCZOS)


def photo(name): return ImageOps.exif_transpose(Image.open(P(name))).convert("RGB")


def framed(base, im, box, r=30, border=4):
    """paste `im` (fit-cropped) into box (x0, y0, x1, y1) with rounded corners and a thin powder frame"""
    x0, y0, x1, y1 = box; w, h = x1 - x0, y1 - y0
    ph = ImageOps.fit(im, (w, h), Image.LANCZOS)
    m = Image.new("L", (w * S, h * S), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w * S - 1, h * S - 1), r * S, fill=255)
    base.paste(ph, (x0, y0), m.resize((w, h), Image.LANCZOS))
    fr = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    ImageDraw.Draw(fr).rounded_rectangle((x0 * S, y0 * S, x1 * S, y1 * S), r * S, outline=POWDER + (255,), width=border * S)
    base.paste(done(fr), (0, 0), done(fr))


def sticker(im, cx, cy, d):
    st = Image.open(STICKER).convert("RGBA").resize((d, d), Image.LANCZOS)
    im.paste(st, (int(cx - d / 2), int(cy - d / 2)), st)


def blur_region(im, box, feather=60, radius=40):
    """strong gaussian over box (x0, y0, x1, y1), feathered edges"""
    b = im.filter(ImageFilter.GaussianBlur(radius))
    m = Image.new("L", im.size, 0); ImageDraw.Draw(m).rectangle(box, fill=255); m = m.filter(ImageFilter.GaussianBlur(feather))
    return Image.composite(b, im, m)


def full(im, y0=0):
    """9:16 crop (full width when possible) from height y0, scaled to the story"""
    w, h = im.size; ch = min(h - y0, int(w * 16 / 9)); cw = int(ch * 9 / 16); x0 = (w - cw) // 2
    return im.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.LANCZOS)


# ------------------------------------------------------------------ media
def frames_video(v, a, d, speed=1.0):
    vf = f"setpts={1 / speed}*PTS,scale={W}:{H}:flags=lanczos,fps={FPS}"
    r = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{a}", "-i", v, "-vf", vf, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    last = None
    for _ in range(int(round(d * FPS))):
        buf = r.stdout.read(W * H * 3)
        if len(buf) < W * H * 3:
            if last is None: break
            yield last; continue
        last = np.frombuffer(buf, np.uint8).reshape(H, W, 3); yield last
    r.stdout.close(); r.wait()


def ease(x): return 0.5 - 0.5 * np.cos(np.pi * min(1.0, max(0.0, x)))


def zoomed(im, z, cx=0.5, cy=0.5):
    if z <= 1.0001: return im
    h, w = im.shape[:2]; cw, ch = w / z, h / z; x0, y0 = (w - cw) * cx, (h - ch) * cy
    return np.asarray(Image.fromarray(im).resize((w, h), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch)))


def still(im, sec, z=0.035, cx=0.5, cy=0.5):
    a = np.asarray(im); n = int(round(sec * FPS))
    for j in range(n): yield zoomed(a, 1 + z * j / n, cx, cy)


def chain(parts, xf=0.5):
    """[(generator, n_frames)] played back to back with `xf` s crossfades"""
    nx = int(round(xf * FPS)); prev_tail = []
    for k, (g, n) in enumerate(parts):
        fr = list(g)
        if prev_tail:
            for i in range(nx):
                t = ease((i + 1) / (nx + 1)); yield (prev_tail[i].astype(np.float32) * (1 - t) + fr[i].astype(np.float32) * t).astype(np.uint8)
            fr = fr[nx:]
        if k + 1 < len(parts): prev_tail = fr[-nx:]; fr = fr[:-nx]
        yield from fr


def silence(n, total):
    out = os.path.join(TMP, f"a{n}.m4a")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", f"{total}",
                    "-c:a", "aac", "-b:a", "128k", out], check=True)
    return out


def picture(n, im, overlay):
    """a photo story as a still image (no motion): the photo with its text, saved as NN.jpg"""
    out = os.path.join(OUT, f"{n:02d}.jpg")
    Image.alpha_composite(Image.fromarray(np.asarray(im)).convert("RGBA"), overlay).convert("RGB").save(out, quality=95)
    print("done", n, "photo", flush=True)


def render(n, gen, overlays, fade=0.3):
    frames = list(gen); total = len(frames) / FPS
    ovs = [(t0, t1, np.asarray(o).astype(np.float32) / 255) for t0, t1, o in overlays]
    out = os.path.join(OUT, f"{n:02d}.mp4")
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", silence(n, total), "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "17", "-preset", "medium",
                          "-pix_fmt", "yuv420p", "-c:a", "copy", "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for fi, fr in enumerate(frames):
        fr = fr.astype(np.float32) / 255; t = fi / FPS
        for t0, t1, o in ovs:
            k = min(1.0, (t - t0) / fade + (1 if t0 <= 0 else 0), (t1 - t) / fade)
            if k > 0: al = o[..., 3:] * k; fr = fr * (1 - al) + o[..., :3] * al
        o = (fr * 255).astype(np.uint8); p.stdin.write(o.tobytes())
        if fi % (FPS * 2) == FPS: Image.fromarray(o).save(os.path.join(OUT, f"{n:02d}_frame{fi // (FPS * 2) + 1}.jpg"), quality=88)
    p.stdin.close(); p.wait()
    print("done", n, round(total, 2), flush=True)


def box_mask(w, h, r=30):
    m = Image.new("L", (w * S, h * S), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w * S - 1, h * S - 1), r * S, fill=255)
    return np.asarray(m.resize((w, h), Image.LANCZOS)).astype(np.float32)[..., None] / 255


def fit(a, w, h):
    return np.asarray(ImageOps.fit(Image.fromarray(a) if isinstance(a, np.ndarray) else a, (w, h), Image.LANCZOS)).astype(np.float32)


def layer(fr, tile, box, m):
    x0, y0, x1, y1 = box
    fr[y0:y1, x0:x1] = fr[y0:y1, x0:x1] * (1 - m) + tile * m
    return fr


def border(box, r=30, width=4):
    im = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([v * S for v in box], r * S, outline=POWDER + (255,), width=width * S)
    return done(im)


# ------------------------------------------------------------------ stories
VID = P("IMG_4380.MP4")


def st1():
    d = 8.0
    ph_ = photo("IMG_9779.jpg")                            # the surgeon in the operating room (sent in chat)
    w, h = ph_.size; cw = int(h * 9 / 16); x0 = min(w - cw, max(0, int(w * 0.6 - cw / 2)))
    cover = ph_.crop((x0, 0, x0 + cw, h)).resize((W, H), Image.LANCZOS)
    im, dr = canvas()
    fp = mont(TXT, THIN)
    bub = Image.open(P("IMG_3133.png")).convert("RGBA")    # the message bubble sent in chat (the patient's question)
    bw = W - 2 * X + 20; bh = int(bw * bub.height / bub.width); bub = bub.resize((bw * S, bh * S), Image.LANCZOS)
    pr = wrap("Знаю, что многих из вас\nименно это и останавливает.\nПоэтому сегодня хочу показать вам\nреальные рубцы моих пациенток\nна разных сроках после операции.", fp, W - 2 * X)
    ph = lines_h(pr, TXT, 1.32)
    top = BOT - bh - 40 - ph                                # at the bottom, over the gown — the face stays clear
    shade(im, (-100, top - 120, W + 100, BOT + 120), 0.7)
    im.alpha_composite(bub, ((X - 10) * S, int(top) * S))
    put(dr, pr, fp, TXT, 1.32, X, top + bh + 40)
    picture(1, cover, done(im))


def st2():
    """abdominoplasty: two edge-to-edge bands cropped to the scar (front on top, side at the bottom), the text between them,
    the close-up IMG_3144 in a circle"""
    base = np.zeros((H, W, 3), np.float32) + np.array(BG, np.float32)

    def band(ph, y0f, y1f, top, h, fade_top, fade_bot):
        tile = np.asarray(ph.resize((W, h), Image.LANCZOS, box=(0, ph.height * y0f, ph.width, ph.height * y1f))).astype(np.float32)
        yy = np.arange(h, dtype=np.float32)
        m = np.ones(h, np.float32)
        if fade_top: m = np.minimum(m, yy / fade_top)
        if fade_bot: m = np.minimum(m, (h - 1 - yy) / fade_bot)
        m = np.clip(m, 0, 1) ** 1.5
        base[top:top + h] = base[top:top + h] * (1 - m[:, None, None]) + tile * m[:, None, None]
    a = photo("IMG_4379.JPG"); hA = 780
    band(a, 0.48 - hA / W * a.width / a.height, 0.48, 0, hA, 0, 150)            # front: from the bra down to the underwear
    b = photo("IMG_4381.JPG"); hB = 700
    band(b, 0.20, 0.20 + hB / W * b.width / b.height, H - hB, hB, 150, 0)        # side: the scar above the underwear
    im = Image.fromarray(base.clip(0, 255).astype(np.uint8))
    c = photo("IMG_3144.png"); R = 175; cx, cy = W - X - R + 20, 330
    cs = c.width * 0.55; cc = c.crop((int(c.width / 2 - cs / 2), int(c.height * 0.53 - cs / 2), int(c.width / 2 + cs / 2), int(c.height * 0.53 + cs / 2)))
    cc = cc.resize((2 * R, 2 * R), Image.LANCZOS)
    m = Image.new("L", (2 * R * S, 2 * R * S), 0); ImageDraw.Draw(m).ellipse((0, 0, 2 * R * S - 1, 2 * R * S - 1), fill=255)
    im.paste(cc, (cx - R, cy - R), m.resize((2 * R, 2 * R), Image.LANCZOS))
    ov, dr = canvas()
    dr.ellipse(((cx - R) * S, (cy - R) * S, (cx + R) * S, (cy + R) * S), outline=POWDER + (255,), width=5 * S)
    pill(dr, cx, cy + R - 22, "КРУПНО", "c", size=22)
    fh, fp = mont(44, BOLD), mont(TXT, THIN)
    hr = wrap("ДАВАЙТЕ СНАЧАЛА ПОСМОТРИМ,\nГДЕ БУДЕТ НАХОДИТЬСЯ\nРУБЕЦ, ЕСЛИ РЕЧЬ\nПРО АБДОМИНОПЛАСТИКУ", fh, W - 2 * X)
    pr = wrap("Я всегда стараюсь расположить его\nтаким образом, чтобы вы могли\nнадеть бельё или купальник\nи по возможности скрыть его.", fp, W - 2 * X)
    th = lines_h(hr, 44, 1.12) + 20 + lines_h(pr, TXT, 1.32); y = (hA + H - hB) / 2 - th / 2 + 10
    y = put(dr, hr, fh, 44, 1.12, X, y) + 20
    put(dr, pr, fp, TXT, 1.32, X, y)
    picture(2, im, done(ov))


def st3():
    """abdominoplasty, the scar: the video on top, the close-up below, the ДО (IMG_3083, three-quarter) in a circle on the seam"""
    d = 8.0; half = H // 2
    c = photo("IMG_3144.png"); cw, ch = c.size; wh = int(cw * half / W)
    close = np.asarray(c.crop((0, 1500 - wh // 2, cw, 1500 - wh // 2 + wh)).resize((W, H - half), Image.LANCZOS)).astype(np.float32)
    R = 190; cx, cy = W - X - R, half
    do = photo("IMG_3083.jpg").crop((560, 1120, 1500, 2060)).resize((2 * R, 2 * R), Image.LANCZOS)   # her abdomen before
    m = Image.new("L", (2 * R * S, 2 * R * S), 0); ImageDraw.Draw(m).ellipse((0, 0, 2 * R * S - 1, 2 * R * S - 1), fill=255)
    ov, dr = canvas()
    ov.paste(do.resize((2 * R * S, 2 * R * S), Image.LANCZOS), ((cx - R) * S, (cy - R) * S), m)
    dr.ellipse(((cx - R - 5) * S, (cy - R - 5) * S, (cx + R + 5) * S, (cy + R + 5) * S), outline=POWDER + (255,), width=6 * S)
    pill(dr, cx, cy - R - 5 - 58 - 14, "ДО", "c")
    dr.rectangle((0, (half - 2) * S, (cx - R - 30) * S, (half + 2) * S), fill=POWDER + (255,))   # the seam between the halves
    pill(dr, X, TOP, "ПОСЛЕ · 1 ГОД И 1,5 МЕСЯЦА")
    over = np.asarray(done(ov)).astype(np.float32) / 255

    def gen():
        for f in frames_video(VID, 0, d, speed=4.0 / d):
            top = np.asarray(Image.fromarray(f).resize((W, H), Image.LANCZOS).crop((0, (H - half) // 2 - 120, W, (H - half) // 2 - 120 + half))).astype(np.float32)
            fr = np.concatenate([top, close])
            fr = fr * (1 - over[..., 3:]) + over[..., :3] * 255 * over[..., 3:]
            yield fr.clip(0, 255).astype(np.uint8)
    render(3, gen(), [])


def st4():
    im = photo("IMG_4112.JPG")
    sticker(im, 800, 62, 230)                              # the nipple at the top edge
    fr = full(im)
    ov, dr = canvas(); fp, fh = mont(TXT, THIN), mont(46, BOLD)
    hr = wrap("ЕСЛИ МЫ ГОВОРИМ\nПРО УВЕЛИЧЕНИЕ ИМПЛАНТАМИ,", fh, W - 2 * X)
    pr = wrap("то доступ находится\nв подгрудной складке", fp, W - 2 * X)
    top = BOT - 58 - 24 - lines_h(hr, 46, 1.12) - 16 - lines_h(pr, TXT, 1.32)
    shade(ov, (-100, top - 110, W + 100, BOT + 120), 0.6)
    y = put(dr, hr, fh, 46, 1.12, X, top) + 16
    y = put(dr, pr, fp, TXT, 1.32, X, y) + 24
    pill(dr, X, y, "1 МЕСЯЦ ПОСЛЕ ОПЕРАЦИИ")             # at the bottom, under the text
    picture(4, fr, done(ov))


def st5():
    """breast lift: video IMG_7832 (T-shaped lift + implants), the camera goes from side to side; chin at the top blurred"""
    ov, dr = canvas(); fp, fh = mont(TXT, THIN), mont(46, BOLD)
    pill(dr, W / 2, TOP + 10, "Т-ОБРАЗНАЯ ПОДТЯЖКА ГРУДИ + ИМПЛАНТЫ", "c", size=26)
    hr = wrap("ЕСЛИ У ВАС ОПУЩЕНИЕ ГРУДИ\nИ ТРЕБУЕТСЯ ПОДТЯЖКА,", fh, W - 2 * X)
    pr = wrap("рубец может выглядеть вот так", fp, W - 2 * X)
    top = BOT - lines_h(hr, 46, 1.12) - 16 - lines_h(pr, TXT, 1.32)
    shade(ov, (-100, top - 90, W + 100, BOT + 140), 0.6)
    y = put(dr, hr, fh, 46, 1.12, W / 2, top, "c") + 16
    put(dr, pr, fp, TXT, 1.32, W / 2, y, "c")
    hb = 300; fm = np.clip((hb - np.arange(hb)) / 120, 0, 1)[:, None, None].astype(np.float32)   # chin at the top edge

    def gen():
        for fr in frames_video(P("IMG_7832.mov"), 0, 5.7):
            fr = fr.copy(); band = Image.fromarray(fr[:hb]).filter(ImageFilter.GaussianBlur(45))
            fr[:hb] = (np.asarray(band, np.float32) * fm + fr[:hb].astype(np.float32) * (1 - fm)).astype(np.uint8)
            yield fr
    render(5, gen(), [(0, 99, done(ov))])


def greedy(text, f, width):
    out, line = [], ""
    for w in text.split():
        t = (line + " " + w).strip()
        if f.getlength(t) / S <= width or not line: line = t
        else: out.append(line); line = w
    return out + [line]


def st6():
    """brachioplasty ДО / ПОСЛЕ: ПОСЛЕ on top (the result, then the scar with a pan along it), ДО marking below — static"""
    fh, fp = mont(44, BOLD), mont(TXT, THIN)
    head, dh = canvas()
    y = put(dh, wrap("А ЕЩЁ ПОКАЖУ ВАМ НЕ ТОЛЬКО\nРУБЦЫ ПОСЛЕ БРАХИОПЛАСТИКИ,", fh, W - 2 * X), fh, 44, 1.12, X, TOP) + 14
    y = int(put(dh, wrap("но и отзыв моей пациентки", fp, W - 2 * X), fp, TXT, 1.32, X, y, col=POWDER)) + 30
    bh = (BOT - y - 20) // 2; bw = W - 2 * X
    A = (X, y, W - X, y + bh); B = (X, y + bh + 20, W - X, y + 2 * bh + 20)
    pa = photo("IMG_3121.JPG"); pb = photo("IMG_3122.JPG"); pb = blur_region(pb, (1740, 250, 2148, 1500), 40, 45)   # her ear / cheek
    do = photo("IMG_3120.JPG"); wh = int(do.width * bh / bw); t0 = int(do.height * 0.30)
    dtile = np.asarray(do.resize((bw, bh), Image.LANCZOS, box=(0, t0, do.width, t0 + wh))).astype(np.float32)
    tags, tg = canvas(); pill(tg, A[0] + 20, A[1] + 20, "ПОСЛЕ · ПОЧТИ 3 ГОДА", size=24); pill(tg, B[0] + 20, B[1] + 20, "ДО", size=24)
    static = np.asarray(Image.alpha_composite(Image.alpha_composite(Image.alpha_composite(done(head), border(A)), border(B)),
                                              done(tags))).astype(np.float32) / 255
    m = box_mask(bw, bh)
    base = np.zeros((H, W, 3), np.float32) + np.array(BG, np.float32); base = layer(base, dtile, B, m)

    def win(ph, top):
        wh = int(ph.width * bh / bw); top = min(max(0, top), ph.height - wh)
        return np.asarray(ph.resize((bw, bh), Image.BICUBIC, box=(0, top, ph.width, top + wh))).astype(np.float32)
    each, xf = 4.5, 0.6; n = int(round(each * FPS)); nx = int(round(xf * FPS))

    def gen():
        for k in range(2):
            for j in range(n):
                u = j / n
                t = ease((j - (n - nx) + 1) / (nx + 1)) if (k == 0 and j >= n - nx) else 0.0
                a = win(pa, pa.height * (0.20 + 0.10 * u)) if k == 0 else win(pb, pb.height * (0.02 + 0.45 * u))
                if t > 0: a = a * (1 - t) + win(pb, pb.height * 0.02) * t
                fr = layer(base.copy(), a, A, m)
                fr = fr * (1 - static[..., 3:]) + static[..., :3] * 255 * static[..., 3:]
                yield fr.clip(0, 255).astype(np.uint8)
    render(6, gen(), [])


def st7():
    """her review without the chat background: the key line as the headline, the rest under it; the arm (ПОСЛЕ) fades in below"""
    base = Image.new("RGB", (W, H), BG)
    arm = photo("IMG_3121.JPG").resize((W, W), Image.LANCZOS)
    a = np.asarray(arm).astype(np.float32); ys = np.arange(W, dtype=np.float32)[:, None, None]
    k = np.clip((ys - 0) / 420, 0, 1) * 0.9
    y0 = H - W; bg = np.asarray(base).astype(np.float32)
    bg[y0:] = bg[y0:] * (1 - k) + a * k; base = Image.fromarray(bg.clip(0, 255).astype(np.uint8))
    im, dr = canvas(); fh, fp = mont(46, BOLD), mont(34, THIN)
    y = pill(dr, X, TOP, "ОТЗЫВ ПАЦИЕНТКИ") + 30
    hr = wrap("«Я не стесняюсь ходить\nс этими шрамами и спокойно\nоголяю руки, я стеснялась\nходить с такими обвисшими\nруками. Кто не был в моей\nситуации, и не поймёт»", fh, W - 2 * X)
    y = put(dr, hr, fh, 46, 1.14, X, y) + 30
    rows = greedy(REVIEW[1], fp, W - 2 * X)
    shade(im, (-100, y - 40, W + 100, y + lines_h(rows, 34, 1.36) + 60), 0.5, 80)
    put(dr, rows, fp, 34, 1.36, X, y)
    print("review ends at", round(y + lines_h(rows, 34, 1.36)))
    picture(7, base, done(im))


for n, f in [(1, st1), (2, st2), (3, st3), (4, st4), (5, st5), (6, st6), (7, st7)]:
    if not ONLY or n in ONLY: f()
