"""3 stories 9:16 'Вот бы вернуть объём… без имплантов' (same look as stories_lipo_or_implants:
three powder dots, classic Montserrat bold/thin, static text straight on the picture, light gradients).

  01  OR footage (video)        — the quote + «А что, если в вашем случае это возможно?»
  02  surgeon photo, darkened   — «Посмотрите на результаты моих пациенток ✨» + 3 lipofilling cases ДО / ПОСЛЕ
  03  OR team photo, darkened   — the test text, room left for the link sticker, «В конце можно задать вопросы»

usage: python3 stories_lipo_results.py MATERIALS_DIR CASES_DIR OUT_DIR
"""
import os, sys, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageOps, ImageFilter

SRC, CASES, OUT = sys.argv[1:4]
sys.argv = [sys.argv[0], os.path.join(SRC, "DSC00891.JPG"), OUT]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from surgeon_style import Slide, mont, POWDER, NAVY, DEEP, WHITE, S  # noqa: E402

W, H, X = 1080, 1920, 78
BOLD, THIN = 700, 300


def wrap(text, f, width):
    out, line = [], ""
    for w in text.split():
        t = (line + " " + w).strip()
        if f.getlength(t) / S <= width or not line: line = t
        else: out.append(line); line = w
    return out + [line]


def para(sl, x, y, text, size, w, col=WHITE, width=W - 2 * X, lh=1.25):
    f = mont(size, w); rows = wrap(text, f, width)
    for i, r in enumerate(rows): sl.text((x, y + i * size * lh), r, f, col)
    return y + len(rows) * size * lh


def dots(sl, y=170):
    for i in range(3):
        cx = X + 6 + i * 24; sl.d.ellipse(((cx - 6) * S, (y - 6) * S, (cx + 6) * S, (y + 6) * S), fill=POWDER + (255,))


def sparkle(sl, cx, cy, r, col=POWDER):
    pts = []
    for k in range(8):
        a = k * np.pi / 4; rr = r if k % 2 == 0 else r * 0.32
        pts.append((cx + rr * np.sin(a), cy - rr * np.cos(a)))
    sl.d.polygon([(x * S, y * S) for x, y in pts], fill=col + (255,))


def veil(top_end, bot_start, top_a, bot_a, base=0.1):
    ys = np.arange(H, dtype=np.float32)
    top = np.clip(1 - ys / top_end, 0, 1) ** 1.3 * top_a
    bot = np.clip((ys - bot_start) / (H - bot_start), 0, 1) ** 1.1 * bot_a
    a = base + (1 - base) * np.maximum(top, bot)
    arr = np.zeros((H, W, 4), np.uint8); arr[..., :3] = DEEP; arr[..., 3] = (a * 255)[:, None]
    return Image.fromarray(arr, "RGBA")


def overlay(fn):
    sl = Slide(W, H, Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))); fn(sl)
    return sl.im.resize((W, H), Image.LANCZOS)


def photo_fill(name, cy=0.5, blur=0):
    im = ImageOps.exif_transpose(Image.open(os.path.join(SRC, name))).convert("RGB")
    s = max(W / im.width, H / im.height); im = im.resize((int(im.width * s) + 1, int(im.height * s) + 1), Image.LANCZOS)
    x, y = (im.width - W) // 2, int((im.height - H) * cy); im = im.crop((x, y, x + W, y + H))
    return im.filter(ImageFilter.GaussianBlur(blur)) if blur else im


def st1():
    def f(sl):
        dots(sl)
        y = para(sl, X, 230, "«Вот бы вернуть объём, скорректировать асимметрию… И всё это без имплантов!»", 62, BOLD, WHITE, W - 2 * X, 1.15)
        para(sl, X, 1460, "А что, если в вашем случае это возможно?", 44, THIN, WHITE)
    ov = os.path.join(OUT, "_ov1.png")
    v = veil(900, 1150, 0.7, 0.8); v.alpha_composite(overlay(f)); v.save(ov)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "6", "-t", "8", "-i", os.path.join(SRC, "new3.mov"), "-loop", "1", "-i", ov,
                    "-filter_complex", f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps=30,setsar=1[v];"
                                       f"[v][1:v]overlay=shortest=1,format=yuv420p[o]",
                    "-map", "[o]", "-an", "-t", "8", "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-movflags", "+faststart",
                    os.path.join(OUT, "01.mp4")], check=True)
    os.remove(ov)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "4", "-i", os.path.join(OUT, "01.mp4"), "-frames:v", "1", "-q:v", "2",
                    os.path.join(OUT, "01_frame.jpg")], check=True)


def case_card(sl, im, box, r=20):
    x0, y0, x1, y1 = box; w, h = int((x1 - x0) * S), int((y1 - y0) * S)
    m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), radius=r * S, fill=255)
    s_ = max(w / im.width, h / im.height); r_ = im.resize((int(im.width * s_) + 1, int(im.height * s_) + 1), Image.LANCZOS)
    cx, cy = (r_.width - w) // 2, (r_.height - h) // 2
    sl.im.paste(r_.crop((cx, cy, cx + w, cy + h)), (int(x0 * S), int(y0 * S)), m)


def pill(sl, x, y, text, bg, fg, size=24):
    f = mont(size, 600); tw = f.getlength(text) / S; ph = size + 20
    sl.rrect((x, y, x + tw + 30, y + ph), ph / 2, bg, 235); sl.text((x + 15, y + ph / 2), text, f, fg, "lm")


def st2():
    base = photo_fill("DSC00891.JPG", 0.25, blur=6).convert("RGBA")
    base.alpha_composite(veil(H, H, 0, 0, base=0.72))
    sl = Slide(W, H, base.resize((W * S, H * S)))
    dots(sl)
    f = mont(56, BOLD); rows = wrap("Посмотрите на результаты моих пациенток", f, W - 2 * X - 40)
    for i, r in enumerate(rows): sl.text((X, 230 + i * 66), r, f, WHITE)
    sparkle(sl, X + f.getlength(rows[-1]) / S + 34, 230 + (len(rows) - 1) * 66 + 26, 22)
    top = 230 + len(rows) * 66 + 50
    gap = 18; cw = (W - 2 * 60 - gap) // 2; ch = int(cw * 355 / 490)
    for i in range(3):
        yy = top + i * (ch + 80)
        sl.text((60, yy), f"Кейс 0{i + 1}", mont(30, 600), POWDER)
        for j, (sfx, lab, bg, fg) in enumerate((("b", "до", NAVY, WHITE), ("a", "после", POWDER, NAVY))):
            im = Image.open(os.path.join(CASES, f"case{i + 1}_{sfx}.jpg")).convert("RGB")
            bx = 60 + j * (cw + gap); box = (bx, yy + 46, bx + cw, yy + 46 + ch)
            case_card(sl, im, box); pill(sl, box[0] + 12, box[1] + 12, lab, bg, fg, 22)
    out = sl.im.resize((W, H), Image.LANCZOS).convert("RGB"); out.save(os.path.join(OUT, "02.jpg"), quality=95)


def st3():
    base = photo_fill("DSC00409.JPG", 0.5, blur=3).convert("RGBA")
    base.alpha_composite(veil(1100, 900, 0.75, 0.85, base=0.35))
    sl = Slide(W, H, base.resize((W * S, H * S)))
    dots(sl)
    f = mont(54, BOLD); sl.text((X, 230), "Оставляю для вас тест", f, WHITE)
    sl.text((X, 300), "«липофилинг или импланты»", mont(54, BOLD), POWDER)
    para(sl, X, 400, "Очень интересно пройти и получить предварительные рекомендации", 40, THIN, WHITE)
    para(sl, X, 1560, "В конце можно задать вопросы", 42, BOLD, WHITE)
    out = sl.im.resize((W, H), Image.LANCZOS).convert("RGB"); out.save(os.path.join(OUT, "03.jpg"), quality=95)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    st1(); st2(); st3(); print("ok")
