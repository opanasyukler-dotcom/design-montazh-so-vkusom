"""4 short live stories 9:16: the first result of the fleur-de-lis patient (−48 kg), the day after stories_flr.py.
Original sound, few words on screen: her first reaction in the mirror and the talk with the surgeon.

The patient's head, nipples and bare pubic area are anonymised beforehand by anon_flr2.py (IMG_4558, IMG_4559); in the operating room
(IMG_4531/4532) her face is under the drapes. Subtitles: the real words, one at a time (corrected faster-whisper word timings).
1 — «Помните нашу пациентку…»: the whole operating-room take with the surgeon (IMG_4531 + 2.7 s of IMG_4532), in sync, with
    subtitles; the recap text at the bottom (static), her ДО (IMG_4476) in a circle at the top left;
2 — «Ой, мама, это я?!»: IMG_4558, her first look (3.5–6.3 s), then «Что такое, дыхание перехватило? — Да.» (23.7–27.2 s);
3 — «Никогда у меня не было такой талии»: IMG_4558 27.2–38.9 s in one piece (no cuts): the waist, the breasts, the back;
4 — the dressing (IMG_4559): the surgeon on the next stage, then her «У меня шкура не висит, уже кайф!… я и швов не боюсь… шкура ушла» —
    the story ends when she finishes; the headline and the small note over the surgeon's black shirt (the patient lies across the bottom).

usage: python3 stories_flr2.py UP_DIR OUT_DIR [story numbers]
(UP_DIR: anonymised IMG_4558/4559.MP4 + IMG_4531/4532.MP4; its parent: fill.json, fill2.json — word timings)
"""
import os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stories_flr as F  # noqa: E402  (reads UP_DIR OUT_DIR [n] from sys.argv)
from stories_flr import (W, H, FPS, X, BOT, BOLD, THIN, mont, wrap, lines_h, put, shade, canvas, done, bottom, frames, sync,
                         speech, words_in, render)  # noqa: E402


def do_circle(R=190):
    """her ДО (IMG_4476, front, from below the chin to the hips; the clinic's stickers on the nipples) in a circle at the top left"""
    from PIL import ImageOps, ImageDraw
    from stories_flr import S, POWDER, pill
    cx, cy = X + R + 10, 545
    do = ImageOps.exif_transpose(Image.open(os.path.join(F.SRC, "IMG_4476.JPG"))).convert("RGB").crop((218, 360, 1318, 1460))
    im, dr = canvas()
    m = Image.new("L", (2 * R * S, 2 * R * S), 0); ImageDraw.Draw(m).ellipse((0, 0, 2 * R * S - 1, 2 * R * S - 1), fill=255)
    im.paste(do.resize((2 * R * S, 2 * R * S), Image.LANCZOS), ((cx - R) * S, (cy - R) * S), m)
    dr.ellipse(((cx - R - 5) * S, (cy - R - 5) * S, (cx + R + 5) * S, (cy + R + 5) * S), outline=POWDER + (255,), width=6 * S)
    pill(dr, cx, cy - R - 5 - 58 - 14, "ДО", "c")
    return done(im).convert("RGBA")


def st1():
    """the whole operating-room take (as stories_flr st4: IMG_4531 from «Сегодня у нас» to «Результатами обязательно поделимся»,
    the false start cut, 2.7 s of IMG_4532 under the same voice) with subtitles; the recap text at the bottom"""
    segs = F.tighten("4531", 15.0, 46.4, drop=[(41.73, 42.76)])
    cut0, cut1 = 20.85, 23.55

    def gen():
        for name, s0, s1 in segs:
            for t0, t1, src in [(s0, min(s1, cut0), None), (max(s0, cut0), min(s1, cut1), "4532"), (max(s0, cut1), s1, None)]:
                if t1 - t0 < 1 / FPS: continue
                if src: yield from frames("4532", 2.0 + (t0 - cut0), t1 - t0)
                else: yield from frames(name, t0, t1 - t0)
    ov, sy = bottom("ПОМНИТЕ НАШУ ПАЦИЕНТКУ,\nКОТОРАЯ ПОХУДЕЛА\nНА 48 КГ?", size=54,
                    foot="Вчера мы показывали её ДО\nи рассказывали о предстоящей операции.\n"
                         "А сегодня уже готовы поделиться\nпервым результатом!")
    ov = Image.alpha_composite(ov.convert("RGBA"), do_circle())
    render(1, gen(), speech(1, segs), ov, words_in(segs), sy)


def st2():
    segs = [("4558", 3.50, 6.30), ("4558", 23.70, 27.20)]                  # «Ой, мама, это я?!» / «Что такое? Дыхание перехватило? — Да.»
    ov, sy = bottom("«ОЙ, МАМА, ЭТО Я?!»", "c", 60)
    render(2, sync(segs), speech(2, segs), ov, words_in(segs), sy)


def st3():
    segs = [("4558", 27.20, 38.90)]                                         # one piece: the waist, the breasts, «как у вас всё сзади»
    ov, sy = bottom("НИКОГДА У МЕНЯ НЕ БЫЛО\nТАКОЙ ТАЛИИ", "c", 56)
    render(3, sync(segs), speech(3, segs), ov, words_in(segs), sy)


def st4():
    segs = [("4559", 0.0, 5.95), ("4559", 6.85, 14.20)]                    # the surgeon on the next stage, then the patient
    im, dr = canvas(); fh, fp = mont(52, BOLD), mont(38, THIN)
    hr = wrap("А ВОТ ЭТА ФРАЗА МЕНЯ\nОСОБЕННО ПОРАДОВАЛА", fh, W - 2 * X)
    pr = wrap("Это первые дни после операции.\nВпереди восстановление,\nотёки ещё будут сходить.", fp, W - 2 * X)
    top = 620
    shade(im, (-100, top - 70, W + 100, top + lines_h(hr, 52, 1.12) + 22 + lines_h(pr, 38, 1.32) + 60), 0.55, 80)
    y = put(dr, hr, fh, 52, 1.12, W / 2, top, "c") + 22
    y = put(dr, pr, fp, 38, 1.32, W / 2, y, "c")
    render(4, sync(segs), speech(4, segs), done(im), words_in(segs), y + 95)


if __name__ == "__main__":
    for n, f in [(1, st1), (2, st2), (3, st3), (4, st4)]:
        if not F.ONLY or n in F.ONLY: f()
