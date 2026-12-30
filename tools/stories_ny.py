"""Новогодняя сторис: портрет Анны Романовны во весь экран, под текстом лёгкое плавное затемнение без границ.

usage: python3 stories_ny.py PHOTO.jpg OUT.jpg
Montserrat Bold для заголовка, Light для текста; золотые искры вместо эмодзи (в шрифте их нет).
Всё рисуется в 2x и уменьшается до 1080x1920.
"""
import os, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

PHOTO, OUT = sys.argv[1:3]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MONT = os.path.join(ROOT, "fonts/Montserrat-VariableFont_wght.ttf")
W, H, S, X, BOT = 1080, 1920, 2, 78, 1610
MILK, POWDER, GOLD, GRAPHITE = (248, 241, 233), (226, 210, 211), (222, 190, 128), (26, 27, 31)
GLUE = {"не", "ни", "и", "а", "но", "в", "во", "с", "со", "к", "ко", "о", "об", "у", "на", "по", "за", "от", "до", "из", "без", "для", "что"}

HEAD = "Мои дорогие,\nс наступающим Новым годом!"
BODY = ["Пусть 2027 год будет щедрым на счастливые моменты, тёплые встречи и исполнение самых заветных желаний.",
        "Спасибо моим пациентам за доверие, а всем вам, за то, что вы здесь, рядом со мной.",
        "Здоровья вам и вашим близким! И пусть в новом году среди всех забот и планов у вас обязательно найдётся время на себя"]


def mont(size, w):
    f = ImageFont.truetype(MONT, size * S); f.set_variation_by_axes([w]); return f


def wrap(text, f, width):
    """greedy lines; a short word (в, и, не …) never ends a line, it moves down with the next word"""
    rows = []
    for para in text.split("\n"):
        line = ""
        for w in para.split():
            t = (line + " " + w).strip()
            if f.getlength(t) / S <= width: line = t
            else:
                ws = line.split()
                if len(ws) > 1 and ws[-1].lower() in GLUE: rows.append(" ".join(ws[:-1])); line = ws[-1] + " " + w
                else: rows.append(line); line = w
        rows.append(line)
    return rows


def sparkle(d, x, y, r, a=255):
    """a four-point gold star with a soft thin cross"""
    x, y, r = x * S, y * S, r * S; k = r * 0.22
    d.polygon([(x, y - r), (x + k, y - k), (x + r, y), (x + k, y + k), (x, y + r), (x - k, y + k), (x - r, y), (x - k, y - k)], fill=GOLD + (a,))


# ---------- the photo: full width, moved up so the face sits above the text
ph = Image.open(PHOTO).convert("RGB")
Z = 1.08                                                                          # a touch closer: the face higher, more air for the text
ph = ph.resize((round(W * Z), round(ph.height * W * Z / ph.width)), Image.LANCZOS)
SHIFT = H - ph.height if ph.height > H else 0                               # the photo reaches the bottom edge: no seam
base = Image.new("RGB", (W, H), GRAPHITE); base.paste(ph, ((W - ph.width) // 2, SHIFT))
a = np.asarray(base).astype(np.float32)
y = np.arange(H, dtype=np.float32)[:, None, None]
t = np.clip((y - 700) / 560, 0, 1); fade = 0.78 * t * t * (3 - 2 * t)                 # a light smooth darkening under the text, no edge
a = a * (1 - fade) + np.float32(GRAPHITE) * fade
im = Image.fromarray(a.clip(0, 255).astype(np.uint8)).convert("RGBA").resize((W * S, H * S), Image.LANCZOS)

# ---------- texts: left-aligned, airy — a small greeting line, a bold headline, short paragraphs with room between them
fg, fh, fb = mont(36, 400), mont(54, 700), mont(34, 300)
gr = ["Мои дорогие,"]
hr = ["С наступающим", "Новым годом!"]
br = [wrap(p, fb, W - 2 * X - 20) for p in BODY]
GL, HL, BL, GAP = 34 * 1.3, 54 * 1.12, 34 * 1.4, 26
total = GL + 8 + len(hr) * HL + 40 + sum(len(r) for r in br) * BL + GAP * (len(br) - 1)
top = BOT - total
ov = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
yy = top
d.text((X * S, yy * S), gr[0], font=fg, fill=MILK + (255,)); yy += GL + 8
for r in hr:
    d.text((X * S, yy * S), r, font=fh, fill=MILK + (255,)); yy += HL
hw = fh.getlength(hr[-1]) / S
sparkle(d, X + hw + 32, yy - HL + 26, 15); sparkle(d, X + hw + 58, yy - HL + 4, 7, 220)   # the ✨
yy += 40
for rows in br:
    for r in rows:
        d.text((X * S, yy * S), r, font=fb, fill=MILK + (255,)); yy += BL
    yy += GAP
last = br[-1][-1]; lw = fb.getlength(last) / S                                              # the 🎄: a small gold pair
sparkle(d, X + lw + 22, yy - GAP - BL + 19, 10); sparkle(d, X + lw + 39, yy - GAP - BL + 4, 5, 220)
sh = Image.new("RGBA", im.size, (10, 10, 14, 0)); sh.putalpha(ov.getchannel("A").filter(ImageFilter.GaussianBlur(9 * S)).point(lambda v: int(v * 0.55)))
im.alpha_composite(sh); im.alpha_composite(ov)
im.convert("RGB").resize((W, H), Image.LANCZOS).save(OUT, quality=94)
print("rows", br, "top", round(top), "end", round(yy - GAP))
