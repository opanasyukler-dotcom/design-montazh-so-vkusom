"""5 live stories 9:16 «Чуть не ушла с операционного стола» (Drive folder 12uVqtzKj1RilPVaZX7g72A6H2Ug9gYBg): abdominoplasty with
liposuction 360° and a breast lift with lipofilling, no implants; the intrigue, our ДО, the surgeon's work, the first day.

Anonymised beforehand by anon_ds.py: her whole head (crown, top-knot and neck, the back of the head too) in the interview IMG_4771,
her hair and chin at the top edge of IMG_4664 and IMG_4639 (its first 4.4 s), the lower-back tattoo in IMG_4664, the operating-room monitor with her ДО photos in IMG_4519;
the cut-aways from IMG_4664 are taken where the tattoo does not show. Her nipples carry the clinic's stickers.
Speech: the original sound, every thought said to its end, long pauses shrunk to 0.45 s; subtitles: the real words one at a time; every text static from the first frame,
inside y 270–1600.
1 — «Моя пациентка чуть не ушла с операционного стола…»: Anna Romanovna on the day of the operation telling what we will do
    (IMG_4638, pushed in: the patient at the left edge cropped off; from 3 s our ДО photos under her words, straight, 3/4 and
    side, 2.4 s each, her chin and hair blurred), then the interview (IMG_4771 «Ну, расскажите, как вы к нам
    вчера приехали…» — «…мне было очень дико страшно»), a slow push-in on her;
2 — «41 год. Трое родов. Два года размышлений об операции.»: the examination (IMG_4639) in sync, cut-aways from IMG_4664 (bending
    forward, pushed in on the abdomen; the profile); on «перерастянута передняя брюшная стенка» a small diastasis animation
    (the recti drifting apart, «диастаз»; on «ушьём» they close, stitches);
3 — the result in the operating room (IMG_4519, to «…наслаждаться своим прекрасным телом») in sync, pushing in on the waist and then the breast; the procedures,
    «И всё это без имплантов!», «Сразу после операции.» at the bottom (over the fresh scars);
4 — «Прошли всего сутки после комплексной операции»: the ward dialogue (IMG_4771) and her getting up and walking, in one take,
    to «…я так не выпрямлюсь», then «По ощущениям хочется, чтобы поставили обезбол…» — «…всё равно ставят»; no music, no effects;
5 — the main question (IMG_4771 «Вы рады, что…» — «…это, наверное, тот результат, который я хотела»), Anna Romanovna's words at
    the bottom.

usage: python3 stories_ds.py UP_DIR OUT_DIR [story numbers]
(UP_DIR: IMG_4519/4639/4664/4771.MP4 anonymised, IMG_4638.MP4 as it is; its parent: fill.json, fill2.json — the checked words)
"""
import os, sys, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stories_flr as F  # noqa: E402  (reads UP_DIR OUT_DIR [n] from sys.argv)
from stories_flr import (W, H, FPS, X, TOP, BOT, BOLD, THIN, S, WHITE, POWDER, NAVY, mont, wrap, lines_h, put, shade, canvas,
                         done, bottom, frames, speech, words_in, render, dur, tighten)  # noqa: E402

F.FIX.update({"ушьем": "ушьём", "счет": "счёт", "ее": "её", "все-таки": "всё-таки", "тянет?": "тянет", "еще": "ещё"})


# ------------------------------------------------------------------ helpers
def zoomed(gen, zf):
    """frames pushed in: zf(i) -> (zoom, cx, cy) in frame coordinates"""
    for i, fr in enumerate(gen):
        z, cx, cy = zf(i)
        if z > 1.001:
            cw, ch = W / z, H / z; x0 = min(max(cx - cw / 2, 0), W - cw); y0 = min(max(cy - ch / 2, 0), H - ch)
            fr = np.asarray(Image.fromarray(fr).crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.BICUBIC))
        yield fr


def ease(k): k = min(max(k, 0.0), 1.0); return k * k * (3 - 2 * k)


def ramp(t, keys):
    """keys [(t, value)] -> eased value at t"""
    if t <= keys[0][0]: return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1: return v0 + (v1 - v0) * ease((t - t0) / max(1e-6, t1 - t0))
    return keys[-1][1]


def story_t(segs, name, t):
    off = 0.0
    for nm, s0, s1 in segs:
        if nm == name and s0 <= t < s1: return off + t - s0
        off += s1 - s0
    return off


def cut(segs, inserts):
    """the kept segments in sync, except the source spans of `inserts` [(name, a, b, (clip, start, zoom, cx, cy))]: there the clip
    runs from `start` instead (pushed in by `zoom` around cx, cy)"""
    for name, s0, s1 in segs:
        t = s0
        for iname, a, b, (clip, st, z, cx, cy) in sorted([i for i in inserts if i[0] == name], key=lambda i: i[1]):
            a, b = max(a, s0), min(b, s1)
            if b - a < 1 / FPS: continue
            if a > t: yield from frames(name, t, a - t)
            yield from zoomed(frames(clip, st, b - a), lambda i, z=z, cx=cx, cy=cy: (z + 0.0015 * i, cx, cy))
            t = b
        if s1 - t >= 1 / FPS: yield from frames(name, t, s1 - t)


def joined(n, parts):
    """each part levelled on its own, then put together"""
    outs = [speech(n * 10 + i, p, 0.12 if i + 1 < len(parts) else 0.4) for i, p in enumerate(parts)]
    aud = os.path.join(F.TMP, f"a{n}.m4a"); ins = sum([["-i", o] for o in outs], [])
    subprocess.run(["ffmpeg", "-v", "error", "-y"] + ins + ["-filter_complex", "".join(f"[{i}:a]" for i in range(len(outs)))
                    + f"concat=n={len(outs)}:v=0:a=1", "-c:a", "aac", "-b:a", "192k", aud], check=True)
    return aud


def emoji(ch, px):
    f = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf", 109)
    im = Image.new("RGBA", (136, 128), (0, 0, 0, 0)); ImageDraw.Draw(im).text((0, 0), ch, font=f, embedded_color=True)
    return im.crop(im.getbbox()).resize((px, px), Image.LANCZOS)


# ------------------------------------------------------------------ the diastasis card
CX, CY, CW, CH = 120, 300, 840, 440                     # the card: upper middle, over the chest


def diastasis(gap, stitch, alpha):
    """the card as RGBA (W x H): two rectus muscles `gap` px apart (0 = closed), `stitch` 0..1 stitches along the midline"""
    s = S; im = Image.new("RGBA", (W * s, H * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((CX * s, CY * s, (CX + CW) * s, (CY + CH) * s), 36 * s, fill=NAVY + (int(225 * alpha),))
    mx, top, mh, mw = CX + 220, CY + 50, CH - 100, 92                       # the muscles: centred at mx, mw wide
    col, line = (206, 112, 104, int(255 * alpha)), (236, 170, 160, int(255 * alpha))
    d.rectangle(((mx - gap / 2 - 6) * s, top * s, (mx + gap / 2 + 6) * s, (top + mh) * s), fill=(226, 206, 198, int(225 * alpha)))
    for sign in (-1, 1):
        x0 = mx + sign * gap / 2 - (mw if sign < 0 else 0)
        d.rounded_rectangle((x0 * s, top * s, (x0 + mw) * s, (top + mh) * s), 40 * s, fill=col)
        for k in range(1, 4):
            y = top + mh * k / 4; d.line((x0 * s + 14 * s, y * s, (x0 + mw) * s - 14 * s, y * s), fill=line, width=4 * s)
    if gap > 24 and stitch < 0.05:                                             # the arrows: drifting apart
        for sign in (-1, 1):
            xe = mx + sign * (gap / 2 + mw + 40); xs = mx + sign * (gap / 2 + mw + 8); y = top + mh / 2
            d.line((xs * s, y * s, xe * s, y * s), fill=POWDER + (int(255 * alpha),), width=6 * s)
            d.polygon([(xe * s, (y - 14) * s), (xe * s, (y + 14) * s), ((xe + sign * 20) * s, y * s)], fill=POWDER + (int(255 * alpha),))
    n = int(round(stitch * 6))
    for k in range(n):                                                         # stitches: little crosses down the midline
        y = top + 30 + (mh - 60) * k / 5
        for dx in (-1, 1): d.line(((mx - 16) * s, (y - 16 * dx) * s, (mx + 16) * s, (y + 16 * dx) * s), fill=WHITE + (int(255 * alpha),), width=5 * s)
    ft, fs = mont(54, BOLD), mont(40, THIN); tx = CX + 430
    d.text((tx * s, (CY + 110) * s), "ДИАСТАЗ", font=ft, fill=POWDER + (int(255 * alpha),))
    y = CY + 190
    for r in ("расхождение", "прямых мышц", "живота"):
        d.text((tx * s, y * s), r, font=fs, fill=WHITE + (int(255 * alpha),)); y += 52
    return np.asarray(im.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255


def with_card(gen, t0, t_close, t_end):
    """the card fades in at t0, the muscles drift apart, close from t_close (stitches), stays until t_end"""
    cache = {}
    for i, fr in enumerate(gen):
        t = i / FPS
        if t < t0 or t > t_end + 0.3: yield fr; continue
        a = min(1.0, (t - t0) / 0.3) * min(1.0, max(0.0, (t_end + 0.3 - t) / 0.3))
        gap = 18 + 92 * ease((t - t0) / 1.2) if t < t_close else 110 * (1 - ease((t - t_close) / 0.9))
        st = 0.0 if t < t_close + 0.5 else ease((t - t_close - 0.5) / 0.8)
        key = (round(gap / 3), round(st * 6), round(a * 10))
        if key not in cache: cache[key] = diastasis(key[0] * 3, key[1] / 6, key[2] / 10)
        c = cache[key]; m = c[..., 3:]
        yield (fr.astype(np.float32) * (1 - m) + c[..., :3] * 255 * m).clip(0, 255).astype(np.uint8)


# ------------------------------------------------------------------ stories
DO_PHOTOS = [("4642", 270), ("4647", 400), ("4653", 460)]      # our ДО: straight, 3/4, side; blurred from the top down to y (photo px)


def do_photo(name, y_px):
    """the ДО photo as a 1080x1920 frame: her chin, lips and hair at the top blurred, full width, soft edge"""
    from PIL import ImageOps, ImageFilter
    im = ImageOps.exif_transpose(Image.open(os.path.join(F.SRC, f"IMG_{name}.JPG"))).convert("RGB").resize((W, H), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32)
    b = np.asarray(im.resize((W // 4, H // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(16)).resize((W, H), Image.BICUBIC)).astype(np.float32)
    y = y_px * W / 1536                                                         # photo px -> frame px
    m = np.clip((y + 60 - np.arange(H)) / 120, 0, 1)[:, None, None]
    return (a * (1 - m) + b * m).astype(np.uint8)


def with_photos(gen, t0, each, xf=0.2):
    """from t0 the ДО photos, `each` s apiece (a slow push-in), dissolving into one another and back into the video"""
    ph = [do_photo(n, y) for n, y in DO_PHOTOS]; t1 = t0 + each * len(ph)
    for i, fr in enumerate(gen):
        t = i / FPS
        if t < t0 - xf or t >= t1 + xf: yield fr; continue
        k = min(len(ph) - 1, max(0, int((t - t0) // each)))
        z = 1.0 + 0.04 * ((t - t0 - k * each) / each)
        cw, ch = W / z, H / z; x0, y0 = (W - cw) / 2, (H - ch) / 2
        img = np.asarray(Image.fromarray(ph[k]).crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.BICUBIC)).astype(np.float32)
        if t < t0: al = (t - t0 + xf) / xf; out = fr * (1 - al) + img * al
        elif t >= t1: al = (t - t1) / xf; out = img * (1 - al) + fr * al
        else:
            tk = t - t0 - k * each
            if k > 0 and tk < xf:                                                  # dissolve from the previous photo
                prev = np.asarray(Image.fromarray(ph[k - 1]).resize((W, H))).astype(np.float32); al = tk / xf
                out = prev * (1 - al) + img * al
            else: out = img
        yield out.clip(0, 255).astype(np.uint8)


def st1():
    a = tighten("4638", 0.75, 24.95, keep=0.45)                                # Anna Romanovna on the day: «…сегодня мы планируем…»
    b = tighten("4771", 9.65, 40.75, keep=0.45)                               # «Ну, расскажите, как вы к нам вчера приехали…» — «…дико страшно.»

    def gen():
        yield from zoomed(F.sync(a), lambda i: (1.16 + 0.06 * ease(i / (dur(a) * FPS)), 620, 760))   # the patient at the left edge cropped off
        yield from zoomed(F.sync(b), lambda i: (1.0 + 0.10 * ease(i / (dur(b) * FPS)), 480, 900))
    ov, sy = bottom("МОЯ ПАЦИЕНТКА\nЧУТЬ НЕ УШЛА\nС ОПЕРАЦИОННОГО СТОЛА…", "l", 52)
    render(1, with_photos(gen(), 3.0, 2.4), joined(1, [a, b]), ov, words_in(a + b), sy)   # from 3 s: our ДО under her words


def st2():
    segs = tighten("4639", 2.1, 29.3, keep=0.45)                               # «За счёт чего мы это можем увидеть?…» — «…жировые отложения.»
    ins = [("4639", 15.95, 18.3, ("4664", 6.8, 1.25, 540, 860)),              # «объём живота … за счёт того»: bending forward
           ("4639", 19.6, 20.2, ("4664", 10.0, 1.1, 560, 900)),             # «брюшная»: the profile
           ("4639", 23.45, 24.9, ("4664", 17.7, 1.2, 420, 760))]              # «ушьём»: bending once more
    t0 = story_t(segs, "4639", 18.45); tc = story_t(segs, "4639", 23.55)      # «перерастянута…», «ушьём»
    ov, sy = bottom("41 ГОД. ТРОЕ РОДОВ.\nДВА ГОДА РАЗМЫШЛЕНИЙ\nОБ ОПЕРАЦИИ.", "l", 56)
    render(2, with_card(cut(segs, ins), t0, tc, story_t(segs, "4639", 26.3)), speech(2, segs), ov, words_in(segs), sy)


def block3():
    im, dr = canvas(); fl, fh, ff = mont(42, THIN), mont(56, BOLD), mont(40, THIN)
    lr = wrap("Абдоминопластика\nЛипосакция 360°\nПодтяжка груди с липофилингом", fl, W - 2 * X)
    hr = wrap("И ВСЁ ЭТО\nБЕЗ ИМПЛАНТОВ!", fh, W - 2 * X); fr = wrap("Сразу после операции.", ff, W - 2 * X)
    y = BOT - lines_h(fr, 40, 1.3); fy = y; y -= 26 + lines_h(hr, 56, 1.12); hy = y; y -= 22 + lines_h(lr, 42, 1.3); ly = y
    shade(im, (-100, ly - 40, W + 100, BOT + 60), 0.36, blur=80)            # a light veil: the result on the table stays visible
    from PIL import ImageFilter
    gl = Image.new("RGBA", im.size, (0, 0, 0, 0)); dg = ImageDraw.Draw(gl)     # a soft dark glow behind the letters instead
    for rows, f, sz, lh, y in ((lr, fl, 42, 1.3, ly), (hr, fh, 56, 1.12, hy), (fr, ff, 40, 1.3, fy)):
        put(dg, rows, f, sz, lh, X, y, col=(0, 0, 0))
    gl = gl.filter(ImageFilter.GaussianBlur(7 * S)); gl.putalpha(gl.getchannel("A").point(lambda v: min(255, v * 2.2)))
    im.alpha_composite(gl)
    put(dr, lr, fl, 42, 1.3, X, ly); put(dr, hr, fh, 56, 1.12, X, hy, col=POWDER); put(dr, fr, ff, 40, 1.3, X, fy)
    return done(im), ly - 80


def st3():
    segs = tighten("4519", 0.0, 22.45, keep=0.45)                             # «Мы закончили операцию…» — «…своим прекрасным телом.»
    tw0, tw1 = story_t(segs, "4519", 3.8), story_t(segs, "4519", 8.9)        # «посмотрите, какую хорошую талию…»
    tb0 = story_t(segs, "4519", 9.5)                                          # «Сделали подтяжку груди…»
    zk = [(0, 1.0), (tw0, 1.0), (tw0 + 0.8, 1.18), (tw1, 1.18), (tb0, 1.0), (tb0 + 0.9, 1.3), (99, 1.32)]
    ck = [(0, 560.0), (tw1, 560.0), (tb0 + 0.6, 415.0), (99, 415.0)]               # the waist, then the breast, both kept
    yk = [(0, 1300.0), (tw1, 1300.0), (tb0 + 0.6, 1120.0), (99, 1120.0)]           # above the text block
    zf = lambda i: (ramp(i / FPS, zk), ramp(i / FPS, ck), ramp(i / FPS, yk))
    ov, sy = block3()
    render(3, zoomed(F.sync(segs), zf), speech(3, segs), ov, words_in(segs), sy)


def st4():
    segs = (tighten("4771", 262.25, 273.4, keep=0.45) + [("4771", 273.4, 286.0)] + tighten("4771", 286.0, 292.6, keep=0.45)
            + tighten("4771", 323.35, 340.75, keep=0.45))     # «Как по болевым ощущениям?…» — «…я так не выпрямлюсь.», «По ощущениям…» — «…всё равно ставят.»
    ov, sy = bottom("ПРОШЛИ ВСЕГО СУТКИ\nПОСЛЕ КОМПЛЕКСНОЙ\nОПЕРАЦИИ", "l", 58)
    render(4, F.sync(segs), speech(4, segs), ov, words_in(segs), sy)


def st5():
    segs = tighten("4771", 341.25, 398.3, keep=0.45)                          # «Вы скажите, вы рады…» — «…тот результат, который я хотела.»
    im, dr = canvas(); fb, ft = mont(46, BOLD), mont(42, THIN)
    br = wrap("Знаете, как же приятно мне\nслышать такие слова\nот своих пациенток", fb, W - 2 * X)
    tr = wrap("Совсем скоро встретимся на перевязке\nи обязательно поделимся с вами\nрезультатом после восстановления.", ft, W - 2 * X)
    y = BOT - lines_h(tr, 42, 1.3); ty = y; y -= 26 + lines_h(br, 46, 1.2); by = y
    shade(im, (-100, by - 170, W + 100, BOT + 140), 0.7)
    put(dr, br, fb, 46, 1.2, X, by); put(dr, tr, ft, 42, 1.3, X, ty)
    e = emoji("🫂", 52); ex = X + fb.getlength(br[-1]) / S + 14; ey = by + (len(br) - 1) * 46 * 1.2 - 2
    im.alpha_composite(e.resize((52 * S, 52 * S), Image.LANCZOS), (int(ex * S), int(ey * S)))
    render(5, F.sync(segs), speech(5, segs), done(im), words_in(segs), by - 80)


if __name__ == "__main__":
    for n, f in [(1, st1), (2, st2), (3, st3), (4, st4), (5, st5)]:
        if not F.ONLY or n in F.ONLY: f()
