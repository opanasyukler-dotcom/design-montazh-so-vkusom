#!/usr/bin/env python3
"""Reels — динамичный монтаж под трек «Burn For You»: грудь через 5 дней после операции.

Every cut lands on a beat of the track (librosa beat grid, reel time = track time - T0); every shot is used once, in story order:
the patient (ДО in motion, the surgeon's voice from the examination; the examination and marking with its own sound) → the surgeon
(the operating room, 0.5x slow motion, the close-up) → the results: front / 3/4 / side, ДО for 2 beats, the slider on a beat
(the 3/4 one on the chorus drop), ПОСЛЕ for 2 beats; her own clip and voice; the logo. The music ducks under the voices.
The patient is never shown above the neck (heads faded out / cropped; her own clip comes with the face blurred).

usage: REEL_SRC=<dir: logo.png, _work/{track.wav, beats.npy, p_{do,po}_{front,34,side}.png (tools/align_pairs_full.py),
                 do_vid.mp4, mark.mp4, surg.mp4, po_vid.mp4 (30 fps 1080x1920), or120.mp4 (120 fps 1080x1920),
                 IMG_0361/0362/0375.wav (48 kHz sound of do_vid / mark / po_vid)}>
       python3 tools/reel_dynamic_burn.py [--preview t1,t2 | --cover | --audio-only]
"""
import os, sys, subprocess, wave, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.environ.get("REEL_SRC", os.path.join(ROOT, "dl_dynamic_burn"))
WORK = os.path.join(SRC, "_work")
NAME = "Reels_dynamic_burn"
W, H, FPS, SR = 1080, 1920, 30, 48000
NAVY = np.float32([0, 12, 40]) / 255; PINK = np.float32([233, 197, 193]) / 255; WHITE = np.float32([1, 1, 1]); DEEP = np.float32([0, 5, 20]) / 255

def cl(x): return min(1.0, max(0.0, x))
def eo(x): x = cl(x); return 1 - (1 - x) ** 3
def eio(x): x = cl(x); return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2
def eback(x): x = cl(x); c = 1.7; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def lerp(a, b, p): return a + (b - a) * p

# ---------------- beat grid
T0 = 3.0                                                               # the reel starts 3 s into the track: its first big hit lands at 1.22 s
B = np.load(os.path.join(WORK, "beats.npy")) - T0
B = B[B > 0]                                                           # B[k]: k-th beat in reel time (B[2] = 1.25 the hit, B[34] = 16.99 the drop)

# ---------------- text
FD = os.path.join(ROOT, "fonts"); _FC = {}
def bebas(size):
    if ("b", size) not in _FC: _FC[("b", size)] = ImageFont.truetype(os.path.join(FD, "bebas-neue-700-normal.woff"), size)
    return _FC[("b", size)]
def mont(size, wght=300):
    if ("m", size, wght) not in _FC:
        f = ImageFont.truetype(os.path.join(FD, "Montserrat-VariableFont_wght.ttf"), size); f.set_variation_by_axes([wght]); _FC[("m", size, wght)] = f
    return _FC[("m", size, wght)]
def alpha_img(txt, f):
    asc, desc = f.getmetrics(); P = int(f.size * 0.18); im = Image.new("L", (int(f.getlength(txt)) + 8, asc + desc + 4 + 2 * P), 0)
    ImageDraw.Draw(im).text((4, 2 + P + asc), txt, font=f, fill=255, anchor="ls"); return np.asarray(im, np.float32) / 255
def blend(fr, a, x, y, col, op=1.0):
    x, y = int(round(x)), int(round(y)); h, w = a.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0 or op <= 0.003: return
    m = a[y0 - y:y1 - y, x0 - x:x1 - x, None] * op; reg = fr[y0:y1, x0:x1]; reg *= 1 - m; reg += m * col

class Head:
    """centred Bebas lines (*word* = pink); every word rises and fades in on its own beat-fraction"""
    def __init__(s, lines, size, y, maxw=920, stag=0.07):
        while max(bebas(size).getlength(ln.replace("*", "")) for ln in lines) > maxw: size -= 2
        f = bebas(size); s.rows = []; pink = False; s.y = y; s.lh = int(size * 0.95); s.stag = stag; i = 0
        for ln in lines:
            row, x = [], 0
            for wd in ln.split(" "):
                if wd.startswith("*"): pink = True
                a = alpha_img(wd.replace("*", ""), f); row.append((a, x, PINK if pink else WHITE, i)); i += 1; x += a.shape[1] + int(size * 0.18)
                if wd.endswith("*"): pink = False
            s.rows.append((row, x - int(size * 0.18)))
        s.h = s.lh * len(lines)
    def draw(s, fr, t, t0, t1=99.0):
        lt = t - t0; out = 1 - eio((t - t1) / 0.25)
        if lt < 0 or out <= 0: return
        for r, (row, w) in enumerate(s.rows):
            for a, x, col, i in row:
                p = eo((lt - i * s.stag) / 0.35)
                if p > 0: blend(fr, a, W / 2 - w / 2 + x - 4, s.y + r * s.lh + 40 * (1 - p), col, p * out)

def caption(fr, txt, y, t, t0, t1, size=40):
    """thin Montserrat, centred, no underlay"""
    p = eo((t - t0) / 0.3) * (1 - eio((t - t1 + 0.25) / 0.25))
    if p <= 0: return
    a = _cap(txt, size); blend(fr, a, W / 2 - a.shape[1] / 2, y + 16 * (1 - p), WHITE, p)
_CAPS = {}
def _cap(txt, size):
    if (txt, size) not in _CAPS: _CAPS[(txt, size)] = alpha_img(txt, mont(size, 300))
    return _CAPS[(txt, size)]

def chip(fr, txt, x, y, op=1.0):
    if op <= 0: return
    a = alpha_img(txt, mont(30, 600)); w, h = a.shape[1] + 34, 58
    box = np.zeros((h + 4, w + 4), np.float32); box[2:h + 2, 2:w + 2] = 1; blend(fr, box, x, y, NAVY, 0.8 * op)
    ln = np.zeros((h + 4, w + 4), np.uint8); cv2.rectangle(ln, (2, 2), (w + 1, h + 1), 255, 2, cv2.LINE_AA); blend(fr, ln.astype(np.float32) / 255, x, y, PINK, op)
    blend(fr, a, x + 17, y + 2 + (h - a.shape[0]) / 2 + 2, WHITE, op)

_lg = np.asarray(Image.open(os.path.join(SRC, "logo.png")).convert("RGBA"))[..., 3].astype(np.float32) / 255
_ys, _xs = np.where(_lg > 0.05); _lg = _lg[_ys.min():_ys.max() + 1, _xs.min():_xs.max() + 1]
def logo_alpha(width): return cv2.resize(_lg, (width, int(_lg.shape[0] * width / _lg.shape[1])), interpolation=cv2.INTER_AREA)
LOGO_S = logo_alpha(200); LOGO_L = logo_alpha(380)

# ---------------- sources
class Src:
    """sequential reader (seeks only by reopening); the frame passes through fx (cleanup) once"""
    def __init__(s, name, fps=30, fx=None): s.path = os.path.join(WORK, name); s.fps = fps; s.fx = fx; s.cap = None; s.i = -1; s.f = None; s.out = None
    def get(s, i):
        i = max(0, int(i))
        if s.cap is None or i < s.i: s.cap = cv2.VideoCapture(s.path); s.i = -1
        moved = False
        while s.i < i:
            ok, f = s.cap.read()
            if not ok: break
            s.i += 1; s.f = f; moved = True
        if moved or s.out is None:
            f = s.fx(s.f) if s.fx else s.f; s.out = cv2.cvtColor(f, cv2.COLOR_BGR2RGB).astype(np.float32) / 255
        return s.out
    def at(s, t): return s.get(round(t * s.fps))

def detext(f, y0=1200, y1=1370):
    """her clip has white subtitles burned in at y≈1240–1330: thin bright strokes → inpainted"""
    b = f[y0:y1]; hsv = cv2.cvtColor(b, cv2.COLOR_BGR2HSV); g = cv2.cvtColor(b, cv2.COLOR_BGR2GRAY)
    th = cv2.morphologyEx(g, cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
    m = ((th > 18) & (hsv[..., 1] < 70) & (g > 150)).astype(np.uint8) * 255; m = cv2.dilate(m, np.ones((5, 5), np.uint8))
    out = f.copy(); out[y0:y1] = cv2.inpaint(b, m, 4, cv2.INPAINT_TELEA); return out
def surg_half(f):
    """the clip is a split screen (IV bag with an editor watermark on top) — keep the surgeon's half only"""
    return f[960:1920]
V = {"do": Src("do_vid.mp4"), "mark": Src("mark.mp4"), "surg": Src("surg.mp4", fx=surg_half),
     "po": Src("po_vid.mp4", fx=detext), "or": Src("or120.mp4", 120)}

def cover(img, z=1.0, fx=0.5, fy=0.5):
    ih, iw = img.shape[:2]; s = max(W / iw, H / ih) * z
    tx = min(0, max(W - iw * s, W / 2 - fx * iw * s)); ty = min(0, max(H - ih * s, H / 2 - fy * ih * s))
    return cv2.warpAffine(img, np.float32([[s, 0, tx], [0, s, ty]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
def zoomc(img, z, cx=540, cy=960):
    if abs(z - 1) < 1e-3: return img
    return cv2.warpAffine(img, np.float32([[z, 0, cx - cx * z], [0, z, cy - cy * z]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

P = {(a, n): cv2.imread(os.path.join(WORK, f"p_{a}_{n}.png"))[..., ::-1].astype(np.float32) / 255 for a in ("do", "po") for n in ("front", "34", "side")}

# ---------------- the edit: (start beat, kind, args); a shot runs until the next one starts
def b(k): return float(B[k])
SHOTS = [                                        # every shot once, in story order: the patient → the surgeon → the results
    (None, "do", (0.0, 1.0)),                   # ПАЦИЕНТКА: ДО in motion, the hands come down — the surgeon's voice from the examination
    (8, "mark", (0.0, 1.0)),                     # the examination and the marking, its own sound
    (21, "or", (0.3, 1.0, "В ОПЕРАЦИОННОЙ")),    # ХИРУРГ: (source s, speed, label) 120 fps → 0.5 = slow motion
    (23, "surg", (0.6, 1.0, 0.62)),
    (25, "or", (4.9, 0.5, None)),
    (27, "or", (9.2, 0.5, None)),
    (30, "pair", ("front", 32)),                 # РЕЗУЛЬТАТЫ: ДО two beats, the slider on the beat, ПОСЛЕ two beats
    (34, "pair", ("34", 36)),                    # the chorus drop
    (38, "pair", ("side", 40)),
    (42, "po", (0.0, 1.22, 0.8)),                # her own clip and voice: «Господи, наконец-то они на своих местах»
    (48, "po", (6.75, 1.32, 1.0)),               # «…сразу чувствуешь себя другим человеком»
    (57, "end", None),
]
DUR = b(61) + 0.3
STARTS = [0.0 if s[0] is None else b(s[0]) for s in SHOTS]
DROP = b(34)
VOICE = [(1.75, "IMG_0361", 1.75, 4.22),         # (reel s, source wav, from, to): «Отпускаем. Отлично. Спасибо.»
         (b(8), "IMG_0362", 0.0, 6.43),          # the examination
         (b(42), "IMG_0375", 0.0, 2.98),         # «Господи, наконец-то они на своих местах.»
         (b(48), "IMG_0375", 6.75, 11.2)]        # «Прямо вот всё, когда на своём месте, сразу чувствуешь себя другим человеком.»
CAPS = [(2.0, 2.62, "Отпускаем."), (2.94, 4.1, "Отлично. Спасибо."),
        (b(42) + 0.0, b(42) + 1.3, "Господи, наконец-то"), (b(42) + 1.3, b(42) + 2.95, "они на своих местах!"),
        (b(48) + 0.1, b(48) + 2.1, "Прямо вот всё, когда на своём месте,"), (b(48) + 2.45, b(48) + 4.45, "сразу чувствуешь себя другим человеком")]

def vclip(k, st, t, z=1.0, fy=0.5, speed=1.0, fx=0.5):
    return cover(V[k].at(st + t * speed), z, fx, fy)
def pair(n, t, b_slide):
    """ДО until the slide beat, then a pink-lined slider sweeps ПОСЛЕ in from the left; a slow push all along"""
    ts = b(b_slide); z = 1.0 + 0.025 * (t - ts + 1.0)
    d, a = zoomc(P[("do", n)], z, 540, 760), zoomc(P[("po", n)], z, 540, 760)
    p = eio((t - ts) / 0.55)
    if p <= 0: fr = d.copy()
    elif p >= 1: fr = a.copy()
    else:
        x = lerp(-10, W + 10, p); m = np.clip((x - xx[:1]) / 3 + 0.5, 0, 1)[..., None]; fr = d * (1 - m) + a * m
        ln = np.clip(1 - np.abs(xx[:1] - x) / 3, 0, 1)[..., None]; fr = fr * (1 - ln) + PINK * ln
        hd = np.zeros((H, W), np.uint8); cv2.circle(hd, (int(x), 760), 40, 255, -1, cv2.LINE_AA); a_ = hd.astype(np.float32)[..., None] / 255; fr = fr * (1 - a_) + PINK * a_
    return fr, p

xx = np.mgrid[0:1, 0:W][1].astype(np.float32); yy = np.arange(H, dtype=np.float32)[:, None, None]
GBOT = (np.clip((yy - 1150) / 600, 0, 1) ** 1.4 * 0.8).astype(np.float32)
NECK = (1 - np.clip((yy - 330) / 90, 0, 1)).astype(np.float32)        # ДО clips: the chin is in the top ~300 rows → faded to deep navy
GTOP = ((1 - np.clip((yy - 180) / 520, 0, 1)) ** 1.5 * 0.75).astype(np.float32)
def shade(fr, g): fr *= 1 - g; fr += g * DEEP

HOOK = Head(["ГРУДЬ *ЧЕРЕЗ 5 ДНЕЙ*", "ПОСЛЕ ОПЕРАЦИИ"], 104, 272)
HEND = Head(["РЕЗУЛЬТАТ *ЧЕРЕЗ 5 ДНЕЙ*"], 92, 1180)

def shot_at(t):
    i = max(j for j, s in enumerate(STARTS) if s <= t + 1e-6); return i, SHOTS[i], STARTS[i]

def base(t):
    i, (_, kind, arg), t0 = shot_at(t); lt = t - t0
    punch = 0.06 * (1 - eo(lt / 0.32)) if i else 0.0                    # every cut lands with a small zoom punch
    if kind == "do":
        st, z = arg; fr = vclip("do", st, lt, z + 0.01 * lt, 0.0); shade(fr, NECK); shade(fr, GTOP); shade(fr, GBOT)
        chip(fr, "ДО", 80, 1480); HOOK.draw(fr, t, 0.05); return fr
    if kind == "mark":
        st, z = arg; fr = vclip("mark", st, lt, z * (1 + punch) + 0.012 * lt, 0.0); shade(fr, NECK); chip(fr, "ОСМОТР И РАЗМЕТКА", 80, 262, eo(lt / 0.3)); return fr
    if kind == "or":
        st, sp, lab = arg; fr = vclip("or", st, lt, 1.0 + punch + 0.02 * lt, 0.5, sp)
        if lab: chip(fr, lab, 80, 262, eo(lt / 0.3))
        return fr
    if kind == "surg":
        st, z, fx = arg; fr = vclip("surg", st, lt, z * (1 + punch), 0.5, fx=fx)
        shade(fr, GBOT * 0.8); blend(fr, LOGO_S, W / 2 - LOGO_S.shape[1] / 2, 1470, WHITE, 0.9 * eo(lt / 0.25)); return fr
    if kind == "pair":
        n, b_sl = arg; fr, p = pair(n, t, b_sl); fr = zoomc(fr, 1 + punch * (1.6 if t0 == DROP else 1), 540, 760); shade(fr, GTOP * 0.6)
        chip(fr, "ДО" if p < 0.5 else "ПОСЛЕ · 5 дней", 80, 262); return fr
    if kind == "po":
        st, z, fy = arg; fr = vclip("po", st, lt, z * (1 + punch), fy); shade(fr, GBOT * 0.7); chip(fr, "ПОСЛЕ · 5 дней", 80, 262); return fr
    if kind == "end":
        fr = cv2.GaussianBlur(vclip("po", 11.2, 0, 1.32, 1.0), (0, 0), 14); k = eo(lt / 0.6); shade(fr, np.float32(0.35 + 0.3 * k))
        HEND.draw(fr, t, t0 + 0.15); blend(fr, LOGO_L, W / 2 - LOGO_L.shape[1] / 2, 1380, WHITE, eo((lt - 0.5) / 0.6)); return fr
    raise ValueError(kind)

def render(t):
    fr = np.ascontiguousarray(base(t), np.float32)
    for k in (8, 21, 30, 34, 42, 57):                                   # a white flash on the section hits
        d = t - b(k)
        if 0 <= d < 0.18: fr += (1 - fr) * (0.55 if k == 34 else 0.3) * (1 - d / 0.18) ** 2
    if 0 <= t - DROP < 0.3:                                             # the drop shakes
        k = 1 - (t - DROP) / 0.3; fr = np.roll(fr, (int(14 * k * np.sin((t - DROP) * 90)), int(10 * k * np.cos((t - DROP) * 70))), (0, 1))
    for t0, t1, txt in CAPS: caption(fr, txt, 1400, t, t0, t1 + 0.15, 40 if len(txt) < 30 else 36)
    fo = cl((DUR - t) / 0.6); return fr * fo

# ---------------- cover
COVERS = [["ГРУДЬ *ЧЕРЕЗ 5 ДНЕЙ*", "ПОСЛЕ ОПЕРАЦИИ"], ["*ДО И ПОСЛЕ:*", "5 ДНЕЙ ПОСЛЕ ОПЕРАЦИИ"], ["ОНИ НА СВОИХ МЕСТАХ!", "*5 ДНЕЙ ПОСЛЕ ОПЕРАЦИИ*"]]
def make_cover(path, k=0):
    fr = np.zeros((H, W, 3), np.float32) + DEEP
    for a, x0 in (("do", 0), ("po", 540)):
        c = cv2.resize(P[(a, "front")][230:1510], (675, 960), interpolation=cv2.INTER_AREA); fr[260:1220, x0:x0 + 540] = c[:, 67:607]
    fr[260:1220, 539:541] = PINK; chip(fr, "ДО", 40, 280); chip(fr, "ПОСЛЕ", 580, 280)
    g = np.clip((yy - 1000) / 220, 0, 1); fr = fr * (1 - g) + DEEP * g
    hd = Head(COVERS[k], 96, 1260); hd.draw(fr, 99, 0)
    blend(fr, logo_alpha(220), 540 - 110, 1500, WHITE, 0.9)
    cv2.imwrite(path, cv2.cvtColor((np.clip(fr, 0, 1) * 255).astype(np.uint8), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 95])

# ---------------- audio: the track from T0, a short fade-in, faded out over the end card, -14 LUFS
def _wav(name):
    w = wave.open(os.path.join(WORK, name + ".wav")); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64).reshape(-1, w.getnchannels()) / 32768
    return x if x.shape[1] == 2 else np.repeat(x, 2, 1)
def hp(x, fc):
    X = np.fft.rfft(x, axis=0); f = np.fft.rfftfreq(len(x), 1 / SR)[:, None]; return np.fft.irfft(X * (f / fc) ** 2 / (1 + (f / fc) ** 2), len(x), axis=0)
def build_audio(path):
    """the track from T0; the voices from the examination and her clip on top, the music ducked under them; -14 LUFS"""
    n = int(DUR * SR); x = _wav("track"); mus = x[int(T0 * SR):int(T0 * SR) + n]; mus = np.pad(mus, ((0, n - len(mus)), (0, 0)))
    mus = mus / np.sqrt(np.mean(mus ** 2)) * 0.1; vo = np.zeros((n, 2)); act = np.zeros(n)
    for t0, name, a, o in VOICE:
        sg = hp(_wav(name)[int(a * SR):int(o * SR)].mean(1, keepdims=True).repeat(2, 1), 110); fi, fo = int(0.04 * SR), int(0.12 * SR)
        sg[:fi] *= (np.sin(np.linspace(0, np.pi / 2, fi)) ** 2)[:, None]; sg[-fo:] *= (np.cos(np.linspace(0, np.pi / 2, fo)) ** 2)[:, None]
        rr = np.sqrt(np.mean(sg[:len(sg) // 960 * 960, 0].reshape(-1, 960) ** 2, 1)); sg *= 0.2 / (np.sqrt(np.mean(np.sort(rr)[-max(1, len(rr) // 4):] ** 2)) + 1e-6)
        i = int(t0 * SR); vo[i:i + len(sg)] += sg[:n - i]; act[max(0, i - int(0.15 * SR)):i + len(sg)] = 1
    vo = np.tanh(vo * 1.4) / 1.4; k = int(0.2 * SR); duck = np.convolve(act, np.ones(k) / k, "same")
    tt = np.arange(n) / SR; mus *= ((1 - 0.72 * duck) * np.clip(tt / 0.04, 0, 1) * np.clip((DUR - tt) / 3.2, 0, 1) ** 1.6)[:, None]
    mix = mus + vo; mix /= max(1, np.abs(mix).max() / 0.95); tmp = path + ".raw.wav"
    with wave.open(tmp, "wb") as o: o.setnchannels(2); o.setsampwidth(2); o.setframerate(SR); o.writeframes((mix * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", str(SR), path], check=True); os.remove(tmp)

def to8(fr): return (np.clip(fr, 0, 1) * 255 + 0.5).astype(np.uint8)
if __name__ == "__main__":
    print(f"duration {DUR:.2f}s; cuts", [round(s, 2) for s in STARTS])
    if "--preview" in sys.argv:
        for t in [float(x) for x in sys.argv[sys.argv.index("--preview") + 1].split(",")]:
            cv2.imwrite(os.path.join(WORK, f"prev_{t:05.2f}.jpg"), cv2.cvtColor(to8(render(t)), cv2.COLOR_RGB2BGR))
        sys.exit()
    if "--cover" in sys.argv:
        for k in range(len(COVERS)): make_cover(os.path.join(ROOT, f"{NAME}_cover{k + 1}.jpg"), k)
        sys.exit()
    build_audio(os.path.join(WORK, "mix.wav"))
    if "--audio-only" in sys.argv: sys.exit()
    vid = os.path.join(WORK, "video.mp4")
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", vid], stdin=subprocess.PIPE)
    for i in range(int(round(DUR * FPS))): p.stdin.write(to8(render(i / FPS)).tobytes())
    p.stdin.close(); p.wait()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", vid, "-i", os.path.join(WORK, "mix.wav"), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
                    os.path.join(ROOT, f"{NAME}.mp4")], check=True)
    for k in range(len(COVERS)): make_cover(os.path.join(ROOT, f"{NAME}_cover{k + 1}.jpg"), k)
    print("done")
