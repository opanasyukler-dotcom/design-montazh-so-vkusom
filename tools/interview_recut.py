"""Patient interview (IMG_3309) recut by speech, face blurred, subtitles in the style of the example screenshot:
a bold lowercase quote «…» centred at ~61 % height and a thin caption under it.

Cuts: only the patient's answers (speaker ID against her voice vs the interviewer's, checked by transcript);
interviewer questions and side talk removed, every phrase padded by 80 ms so nothing is clipped.

usage: python3 interview_recut.py SOURCE.mp4 OUT.mp4
"""
import os, sys, subprocess, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

SRC, OUT = sys.argv[1:3]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MONT = os.path.join(ROOT, "fonts/Montserrat-VariableFont_wght.ttf")
W, H, FPS = 1080, 1920, 30
TMP = tempfile.mkdtemp()

SEGS = [(23.01, 24.92), (25.53, 26.79), (27.15, 27.99), (28.47, 30.45),
        (37.12, 38.68), (39.23, 40.27), (40.64, 42.69), (43.29, 44.26), (44.55, 45.45), (46.42, 47.31),
        (55.81, 57.86), (58.66, 61.86), (62.88, 66.53), (67.06, 68.42), (69.69, 71.90),
        (73.60, 77.40), (78.23, 79.20),
        (80.97, 84.35), (84.63, 86.37), (87.01, 90.04), (90.43, 91.34), (91.69, 92.38), (99.37, 104.01), (104.88, 105.63),
        (108.30, 110.09), (110.61, 112.99),
        (123.95, 127.23), (127.82, 129.28), (129.72, 130.19)]
PAD = 0.08
# quote shown while the source time is inside the range (her own words, shortened)
QUOTES = [(20, 33, ["«я прекрасно себя чувствую,", "ничего не болит…»"]),
          (33, 50, ["«буквально встала", "через несколько часов…»"]),
          (50, 72.5, ["«мой выбор остановился", "на другой клинике…»"]),
          (72.5, 80, ["«результат меня", "перестал устраивать…»"]),
          (80, 107, ["«вижу, насколько высокий", "профессионализм у этого хирурга»"]),
          (107, 115, ["«вернулась", "и не пожалела…»"]),
          (115, 140, ["«он превзошёл все мои ожидания,", "я счастлива»"])]
CAPTION = ["после первой операции в другой клинике,", "моя пациентка обратилась ко мне, так как", "результат не очень устраивал"]
FACE = (415, 345, 125, 155)   # centre x, y, radii in source 720x1280 px (she sits still; static, no jumping)


def mont(size, w):
    f = ImageFont.truetype(MONT, size); f.set_variation_by_axes([w]); return f


NO_TEXT = True   # clean version: no subtitles at all


def text_layer(quote, path):
    if NO_TEXT:
        Image.new("RGBA", (W, H), (0, 0, 0, 0)).save(path); return
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    fq, fc = mont(46, 650), mont(31, 400)
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ds = ImageDraw.Draw(sh)
    y = 1170
    rows = [(r, fq, 58) for r in quote] + [(None, None, 34)] + [(r, fc, 42) for r in CAPTION]
    for r, f, lh in rows:
        if r: ds.text((W / 2, y + 2), r, font=f, fill=(0, 0, 0, 200), anchor="ma"); d.text((W / 2, y), r, font=f, fill=(255, 255, 255, 255), anchor="ma")
        y += lh
    out = sh.filter(ImageFilter.GaussianBlur(7)); out = Image.alpha_composite(out, out)   # soft shade so it reads on the white robe
    out.alpha_composite(im); out.save(path)


def face_mask(path):
    s = W / 720; cx, cy, rx, ry = [v * s for v in FACE]
    m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=255)
    m.filter(ImageFilter.GaussianBlur(28)).save(path)


def main():
    mask = os.path.join(TMP, "mask.png"); face_mask(mask)
    parts = []
    for k, (a, b) in enumerate(SEGS):
        a0, b0 = a - PAD, b + PAD; mid = (a + b) / 2
        q = next(qq for lo, hi, qq in QUOTES if lo <= mid < hi)
        tl = os.path.join(TMP, f"t{k}.png"); text_layer(q, tl)
        p = os.path.join(TMP, f"p{k}.mp4")
        fc = (f"[0:v]scale={W}:{H}:flags=lanczos,fps={FPS},setsar=1,split[a][b];[b]gblur=sigma=38[bl];"
              f"[bl][1:v]alphamerge[blm];[a][blm]overlay[f];[f][2:v]overlay,format=yuv420p[v];"
              f"[0:a]afade=in:d=0.03,afade=out:st={b0 - a0 - 0.04}:d=0.04,aresample=48000[au]")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a0}", "-t", f"{b0 - a0}", "-i", SRC,
                        "-loop", "1", "-i", mask, "-loop", "1", "-i", tl, "-filter_complex", fc, "-map", "[v]", "-map", "[au]",
                        "-t", f"{b0 - a0}", "-c:v", "libx264", "-crf", "17", "-preset", "fast", "-c:a", "aac", "-b:a", "192k", p], check=True)
        parts.append(p)
    lst = os.path.join(TMP, "l.txt"); open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c:v", "libx264", "-crf", "17",
                    "-preset", "medium", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", OUT], check=True)
    print("ok", OUT)


if __name__ == "__main__":
    main()
