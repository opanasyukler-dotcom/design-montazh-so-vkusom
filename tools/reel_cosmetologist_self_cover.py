"""Covers for the «личный выбор врача-косметолога» reel: the main one + three alternative headlines.

usage: python3 reel_cosmetologist_self_cover.py FRAME.jpg MAT_DIR OUT_PREFIX
FRAME.jpg: a 1080x1920 still of the doctor (take 2). Text sits inside the 3:4 grid crop (y 240..1680).
"""
import sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from fontTools.ttLib import TTFont

FRAME, MAT, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NEXA = os.path.join(MAT, "Nexa-ExtraLight.ttf")
NYGHT = os.path.join(MAT, "NyghtSerif-Regular.ttf")
FORUM = os.path.join(ROOT, "fonts", "Forum-Regular.ttf")
W, H = 1080, 1920
DARK, BROWN, ROSE, BLUSH = (47, 6, 0), (130, 93, 77), (197, 162, 156), (247, 223, 221)
CMAP = {p: set(TTFont(p).getBestCmap()) for p in (NEXA, NYGHT, FORUM)}


def text_img(s, path, size, color, track=0):
    f, fb = ImageFont.truetype(path, size), ImageFont.truetype(FORUM, size)
    asc, desc = f.getmetrics(); h = asc + desc + size // 6
    parts, x = [], 0.0
    for c in s:
        fo = f if (ord(c) in CMAP[path] or c == " ") else fb
        parts.append((x, c, fo)); x += fo.getlength(c) + track
    im = Image.new("RGBA", (int(x - track) + 8, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for x0, c, fo in parts: d.text((x0 + 4, 0), c, font=fo, fill=color)
    return im


def fit(s, path, maxw, size, color, track=0):
    im = text_img(s, path, size, color, track)
    while im.width > maxw: size -= 2; im = text_img(s, path, size, color, track)
    return im


def base():
    im = Image.open(FRAME).convert("RGB")
    z = 1.06; cw, ch = W / z, H / z
    im = im.resize((W, H), Image.LANCZOS, box=(max(0, min(480 - cw / 2, W - cw)), 0, max(0, min(480 - cw / 2, W - cw)) + cw, ch)).convert("RGBA")
    yy = np.linspace(0, 1, H)[:, None]
    a = np.clip((yy - 0.33) / 0.19, 0, 1) ** 1.2 * 0.95
    veil = np.zeros((H, W, 4), np.uint8); veil[..., :3] = BLUSH; veil[..., 3] = (a * 255).astype(np.uint8).repeat(W, 1)
    return Image.alpha_composite(im, Image.fromarray(veil))


def stack(lines, y, gap=8):
    im = base()
    for l in lines:
        if isinstance(l, int): y += l; continue
        im.alpha_composite(l, ((W - l.width) // 2, y)); y += l.height + gap
    return im


SUB = text_img("4 пункта моего ухода как врача-косметолога", NEXA, 38, BROWN, 1)
covers = {
    "main": stack([text_img("Я ПРИНЯЛА", NEXA, 52, BROWN, 8),
                   text_img("10 000+", NYGHT, 250, DARK),
                   fit("ПАЦИЕНТОВ.", NYGHT, 900, 104, DARK), 10,
                   text_img("ВОТ ЧТО ДЕЛАЮ СЕБЕ", NEXA, 56, DARK, 6), 22, SUB], 960),
    "alt1": stack([fit("ЧТО ВРАЧ-КОСМЕТОЛОГ", NYGHT, 940, 100, DARK),
                   fit("ДЕЛАЕТ СО СВОИМ", NYGHT, 940, 100, DARK),
                   fit("ЛИЦОМ?", NYGHT, 940, 130, BROWN), 24, SUB], 1060),
    "alt2": stack([text_img("ЕСЛИ БЫ Я ВЫБИРАЛА", NEXA, 56, BROWN, 6), 6,
                   fit("ТОЛЬКО 4 ПРОЦЕДУРЫ", NYGHT, 940, 104, DARK),
                   fit("ДЛЯ СЕБЯ…", NYGHT, 940, 104, DARK), 24, SUB], 1080),
    "alt3": stack([text_img("10 000 ПАЦИЕНТОВ СПУСТЯ.", NEXA, 50, BROWN, 6), 6,
                   fit("МОЙ ЛИЧНЫЙ", NYGHT, 940, 120, DARK),
                   fit("ВЫБОР ПРОЦЕДУР", NYGHT, 940, 104, DARK), 24, SUB], 1080),
}
for k, im in covers.items():
    im.convert("RGB").save(f"{OUT}_{k}.jpg", quality=93)
    print("saved", f"{OUT}_{k}.jpg")
