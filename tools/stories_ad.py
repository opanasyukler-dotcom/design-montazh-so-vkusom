"""5 stories 9:16 «А вы бы догадались?» — breast augmentation with her own fat (Drive folder 1qPZkKSzJBiQBFqKjoVeM0fsq4kAwHqI9).
Her face is blurred to the neck (the shoulders open) and the tattoo under her collarbone, by anon_ad.py. Calm look: milk text, the brand's powder-pink accents, thin lines, slow push-ins; silent (no music). Her nipples carry the clinic's
stickers, the briefs are opaque. Every text static from the first frame, inside y 270–1600.
1 — «А вы бы догадались…»: straight from the result, the turn after the operation (IMG_4846 0–7 s), opening out from a close-up,
    the «ПОСЛЕ» pill;
2 — ДО (a pill): the turn IMG_4306 15–29 s; in profile the frame stops and pushes in on the breast, a thin line along the upper pole;
3 — ДО/ПОСЛЕ slider, the body cut out (neck to knees) on a light panel, aligned at the shoulders: three-quarter (IMG_4294 | IMG_4833), then profile (IMG_4298 | IMG_4836), the same scale; «Ранний результат»;
4 — the result in motion («ПОСЛЕ»): IMG_4845 (front, close) then IMG_4846's right profile and the turn back, slow push-in, dissolves;
5 — the poll slide (a still 05.jpg) on the operating-room photo from our chat (IMG_9779.jpg), room for the poll sticker, the «ТЕСТ» note.

usage: python3 stories_ad.py UP_DIR OUT_DIR [story numbers]
(UP_DIR: anon_ad.py output — IMG_4306/4845/4846.MP4 and IMG_*.png; its parent: IMG_9779.jpg, jpg/IMG_*.png (the photos
unblurred, for the cut-out mask only), fill.json / fill2.json ({}))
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
    """silence (no music, as asked); a silent track so the story plays everywhere"""
    out = os.path.join(F.TMP, f"m{n}.m4a")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", f"{total}",
                    "-c:a", "aac", "-b:a", "128k", out], check=True)
    return out


def zoom(fr, z, cx=W / 2, cy=H / 2):
    if z <= 1.0001: return fr
    cw, ch = W / z, H / z; x0 = min(max(0, cx - cw / 2), W - cw); y0 = min(max(0, cy - ch / 2), H - ch)
    return np.asarray(Image.fromarray(fr).resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch)))


def ease(t): t = min(1, max(0, t)); return t * t * (3 - 2 * t)


def pill(d, x, y, txt, anchor="l", size=28, dark=False):
    ft = mont(size, BOLD); tw = ft.getlength(txt) / S; pw, ph = tw + 48, size + 26
    x0 = x if anchor == "l" else (x - pw / 2 if anchor == "c" else x - pw)
    d.rounded_rectangle((x0 * S, y * S, (x0 + pw) * S, (y + ph) * S), ph / 2 * S, fill=(NAVY if dark else POWDER) + (255,))
    d.text(((x0 + pw / 2) * S, (y + ph / 2) * S), txt, font=ft, fill=(MILK if dark else NAVY) + (255,), anchor="mm")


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
def with_pill(ov, txt):
    ov = ov.convert("RGBA"); lab, dr = canvas(); pill(dr, X, TOP, txt); ov.alpha_composite(done(lab)); return ov


def st1():
    """straight from the result: the turn after the operation (IMG_4846 0–7 s), opening out from a close-up; the «ПОСЛЕ» pill"""
    b = 7.0

    def gen():
        for i, fr in enumerate(frames("4846", 0.0, b)):
            t = i / FPS; yield zoom(fr, 1.0 + 0.22 * (1 - ease(t / 2.6)), 560, 620)
    ov = block("А вы бы догадались, что эта грудь после пластической операции?",
               "Сегодня покажу вам, как может выглядеть\nувеличение груди собственным жиром", 54)
    render(1, gen(), music(1, b, 0.0), with_pill(ov, "ПОСЛЕ"))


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
    ov = with_pill(ov, "ДО")
    render(2, gen(), music(2, b - a + hold, 6.0), ov)


# ------------------------------------------------------------------ 3
def sticker(img):
    """the nipple sticker's centre: the navy disc (blue clearly above red and green)"""
    a = np.asarray(img.resize((270, 480))).astype(np.int16)
    m = (a[..., 2] > a[..., 0] + 25) & (a[..., 2] > a[..., 1] + 10) & (a[..., 2] > 60)
    m[:80] = False
    ys, xs = np.nonzero(m); return xs, ys


PY, PH = 0, 1920                                                           # the body fills the whole screen, neck at the top, knees at the bottom
# per pair, in the ДО photo's 1080x1920 coords: the window from the base of the neck (just above the shoulders) to below the knees,
# the body centre; the ПОСЛЕ photo is shifted onto it so the shoulders (and the knees) line up — the scale of both shoots is the
# same (shoulder width 435 / 440 px, shoulder-to-knee 1290 / 1290 px in three-quarter; shoulder-to-knee 1255 / 1280 in profile)
GEOM = {"34": dict(top=200, bot=1560, cx=495, dx=23, dy=-40, k=1.0), "pr": dict(top=165, bot=1470, cx=545, dx=-10, dy=60, k=1.02)}
# the black briefs of IMG_4836 meet the black backdrop at the buttock and the front of the hip: the body outline there by hand
SEAL = {"4836": [[(420, 885), (525, 885), (525, 1012), (377, 1006), (388, 975), (398, 930)],
                 [(625, 958), (724, 972), (713, 1040), (696, 1092), (625, 1092)]]}
BG0, BG1 = (0, 0, 0), (0, 0, 0)                                            # black, one with the rest of the screen


def matte(im, name, colours=None):
    """the body cut out of the black backdrop: brightness, the holes filled (the black briefs inside the skin), the largest
    component only, the hand seals, a soft edge; the edge colours taken from inside (no dark fringe)"""
    import cv2
    a = np.asarray(im).astype(np.float32); lum = a.max(2)
    if colours is not None: a = np.asarray(colours).astype(np.float32)     # the cut from the original, the colours anonymised
    h, w = lum.shape; bg = float(np.median(np.concatenate([lum[h // 10:h * 3 // 4, :w // 18].ravel(), lum[h // 10:h * 3 // 4, -w // 18:].ravel()])))
    hard = (lum > bg + 32).astype(np.uint8); print(name, "backdrop", round(bg))
    n, lab, st, _ = cv2.connectedComponentsWithStats(hard)
    big = 1 + int(np.argmax(st[1:, 4])); body = (lab == big).astype(np.uint8)
    for poly in SEAL.get(name, []): cv2.fillPoly(body, [np.int32([(x * im.width / W, y * im.height / H) for x, y in poly])], 1)
    ff = body.copy(); mask = np.zeros((ff.shape[0] + 2, ff.shape[1] + 2), np.uint8)
    for x, y in [(x, y) for x in range(0, w, 8) for y in (0, h - 1)] + [(x, y) for y in range(0, h, 8) for x in (0, w - 1)]:
        if ff[y, x] == 0: cv2.floodFill(ff, mask, (x, y), 2)             # the backdrop reached from every edge
    body = np.where(ff == 2, 0, 1).astype(np.float32)                      # holes inside the silhouette filled
    soft = np.clip((lum - bg - 12) / 40, 0, 1)
    al = np.where(body > 0, np.maximum(soft, (cv2.erode(body, np.ones((5, 5), np.uint8)) > 0) * 1.0), 0)
    al = cv2.GaussianBlur(al.astype(np.float32), (0, 0), 1.2)
    core = (al > 0.95).astype(np.float32)
    num = cv2.GaussianBlur(a * core[..., None], (0, 0), 6); den = cv2.GaussianBlur(core, (0, 0), 6)[..., None]
    fill = num / np.maximum(den, 1e-3); a = np.where((al < 0.95)[..., None] & (den > 0.02), fill, a)
    return np.dstack([a, al * 255]).clip(0, 255).astype(np.uint8)


def framed(name, g, after):
    """the cut-out body in the panel (W x PH, RGBA float): the window of GEOM (shifted by dx/dy for the ПОСЛЕ photo) scaled to PH"""
    im = Image.open(os.path.join(F.SRC, f"IMG_{name}.png")).convert("RGB")
    orig = Image.open(os.path.join(F.SRC, "..", "jpg", f"IMG_{name}.png")).convert("RGB").resize(im.size, Image.LANCZOS)
    rgba = Image.fromarray(matte(orig, name, im), "RGBA"); pad = 700
    big = Image.new("RGBA", (rgba.width + 2 * pad, rgba.height + 2 * pad), (0, 0, 0, 0)); big.paste(rgba, (pad, pad))
    z = g["k"] if after else 1.0; hh = (g["bot"] - g["top"]) * z; ww = W * hh / PH
    cx, top = g["cx"] + (g["dx"] if after else 0), g["top"] + (g["dy"] if after else 0)
    box = (cx - ww / 2 + pad, top + pad, cx + ww / 2 + pad, top + hh + pad)
    return np.asarray(big.resize((W, PH), Image.LANCZOS, box=box)).astype(np.float32)


def backdrop():
    t = np.linspace(0, 1, PH)[:, None, None]
    return np.broadcast_to(np.float32(BG0) * (1 - t) + np.float32(BG1) * t, (PH, W, 3)).astype(np.float32)


def slider(before, after, x):
    """ДО left of the divider at x, ПОСЛЕ right of it, both cut out on black; a thin milk line with a round handle"""
    f = np.where((np.arange(W) < x)[None, :, None], before, after); al = f[..., 3:] / 255
    f = backdrop() * (1 - al) + f[..., :3] * al
    im = Image.fromarray(f.clip(0, 255).astype(np.uint8)).convert("RGBA"); ov = Image.new("RGBA", (W * 2, PH * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    if 2 < x < W - 2:
        d.line((x * 2, 0, x * 2, PH * 2), fill=MILK + (230,), width=5)
        cy = PH; r = 34; d.ellipse((x * 2 - r * 2, cy - r * 2, x * 2 + r * 2, cy + r * 2), fill=MILK + (245,))
        for sgn in (-1, 1):
            tx = x * 2 + sgn * 26; d.polygon([(tx + sgn * 14, cy), (tx - sgn * 4, cy - 16), (tx - sgn * 4, cy + 16)], fill=NAVY + (255,))
    im.alpha_composite(ov.resize((W, PH), Image.LANCZOS)); return np.asarray(im.convert("RGB")).astype(np.float32)


_y = np.arange(H, dtype=np.float32)
SHADE = (1 - 0.72 * np.clip((_y - 1050) / 300, 0, 1))[:, None, None]                     # darker under the texts at the bottom


def st3():
    """ДО/ПОСЛЕ slider, the body cut out from the neck to the knees filling the whole black screen, aligned at the shoulders: three-quarter (IMG_4294 | IMG_4833), then profile (IMG_4298 | IMG_4836); the divider sweeps from
    all-ДО to all-ПОСЛЕ, comes back to the middle and rests; a dissolve between the pairs"""
    txt, dr = canvas(); fh, fs, fn = mont(46, BOLD), mont(36, THIN), mont(28, THIN)
    hr = wrap("ПОСМОТРИТЕ, КАК ДЕЛИКАТНО\nМОЖНО ИЗМЕНИТЬ ФОРМУ ГРУДИ", fh, W - 2 * X)
    sr = wrap("Добавить наполненности, сохранив\nестественные пропорции фигуры", fs, W - 2 * X)
    y = BOT - lines_h(hr, 46, 1.14) - 10 - lines_h(sr, 36, 1.3) - 16 - 38               # the texts low, over the thighs: the breast stays clear
    y = put(dr, hr, fh, 46, 1.14, W / 2, y, "c", MILK) + 10
    y = put(dr, sr, fs, 36, 1.3, W / 2, y, "c", MILK) + 16
    put(dr, ["Ранний результат"], fn, 28, 1.2, W / 2, y, "c", POWDER)
    pill(dr, X, TOP, "ДО"); pill(dr, W - X, TOP, "ПОСЛЕ", "r")
    o = np.asarray(done(txt)).astype(np.float32) / 255; oa, orgb = o[..., 3:], o[..., :3] * 255
    pairs = [(framed("4294", GEOM["34"], False), framed("4833", GEOM["34"], True)),
             (framed("4298", GEOM["pr"], False), framed("4836", GEOM["pr"], True))]
    keys = [(0, W), (0.7, W), (2.6, 0), (3.2, 0), (4.4, W / 2), (5.3, W / 2)]   # (s, divider x)
    each, xf = keys[-1][0], 0.5

    def page(pi, t):
        x = np.interp(t, [k[0] for k in keys], [k[1] for k in keys])
        k = np.searchsorted([k[0] for k in keys], t)
        if 0 < k < len(keys):                                                  # eased between the keys
            (t0, x0), (t1, x1) = keys[k - 1], keys[k]; x = x0 + (x1 - x0) * ease((t - t0) / (t1 - t0))
        fr = np.zeros((H, W, 3), np.float32); fr[PY:PY + PH] = slider(*pairs[pi], x); fr *= SHADE
        return fr * (1 - oa) + orgb * oa

    def gen():
        n = int(each * FPS); m = int(xf * FPS)
        for i in range(n): yield page(0, i / FPS).astype(np.uint8)
        a, b = page(0, each), page(1, 0)
        for i in range(m): k = (i + 1) / (m + 1); yield (a * (1 - k) + b * k).astype(np.uint8)
        for i in range(n): yield page(1, i / FPS).astype(np.uint8)
        for i in range(int(0.6 * FPS)): yield page(1, each).astype(np.uint8)
    Image.fromarray(page(1, 4.0).astype(np.uint8)).save(os.path.join(F.OUT, "03_frame.jpg"), quality=92)
    render(3, gen(), music(3, 2 * each + xf + 0.6, 20.0), Image.new("RGBA", (W, H), (0, 0, 0, 0)))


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
    """the poll slide on the cover photo from our chat: Anna Romanovna in the operating room (IMG_9779.jpg, beside UP_DIR), her face
    in the upper part; the poll sticker goes over the gown in the middle, the text in the lower part"""
    ph = Image.open(os.path.join(F.SRC, "..", "IMG_9779.jpg")).convert("RGB")
    sc = H / ph.height; ph = ph.resize((int(ph.width * sc), H), Image.LANCZOS)
    base = ph.crop((ph.width - W, 0, ph.width, H))                                  # right-aligned: the drapes at the left edge out
    im, dr = canvas(); fh, fs, fn = mont(50, BOLD), mont(36, THIN), mont(30, THIN)
    hr = wrap("А КАКУЮ ГРУДЬ\nВЫ БЫ ХОТЕЛИ ДЛЯ СЕБЯ?", fh, W - 2 * X)
    qr = wrap("Максимально естественную, чтобы никто\nдаже не догадался об операции?\nИли всё-таки с более выраженным\n"
              "объёмом и наполненным декольте?", fs, W - 2 * X)
    nr = wrap("Не знаете, что вам больше подойдёт:\nлипофилинг или импланты? В актуальном\n«ТЕСТ» можно подробнее разобраться\nв этом вопросе", fn, W - 2 * X)
    hgt = lines_h(hr, 50, 1.14) + 16 + lines_h(qr, 36, 1.32) + 34 + lines_h(nr, 30, 1.3); y = BOT - hgt
    F.shade(im, (-100, y - 120, W + 100, H + 100), 0.8, 90)
    y = put(dr, hr, fh, 50, 1.14, W / 2, y, "c", MILK) + 16
    y = put(dr, qr, fs, 36, 1.32, W / 2, y, "c", MILK) + 14
    dr.line(((W / 2 - 45) * S, (y + 4) * S, (W / 2 + 45) * S, (y + 4) * S), fill=POWDER + (255,), width=2 * S); y += 20
    put(dr, nr, fn, 30, 1.3, W / 2, y, "c", MILK)
    print("text from", int(BOT - hgt), "- the poll sticker above it, over the gown")
    out = base.convert("RGBA"); out.alpha_composite(done(im))
    p = os.path.join(F.OUT, "05.jpg"); out.convert("RGB").save(p, quality=95, subsampling=0); print("done 5", p)


if __name__ == "__main__":
    for n, f in [(1, st1), (2, st2), (3, st3), (4, st4), (5, st5)]:
        if not F.ONLY or n in F.ONLY: f()
