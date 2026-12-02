"""@mcg.va — reel cover «Давайте знакомиться» (1080x1920) in the brand guide style: her photo, Playfair Display title in
wine on the light lower part (her white dress / floor), Inter SemiBold −1 px line under it; text inside the 3:4 grid crop.
  python3 -I cover_znakomstvo.py PHOTO OUT.jpg
"""
import os, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
FU = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fonts", "user")
W, H = 1080, 1920
MILK, WINE, BERRY, COFFEE = (251, 248, 244), (107, 48, 62), (166, 75, 100), (51, 43, 40)

def font(name, size, axes):
    f = ImageFont.truetype(os.path.join(FU, name), size); f.set_variation_by_axes(axes); return f

def tracked(d, cx, y, text, f, fill, t=-1.0):
    tw = sum(f.getlength(c) + t for c in text) - t; x = cx - tw / 2
    for c in text: d.text((x, y), c, font=f, fill=fill, anchor="ls"); x += f.getlength(c) + t

def main(src, out):
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB"); s = H / im.height
    im = im.resize((math.ceil(im.width * s), H), Image.LANCZOS); cx = int(im.width * 0.505)
    x0 = min(max(cx - W // 2, 0), im.width - W); im = im.crop((x0, 0, x0 + W, H))
    a = np.asarray(im, np.float32) / 255; a = 0.02 + a * 0.97; a *= np.array([1.015, 1.0, 0.985])      # light warmth, no filter look
    im = Image.fromarray((a.clip(0, 1) * 255).astype(np.uint8)).convert("RGBA")
    g = np.zeros((H, 1), np.float32); y = np.arange(H); g[:, 0] = np.clip((y - 1180) / 330, 0, 1) ** 1.4 * 0.55   # milk fade under the text
    fade = Image.new("RGBA", (W, H), MILK + (0,)); fade.putalpha(Image.fromarray((np.repeat(g, W, 1) * 255).astype(np.uint8)))
    im.alpha_composite(fade); d = ImageDraw.Draw(im)
    d.text((W / 2, 1440), "Давайте", font=font("PlayfairDisplay-Variable.ttf", 128, [500]), fill=WINE, anchor="ms")
    d.text((W / 2, 1560), "знакомиться", font=font("PlayfairDisplay-Italic-Variable.ttf", 128, [500]), fill=WINE, anchor="ms")
    tracked(d, W / 2, 1640, "мама · жена · контент-креатор", font("Inter-Variable.ttf", 40, [32, 600]), COFFEE)
    im.convert("RGB").save(out, quality=95); print(out)

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
