"""Key frames of the studied «card + speaker» Reels style, redrawn in @mcg.va fonts and colours.
Usage: python3 tools/ref_style_frames.py <out_dir>
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(R, "fonts", "user")
W, H = 1080, 1920
CREAM = (245, 239, 230); BEIGE = (222, 208, 191); ROSE = (189, 153, 154); WINE = (116, 52, 63)
CHOC = (89, 65, 57); INK = (38, 35, 35)


def font(name, size, w):
    f = ImageFont.truetype(os.path.join(F, name), size); f.set_variation_by_axes([w]); return f
tight = lambda s, w=500: font("InterTight-Variable.ttf", s, w)
play = lambda s, w=400: font("PlayfairDisplay-Variable.ttf", s, w)
playi = lambda s, w=400: font("PlayfairDisplay-Italic-Variable.ttf", s, w)


def ctext(d, y, t, f, fill, track=-0.01, **kw):
    sp = f.size * track; tw = sum(d.textlength(c, font=f) + sp for c in t) - sp; x = W / 2 - tw / 2
    for c in t:
        d.text((x, y), c, font=f, fill=fill, anchor="ls", **kw); x += d.textlength(c, font=f) + sp


def speaker():
    im = Image.open(os.path.join(R, "reels/rody_ch1_cover.jpg")).convert("RGB").crop((1200, 0, 2415, 2160)).resize((W, H))
    a = np.asarray(im).astype(np.float32) / 255
    a = np.clip(a, 0, 1) ** 1.25 * np.array([1.0, 0.93, 0.85]) * 0.92        # warm, a bit lower-key
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))


def framed(cv, ph, box, r=6):
    x0, y0, x1, y1 = box
    sh = Image.new("L", cv.size, 0); ImageDraw.Draw(sh).rectangle((x0 + 14, y0 + 22, x1 + 14, y1 + 22), fill=120)
    cv.paste(Image.new("RGB", cv.size, INK), (0, 0), sh.filter(ImageFilter.GaussianBlur(18)))
    cv.paste(ph.resize((x1 - x0, y1 - y0)), (x0, y0))


def thumb(sp):  # 4:3 window from the speaker frame
    return sp.crop((140, 470, 1080, 1175))


def f_intro(sp):
    cv = Image.new("RGB", (W, H), BEIGE); d = ImageDraw.Draw(cv)
    for i, l in enumerate(("ЧЕМУ МЕНЯ", "НАУЧИЛ")): ctext(d, 520 + i * 130, l, play(118), WINE)
    ctext(d, 790, "декрет", playi(130), WINE)
    framed(cv, thumb(sp), (290, 900, 790, 1275)); return cv


def f_number(sp):
    cv = sp.copy(); ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    ctext(d, 300, "ДЕКРЕТ", play(150), CREAM + (255,))
    ctext(d, 352, "научил меня", tight(40, 600), WINE + (255,))
    ctext(d, 470, "ПРОСИТЬ", play(150), CREAM + (255,))
    d.text((150, 1000), "1", font=play(420), fill=CREAM + (150,), anchor="ls")     # translucent number beside the face
    ctext(d, 1470, "помощи", playi(150), CREAM + (255,))
    d.line((380, 1500, 700, 1500), fill=WINE + (255,), width=6)
    cv.paste(ov, (0, 0), ov); return cv


def f_list(sp):
    cv = sp.copy(); y0, y1 = 1160, 1500                                         # hard-edged blur band (her trend)
    cv.paste(cv.crop((0, y0, W, y1)).filter(ImageFilter.GaussianBlur(28)), (0, y0))
    d = ImageDraw.Draw(cv)
    hx, hy = 150, 330                                                           # wine heart with one live word
    d.ellipse((hx - 70, hy - 60, hx + 5, hy + 15), fill=WINE); d.ellipse((hx - 5, hy - 60, hx + 70, hy + 15), fill=WINE)
    d.polygon([(hx - 68, hy - 10), (hx + 68, hy - 10), (hx, hy + 75)], fill=WINE)
    d.text((hx, hy - 8), "главное", font=tight(30, 500), fill=CREAM, anchor="ms")
    for i, (t, a) in enumerate((("1. Просить", 255), ("2. Отдыхать", 255), ("3. Не сравни", 110))):
        d.text((120, 1250 + i * 80), t, font=tight(64, 600), fill=CREAM + (a,) if False else tuple(int(c * a / 255 + 60 * (1 - a / 255)) for c in CREAM), anchor="ls")
    return cv


def f_type():
    cv = Image.new("RGB", (W, H), BEIGE); d = ImageDraw.Draw(cv)
    ctext(d, 820, "мне правда", tight(110, 600), BEIGE, stroke_width=3, stroke_fill=CHOC)
    ctext(d, 1060, "ЭТО", play(300, 700), WINE)
    ctext(d, 1190, "помогло", tight(110, 600), BEIGE, stroke_width=3, stroke_fill=CHOC)
    return cv


def f_end(sp):
    cv = Image.new("RGB", (W, H), BEIGE); d = ImageDraw.Draw(cv)
    for i, l in enumerate(("Я БЫ", "СКАЗАЛА СЕБЕ", "ЭТО РАНЬШЕ")): ctext(d, 520 + i * 125, l, play(104), WINE)
    framed(cv, thumb(sp), (290, 860, 790, 1235)); return cv


if __name__ == "__main__":
    out = sys.argv[1]; os.makedirs(out, exist_ok=True); sp = speaker()
    frames = [("1_intro", f_intro(sp)), ("2_number", f_number(sp)), ("3_list", f_list(sp)), ("4_type", f_type()), ("5_end", f_end(sp))]
    for n, im in frames: im.save(os.path.join(out, f"{n}.jpg"), quality=92)
    tw, th = 400, 711; S = Image.new("RGB", (len(frames) * (tw + 30) + 30, th + 130), INK); d = ImageDraw.Draw(S)
    caps = ("интро-карточка", "цифра + заголовок", "сердце-субтитр + список", "текстовая карточка", "финал")
    for i, (n, im) in enumerate(frames):
        x = 30 + i * (tw + 30); m = Image.new("L", (tw, th), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, tw - 1, th - 1), 26, fill=255)
        S.paste(im.resize((tw, th)), (x, 30), m); d.text((x + tw / 2, th + 90), caps[i], font=tight(30, 500), fill=CREAM, anchor="ms")
    S.save(os.path.join(out, "style_sheet.jpg"), quality=92); print("ok")
