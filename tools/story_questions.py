"""Story 9:16 'Давайте сегодня без стеснения!' — Q&A invitation on the OR photo.
Photo zoomed in and cropped so the assistant on the right is mostly out of frame; all text sits above the
surgeon's head (top gradient over the ceiling), the drapes at the bottom stay free for the «Ваш вопрос» sticker.

usage: python3 story_questions.py PHOTO OUT.jpg
"""
import os, sys
import numpy as np
from PIL import Image, ImageOps

PHOTO, OUTF = sys.argv[1:3]
sys.argv = [sys.argv[0], PHOTO, os.path.dirname(os.path.abspath(OUTF))]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from surgeon_style import Slide, mont, POWDER, DEEP, WHITE, S  # noqa: E402

W, H, X = 1080, 1920, 78
im = ImageOps.exif_transpose(Image.open(PHOTO)).convert("RGB")
k = im.width / 1449
im = im.crop((0, int(265 * k), int(1300 * k), int((265 + 2311) * k))).resize((W, H), Image.LANCZOS).convert("RGBA")
ys = np.arange(H, dtype=np.float32)
a = np.clip(1 - (ys - 520) / 260, 0, 1) ** 1.2 * 0.82        # dark over the ceiling, fading out above her head
v = np.zeros((H, W, 4), np.uint8); v[..., :3] = DEEP; v[..., 3] = (a * 255)[:, None]
im.alpha_composite(Image.fromarray(v, "RGBA"))
sl = Slide(W, H, im.resize((W * S, H * S)))


def wrap(text, f, width):
    out, line = [], ""
    for w in text.split():
        t = (line + " " + w).strip()
        if f.getlength(t) / S <= width or not line: line = t
        else: out.append(line); line = w
    return out + [line]


def para(y, text, size, w, col=WHITE, lh=1.25):
    f = mont(size, w)
    for r in wrap(text, f, W - 2 * X): sl.text((X, y), r, f, col); y += size * lh
    return y


for i in range(3):
    cx = X + 6 + i * 24; sl.d.ellipse(((cx - 6) * S, 164 * S, (cx + 6) * S, 176 * S), fill=POWDER + (255,))
y = para(210, "ДАВАЙТЕ СЕГОДНЯ БЕЗ СТЕСНЕНИЯ!", 64, 700, WHITE, 1.1)
y = para(y + 20, "Давно хотели что-то спросить у пластического хирурга, но всё не решались?", 32, 600)
y = para(y + 14, "Про операции, рубцы, наркоз, восстановление, стоимость или даже то, о чём неловко говорить на консультации.", 30, 300)
y = para(y + 14, "Задавайте любые вопросы, постараюсь ответить на всё!", 32, 600, POWDER)
print("text ends at", int(y))
sl.im.resize((W, H), Image.LANCZOS).convert("RGB").save(OUTF, quality=95)
