"""5 live stories 9:16 «Липомоделирование: жир с живота и спины — в ягодицы и грудь» (Drive folder 1kIS2PYmQQeWKvNNhPItWMxQkF8cTe0GE):
from the examination (the surgeon shows the zones) to the result.

The patient's face is blurred beforehand by anon_lf.py (it only enters at the top edge); her nipples carry the clinic's stickers,
the disposable briefs are opaque; the ДО profile photo (IMG_0597) is cropped below the neck. Subtitles: the surgeon's (and the
patient's) real words, one at a time (faster-whisper word timings, checked). Every text static from the first frame, inside y 270–1600.
1 — «Не спешите снижать вес»: IMG_0612 in sync, «кроме абдоминопластики, мы весь забранный жир пересадим
    в область ягодиц… и в область груди»;
2 — «А вот что пациентка хотела изменить в груди»: IMG_0612 in sync, «А что вас беспокоит в груди… — Размер. — Липофилинг…»;
3 — «А вот какие зоны мы корректировали»: the surgeon's «Сделаем липосакцию полностью живота, спинки…» (IMG_0612 23.5 s) over
    IMG_0611 (she shows the belly), the back view (IMG_0612, the surgeon's hand on the hip) and the ДО profile photo;
4 — «А теперь посмотрите, как изменилась фигура»: the ready collages full screen (ПОСЛЕ above, ДО below) front, three-quarter, back, the text in the middle; silent;
5 — «А вот так результат выглядит в движении»: the turntable IMG_4593 in one piece, from the back round to the front (it ends there),
    the surgeon's «…более женственную фигуру хотим, правильно?» (IMG_0612 101 s) over its start; the video scaled to 84 %, its edges faded, on its own
    black backdrop so the caption sits below the hips;
6 — the closing slide on navy: the three breast lipofilling cases (cut out of cases.jpg, the card sent in the chat) and the test.

usage: python3 stories_lf.py UP_DIR OUT_DIR [story numbers]
(UP_DIR: anonymised IMG_0611/0612/4593.MP4, IMG_0597.jpg, c1/c2/c4.jpeg (the collages); its parent: fill.json, fill2.json)
"""
import os, sys, subprocess
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stories_flr as F  # noqa: E402  (reads UP_DIR OUT_DIR [n] from sys.argv)
from stories_flr import (W, H, FPS, X, TOP, BOLD, THIN, mont, wrap, lines_h, put, pill, canvas, done, bottom, frames, sync,
                         speech, words_in, render, dur, tighten, broll)  # noqa: E402


def padded(n, segs, total, fo=0.4):
    """the speech of `segs`, then silence up to `total` s"""
    a = speech(n, segs, fo); out = a[:-4] + "p.m4a"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a, "-af", "apad", "-t", f"{total}", "-c:a", "aac", "-b:a", "192k", out], check=True)
    return out


def silent(n, total):
    out = os.path.join(F.TMP, f"s{n}.m4a")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", f"{total}", "-c:a", "aac", out],
                   check=True)
    return out


def still(img, d, z0=1.0, z1=1.06):
    """a photo filling 9:16, slowly pushed in"""
    im = img.convert("RGB"); n = int(round(d * FPS))
    for i in range(n):
        z = z0 + (z1 - z0) * i / max(1, n - 1); w, h = im.size; cw, ch = w / z, h / z
        yield np.asarray(im.crop(((w - cw) / 2, (h - ch) / 2, (w + cw) / 2, (h + ch) / 2)).resize((W, H), Image.BICUBIC))


def st1():
    segs = tighten("0612", 32.05, 41.85)            # «Кроме абдоминопластики, мы весь забранный жир пересадим … и в область груди.»
    ov, sy = bottom("НЕ СПЕШИТЕ\nСНИЖАТЬ ВЕС", "l", 62, "Жировая ткань\nнам ещё понадобится")
    render(1, sync(segs), speech(1, segs), ov, words_in(segs), sy)


def st2():
    segs = tighten("0612", 121.75, 133.4)          # «А что вас беспокоит в груди, вы мне скажите? — Размер. — Липофилинг … Понимаете?»
    ov, sy = bottom("А ВОТ ЧТО ПАЦИЕНТКА\nХОТЕЛА ИЗМЕНИТЬ В ГРУДИ", "l", 54,
                    "В этом случае выбрали увеличение\nсобственной жировой тканью\nбез подтяжки")
    render(2, sync(segs), speech(2, segs), ov, words_in(segs), sy)


def st3():
    voice = tighten("0612", 23.35, 30.95)           # «Сделаем липосакцию полностью живота, спинки, липосакция у нас 360, руки мы будем делать.»
    prof = Image.open(os.path.join(F.SRC, "IMG_0597.jpg")).crop((175, 560, 1885, 3600))     # ДО in profile, below the neck
    total = dur(voice) + 0.6

    def gen():
        yield from broll([("0611", 1.0, 3.0), ("0612", 87.6, 2.3)], 5.3)
        yield from still(prof, total - 5.3)
    ov, sy = bottom("А ВОТ КАКИЕ ЗОНЫ\nМЫ КОРРЕКТИРОВАЛИ", "l", 56,
                    "Также выполнили абдоминопластику,\nкоррекцию внутренней поверхности бёдер\nи липофилинг ягодиц")
    render(3, gen(), padded(3, voice, total), ov, words_in(voice), sy)


def st4():
    """the collages full screen (ПОСЛЕ above, ДО below), the text in the middle, on the seam between the halves"""
    im, dr = canvas(); fh, fp = mont(52, BOLD), mont(38, THIN)
    hr = wrap("А ТЕПЕРЬ ПОСМОТРИТЕ,\nКАК ИЗМЕНИЛАСЬ ФИГУРА", fh, W - 2 * X)
    pr = wrap("Убрали избытки кожи живота,\nскорректировали жировые отложения\nи добавили объём там, где его не хватало", fp, W - 2 * X)
    bh = lines_h(hr, 52, 1.12) + 18 + lines_h(pr, 38, 1.32); y0 = H / 2 - bh / 2
    F.shade(im, (-100, y0 - 40, W + 100, y0 + bh + 40), 0.6, 70)
    y = put(dr, hr, fh, 52, 1.12, W / 2, y0, "c") + 18
    put(dr, pr, fp, 38, 1.32, W / 2, y, "c")
    pill(dr, X, TOP, "ПОСЛЕ"); pill(dr, X, int(y0 + bh + 60), "ДО")
    ov = done(im)
    cols = [np.asarray(Image.open(os.path.join(F.SRC, c + ".jpeg")).convert("RGB").resize((W, H), Image.LANCZOS)).astype(np.float32)
            for c in ("c1", "c4", "c2")]            # front, three-quarter, back
    hold, xf = 3.4, 0.4
    total = len(cols) * hold + (len(cols) - 1) * xf

    def gen():
        for i, c in enumerate(cols):
            for _ in range(int(round(hold * FPS))): yield c.astype(np.uint8)
            if i + 1 < len(cols):
                n = int(round(xf * FPS))
                for k in range(n): a = (k + 1) / (n + 1); yield (c * (1 - a) + cols[i + 1] * a).astype(np.uint8)
    render(4, gen(), silent(4, total), ov)


def st5():
    voice = tighten("0612", 101.17, 109.03)          # «Нужно просто убрать объёмы, чтобы спинка казалась меньше, а бёдра казались шире. Более женственную фигуру хотим, правильно?»
    a, b = 4.0, 21.2                                 # the turntable from the back round to the front
    sc = 0.84; vw, vh = int(W * sc), int(H * sc); x0 = (W - vw) // 2
    fade = (np.clip((vh - np.arange(vh)) / 220, 0, 1)[:, None] *
            np.clip(np.minimum(np.arange(vw), vw - 1 - np.arange(vw)) / 90, 0, 1)[None, :])[..., None].astype(np.float32)

    def gen():
        for fr in frames("4593", a, b - a):
            bg = np.zeros((H, W, 3), np.uint8)
            small = np.asarray(Image.fromarray(fr).resize((vw, vh), Image.LANCZOS)).astype(np.float32) * fade
            bg[:vh, x0:x0 + vw] = small.astype(np.uint8); yield bg
    ov, sy = bottom("А ВОТ ТАК РЕЗУЛЬТАТ\nВЫГЛЯДИТ В ДВИЖЕНИИ", "l", 54,
                    "При липомоделировании мы учитываем\nпропорции всей фигуры.\nВозможность переноса жира и объём\n"
                    "коррекции определяются индивидуально")
    render(5, gen(), padded(5, voice, b - a, 0.06), ov, words_in(voice), sy)


def st6():
    """the closing slide on the surgeon's navy: the six photos of the clinic's card of three breast cases (cases.jpg) cut out of
    their card (no card background, no baked-in labels), larger, ДО | ПОСЛЕ per row; «Приготовьтесь удивляться!»: no implants —
    lipofilling in all three; the test, and room below the text for the link sticker; a still image (06.jpg), dark navy"""
    from PIL import ImageDraw
    from stories_flr import S
    DEEP = (9, 20, 38)                                              # a darker navy than the brand NAVY
    card = Image.open(os.path.join(F.SRC, "cases.jpg")).convert("RGB")
    rows = [(262, 447), (543, 727), (824, 1007)]                    # each case below its «до»/«после» labels
    colx = [(42, 352), (369, 678)]
    im, dr = canvas(); fh, fp = mont(54, BOLD), mont(38, THIN)
    dr.rectangle((0, 0, W * S, H * S), fill=DEEP + (255,))
    y = put(dr, wrap("ПРИГОТОВЬТЕСЬ\nУДИВЛЯТЬСЯ!", fh, W - 2 * X), fh, 54, 1.12, W / 2, TOP, "c") + 26
    gap = 16; pw = (W - 2 * X - gap) // 2
    p1 = wrap("Ни у одной из пациенток на фото\nнет имплантов. Во всех трёх случаях\nя выполнила липофилинг груди", fp, W - 2 * X)
    p2 = wrap("Оставляю для вас тест, он предварительно\nдаст рекомендации, подойдёт ли вам\nтакой метод коррекции", fp, W - 2 * X)
    end = 1560                                                      # the text ends here: room below for the link sticker
    ty = end - lines_h(p1, 38, 1.3) - 18 - lines_h(p2, 38, 1.3)
    ph = int((ty - 30 - y - 2 * gap) // 3)                          # the photos as large as the column width and the text allow
    for r, (y0, y1) in enumerate(rows):
        sw = colx[0][1] - colx[0][0]; sh = sw * ph / pw; yc = (y0 + y1) / 2
        for c, (x0, x1) in enumerate(colx):
            m = Image.new("L", (pw * S, ph * S), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, pw * S - 1, ph * S - 1), 20 * S, fill=255)
            px = X + c * (pw + gap)
            src = card.crop((x0, yc - sh / 2, x1, yc + sh / 2)).resize((pw * S, ph * S), Image.LANCZOS)
            im.paste(src, (px * S, int(y) * S), m)
            pill(dr, px + 12, int(y) + ph - 12 - 46, "ДО" if c == 0 else "ПОСЛЕ", "l", 22)
        y += ph + gap
    y = put(dr, p1, fp, 38, 1.3, W / 2, ty, "c") + 18
    y = put(dr, p2, fp, 38, 1.3, W / 2, y, "c")
    print("text bottom", y, "- the link sticker goes below")
    out = os.path.join(F.OUT, "06.jpg"); done(im).convert("RGB").save(out, quality=95, subsampling=0)   # a photo story, not a video
    print("done 6", out)


if __name__ == "__main__":
    for n, f in [(1, st1), (2, st2), (3, st3), (4, st4), (5, st5), (6, st6)]:
        if not F.ONLY or n in F.ONLY: f()
