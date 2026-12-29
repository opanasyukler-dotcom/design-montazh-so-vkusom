"""5 stories 9:16 «А вы бы догадались?» — breast augmentation with her own fat (Drive folder 1qPZkKSzJBiQBFqKjoVeM0fsq4kAwHqI9).
Calm look: milk text, the brand's powder-pink accents, thin lines, slow push-ins; a soft synthesised piano bed (music_soft_piano.py),
no speech. Her face and the tattoo under her collarbone are blurred beforehand by anon_ad.py; her nipples carry the clinic's
stickers, the briefs are opaque. Every text static from the first frame, inside y 270–1600.
1 — «А вы бы догадались…»: the surgeon's hands with the marker (IMG_4307 0–4 s), dissolving into the turn after the operation
    (IMG_4846 0–6.5 s), which opens out from a close-up;
2 — ДО (a pill): the turn IMG_4306 15–29 s; in profile the frame stops and pushes in on the breast, a thin line along the upper pole;
3 — ДО | ПОСЛЕ collages on black: three-quarter (IMG_4294 | IMG_4833), then profile (IMG_4298 | IMG_4836), the same scale,
    aligned at the nipple; «Ранний результат»;
4 — the result in motion: IMG_4845 (front, close) then IMG_4846's right profile and the turn back, slow push-in, dissolves;
5 — the poll slide (a still 05.jpg): IMG_4836 below the text, room for the poll sticker, the «ТЕСТ» note at the bottom.

usage: python3 stories_ad.py UP_DIR OUT_DIR [story numbers]
(UP_DIR: anon_ad.py output — IMG_4306/4307/4845/4846.MP4 and IMG_*.png; its parent: piano.wav, and fill.json / fill2.json ({}))
"""
import os, sys, subprocess
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stories_flr as F  # noqa: E402  (reads UP_DIR OUT_DIR [n] from sys.argv)
from stories_flr import W, H, FPS, X, TOP, BOT, BOLD, THIN, S, mont, wrap, lines_h, put, canvas, done, frames, render  # noqa: E402
from surgeon_style import POWDER, NAVY  # noqa: E402

MILK = (248, 241, 233)


def music(n, total, off=0.0):
    out = os.path.join(F.TMP, f"m{n}.m4a")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{off}", "-i", os.path.join(F.SRC, "..", "piano.wav"), "-t", f"{total}",
                    "-af", f"volume=-6dB,afade=t=in:d=0.6,afade=t=out:st={total - 1.2}:d=1.2", "-ac", "2", "-ar", "48000",
                    "-c:a", "aac", "-b:a", "192k", out], check=True)
    return out


def zoom(fr, z, cx=W / 2, cy=H / 2):
    if z <= 1.0001: return fr
    cw, ch = W / z, H / z; x0 = min(max(0, cx - cw / 2), W - cw); y0 = min(max(0, cy - ch / 2), H - ch)
    return np.asarray(Image.fromarray(fr).resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch)))


def ease(t): t = min(1, max(0, t)); return t * t * (3 - 2 * t)


def pill(d, x, y, txt, anchor="l", size=28):
    ft = mont(size, BOLD); tw = ft.getlength(txt) / S; pw, ph = tw + 48, size + 26
    x0 = x if anchor == "l" else (x - pw / 2 if anchor == "c" else x - pw)
    d.rounded_rectangle((x0 * S, y * S, (x0 + pw) * S, (y + ph) * S), ph / 2 * S, fill=POWDER + (255,))
    d.text(((x0 + pw / 2) * S, (y + ph / 2) * S), txt, font=ft, fill=NAVY + (255,), anchor="mm")


def block(head, sub, hsize=52, ssize=38, upper=True, shade=0.6):
    """the bottom text block, from BOT up: the thin sub line, a short powder rule, the headline"""
    im, dr = canvas(); fh, fs = mont(hsize, BOLD), mont(ssize, THIN)
    sr = wrap(sub, fs, W - 2 * X); hr = wrap(head.upper() if upper else head, fh, W - 2 * X)
    y = BOT - lines_h(sr, ssize, 1.32); sy = y; y -= 34; ry = y + 12; y -= lines_h(hr, hsize, 1.14); hy = y
    F.shade(im, (-100, hy - 150, W + 100, BOT + 140), shade)
    put(dr, hr, fh, hsize, 1.14, X, hy, "l", MILK)
    dr.line((X * S, ry * S, (X + 90) * S, ry * S), fill=POWDER + (255,), width=2 * S)
    put(dr, sr, fs, ssize, 1.32, X, sy, "l", MILK)
    return done(im)


# ------------------------------------------------------------------ 1
def st1():
    a, b, xf = 4.0, 6.5, 0.7                                            # the marker, the turn, the dissolve

    def gen():
        mk = list(frames("4307", 0.0, a))
        n = int(xf * FPS)
        for i, fr in enumerate(mk[:-n]): yield zoom(fr, 1.0 + 0.06 * i / len(mk), 620, 560)
        after = frames("4846", 0.0, b)
        for i, fr in enumerate(after):
            t = i / FPS; z = 1.0 + 0.22 * (1 - ease(t / 2.6))             # opens out from the breast to the whole figure
            g = zoom(fr, z, 560, 620)
            if i < n:
                k = (i + 1) / (n + 1); m = zoom(mk[len(mk) - n + i], 1.06, 620, 560)
                g = (m.astype(np.float32) * (1 - k) + g.astype(np.float32) * k).astype(np.uint8)
            yield g
    ov = block("А вы бы догадались, что эта грудь после пластической операции?",
               "Сегодня покажу вам, как может выглядеть\nувеличение груди собственным жиром", 54)
    render(1, gen(), music(1, a + b - xf, 0.0), ov)


# ------------------------------------------------------------------ 2
UPPER = [(649, 352), (664, 380), (680, 410), (691, 432), (700, 455), (705, 480), (708, 505)]   # the upper pole in profile (18.3 s)


def lines(fr, p):
    """the thin powder line along the upper pole (drawn to fraction p) and its label"""
    im = Image.fromarray(fr).convert("RGBA").resize((W * 2, H * 2)); ov = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    pts = [(x + 16, y) for x, y in UPPER]; L = len(pts) - 1; k = p * L; seg = pts[:int(k) + 1]
    if int(k) < L: f = k - int(k); (x0, y0), (x1, y1) = pts[int(k)], pts[int(k) + 1]; seg.append((x0 + (x1 - x0) * f, y0 + (y1 - y0) * f))
    if len(seg) > 1: d.line([(x * 2, y * 2) for x, y in seg], fill=POWDER + (255,), width=5, joint="curve")
    for x, y in (pts[0], pts[-1]):
        if p > 0.02: d.ellipse(((x - 5) * 2, (y - 5) * 2, (x + 5) * 2, (y + 5) * 2), fill=POWDER + (255,))
    q = min(1, max(0, (p - 0.6) / 0.4))
    if q > 0:
        lx, ly = 770, 400; d.line(((pts[2][0] + 8) * 2, pts[2][1] * 2, (lx - 10) * 2, ly * 2), fill=POWDER + (int(255 * q),), width=3)
        ft = mont(22, THIN); al = int(255 * q)
        d.text((lx * 2, (ly - 28) * 2), "верхний", font=ft, fill=MILK + (al,)); d.text((lx * 2, (ly + 2) * 2), "полюс", font=ft, fill=MILK + (al,))
    im.alpha_composite(ov); return np.asarray(im.convert("RGB").resize((W, H), Image.LANCZOS))


def st2():
    a, t_stop, b, hold = 15.0, 18.3, 29.0, 3.0
    cx, cy, zmax = 700, 520, 1.55

    def gen():
        last = None
        for fr in frames("4306", a, t_stop - a): last = fr; yield fr
        n = int(hold * FPS)
        for i in range(n):
            t = i / FPS; z = 1 + (zmax - 1) * ease(t / 1.1); p = ease((t - 0.9) / 1.4)
            yield zoom(lines(last, p), z, cx, cy)
        for i, fr in enumerate(frames("4306", t_stop, b - t_stop)):
            t = i / FPS; z = 1 + (zmax - 1) * (1 - ease(t / 1.2)); p = 1 - ease(t / 0.5)
            yield zoom(lines(fr, p) if p > 0.01 else fr, z, cx, cy)
    ov = block("Когда хочется немного\nбольше объёма, но при этом\nмаксимально естественную\nгрудь, я рассматриваю\nвозможность липофилинга.",
               "То есть увеличения груди\nсобственной жировой тканью", 44, upper=False)
    ov = ov.convert("RGBA"); lab, dr = canvas(); pill(dr, X, TOP, "ДО"); ov.alpha_composite(done(lab))
    render(2, gen(), music(2, b - a + hold, 6.0), ov)


# ------------------------------------------------------------------ 3
def sticker(img):
    """the nipple sticker's centre: the navy disc (blue clearly above red and green)"""
    a = np.asarray(img.resize((270, 480))).astype(np.int16)
    m = (a[..., 2] > a[..., 0] + 25) & (a[..., 2] > a[..., 1] + 10) & (a[..., 2] > 60)
    m[:80] = False
    ys, xs = np.nonzero(m); return xs, ys


PW, PH, GAP, PY = 524, 1000, 12, 560                                      # the two panels


def panel(name, side_x=None):
    im = Image.open(os.path.join(F.SRC, f"IMG_{name}.png")).convert("RGB")
    xs, ys = sticker(im); ny = float(np.median(ys)) * 4
    cx = side_x if side_x else 540
    box = (cx - PW / 2, ny - 230, cx + PW / 2, ny - 230 + PH)
    return im.crop(tuple(int(round(v)) for v in box)), ny


def collage(pair, label_y):
    im, dr = canvas()
    for i, (name, cx) in enumerate(pair):
        p, ny = panel(name, cx); print(name, "nipple y", ny)
        m = Image.new("L", (PW * S, PH * S), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, PW * S - 1, PH * S - 1), 18 * S, fill=255)
        x = (W - 2 * PW - GAP) // 2 + i * (PW + GAP)
        im.paste(p.resize((PW * S, PH * S), Image.LANCZOS), (x * S, PY * S), m)
        pill(dr, x + PW / 2, label_y, "ДО" if i == 0 else "ПОСЛЕ", "c")
    return im


def st3():
    hold1, xf, hold2 = 4.6, 0.6, 5.6
    txt, dr = canvas(); fh, fs, fn = mont(46, BOLD), mont(36, THIN), mont(28, THIN)
    hr = wrap("ПОСМОТРИТЕ, КАК ДЕЛИКАТНО\nМОЖНО ИЗМЕНИТЬ ФОРМУ ГРУДИ", fh, W - 2 * X)
    y = put(dr, hr, fh, 46, 1.14, W / 2, TOP, "c", MILK) + 10
    put(dr, wrap("Добавить наполненности, сохранив\nестественные пропорции фигуры", fs, W - 2 * X), fs, 36, 1.3, W / 2, y, "c", MILK)
    put(dr, ["Ранний результат"], fn, 28, 1.2, W / 2, PY + PH + 26, "c", POWDER)
    ly = PY + PH - 70
    c1 = collage([("4294", 545), ("4833", 560)], ly); c1.alpha_composite(txt)
    c2 = collage([("4298", 570), ("4836", 555)], ly); c2.alpha_composite(txt)
    bg = np.zeros((H, W, 3), np.float32)

    def flat(c):
        o = np.asarray(done(c)).astype(np.float32) / 255; return bg * (1 - o[..., 3:]) + o[..., :3] * 255 * o[..., 3:]
    f1, f2 = flat(c1), flat(c2)
    Image.fromarray(f1.astype(np.uint8)).save(os.path.join(F.OUT, "03_a.jpg"), quality=92)
    Image.fromarray(f2.astype(np.uint8)).save(os.path.join(F.OUT, "03_b.jpg"), quality=92)

    def gen():
        for _ in range(int(hold1 * FPS)): yield f1.astype(np.uint8)
        n = int(xf * FPS)
        for k in range(n): a = (k + 1) / (n + 1); yield (f1 * (1 - a) + f2 * a).astype(np.uint8)
        for _ in range(int(hold2 * FPS)): yield f2.astype(np.uint8)
    render(3, gen(), music(3, hold1 + xf + hold2, 20.0), Image.new("RGBA", (W, H), (0, 0, 0, 0)))


# ------------------------------------------------------------------ 4
def st4():
    parts, xf = [("4845", 2.6, 5.9, 540, 700), ("4846", 6.2, 8.3, 600, 620), ("4846", 9.4, 11.9, 560, 620)], 0.5
    total = sum(b - a for _, a, b, _, _ in parts) - xf * (len(parts) - 1)

    def gen():
        n, t, prev = int(xf * FPS), 0, None
        for j, (name, a, b, cx, cy) in enumerate(parts):
            cur = [zoom(fr, 1.0 + 0.10 * (t + i / FPS) / total, cx, cy) for i, fr in enumerate(frames(name, a, b - a))]
            if prev is not None:
                for i in range(n): k = (i + 1) / (n + 1); cur[i] = (prev[i].astype(np.float32) * (1 - k) + cur[i].astype(np.float32) * k).astype(np.uint8)
            last = j == len(parts) - 1
            yield from (cur if last else cur[:-n]); prev = None if last else cur[-n:]; t += (b - a) - xf
    ov = block("Мне особенно нравится\nв липофилинге возможность\nполучить очень естественные\nконтуры груди.",
               "Когда хочется добавить объёма,\nно сохранить ощущение своей фигуры", 44, upper=False)
    render(4, gen(), music(4, total, 34.0), ov)


# ------------------------------------------------------------------ 5
def st5():
    """the poll slide: the profile ПОСЛЕ (IMG_4836) from below the blurred band, moved down below the text, black above; room for the poll sticker"""
    ph = Image.open(os.path.join(F.SRC, "IMG_4836.png")).convert("RGB").resize((W, H), Image.LANCZOS)
    base = Image.new("RGB", (W, H), (0, 0, 0)); top, dy = 400, 640                # from below the blurred band (her chin, the tattoo)
    fade = np.clip(np.arange(H - dy) / 220, 0, 1)[:, None, None]
    part = (np.asarray(ph)[top:top + H - dy].astype(np.float32) * fade).astype(np.uint8)
    base.paste(Image.fromarray(part), (0, dy))
    im, dr = canvas(); fh, fs, fn = mont(50, BOLD), mont(36, THIN), mont(30, THIN)
    y = put(dr, wrap("А КАКУЮ ГРУДЬ\nВЫ БЫ ХОТЕЛИ ДЛЯ СЕБЯ?", fh, W - 2 * X), fh, 50, 1.14, W / 2, TOP, "c", MILK) + 16
    y = put(dr, wrap("Максимально естественную, чтобы никто\nдаже не догадался об операции?\nИли всё-таки с более выраженным\n"
                     "объёмом и наполненным декольте?", fs, W - 2 * X), fs, 36, 1.32, W / 2, y, "c", MILK)
    print("text bottom", y)
    nr = wrap("Не знаете, что вам больше подойдёт:\nлипофилинг или импланты? В актуальном\n«ТЕСТ» можно подробнее разобраться\nв этом вопросе", fn, W - 2 * X)
    ny = BOT - lines_h(nr, 30, 1.3)
    F.shade(im, (-100, ny - 60, W + 100, BOT + 120), 0.72, 70)
    put(dr, nr, fn, 30, 1.3, W / 2, ny, "c", MILK)
    print("poll room", int(y) + 40, "-", int(ny) - 40)
    out = base.convert("RGBA"); out.alpha_composite(done(im))
    p = os.path.join(F.OUT, "05.jpg"); out.convert("RGB").save(p, quality=95, subsampling=0); print("done 5", p)


if __name__ == "__main__":
    for n, f in [(1, st1), (2, st2), (3, st3), (4, st4), (5, st5)]:
        if not F.ONLY or n in F.ONLY: f()
