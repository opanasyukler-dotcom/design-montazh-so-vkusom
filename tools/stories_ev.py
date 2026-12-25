"""4 live stories 9:16 «Как изменилась повседневная жизнь пациентки» (Drive folder 1oj1QOXlEUKuyCB-56NoIz1UAohhqtJXj):
abdominoplasty + liposuction after four births; as much original sound as possible, little text.

Her whole head (crown to neck, the back of it too) is blurred beforehand by anon_ev.py in every clip she is in; the ДО profile
photo (IMG_9028) is cropped below the neck, the chin at the top edge of the collages blurred.
Subtitles: the real words one at a time (faster-whisper word timings, checked); in story 1 the key words are set off in bold powder.
Every text static from the first frame, inside y 270–1600.
1 — «Пациентке подруга сказала: «Ты мне больше не подруга…»»: the friend fragment (IMG_9436 in sync to her laugh, «Ты мне
    теперь не подруга!» popping up as an incoming message), then, under «Давайте вернёмся к началу истории моей пациентки», 1 s of the operating room (IMG_9039), then the surgeon (IMG_9040) «Вот этот фартук будем
    убирать…», the picture changing every ~2 s: her hands on the abdomen (IMG_9041), the ДО front (IMG_9029), bending forward (IMG_9030)
    on «нагнуться»;
2 — «Четверо родов. Годы диет. А живот не уходил.»: the interview (IMG_9178 «Эта проблема беспокоит меня много лет…»,
    IMG_9179 «…думали, что я в положении всё время») over the ДО profile photo, the ДО front and profile clips; no music is added;
3 — «А вот в каких брюках моя пациентка приехала на осмотр»: IMG_9435 in sync, the picture pushing in on the trousers on «сейчас …
    свободно»; the video scaled down to the bottom over its blurred copy, the headline above it;
4 — the result: the three collages full screen (profile, front, three-quarter; ПОСЛЕ above, ДО below), her voice
    «…Подхожу к зеркалу… даже не верится, что это я» (IMG_9179); in the middle «Абдоминопластика + липосакция» and the note
    «Ранний результат…»; no time after surgery is named;
(the former story 5, the friend's reaction, now opens story 1)

usage: python3 stories_ev.py UP_DIR OUT_DIR [story numbers]
(UP_DIR: IMG_*.MP4 (anonymised by anon_ev.py), IMG_9028.JPG, c_side/c_front/c_34.jpeg; its parent: fill.json, fill2.json)
"""
import os, sys, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stories_flr as F  # noqa: E402  (reads UP_DIR OUT_DIR [n] from sys.argv)
from stories_flr import (W, H, FPS, X, TOP, BOT, BOLD, THIN, S, WHITE, POWDER, NAVY, mont, wrap, lines_h, put, pill, shade, canvas,
                         done, bottom, frames, speech, words_in, render, dur, tighten)  # noqa: E402

F.FIX.update({"тяжелых": "тяжёлых", "еще": "ещё"})


# ------------------------------------------------------------------ helpers
def padded(n, segs, total, fo=0.4):
    a = speech(n, segs, fo); out = a[:-4] + "p.m4a"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a, "-af", "apad", "-t", f"{total}", "-c:a", "aac", "-b:a", "192k", out], check=True)
    return out


def photo(name, box):
    return ImageOps.exif_transpose(Image.open(os.path.join(F.SRC, name))).convert("RGB").crop(box)


def still(img, d, z0=1.0, z1=1.06):
    n = int(round(d * FPS)); w, h = img.size
    for i in range(n):
        z = z0 + (z1 - z0) * i / max(1, n - 1); cw, ch = w / z, h / z
        yield np.asarray(img.crop(((w - cw) / 2, (h - ch) / 2, (w + cw) / 2, (h + ch) / 2)).resize((W, H), Image.BICUBIC))


def cut(segs, inserts):
    """the kept segments in sync, except the source spans of `inserts` [(name, a, b, what)]: there `what` plays instead —
    (clip, start) runs on from `start`, a PIL image is a slowly pushed still. Inserts are cut only at the segment edges."""
    stills = {}
    for name, s0, s1 in segs:
        t = s0
        for iname, a, b, what in sorted([i for i in inserts if i[0] == name], key=lambda i: i[1]):
            a, b = max(a, s0), min(b, s1)
            if b - a < 1 / FPS: continue
            if a > t: yield from frames(name, t, a - t)
            if isinstance(what, Image.Image):
                key = id(what)
                if key not in stills: stills[key] = list(still(what, 3.5))
                done_n = stills.setdefault(("n", key), [0]); k = int(round((b - a) * FPS))
                for j in range(k): yield stills[key][min(done_n[0] + j, len(stills[key]) - 1)]
                done_n[0] += k
            else:
                clip, st = what; off = stills.setdefault(("o", clip, st), [0.0])
                yield from frames(clip, st + off[0], b - a); off[0] += b - a
            t = b
        if s1 - t >= 1 / FPS: yield from frames(name, t, s1 - t)


def inset(fr, sc=0.76):
    """the frame scaled down to the bottom centre over a blurred, enlarged copy of itself: the top stays free for the headline
    (the interview's wall above her head)"""
    im = Image.fromarray(fr); vw, vh = int(W * sc), int(H * sc)
    bg = im.resize((W // 8, H // 8), Image.BILINEAR).filter(ImageFilter.GaussianBlur(6)).resize((W, H), Image.BICUBIC)
    bg = Image.blend(bg, Image.new("RGB", (W, H), (20, 24, 34)), 0.35)
    bg.paste(im.resize((vw, vh), Image.LANCZOS), ((W - vw) // 2, H - vh))
    return np.asarray(bg)


def story_t(segs, name, t):
    """source time `t` of `name` -> story time"""
    off = 0.0
    for nm, s0, s1 in segs:
        if nm == name and s0 <= t < s1: return off + t - s0
        off += s1 - s0
    return off


# key words of story 1 in bold powder
KEY = set()
_word_png = F.word_png


def word_png(w, cy, size=58):
    if w.lower().strip("«»!?,.") not in KEY: return _word_png(w, cy, size)
    f = mont(size + 4, BOLD); cx = W / 2
    sh = Image.new("L", (W * S, H * S), 0); ImageDraw.Draw(sh).text((cx * S, cy * S), w, font=f, fill=255, anchor="mm")
    sh = Image.fromarray((np.asarray(sh.filter(ImageFilter.GaussianBlur(10 * S))) * 0.9).astype(np.uint8))
    im = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)); im.putalpha(sh)
    ImageDraw.Draw(im).text((cx * S, cy * S), w, font=f, fill=POWDER + (255,), anchor="mm")
    return np.asarray(im.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255


F.word_png = word_png


def emoji(ch, px):
    f = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf", 109)
    im = Image.new("RGBA", (136, 128), (0, 0, 0, 0)); ImageDraw.Draw(im).text((0, 0), ch, font=f, embedded_color=True)
    return im.crop(im.getbbox()).resize((px, px), Image.LANCZOS)


from PIL import ImageFont  # noqa: E402


# ------------------------------------------------------------------ stories
FRIEND = tighten("9436", 11.95, 22.55)                           # «Одна подруга сказала: …на фоне тебя?» and her laugh


def friend():
    """the friend fragment (IMG_9436) in sync, «Ты мне теперь не подруга!» popping up as an incoming message"""
    segs = FRIEND; t0 = story_t(segs, "9436", 13.36)
    b = bubble("Ты мне теперь\nне подруга!"); bx, by = 40, 600
    ba = np.asarray(b).astype(np.float32) / 255
    for i, fr in enumerate(cut(segs, [])):
        t = i / FPS
        if t >= t0:
            k = min(1.0, (t - t0) / 0.18); s = 0.85 + 0.15 * k
            bb = ba if k >= 1 else np.asarray(b.resize((int(b.width * s), int(b.height * s)), Image.LANCZOS)).astype(np.float32) / 255
            h, w = bb.shape[:2]; y0 = by + (b.height - h); m = bb[..., 3:] * k
            fr = fr.astype(np.float32); fr[y0:y0 + h, bx:bx + w] = fr[y0:y0 + h, bx:bx + w] * (1 - m) + bb[..., :3] * 255 * m
            fr = fr.astype(np.uint8)
        yield fr


def st1():
    """the friend fragment first, then the operating room and the surgeon"""
    KEY.update({"фартук", "тяжёлых", "мук", "физиология", "нагнуться", "ходить"})
    segs = [("9039", 1.0, 2.0)] + tighten("9040", 8.45, 19.75)     # 1 s of the operating room, then «Вот этот фартук … что-то делать.»
    ins = [("9040", 10.55, 12.75, ("9041", 0.5)),                 # «избавлять человека от тяжёлых»: her hands on the abdomen
           ("9040", 14.45, 16.0, ("9029", 1.0)),                  # «не красота, а физиология»: the ДО front
           ("9040", 16.0, 18.15, ("9030", 9.35))]                 # «трудно нагнуться, ходить»: bending forward

    ov1, sy = bottom("ПАЦИЕНТКЕ ПОДРУГА\nСКАЗАЛА: «ТЫ МНЕ\nБОЛЬШЕ НЕ ПОДРУГА…»", "l", 58)
    ov2, sy2 = bottom("ДАВАЙТЕ ВЕРНЁМСЯ\nК НАЧАЛУ ИСТОРИИ\nМОЕЙ ПАЦИЕНТКИ", "l", 58)   # from the operating room on
    sy = min(sy, sy2)

    def lay(frames_, ov):
        o = np.asarray(ov).astype(np.float32) / 255; al = o[..., 3:]; rgb = o[..., :3] * 255 * al
        for fr in frames_: yield (fr.astype(np.float32) * (1 - al) + rgb).astype(np.uint8)

    def gen():
        yield from lay(friend(), ov1); yield from lay(cut(segs, ins), ov2)
    a1, a2 = speech(11, FRIEND, 0.15), speech(12, segs)          # each part levelled on its own
    aud = os.path.join(F.TMP, "a1.m4a")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a1, "-i", a2, "-filter_complex", "[0:a][1:a]concat=n=2:v=0:a=1", "-c:a", "aac",
                    "-b:a", "192k", aud], check=True)
    render(1, gen(), aud, Image.new("RGBA", (W, H), (0, 0, 0, 0)), words_in(FRIEND + segs), sy)
    KEY.clear()


def st2():
    prof = photo("IMG_9028.JPG", (580, 380, 2623, 4012))           # ДО in profile, below the neck
    segs = tighten("9178", 31.75, 43.45) + tighten("9179", 69.15, 78.2)
    ins = [("9178", 34.6, 37.75, prof),                            # «кожа не эластичная»
           ("9178", 37.75, 41.3, ("9029", 2.5)),                   # «четверо родов, постоянные диеты»: her hands on the abdomen
           ("9179", 73.55, 75.8, ("9030", 23.9))]                  # «а молодая женщина…»: the profile
    ov, sy = bottom("ЧЕТВЕРО РОДОВ.\nГОДЫ ДИЕТ.\nА ЖИВОТ НЕ УХОДИЛ.", "l", 58)
    render(2, cut(segs, ins), speech(2, segs), ov, words_in(segs), sy)


def st3():
    segs = tighten("9435", 49.25, 74.8)                            # «Уже новые наряды носите…» … «сидят они на мне неплохо.»
    z0 = story_t(segs, "9435", 69.3); z1 = z0 + 0.9                # «То сейчас вот это всё, конечно, свободно»: onto the trousers

    def gen():
        for i, fr in enumerate(cut(segs, [])):
            t = i / FPS; k = float(np.clip((t - z0) / (z1 - z0), 0, 1)); k = k * k * (3 - 2 * k)
            z = 1 + 0.55 * k
            if z > 1.001:
                cw, ch = W / z, H / z; cx, cy = W / 2, H / 2 + (1350 - H / 2) * k
                y0 = min(max(cy - ch / 2, 0), H - ch); x0 = cx - cw / 2
                fr = np.asarray(Image.fromarray(fr).crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.BICUBIC))
            yield fr
    im, dr = canvas(); fh = mont(52, BOLD)
    hr = wrap("А ВОТ В КАКИХ БРЮКАХ\nМОЯ ПАЦИЕНТКА\nПРИЕХАЛА НА ОСМОТР", fh, W - 2 * X)
    put(dr, hr, fh, 52, 1.12, W / 2, TOP, "c")
    render(3, (inset(f) for f in gen()), speech(3, segs), done(im), words_in(segs), 1090)


def st4():
    voice = tighten("9179", 34.95, 42.1)                           # «Прекрасно. Ещё не могу пока поверить … что это я.»
    im, dr = canvas(); fs, fp = mont(46, BOLD), mont(40, THIN)
    sr = wrap("Абдоминопластика + липосакция", fs, W - 2 * X)
    pr = wrap("Ранний результат.\nВосстановление ещё продолжается.", fp, W - 2 * X)
    bh = lines_h(sr, 46, 1.15) + 14 + lines_h(pr, 40, 1.3); y0 = H / 2 - bh / 2
    shade(im, (-100, y0 - 40, W + 100, y0 + bh + 40), 0.6, 70)
    y = put(dr, sr, fs, 46, 1.15, W / 2, y0, "c") + 14; put(dr, pr, fp, 40, 1.3, W / 2, y, "c")
    pill(dr, X, TOP, "ПОСЛЕ"); pill(dr, X, int(y0 + bh + 60), "ДО")
    fade = np.clip((90 - np.arange(H)) / 40, 0, 1)[:, None, None].astype(np.float32)      # the chin at the top edge of the ПОСЛЕ half

    def col(c):
        im_ = Image.open(os.path.join(F.SRC, c + ".jpeg")).convert("RGB").resize((W, H), Image.LANCZOS)
        a_, b_ = np.asarray(im_).astype(np.float32), np.asarray(im_.filter(ImageFilter.GaussianBlur(30))).astype(np.float32)
        return b_ * fade + a_ * (1 - fade)
    cols = [col(c) for c in ("c_side", "c_front", "c_34")]
    total = dur(voice) + 1.0; xf = 0.45; hold = (total - 2 * xf) / 3

    def gen():
        n = 0; N = int(round(total * FPS))
        for i, c in enumerate(cols):
            for _ in range(int(round(hold * FPS))): n += 1; yield c.astype(np.uint8)
            if i + 1 < len(cols):
                k = int(round(xf * FPS))
                for j in range(k): a = (j + 1) / (k + 1); n += 1; yield (c * (1 - a) + cols[i + 1] * a).astype(np.uint8)
        while n < N: n += 1; yield cols[-1].astype(np.uint8)
    render(4, gen(), padded(4, voice, total), done(im), words_in(voice), y0 - 80)


def bubble(text):
    """an incoming message: a light rounded bubble with a tail on the left, dark text"""
    f = mont(40, 500); rows = text.split("\n"); tw = max(f.getlength(r) for r in rows) / S; th = len(rows) * 52
    pw, ph = int(tw + 64), int(th + 40)
    im = Image.new("RGBA", ((pw + 30) * S, (ph + 30) * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    sh = Image.new("L", im.size, 0); ImageDraw.Draw(sh).rounded_rectangle((14 * S, 10 * S, (14 + pw) * S, (10 + ph) * S), 34 * S, fill=110)
    im.putalpha(sh.filter(ImageFilter.GaussianBlur(9 * S)))
    col = (236, 236, 240, 255)
    d.rounded_rectangle((10 * S, 4 * S, (10 + pw) * S, (4 + ph) * S), 34 * S, fill=col)
    d.polygon([(2 * S, (ph + 6) * S), (26 * S, (ph - 24) * S), (44 * S, (ph + 2) * S)], fill=col)
    y = 4 + 20
    for r in rows: d.text(((10 + 32) * S, y * S), r, font=f, fill=(20, 22, 30, 255)); y += 52
    return im.resize((im.width // S, im.height // S), Image.LANCZOS)


if __name__ == "__main__":
    for n, f in [(1, st1), (2, st2), (3, st3), (4, st4)]:
        if not F.ONLY or n in F.ONLY: f()
