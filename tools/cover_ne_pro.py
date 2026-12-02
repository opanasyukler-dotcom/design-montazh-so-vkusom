"""@mcg.va — Reels cover «Материнство — это не про ребёнка» from a 3:4 photo (brandbook v1).
Canvas 1080x1920: the photo fills exactly the 3:4 grid window (y 240–1680), the extra top/bottom is the photo's own edge
softly extended, so neither the Reels view nor the profile grid crops anything important. Text sits on the light dress,
inside the grid window, above the Reels caption zone and left of the action buttons.
  python3 -I cover_ne_pro.py PHOTO OUT.jpg
"""
import os, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
FU = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fonts", "user")
W, H, Y0 = 1080, 1920, 240
INK, WINE = (38, 35, 35), (116, 52, 63)

def font(n, s, ax):
    f = ImageFont.truetype(os.path.join(FU, n), s); f.set_variation_by_axes(ax); return f

def tracked(d, x, y, t, f, fill, tr=-1):
    for c in t: d.text((x, y), c, font=f, fill=fill, anchor="ls"); x += f.getlength(c) + tr

def main(src, out):
    ph = ImageOps.exif_transpose(Image.open(src)).convert("RGB"); ph = ph.resize((W, round(ph.height * W / ph.width)), Image.LANCZOS)
    cv = Image.new("RGB", (W, H))
    import numpy as np
    def band(box, h):                                   # flat tone of the edge + the photo's own grain
        c = np.asarray(ph.crop(box), np.float32).mean((0, 1)); n = np.random.default_rng(1).normal(0, 6, (h, W, 1))
        return Image.fromarray(np.clip(c + n, 0, 255).astype(np.uint8))
    top = band((0, 0, W, 160), Y0 + 40); bot = band((0, ph.height - 160, W, ph.height), H - Y0 - ph.height + 40)
    cv.paste(top, (0, 0)); cv.paste(bot, (0, Y0 + ph.height - 40))
    m = Image.new("L", ph.size, 255); ImageDraw.Draw(m).rectangle((0, 0, W, 60), fill=0); ImageDraw.Draw(m).rectangle((0, ph.height - 60, W, ph.height), fill=0)
    cv.paste(ph, (0, Y0), m.filter(ImageFilter.GaussianBlur(40)))
    d = ImageDraw.Draw(cv); x = 96
    tracked(d, x, 1390, "МАТЕРИНСТВО —", font("Inter-Variable.ttf", 76, [32, 600]), INK)
    d.text((x, 1478), "это не про ребёнка", font=font("PlayfairDisplay-Italic-Variable.ttf", 78, [400]), fill=WINE, anchor="ls")
    d.line((x, 1512, x + 230, 1512), fill=WINE, width=3)
    cv.save(out, quality=95); print(out)

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
