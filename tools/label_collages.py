"""Label the clinic before/after collages (after on top, before below) with «1 год после операции» on the seam.

python3 label_collages.py OUT_DIR collage.jpg [...]
"""
import os, sys
from PIL import Image, ImageDraw, ImageFilter, ImageOps

OUT, FILES = sys.argv[1], sys.argv[2:]
HERE = os.path.dirname(os.path.abspath(__file__))
_argv = sys.argv; sys.argv = [_argv[0], FILES[0], OUT]
sys.path.insert(0, HERE)
from surgeon_style import mont, POWDER, NAVY, S  # noqa: E402
sys.argv = _argv

TEXT = "1 год после операции"

for path in FILES:
    im = ImageOps.exif_transpose(Image.open(path)).convert("RGBA")
    w, h = im.size; k = w / 1080                      # sizes are given for a 1080 px wide collage
    big = im.resize((w * S, h * S), Image.LANCZOS)
    f = mont(round(34 * k), 600)
    tw = f.getlength(TEXT) / S; ph = 76 * k; pw = tw + 76 * k
    x0, y0 = (w - pw) / 2, h / 2 - ph / 2               # a powder pill centred on the seam
    sh = Image.new("L", big.size, 0)                  # soft shadow so it sits on both photos
    ImageDraw.Draw(sh).rounded_rectangle((x0 * S, (y0 + 6 * k) * S, (x0 + pw) * S, (y0 + ph + 6 * k) * S), ph / 2 * S, fill=110)
    sh = sh.filter(ImageFilter.GaussianBlur(14 * k * S)); dark = Image.new("RGBA", big.size, (0, 0, 0, 0)); dark.putalpha(sh)
    big.alpha_composite(dark)
    d = ImageDraw.Draw(big)
    d.rounded_rectangle((x0 * S, y0 * S, (x0 + pw) * S, (y0 + ph) * S), ph / 2 * S, fill=POWDER + (255,))
    d.text((w / 2 * S, h / 2 * S), TEXT, font=f, fill=NAVY + (255,), anchor="mm")
    out = big.resize((w, h), Image.LANCZOS).convert("RGB")
    name = os.path.splitext(os.path.basename(path))[0] + "_1god.jpg"
    out.save(os.path.join(OUT, name), quality=95); print(name, w, h)
