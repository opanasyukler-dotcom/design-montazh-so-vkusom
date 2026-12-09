"""Stories 9:16 «Ответы на вопросы»: cover + 3 answers, each with the real question-sticker screenshot from the folder.

Backgrounds: C0585 (cover video; also Q1, zoomed, ping-pong ~16 s), DSC00923 (Q2 photo), DSC00899 (Q3 photo).
Text is static, sits on a soft DEEP gradient at the bottom (cover: at the top, above the surgeon's cap),
never over the surgeon's face. Photos are rendered both as JPG and as a 15 s mp4 with a slow zoom.

usage: python3 stories_qa_answers.py SRC_DIR OUT_DIR
"""
import os, subprocess, sys
import numpy as np
from PIL import Image, ImageOps

SRC, OUT = sys.argv[1:3]
os.makedirs(OUT, exist_ok=True)
sys.argv = [sys.argv[0], os.path.join(SRC, "DSC00899.JPG"), OUT]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from surgeon_style import Slide, mont, POWDER, DEEP, NAVY, INK, WHITE, S  # noqa: E402

W, H, X = 1080, 1920, 78
QA = [
    ("D1F50A74-1416-46EA-A752-C3EEA2C68A40.png",
     "Если с имплантами всё хорошо, нет жалоб и осложнений, менять их только потому, что прошло 10–15 лет, не нужно.",
     "Но импланты не считаются пожизненными. Со временем может потребоваться замена, поэтому важно регулярно "
     "проходить осмотры и рекомендованные обследования."),
    ("3ED4DDDC-1B58-4D86-AFB4-64363418A7E2.png",
     "Потому что пересаженному жиру нужно прижиться и получить кровоснабжение.",
     "Если ввести слишком большой объём, часть ткани может не прижиться, повышается риск жирового некроза "
     "и образования уплотнений. Поэтому объём я подбираю индивидуально."),
    ("7D5D701B-A4FE-4046-ADEA-5877A29B2B28.png",
     "Необязательно! Даже если жировой ткани станет больше, грудь не сможет принять любой объём за одну операцию.",
     "Кроме того, если после липофилинга вы похудеете, часть полученного объёма может уйти вместе с весом. "
     "Поэтому специально набирать килограммы без рекомендации хирурга я не советую."),
]


def wrap(text, f, width):
    out, line = [], ""
    for w in text.split():
        t = (line + " " + w).strip()
        if f.getlength(t) / S <= width or not line: line = t
        else: out.append(line); line = w
    return out + [line]


def grad(top, y0, y1, amax):
    """DEEP veil: top=True dark above y1 fading by y1; else fading in from y0 to y1 and dark below."""
    ys = np.arange(H, dtype=np.float32)
    a = np.clip((y1 - ys) / (y1 - y0), 0, 1) if top else np.clip((ys - y0) / (y1 - y0), 0, 1)
    v = np.zeros((H, W, 4), np.uint8); v[..., :3] = DEEP; v[..., 3] = (a ** 1.3 * amax * 255)[:, None]
    return Image.fromarray(v, "RGBA")


def dots(sl, y):
    for i in range(3):
        cx = X + 6 + i * 24; sl.d.ellipse(((cx - 6) * S, (y - 6) * S, (cx + 6) * S, (y + 6) * S), fill=POWDER + (255,))


def sticker(path):
    """Real «Задайте мне вопрос» screenshot: cut the card out of the ragged cut-out and give it clean round corners."""
    im = Image.open(path).convert("RGBA"); a = np.asarray(im)[..., 3] > 200
    ys = np.where(a.mean(1) > 0.3)[0]; y0, y1 = ys[0], ys[-1]
    mid = np.where(a[(y0 + y1) // 2])[0]
    runs = np.split(mid, np.where(np.diff(mid) > 1)[0] + 1); run = max(runs, key=len)
    x0, x1 = run[0] + 4, run[-1] - 4; y0, y1 = y0 + 2, y1 - 2
    card = im.crop((x0, y0, x1 + 1, y1 + 1))
    w = W - 2 * X; h = round(card.height * w / card.width)
    card = card.resize((w * S, h * S), Image.LANCZOS)
    m = Image.new("L", card.size, 0)
    __import__("PIL.ImageDraw", fromlist=["x"]).Draw(m).rounded_rectangle((0, 0, card.width - 1, card.height - 1), 30 * S, fill=255)
    card.putalpha(m)
    return card, h


def answer_overlay(n, q, lead, rest):
    fl, fr = mont(33, 600), mont(30, 300)
    card, card_h = sticker(os.path.join(SRC, q))
    lrows, rrows = wrap(lead, fl, W - 2 * X), wrap(rest, fr, W - 2 * X)
    ans_h = len(lrows) * 33 * 1.28 + 16 + len(rrows) * 30 * 1.32
    top = 1840 - (40 + card_h + 44 + ans_h)
    sl = Slide(W, H, Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)))
    g = grad(False, top - 330, top + 40, 0.86).resize((W * S, H * S))
    sl.im.alpha_composite(g); sl.d = __import__("PIL.ImageDraw", fromlist=["x"]).Draw(sl.im)
    dots(sl, top)
    sl.text((X + 84, top - 15), f"ВОПРОС {n} / 3", mont(22, 600), POWDER)
    y = top + 40
    box = (X, y, W - X, y + card_h)
    sl.shadow(box, 30, blur=22, a=80)
    sl.im.alpha_composite(card, (X * S, int(y * S)))
    y = y + card_h + 44
    for r in lrows: sl.text((X, y), r, fl, WHITE); y += 33 * 1.28
    y += 16
    for r in rrows: sl.text((X, y), r, fr, WHITE); y += 30 * 1.32
    print(f"Q{n}: block {int(top)}..{int(y)}")
    return sl.im.resize((W, H), Image.LANCZOS)


def cover_overlay():
    sl = Slide(W, H, Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)))
    sl.im.alpha_composite(grad(True, 300, 520, 0.84).resize((W * S, H * S)))
    sl.d = __import__("PIL.ImageDraw", fromlist=["x"]).Draw(sl.im)
    dots(sl, 150)
    y = 190
    for r in ["ОТВЕЧАЮ", "НА ВАШИ ВОПРОСЫ"]:
        sl.text((X, y), r, mont(64, 700), WHITE); y += 64 * 1.08
    ay = y + 40                                   # «далее» arrow under the headline
    sl.poly([(X, ay), (X + 150, ay)], POWDER, w=3)
    sl.head([(X, ay), (X + 150, ay)], POWDER, w=3, size=20)
    print("cover text ends at", int(ay + 12))
    return sl.im.resize((W, H), Image.LANCZOS)


def video(src, ov, out, pingpong=0, zoom=1.0, dy=0):
    ovp = out + ".ov.png"; ov.save(ovp)
    zw, zh = round(W * zoom / 2) * 2, round(H * zoom / 2) * 2
    base = f"[0:v]scale={zw}:{zh},crop={W}:{H}:{(zw - W) // 2}:{dy},setsar=1,fps=25"
    if pingpong:
        f = f"{base},split[a][b];[b]reverse[r];[a][r]concat=n=2:v=1:a=0,loop={pingpong - 1}:size=1000:start=0[v0];"
    else:
        f = f"{base}[v0];"
    f += "[v0][1:v]overlay=0:0,format=yuv420p[v]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-i", ovp, "-filter_complex", f, "-map", "[v]",
                    "-an", "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-movflags", "+faststart", out],
                   check=True)
    os.remove(ovp)


def photo(src, ov, out_base, secs=15, zoom=0.06):
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    big = np.asarray(im.resize((int(W * 1.6), int(H * 1.6)), Image.LANCZOS))
    ova = np.asarray(ov).astype(np.float32); al = ova[..., 3:] / 255; oc = ova[..., :3]
    import cv2
    n = secs * 25
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", "25", "-i", "-", "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p",
                          "-movflags", "+faststart", out_base + ".mp4"], stdin=subprocess.PIPE)
    for i in range(n):
        z = 1 + zoom * (i / (n - 1))
        sc = z * W / big.shape[1]
        M = np.array([[sc, 0, W / 2 * (1 - z)], [0, sc, H / 2 * (1 - z)]], np.float32)
        fr = cv2.warpAffine(big, M, (W, H), flags=cv2.INTER_AREA if sc < 1 else cv2.INTER_LINEAR)
        fr = (fr * (1 - al) + oc * al).astype(np.uint8)
        if i == 0: Image.fromarray(fr).save(out_base + ".jpg", quality=95)
        p.stdin.write(fr.tobytes())
    p.stdin.close(); p.wait()


video(os.path.join(SRC, "C0585.MP4"), cover_overlay(), os.path.join(OUT, "Story_QA_1_cover.mp4"))
# Q1: same OR video as the cover, zoomed a little and lifted so the answer block sits below her mask
video(os.path.join(SRC, "C0585.MP4"), answer_overlay(1, *QA[0]), os.path.join(OUT, "Story_QA_2_implants.mp4"),
      pingpong=1, zoom=1.2, dy=340)
photo(os.path.join(SRC, "DSC00923.JPG"), answer_overlay(2, *QA[1]), os.path.join(OUT, "Story_QA_3_fat_volume"))
photo(os.path.join(SRC, "DSC00899.JPG"), answer_overlay(3, *QA[2]), os.path.join(OUT, "Story_QA_4_weight_gain"))
