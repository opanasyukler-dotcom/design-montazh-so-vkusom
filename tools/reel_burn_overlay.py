#!/usr/bin/env python3
"""Reels «Наконец-то всё на своих местах!» — the client's own edit (ref.mov, 1080x1920 60 fps, her sound) kept as it is,
only dressed: the text by meaning on navy plates in the lower part (never over the face or the breasts, no darkening of the picture),
her words as subtitles where the edit has none, the lift shown with navy dashed levels and an arrow after each slider, sound effects
(the client's key clicks and tick + swooshes, a boom on the flash, pops, a glass ring at the end) mixed over her sound.

usage: REEL_SRC=<dir: logo.png, keys/, tick.wav, _work/ref.mov>  python3 tools/reel_burn_overlay.py [--preview t1,t2]
"""
import os, sys, subprocess, wave, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reel_dynamic_burn as R
from reel_dynamic_burn import W, H, SR, NAVY, PINK, WHITE, cl, eo, eio, eback, lerp, bebas, mont, alpha_img, blend

ROOT, SRC, WORK = R.ROOT, R.SRC, R.WORK
NAME = "Reels_burn_final"; FPS = 60
REF = os.path.join(WORK, "ref.mov")

# ---------------- the client's edit: where things are (measured on ref.mov)
# cuts: 0.93 zoom on ДО · 1.58 flash · 1.75 front pair · 4.75 examination · 5.48 OR · 6.02 surgeon · 6.60 her clip · 9.03 3/4 pair · 12.07 side pair
# sliders: front 2.00–3.20 (ПОСЛЕ from the left) · 3/4 9.93–10.30 · side 13.20–13.55 (ПОСЛЕ from the right); her clip has its own subtitles 6.6–9.0
DUR = 919 / FPS

def rr(x0, y0, x1, y1, r):
    m = np.zeros((H, W), np.uint8); x0, y0, x1, y1, r = int(x0), int(y0), int(x1), int(y1), int(r)
    cv2.rectangle(m, (x0 + r, y0), (x1 - r, y1), 255, -1); cv2.rectangle(m, (x0, y0 + r), (x1, y1 - r), 255, -1)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)): cv2.circle(m, (cx, cy), r, 255, -1, cv2.LINE_AA)
    return m
class Plate:
    """a navy plate with a pink hairline, bottom-anchored; it springs open, then the words rise in one by one (a key click each)"""
    def __init__(s, lines, size, bottom, font="bebas", wght=500, maxw=860, stag=0.06, sub=None, sub_size=34, op=0.86):
        s.hd = R.Head(lines, size, 0, maxw=maxw, stag=stag, font=font, wght=wght); s.stag = stag; s.op = op
        s.sub = R.Head([sub], sub_size, 0, maxw=maxw, stag=stag, font="mont", wght=400) if sub else None      # an optional small line under the headline
        sh = s.sub.h + 4 if s.sub else 0
        s.w = max(w for _, w in s.hd.rows + (s.sub.rows if s.sub else [])) + 2 * 44; s.h = s.hd.h + sh + (44 if font == "bebas" else 36)
        s.x0 = W / 2 - s.w / 2; s.y0 = bottom - s.h; s.hd.y = s.y0 + (16 if font == "bebas" else 10); s.n = s.hd.n
        if s.sub: s.sub.y = s.hd.y + s.hd.h + 6
    def draw(s, fr, t, t0, t1):
        if t < t0 or t > t1 + 0.3: return
        p = eback((t - t0) / 0.3); out = 1 - eio((t - t1) / 0.25); sw = s.w * min(1, p); cx, cy = W / 2, s.y0 + s.h / 2
        if sw > 4:
            m = rr(cx - sw / 2, cy - s.h * min(1, p) / 2, cx + sw / 2, cy + s.h * min(1, p) / 2, 26).astype(np.float32) / 255
            blend(fr, m, 0, 0, NAVY, s.op * out)
            e = cv2.morphologyEx((m > 0.5).astype(np.uint8) * 255, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)); blend(fr, e.astype(np.float32) / 255, 0, 0, PINK, 0.9 * out)
        if t > t0 + 0.18: s.hd.draw(fr, t, t0 + 0.18, t1)
        if s.sub and t > t0 + 0.18 + s.n * s.stag: s.sub.draw(fr, t, t0 + 0.18 + s.n * s.stag, t1)

def caption(fr, txt, y, t, t0, t1, size=42):
    p = eo((t - t0) / 0.25) * (1 - eio((t - t1) / 0.2))
    if p <= 0: return
    a = R._cap(txt, size); x0 = int(W / 2 - a.shape[1] / 2); y0 = int(y + 14 * (1 - p))
    reg = fr[y0:y0 + a.shape[0], x0:x0 + a.shape[1]]; lum = float((reg.mean(2) * a).sum() / (a.sum() + 1e-6))
    blend(fr, a, x0, y0, NAVY if lum > 0.62 else WHITE, p)                    # navy letters over white underwear / walls, white elsewhere — no underlay

def dashed_h(fr, y, x0, x1, p, op=1.0, dash=16):
    if p <= 0: return
    m = np.zeros((H, W), np.uint8); xe = lerp(x0, x1, p); x = x0
    while x < xe: cv2.line(m, (int(x), int(y)), (int(min(x + dash, xe)), int(y)), 255, 5, cv2.LINE_AA); x += 2 * dash
    blend(fr, m.astype(np.float32) / 255, 0, 0, NAVY, op)
def arrow_up(fr, x, y0, y1, p, op=1.0):
    if p <= 0: return
    m = np.zeros((H, W), np.uint8); ye = lerp(y0, y1, p); cv2.line(m, (int(x), int(y0)), (int(x), int(ye + 10)), 255, 6, cv2.LINE_AA)
    cv2.fillPoly(m, [np.int32([(x, ye - 22), (x - 16, ye + 6), (x + 16, ye + 6)])], 255, cv2.LINE_AA); blend(fr, m.astype(np.float32) / 255, 0, 0, NAVY, op)
LIFT = [(3.30, 4.70, 628, 511, 515, 400, 640),        # (t0, t1, ДО nipple row, ПОСЛЕ row, arrow x, line x0, x1) — between the breasts, front
        (10.40, 11.95, 712, 605, 905, 840, 975)]       # 3/4: beside the breast
def lift(fr, t):
    for t0, t1, yd, yp, ax, x0, x1 in LIFT:
        if not (t0 <= t <= t1 + 0.3): continue
        out = 1 - eio((t - t1) / 0.3); dashed_h(fr, yd, x0, x1, eo((t - t0) / 0.3), 0.8 * out)
        dashed_h(fr, yp, x0, x1, eo((t - t0 - 0.3) / 0.3), out); arrow_up(fr, ax, yd - 6, yp + 14, eo((t - t0 - 0.55) / 0.45), out)

def chip_fade(fr, txt, x, y, t, t0, t1):
    op = eo((t - t0) / 0.2) * (1 - eio((t - t1) / 0.2))
    if op > 0: R.chip(fr, txt, x, y, op)

def sparkle(fr, cx, cy, r, t, t0):
    lt = t - t0
    if lt < 0 or lt > 1.2: return
    s = eback(lt / 0.3) * (1 - eio((lt - 0.8) / 0.4)); a = -np.pi / 2 + lt * 1.2
    pts = [(cx + (r * s if k % 2 == 0 else r * s * 0.22) * np.cos(a + k * np.pi / 4), cy + (r * s if k % 2 == 0 else r * s * 0.22) * np.sin(a + k * np.pi / 4)) for k in range(8)]
    m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.int32(pts)], 255, cv2.LINE_AA); blend(fr, m.astype(np.float32) / 255, 0, 0, PINK, 1)

# ---------------- the text, by meaning (plates bottom-anchored at 1350: below the breasts and her logo, above the subtitles)
B0 = 1350
TEXT = [(Plate(["ГРУДЬ ПОТЕРЯЛА ФОРМУ", "*И ОПУСТИЛАСЬ*"], 84, B0), 0.05, 1.50),                   # ДО
        (Plate(["НАКОНЕЦ-ТО ВСЕ", "*НА СВОИХ МЕСТАХ!*"], 96, B0), 1.72, 4.66),                      # the reveal — the headline
        (Plate(["ВЫПОЛНИЛИ", "*ПОДТЯЖКУ ГРУДИ*", "БЕЗ ИМПЛАНТОВ"], 84, 1070), 4.80, 6.52),                           # examination, operating room, surgeon: below the breasts, above the surgeon’s face
        (Plate(["Я *ХУДЕЕ СТАЛА*"], 96, B0, sub="5 дней после операции", op=0.98), 6.66, 8.98),   # her clip: her own words, the day count small; solid — it hides the edit's own misspelt subtitle
        (Plate(["*Задача:* вернуть более высокое", "положение груди и скорректировать", "её форму."], 40, B0, font="mont", wght=500, stag=0.04), 9.08, 12.0),   # 3/4: the task and how it came out
        (Plate(["СРАЗУ ЧУВСТВУЕШЬ СЕБЯ", "*ДРУГИМ ЧЕЛОВЕКОМ*"], 80, B0), 12.12, 99)]               # side, to the end
CAP_Y = 1400
CAPS = [(1.06, 1.88, "Господи, наконец-то"), (1.88, 3.15, "они на своих местах."),               # her voice where the edit has no subtitles
        (9.44, 11.5, "Прямо вот всё, когда на своём месте,")]                                     # «…сразу чувствуешь себя другим человеком» — the headline itself says it
DISC = [(13.95, "Это первые дни после операции."), (14.05, "Форма груди и рубцы продолжат меняться.")]
CHIPS = [("ДО", 80, 1490, 0.15, 1.95), ("ПОСЛЕ", 80, 1490, 3.2, 4.66), ("ДО", 80, 1490, 9.1, 9.95), ("ПОСЛЕ", 80, 1490, 10.3, 12.0), ("ДО", 80, 1490, 12.2, 13.2)]

def overlay(fr, t):
    lift(fr, t)
    for pl, t0, t1 in TEXT: pl.draw(fr, t, t0, t1)
    sparkle(fr, 140, TEXT[1][0].y0 + 6, 34, t, 2.3); sparkle(fr, 950, TEXT[1][0].y0 + TEXT[1][0].h - 10, 24, t, 2.55)
    for t0, t1, txt in CAPS: caption(fr, txt, CAP_Y, t, t0, t1, 42 if len(txt) < 30 else 38)
    if t < 13.9:
        for txt, x, y, t0, t1 in CHIPS: chip_fade(fr, txt, x, y, t, t0, t1)
    for j, (t0, ln) in enumerate(DISC): caption(fr, ln, 1540 + j * 38, t, t0, 99, 28)       # below her logo
    return fr

# ---------------- sound: her edit's track untouched, the effects on top
def sfx(n):
    out = np.zeros(n + 3 * SR); KEYS = [R._load(os.path.join(SRC, "keys", f"k{i:03d}.wav")) for i in range(1, 9)]; TICK = R._load(os.path.join(SRC, "tick.wav"))
    def put(x, t, g): i = int(max(0, t) * SR); seg = out[i:i + len(x)]; seg += x[:len(seg)] * g
    for j, (pl, t0, _) in enumerate(TEXT):
        put(R.pop(900, 420, 0.08), t0, 0.22)
        for w in range(pl.n): put(KEYS[(w + j) % 8], t0 + 0.18 + w * pl.stag, 0.2)
    for c in (0.93, 4.75, 5.48, 6.02, 6.60, 9.03, 12.07): put(R.swoosh(0.4), c - 0.25, 0.13)
    put(R.boom(), 1.58, 0.32); put(R.swoosh(1.1), 2.0, 0.16); put(R.swoosh(0.45), 9.9, 0.16); put(R.swoosh(0.45), 13.17, 0.16)
    for t0, *_ in LIFT: put(R.pop(), t0, 0.2); put(R.pop(1300, 500), t0 + 0.3, 0.2); put(TICK, t0 + 1.0, 0.35)
    for _, _, _, t0, _ in CHIPS: put(TICK, t0, 0.22)
    put(R.glass(1174.7), 12.2, 0.07); put(R.glass(1568), 13.95, 0.06)
    return out[:n]
def build_audio(path):
    tmp = path + ".src.wav"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", REF, "-vn", "-ac", "2", "-ar", str(SR), tmp], check=True)
    w = wave.open(tmp); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64).reshape(-1, 2) / 32768; os.remove(tmp)
    n = len(x); mix = x + sfx(n)[:, None] * np.float64([[0.95, 1.0]]) * 0.6
    mix /= max(1, np.abs(mix).max() / 0.98)
    with wave.open(path, "wb") as o: o.setnchannels(2); o.setsampwidth(2); o.setframerate(SR); o.writeframes((mix * 32767).astype(np.int16).tobytes())

def frames():
    cap = cv2.VideoCapture(REF)
    while True:
        ok, f = cap.read()
        if not ok: return
        yield cv2.cvtColor(f, cv2.COLOR_BGR2RGB).astype(np.float32) / 255
def to8(fr): return (np.clip(fr, 0, 1) * 255 + 0.5).astype(np.uint8)
if __name__ == "__main__":
    if "--preview" in sys.argv:
        ts = sorted(float(x) for x in sys.argv[sys.argv.index("--preview") + 1].split(",")); want = {int(round(t * FPS)): t for t in ts}
        for i, fr in enumerate(frames()):
            if i in want: cv2.imwrite(os.path.join(WORK, f"ov_{want[i]:05.2f}.jpg"), cv2.cvtColor(to8(overlay(fr, i / FPS)), cv2.COLOR_RGB2BGR))
            if i > max(want): break
        sys.exit()
    build_audio(os.path.join(WORK, "ov_mix.wav"))
    vid = os.path.join(WORK, "ov_video.mp4")
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", vid], stdin=subprocess.PIPE)
    for i, fr in enumerate(frames()): p.stdin.write(to8(overlay(fr, i / FPS)).tobytes())
    p.stdin.close(); p.wait()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", vid, "-i", os.path.join(WORK, "ov_mix.wav"), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
                    os.path.join(ROOT, f"{NAME}.mp4")], check=True)
    print("done")
