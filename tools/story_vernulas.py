"""Story: «И снова она резко пропала и также резко появилась» — zoomed so the floor cable is out of frame."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); F = os.path.join(R, "fonts", "user")
W, H = 1080, 1920; INK = (38, 35, 35); WINE = (116, 52, 63)
def font(n, s, w):
    f = ImageFont.truetype(os.path.join(F, n), s); f.set_variation_by_axes([w]); return f
def ctext(d, y, t, f, fill, track=-0.01):
    sp = f.size * track; tw = sum(d.textlength(c, font=f) + sp for c in t) - sp; x = W / 2 - tw / 2
    for c in t: d.text((x, y), c, font=f, fill=fill, anchor="ls"); x += d.textlength(c, font=f) + sp
src, out = sys.argv[1], sys.argv[2]
im = Image.open(src).convert("RGB")
y1 = 1275; h = y1; w = round(h * 9 / 16); x0 = 255            # bottom edge above the floor line
im = im.crop((x0, 0, x0 + w, y1)).resize((W, H), Image.LANCZOS)
a = np.asarray(im).astype(np.float32) / 255
a = np.clip(a * np.array([1.0, 0.975, 0.94]), 0, 1) ** 1.04   # light warm correction, no retouch
im = Image.fromarray((a * 255).astype(np.uint8)); d = ImageDraw.Draw(im)
ctext(d, 1350, "И снова она резко пропала", font("InterTight-Variable.ttf", 60, 600), INK)
ctext(d, 1425, "и также резко", font("InterTight-Variable.ttf", 60, 600), INK)
ctext(d, 1540, "появилась", font("PlayfairDisplay-Italic-Variable.ttf", 124, 400), WINE)
im.save(out, quality=94); print("ok")
