"""@mcg.va — «Давайте знакомиться» cover rebuilt after her own layout (reference screenshot): warm dark moody grade with a soft
vignette, «ДАВАЙТЕ» small spaced caps, «знакомиться» large Playfair Display italic in milk, a wine brush underline, and a
vertical hairline with a spaced-caps list on the right: МАМА / ЖЕНА / КОНТЕНТ- / КРЕАТОР.
  python3 -I cover_znakomstvo2.py PHOTO OUT.jpg
"""
import os, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
FU = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fonts", "user")
W, H = 1080, 1920
MILK, WINE = (246, 238, 228), (128, 30, 40)

def font(name, size, axes):
    f = ImageFont.truetype(os.path.join(FU, name), size); f.set_variation_by_axes(axes); return f

def spaced(d, x, y, text, f, fill, tr, anchor="l"):
    ws = [f.getlength(c) + tr for c in text]; tw = sum(ws) - tr
    if anchor == "m": x -= tw / 2
    for c, w in zip(text, ws): d.text((x, y), c, font=f, fill=fill, anchor="ls"); x += w
    return tw

def frame(src, sc=0.88, face=(735, 580), at=(480, 690)):
    """her photo scaled (sc × a 1500-px-wide original), face centre placed at `at`; a short gap on top is filled with the
    blurred top of the picture (lost in the dark vignette)"""
    o = ImageOps.exif_transpose(Image.open(src)).convert("RGB"); s = sc * 1500 / o.width
    o = o.resize((round(o.width * s), round(o.height * s)), Image.LANCZOS)
    x0 = int(face[0] * sc - at[0]); top = int(at[1] - face[1] * sc)
    cv = Image.new("RGB", (W, H)); body = o.crop((x0, max(0, -top), x0 + W, max(0, -top) + H - max(top, 0)))
    if top > 0:
        fill = o.crop((x0, 0, x0 + W, 60)).resize((W, top + 60)).filter(ImageFilter.GaussianBlur(25)).point(lambda v: int(v * 0.55))
        cv.paste(fill, (0, 0))
    body_m = Image.new("L", body.size, 255)
    if top > 0: ImageDraw.Draw(body_m).rectangle((0, 0, W, 40), fill=0); body_m = body_m.filter(ImageFilter.GaussianBlur(20))
    cv.paste(body, (0, max(top, 0)), body_m)
    if max(top, 0) + body.height < H:
        y = max(top, 0) + body.height; cv.paste(o.crop((x0, o.height - 3, x0 + W, o.height)).resize((W, H - y)), (0, y))
    return cv

def grade(im):
    a = np.asarray(im, np.float32) / 255
    a = a * np.array([1.0, 0.91, 0.82])                                      # warm brown cast
    a = np.clip(a, 0, 1) ** 1.15                                           # darker mids
    yy, xx = np.mgrid[0:H, 0:W]; d = np.sqrt(((xx - 500) / (W * 0.62)) ** 2 + ((yy - 1050) / (H * 0.62)) ** 2)
    v = np.clip(1.06 - 0.45 * d ** 1.6, 0.35, 1.08)[..., None]               # subject lit, edges dark
    a = a * v; a = a + 0.02
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))

def brush(d, x0, x1, y, col):
    n = 80
    for i in range(n):
        u = i / (n - 1); x = x0 + (x1 - x0) * u; w = 10 * math.sin(math.pi * min(1, u * 1.15)) + 1
        yy = y - 6 * math.sin(math.pi * u) + 3 * u
        d.ellipse((x - 3, yy - w / 2, x + 3, yy + w / 2), fill=col)

def main(src, out):
    im = grade(frame(src)).convert("RGBA"); d = ImageDraw.Draw(im)
    spaced(d, 551, 290, "ДАВАЙТЕ", font("Inter-Variable.ttf", 36, [32, 400]), MILK, 13, "m")
    f = font("PlayfairDisplay-Italic-Variable.ttf", 200, [400]); size = 200
    while f.getlength("знакомиться") > 850: size -= 4; f = font("PlayfairDisplay-Italic-Variable.ttf", size, [400])
    d.text((537, 420), "знакомиться", font=f, fill=MILK, anchor="ms")
    brush(d, 318, 768, 472, WINE + (255,))
    d.line((748, 605, 748, 785), fill=MILK + (200,), width=2)
    fl = font("Inter-Variable.ttf", 27, [24, 400])
    for y, t in ((632, "МАМА"), (692, "ЖЕНА"), (752, "КОНТЕНТ-"), (786, "КРЕАТОР")): spaced(d, 782, y, t, fl, MILK, 7)
    im.convert("RGB").save(out, quality=95); print(out)

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
