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
ph = ph.resize((W, round(ph.height * W / ph.width)), Image.LANCZOS)
SHIFT = H - ph.height if ph.height > H else 0                               # the photo reaches the bottom edge: no seam
base = Image.new("RGB", (W, H), GRAPHITE); base.paste(ph, (0, SHIFT))
a = np.asarray(base).astype(np.float32)
y = np.arange(H, dtype=np.float32)[:, None, None]
t = np.clip((y - 640) / 620, 0, 1); fade = 0.74 * t * t * (3 - 2 * t)                 # a light smooth darkening under the text, no edge
a = a * (1 - fade) + np.float32(GRAPHITE) * fade
im = Image.fromarray(a.clip(0, 255).astype(np.uint8)).convert("RGBA").resize((W * S, H * S), Image.LANCZOS)

# ---------- texts, laid out from the bottom up so they end at BOT
fh, fb = mont(48, 700), mont(36, 300)
hr = wrap(HEAD, fh, W - 2 * X)
br = [wrap(p, fb, W - 2 * X) for p in BODY]
HL, BL, GAP = 48 * 1.18, 36 * 1.34, 22
total = len(hr) * HL + 34 + sum(len(r) for r in br) * BL + GAP * (len(br) - 1)
top = BOT - total
ov = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
yy = top
for r in hr:
    d.text((W / 2 * S, yy * S), r, font=fh, fill=MILK + (255,), anchor="ma"); yy += HL
hw = max(fh.getlength(r) for r in hr) / S
# sparkles by the headline (the ✨) and a thin powder rule under it
sparkle(d, W / 2 + hw / 2 + 26, top + 18, 14); sparkle(d, W / 2 + hw / 2 + 46, top - 4, 7, 220); sparkle(d, W / 2 - hw / 2 - 28, top + HL + 30, 9, 220)
yy += 12; d.line(((W / 2 - 60) * S, yy * S, (W / 2 + 60) * S, yy * S), fill=POWDER + (200,), width=2 * S); yy += 22
for i, rows in enumerate(br):
    for r in rows:
        d.text((W / 2 * S, yy * S), r, font=fb, fill=MILK + (255,), anchor="ma"); yy += BL
    yy += GAP
# the fir tree (the 🎄) after the last line: a small gold sparkle pair
last = br[-1][-1]; lw = fb.getlength(last) / S
sparkle(d, W / 2 + lw / 2 + 24, yy - GAP - BL + 20, 11); sparkle(d, W / 2 + lw / 2 + 42, yy - GAP - BL + 4, 6, 220)
sh = Image.new("RGBA", im.size, (10, 10, 14, 0)); sh.putalpha(ov.getchannel("A").filter(ImageFilter.GaussianBlur(9 * S)).point(lambda v: int(v * 0.55)))
im.alpha_composite(sh); im.alpha_composite(ov)
im.convert("RGB").resize((W, H), Image.LANCZOS).save(OUT, quality=94)
print("rows", [len(r) for r in br], "top", round(top), "end", round(yy - GAP))
