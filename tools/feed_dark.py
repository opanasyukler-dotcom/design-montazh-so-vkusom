"""Dark-aesthetic feed demo: 9 posts (1080x1440, 3:4) + dark Instagram profile mock-up.

Low-key grade on her own photos: crushed shadows, muted warm-olive colour, deep vignette, grain.
Typography: Inter Tight (tracking -1%) + Playfair Display Italic accent.
Usage: python3 tools/feed_dark.py <out_dir>
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(R, "fonts", "user")
W, H = 1080, 1440
MILK = (236, 228, 216); ROSE = (189, 153, 154); INK = (18, 16, 15); GREY = (150, 142, 134)


def tight(size, w=500):
    f = ImageFont.truetype(os.path.join(F, "InterTight-Variable.ttf"), size)
    f.set_variation_by_axes([w]); return f


def play(size, w=400):
    f = ImageFont.truetype(os.path.join(F, "PlayfairDisplay-Italic-Variable.ttf"), size)
    f.set_variation_by_axes([w]); return f


def tracked(d, x, y, text, f, fill, track=-0.01, anchor="l"):
    sp = f.size * track
    tw = sum(d.textlength(c, font=f) + sp for c in text) - sp
    if anchor == "m": x -= tw / 2
    for c in text:
        d.text((x, y), c, font=f, fill=fill, anchor="ls"); x += d.textlength(c, font=f) + sp
    return tw


def crop(p, box=(0, 0, 1, 1), fx=0.5, fy=0.5):
    im = ImageOps.exif_transpose(Image.open(os.path.join(R, p))).convert("RGB")
    w, h = im.size; im = im.crop((int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h)))
    w, h = im.size; t = 3 / 4
    if w / h > t: nw = int(h * t); x = int((w - nw) * fx); im = im.crop((x, 0, x + nw, h))
    else: nh = int(w / t); y = int((h - nh) * fy); im = im.crop((0, y, w, y + nh))
    return im.resize((W, H), Image.LANCZOS)


def dark(im, sat=0.35, bw=False, gamma=1.45, gain=0.86, seed=0, vig=0.55):
    a = np.asarray(im).astype(np.float32) / 255
    lum = (a @ np.array([0.299, 0.587, 0.114], np.float32))[..., None]
    a = lum + (a - lum) * (0.0 if bw else sat)
    a = np.clip(a, 0, 1) ** gamma * gain                      # crush + pull highlights down
    a = a * np.array([1.0, 0.965, 0.89], np.float32)            # warm olive / tobacco cast
    a = 0.035 + a * 0.965                                        # slightly lifted, matte blacks
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H * 0.45) / (H * 0.62)) ** 2)
    a *= (1 - vig * np.clip(r - 0.35, 0, 1) ** 1.6)[..., None]
    g = np.random.default_rng(seed).normal(0, 0.022, (H, W, 1)).astype(np.float32)
    return Image.fromarray((np.clip(a + g, 0, 1) * 255).astype(np.uint8))


def caption(im, small, accent, y=1300):
    d = ImageDraw.Draw(im)
    tracked(d, W / 2, y - 62, small.upper(), tight(44, 500), MILK, anchor="m")
    d.text((W / 2, y + 8), accent, font=play(64), fill=ROSE, anchor="ms")
    return im


def text_tile(out, seed=0):
    a = np.full((H, W, 3), INK, np.float32) / 255
    a += np.random.default_rng(seed).normal(0, 0.018, (H, W, 1))
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    tracked(d, 90, 120, "@MCG.VA", tight(26, 500), GREY, track=0.12)
    tracked(d, 90, 640, "МАТЕРИНСТВО", tight(112, 500), MILK)
    d.text((92, 760), "это не про ребёнка", font=play(84), fill=ROSE, anchor="ls")
    d.line((92, 1250, 230, 1250), fill=ROSE, width=2)
    tracked(d, 90, 1320, "REELS", tight(26, 500), GREY, track=0.12)
    im.save(out, quality=93)


def mockup(posts, avatar, out):
    PW = 1179; cell = (PW - 4) // 3; chh = round(cell * 4 / 3); top = 830
    PH = top + 3 * chh + 4 + 40; BG = (0, 0, 0); FG = (245, 245, 245); SUB = (168, 168, 168)
    cv = Image.new("RGB", (PW, PH), BG); d = ImageDraw.Draw(cv)
    tf = lambda s, w=400: tight(s, w)
    d.text((PW / 2, 90), "mcg.va", font=tf(42, 600), fill=FG, anchor="ms")
    av = avatar.resize((230, 230)); m = Image.new("L", (230, 230), 0); ImageDraw.Draw(m).ellipse((0, 0, 229, 229), fill=255)
    d.ellipse((52, 142, 297, 387), outline=ROSE, width=4); cv.paste(av, (60, 150), m)
    for i, (n, l) in enumerate((("000", "публикаций"), ("0 000", "подписчиков"), ("000", "подписок"))):
        x = 470 + i * 240
        d.text((x, 250), n, font=tf(40, 600), fill=FG, anchor="ms"); d.text((x, 296), l, font=tf(28), fill=FG, anchor="ms")
    d.text((60, 440), "Валерия · мама Агаты", font=tf(32, 600), fill=FG, anchor="ls")
    for i, l in enumerate(("контент-креатор в декрете", "материнство без глянца")):
        d.text((60, 488 + i * 44), l, font=tf(30), fill=FG, anchor="ls")
    for i, lab in enumerate(("роды", "день", "ИВ", "контент", "мы")):
        cx = 120 + i * 230
        d.ellipse((cx - 72, 588, cx + 72, 732), outline=(70, 66, 62), width=3)
        d.ellipse((cx - 64, 596, cx + 64, 724), fill=(26, 23, 22))
        d.text((cx, 682), {"роды": "р", "день": "д", "ИВ": "ив", "контент": "к", "мы": "м"}[lab], font=play(60), fill=ROSE, anchor="ms")
        d.text((cx, 776), lab, font=tf(26), fill=FG, anchor="ms")
    for k, p in enumerate(posts):
        r, c = divmod(k, 3); im = Image.open(p).convert("RGB").resize((cell, chh), Image.LANCZOS)
        cv.paste(im, (c * (cell + 2), top + r * (chh + 2)))
    cv.save(out, quality=92)


if __name__ == "__main__":
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    o = lambda n: os.path.join(out, f"post_{n}.jpg")
    # row 1 — portrait / text / child
    dark(crop("reels/carousel_depressiya/slide_08.jpg", (0.0, 0.0, 1, 0.7)), sat=0.25, seed=1).save(o(1), quality=93)
    text_tile(o(2), seed=2)
    dark(crop("reels/feed_grid/post_3.jpg"), bw=True, seed=3).save(o(3), quality=93)
    # row 2 — detail / hero portrait with title / detail
    dark(crop("reels/feed_grid/post_1.jpg", fx=0.5), sat=0.3, seed=4, gamma=1.6).save(o(4), quality=93)
    caption(dark(crop("reels/znakomstvo/cover.jpg", (0, 0.0, 1, 0.655)), sat=0.3, seed=5, vig=0.4), "давайте", "знакомиться", y=250).save(o(5), quality=93)
    dark(crop("coffee_mug_retouched.jpg"), sat=0.3, seed=6, gamma=1.6).save(o(6), quality=93)
    # row 3 — child with me / b&w portrait / pregnancy
    dark(crop("reels/feed_grid/post_5.jpg"), sat=0.25, seed=7).save(o(7), quality=93)
    dark(crop("reels/carousel_depressiya/slide_01.jpg", (0.0, 0.0, 1, 0.7), fx=0.55), bw=True, seed=8).save(o(8), quality=93)
    dark(crop("reels/feed_pinstyle/covers/s1_r4c3.jpg", (0, 0, 1, 0.62)), bw=True, seed=9).save(o(9), quality=93)
    av = dark(crop("reels/znakomstvo/cover.jpg", (0.25, 0.12, 0.75, 0.47)), sat=0.3, seed=10, vig=0.2).resize((230, 307)).crop((0, 20, 230, 250))
    mockup([o(i) for i in range(1, 10)], av, os.path.join(out, "profile_dark.jpg")); print("ok")
