#!/usr/bin/env python3
"""Reel «Жир убрали с талии. А куда его перенесли?» (abdominoplasty, liposuction 360, the fat moved into the breasts and the
buttocks) — asset prep for the Remotion project motion/lipomodel.

Story (the producer's brief): the surgeon shows the back and the buttocks («весь забранный жир мы пересадим в область ягодиц.
И в область груди»), the tummy before (stretch marks, «спортом это не уберётся»), the plan (liposuction 360, wider hips, projection),
the talk about the breasts (lipofilling adds a size, a size and a half; more needs an implant), the result on the turntable and the
four ready-made collages, the question «более женственную фигуру хотим, правильно?», the closing line. Every phrase is whole.

Writes into <pub>:
  v12b.mp4     the consultation (IMG_0612, 0–134 s), 1080x1920 30 fps, no audio, her chin / the back of her head at the top edge blurred
  v11.mp4      IMG_0611 (the tummy before), her lower face at the top edge blurred (tools/body_clip.py)
  v_or.mp4     the operating room (the fat in the syringes, OR_lipofilling.mov: the clip from the client's second link)
  sl_<after|before>.jpg   the profile slider (the original side photos, full resolution)
  v93.mp4      IMG_4593 (the result on the turntable), her lower face at the top edge blurred
  ph_prof.jpg  the before profile (IMG_0597), her face blurred
  col_<front|q|side|back>.jpg   the ready-made collages (ПОСЛЕ on top, ДО below) at 1080x1920
  timeline.json, audio.wav      the voice (lightly denoised) and quiet sounds from the client's pack (no music, no whooshes)

usage: python3 tools/prep_lipomodel_motion.py <drive dir> <models dir> <sound pack dir> <pub dir>
"""
import os, sys, json, subprocess, wave, numpy as np, cv2
os.environ["HEAD_BLUR"] = "strong"                        # her face and the back of her head: wide and strong

SRC, MODELS, PACK, PUB = sys.argv[1:5]
HERE = os.path.dirname(os.path.abspath(__file__))
os.makedirs(PUB, exist_ok=True)
SR = 48000
def run(*a): subprocess.run(list(a), check=True)

F91, F83, F82, F75, FOR = "IMG_0191.MOV", "IMG_4383.MP4", "IMG_3082.MP4", "IMG_4375.MP4", "copy_28DEC6FD-30C5-4A62-A30A-83288D9DE14E.mov"

# ---------------------------------------------------------------- the voices: lightly denoised, a touch of presence (cached)
def clean(f):
    o = os.path.join(PUB, "_dn", f + ".wav")
    if not os.path.exists(o):
        os.makedirs(os.path.dirname(o), exist_ok=True)
        run("ffmpeg", "-v", "error", "-y", "-i", os.path.join(SRC, f), "-map", "0:a:0", "-ac", "1", "-ar", str(SR),
            "-af", "highpass=f=80,afftdn=nr=10:nf=-40:tn=1,equalizer=f=3000:t=q:w=1.2:g=2.5,lowpass=f=11000", o)
    return o
def load_audio(path, a=None, b=None):
    cmd = ["ffmpeg", "-v", "error"] + (["-ss", str(a), "-t", str(b - a)] if a is not None else []) + ["-i", path, "-map", "0:a:0", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).astype(np.float64)


F12, F11, F93, FOR = "IMG_0612.MOV", "IMG_0611.MOV", "IMG_4593.MP4", "OR_lipofilling.mov"

# ---------------------------------------------------------------- the timeline (reel seconds); voice pieces: (file, a, b, at)
PIECES = []
def _rms(f, a, b):
    x = load_audio(clean(f), max(0, a), b); hop, win = SR // 100, SR // 25
    return np.array([np.sqrt(np.mean(x[i:i + win] ** 2)) for i in range(0, max(1, len(x) - win), hop)])
def breath(f, a, b, max_end=None):
    """let the last word ring out to the first real pause (≤0.6 s); start from the pause before"""
    r = _rms(f, b - 0.5, b + 0.7); ref = np.percentile(r[:50], 90) + 1e-9; quiet = r < 0.1 * ref
    e = b + 0.6
    for i in range(45, len(r) - 6):
        if quiet[i:i + 6].all(): e = b - 0.5 + i / 100 + 0.06; break
    st = a - 0.02
    if a > 0.35:
        r2 = _rms(f, a - 0.3, a + 0.2); ref2 = np.percentile(r2[25:], 90) + 1e-9
        for i in range(30, 5, -1):
            if (r2[i - 6:i] < 0.1 * ref2).all(): st = a - 0.3 + i / 100 - 0.03; break
    e = max(e, b + 0.12)
    if max_end is not None: e = min(e, max_end)
    return round(max(0, min(st, a)), 3), round(e, 3)
FADE = {}
_ENV = {}
def _env(f):
    """the clean voice's level, dB, in 20 ms windows every 5 ms, and its loud level (95th percentile)"""
    if f not in _ENV:
        x = load_audio(clean(f)); hop, win = SR // 200, SR // 50
        e = np.array([np.sqrt(np.mean(x[i:i + win] ** 2)) for i in range(0, len(x) - win, hop)])
        e = 20 * np.log10(e + 1e-9); _ENV[f] = (e, np.percentile(e[e > -70], 95))
    return _ENV[f]
def snap(f, s, kind, lo, hi):
    """move an edge into the pause next to it so no word is cut: an end goes forward (≤hi) to the first quiet spot, a start
    goes back (≥lo); with no quiet spot, the quietest one"""
    e, ref = _env(f); q = ref - 32
    i0, i1 = int(max(lo, 0) * 200), int(hi * 200)
    idx = range(int(s * 200), i1) if kind == "end" else range(int(s * 200), i0, -1)
    for i in idx:
        if i + 2 < len(e) and e[i] < q and e[i + (1 if kind == "end" else -1)] < q: return i / 200 + (0.03 if kind == "end" else -0.03)
    seg = e[i0:i1]; return (i0 + int(np.argmin(seg))) / 200
def piece(f, a, b, at, exact=False, max_end=None, fade=None, cuts=(), start_lo=None):
    """a whole phrase from a to b, heard from reel time at; cuts: (c0, c1) source spans taken out (her «ааа», «ммм», a stumble),
    the rest joined end to end; every edge sits in a pause, so each word is heard whole, with soft fades"""
    a2, b2 = breath(f, a, b, max_end); a2 = max(a2, a - at + 0.01)
    if exact: a2 = a
    a2 = snap(f, a2, "start", start_lo if start_lo is not None else a2 - 0.3, a2 + 0.06); b2 = snap(f, b2, "end", b2 - 0.06, b2 + 0.3)
    cs = []
    for c0, c1 in cuts:
        h = min(0.25, (c1 - c0) / 2)
        cs.append((snap(f, c0, "end", c0 - 0.06, c0 + h), snap(f, c1, "start", c1 - h, c1 + 0.06)))
    fi, fo = fade or (0.04, 0.08)
    t = at - (a - a2); edges = [a2] + [v for c in cs for v in c] + [b2]
    for k in range(0, len(edges), 2):
        s0, s1 = edges[k], edges[k + 1]
        FADE[len(PIECES)] = (fi if k == 0 else 0.025, fo if k + 2 == len(edges) else 0.025)
        PIECES.append((f, round(s0, 3), round(s1, 3), round(t, 3))); t += s1 - s0
    return t
T = {}
T["hook"] = 0.0
e = piece(F12, 33.56, 37.26, 0.5, exact=True, max_end=37.28)          # «Мы весь забранный жир пересадим в область ягодиц.»
T["breastcut"] = e + 0.25
e = piece(F12, 40.56, 41.48, T["breastcut"], exact=True)   # «И в область груди.»
T["before"] = e + 0.4
e = piece(F12, 14.28, 23.28, T["before"] + 0.2, exact=True, max_end=23.31, cuts=[(20.86, 21.22)])        # «Здесь достаточно большое количество растяжек, поэтому спортом, к сожалению, это не уберётся.
                                                       #   Плюс жировые отложения есть, которые мы тоже уменьшим.»
T["plan1"] = e + 0.3
e = piece(F12, 23.32, 30.60, T["plan1"] + 0.1, max_end=30.78)         # «Сделаем липосакцию полностью живота, спинки. Липосакция у нас 360, руки мы будем делать.»
T["plan2"] = e + 0.3
e = piece(F12, 90.10, 99.24, T["plan2"] + 0.1, exact=True, start_lo=90.04, cuts=[(90.62, 91.00), (93.26, 97.06)])         # «Обязательно немножко расширим бёдра в этой зоне, чтобы здесь был более округлый контур.
                                                       #   И добавим, конечно же, проекцию.»
T["breast"] = e + 0.3
e = piece(F12, 121.74, 132.88, T["breast"] + 0.1, exact=True, max_end=132.9, cuts=[(131.78, 132.35)])   # «А что вас беспокоит в груди? Вы мне скажите.» — «Размер.» — «Липофилинг
                                                       #   увеличивает на размер, на полтора, это вы тоже знаете. То есть какой-то огромный размер мы не
                                                       #   сделаем, для этого нужен имплант, понимаете?»
T["res"] = e + 0.4
T["col1"] = T["res"] + 2.6
T["col2"] = T["col1"] + 2.2; T["col3"] = T["col2"] + 2.0; T["col4"] = T["col3"] + 4.2   # col3: the profile as a before/after slider
T["fin"] = T["col4"] + 2.0
e = piece(F12, 106.95, 109.00, T["fin"] + 0.4, exact=True, start_lo=106.90, max_end=109.06)   # «Более женственную фигуру хотим, правильно?»
T["split"] = e + 0.4
DUR = round(T["split"] + 4.2, 2)                         # the closing line, read in silence

def at(f, s):
    """reel time of source second s; a second that fell into a cut (the edges moved into pauses) goes to the nearest kept one"""
    best = None
    for f_, a, b, t in PIECES:
        if f_ != f: continue
        d = 0 if a <= s <= b else min(abs(s - a), abs(s - b))
        if best is None or d < best[0]: best = (d, round(t + min(max(s, a), b) - a, 3))
    if best is None or best[0] > 0.35: raise ValueError((f, s))
    return best[1]
T["prof"] = at(F12, 19.46)                              # «Плюс жировые отложения…»: the before profile
T["or"] = at(F12, 97.06)                                # «И добавим, конечно же, проекцию.»: the fat in the syringes (the operating room)

LINES = [
    (F12, 33.56, 35.26, "хирург", "Мы весь забранный жир пересадим"), (F12, 35.26, 37.26, "", "в область ягодиц."),
    (F12, 40.56, 41.48, "", "И в область груди."),
    (F12, 14.30, 16.70, "", "Здесь достаточно большое количество растяжек,"), (F12, 16.70, 19.46, "", "поэтому спортом, к сожалению, это не уберётся."),
    (F12, 19.46, 21.48, "", "Плюс жировые отложения есть,"), (F12, 21.58, 23.28, "", "которые мы тоже уменьшим."),
    (F12, 23.32, 27.20, "", "Сделаем липосакцию полностью живота, спинки."), (F12, 27.78, 28.86, "", "Липосакция у нас 360,"),
    (F12, 29.32, 30.60, "", "руки мы будем делать."),
    (F12, 90.10, 93.26, "", "Обязательно немножко расширим бёдра в этой зоне."),
    (F12, 97.06, 99.24, "", "И добавим, конечно же, проекцию."),
    (F12, 121.74, 123.72, "хирург", "А что вас беспокоит в груди? Вы мне скажите."), (F12, 123.72, 124.38, "пациентка", "Размер."),
    (F12, 124.38, 127.76, "хирург", "Липофилинг увеличивает на размер, на полтора,"), (F12, 127.76, 128.64, "", "это вы тоже знаете."),
    (F12, 128.64, 130.72, "", "То есть какой-то огромный размер мы не сделаем,"), (F12, 130.72, 132.88, "", "для этого нужен имплант, понимаете?"),
    (F12, 106.95, 109.00, "хирург", "Более женственную фигуру хотим, правильно?"),
]
lines = [{"t": at(f, a), "e": at(f, b), "who": w, "text": x} for f, a, b, w, x in LINES]
lines.sort(key=lambda l: l["t"])

# ---------------------------------------------------------------- videos and photos
def seg(src, a, b, out):
    o = os.path.join(PUB, out)
    if os.path.exists(o): return
    run("ffmpeg", "-v", "error", "-y", "-ss", str(a), "-t", str(b - a), "-i", os.path.join(SRC, src), "-an",
        "-vf", "scale=1080:1920:flags=lanczos:force_original_aspect_ratio=increase,crop=1080:1920,fps=30",
        "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p", o)
VID = {"v12.mp4": (F12, 0.0, 134.0), "v_or.mp4": (FOR, 4.6, 8.2)}
seg(FOR, 4.6, 8.2, "v_or.mp4")
seg(F12, 0.0, 134.0, "v12.mp4")
# her chin and, in the back views, the back of her head touch the top edge: blurred, following her head (tools/body_clip.py)
if not os.path.exists(os.path.join(PUB, "v12b.mp4")):
    run("python3", os.path.join(HERE, "body_clip.py"), os.path.join(PUB, "v12.mp4"), os.path.join(PUB, "v12b.mp4"), "0", "134", "0.09")
VID["v12b.mp4"] = VID.pop("v12.mp4")
for o, f, b, head in (("v11.mp4", F11, 11.8, "0.10"), ("v93.mp4", F93, 36.3, "0.13")):
    if not os.path.exists(os.path.join(PUB, o)):
        run("python3", os.path.join(HERE, "body_clip.py"), os.path.join(SRC, f), os.path.join(PUB, o), "0", str(b), head)
    VID[o] = (f, 0.0, b)
def strong_blur(img, cx, cy, rx, ry):
    h, w = img.shape[:2]
    sm = cv2.resize(cv2.resize(img, (w // 16, h // 16), interpolation=cv2.INTER_AREA), (w, h), interpolation=cv2.INTER_LINEAR)
    sm = cv2.GaussianBlur(sm, (0, 0), 14)
    m = np.zeros((h, w), np.float32); cv2.ellipse(m, (cx, cy), (rx, ry), 0, 0, 360, 1, -1)
    m = cv2.GaussianBlur(m, (0, 0), 6)[..., None]
    return (img * (1 - m) + sm * m).astype(np.uint8)
o = os.path.join(PUB, "ph_prof.jpg")
if not os.path.exists(o):
    from PIL import Image, ImageOps
    import pillow_heif; pillow_heif.register_heif_opener()
    im = np.array(ImageOps.exif_transpose(Image.open(os.path.join(SRC, "IMG_0597.heic"))).convert("RGB"))[..., ::-1]
    im = cv2.resize(im, (1080, 1920), interpolation=cv2.INTER_AREA)
    cv2.imwrite(o, strong_blur(strong_blur(im, 590, 60, 360, 360), 590, 60, 300, 300), [cv2.IMWRITE_JPEG_QUALITY, 93])   # her face, ear to chin
COL = {"front": "copy_234B3564-F2B3-48C4-ADC9-ADBCB3F22B20.jpeg", "q": "copy_FA578B41-640C-43B8-BEED-440DA474B90D.jpeg",
       "side": "copy_52232FA2-A129-4918-B41B-ABC7C6F28361.jpeg", "back": "copy_442C84AA-ACCA-43B1-A6F2-331A193D823D.jpeg"}
# the profile slider: the original side photos at full resolution (before IMG_0597, after IMG_3245), the after one scaled and moved
# so the breast sits where it does in the before one; her face blurred in both, as in ph_prof.jpg
def _photo(fn):
    from PIL import Image, ImageOps
    import pillow_heif; pillow_heif.register_heif_opener()
    return np.array(ImageOps.exif_transpose(Image.open(os.path.join(SRC, fn))).convert("RGB"))[..., ::-1]
for k, fn in (("before", "IMG_0597.heic"), ("after", "IMG_3245.JPG")):
    o = os.path.join(PUB, f"sl_{k}.jpg")
    if os.path.exists(o): continue
    im = cv2.resize(_photo(fn), (1080, 1920), interpolation=cv2.INTER_AREA)
    if k == "after":   # its nipple (750, 560) onto the before one's (700, 590), 4% larger
        s = 1.04; M = np.float32([[s, 0, 700 - 750 * s], [0, s, 590 - 560 * s]])
        im = cv2.warpAffine(im, M, (1080, 1920), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        cx, cy = 600, 90
    else:
        cx, cy = 590, 60
    cv2.imwrite(o, strong_blur(strong_blur(im, cx, cy, 360, 360), cx, cy, 300, 300), [cv2.IMWRITE_JPEG_QUALITY, 95])
for k, fn in COL.items():
    o = os.path.join(PUB, f"col_{k}.jpg")
    if not os.path.exists(o): cv2.imwrite(o, cv2.resize(cv2.imread(os.path.join(SRC, fn)), (1080, 1920), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 93])

# ---------------------------------------------------------------- audio
def hp(x, fc):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(X * (f / np.sqrt(f ** 2 + fc ** 2)), len(x))
n = int(DUR * SR); vo = np.zeros(n); act = np.zeros(n)
XS, GRP = [], []
for k_, (f, a, b, t) in enumerate(PIECES):
    x = hp(load_audio(clean(f), max(0, a - 0.02), b + 0.02), 80)[int(min(a, 0.02) * SR):]  # filtered with a margin: no click at a joint
    x = x[:max(1, int((b - a) * SR))]
    fi, fo = (int(v * SR) for v in FADE.get(k_, (0.03, 0.16))); x[:fi] *= np.linspace(0, 1, fi); x[-fo:] *= np.linspace(1, 0, fo)
    joined = k_ and abs(t - (PIECES[k_ - 1][3] + PIECES[k_ - 1][2] - PIECES[k_ - 1][1])) < 2e-3
    GRP.append(GRP[-1] if joined else k_); XS.append(x)
GAIN = {}
for g_ in set(GRP):                                      # one gain per phrase, whatever was cut out of it
    x = np.concatenate([XS[k] for k in range(len(XS)) if GRP[k] == g_])
    r = np.sqrt(np.mean(x[:len(x) // 960 * 960].reshape(-1, 960) ** 2, 1)); GAIN[g_] = 0.1 / (np.sqrt(np.mean(np.sort(r)[-max(1, len(r) * 2 // 5):] ** 2)) + 1e-6)
for k_, (f, a, b, t) in enumerate(PIECES):
    x = XS[k_]; g = GAIN[GRP[k_]]
    i = int(t * SR); vo[i:i + len(x)] += (x * g)[:n - i]; act[max(0, i - int(0.2 * SR)):i + len(x) + int(0.1 * SR)] = 1
vo = np.tanh(vo * 2.2) / 2.2
def wav(fn):
    w = wave.open(fn); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64) / 32768
    if w.getnchannels() == 2: x = x.reshape(-1, 2).mean(1)
    if w.getframerate() != SR: x = np.interp(np.arange(int(len(x) * SR / w.getframerate())) * w.getframerate() / SR, np.arange(len(x)), x)
    return x / (np.abs(x).max() + 1e-9)
HAVE_PACK = os.path.exists(os.path.join(PACK, "sounds.wav"))   # without the pack: the voice alone
pack = wav(os.path.join(PACK, "sounds.wav")) if HAVE_PACK else np.zeros(5 * SR)
def cut(a, b):
    x = pack[int(a * SR):int(b * SR)].copy(); f_ = int(0.008 * SR); x[:f_] *= np.linspace(0, 1, f_); x[-f_:] *= np.linspace(1, 0, f_); return x / (np.abs(x).max() + 1e-9)
U = {"snap": cut(0.58, 0.72), "card": cut(3.15, 3.58), "roll": cut(3.98, 4.56)}
for k in ("click", "bloom", "squish", "title_hit", "flutter"): U[k] = wav(os.path.join(PACK, "sfx_ref", f"{k}.wav")) if HAVE_PACK else np.zeros(SR)
KEYS = [wav(os.path.join(PACK, "keys", f)) for f in sorted(os.listdir(os.path.join(PACK, "keys")))] if HAVE_PACK else [np.zeros(SR)]
sfx = np.zeros(n + 4 * SR)
def put(x, t, g): i = int(max(0, t) * SR); s = sfx[i:i + len(x)]; s += x[:len(s)] * g
def typing(t0, t1, step=0.075, g=0.18):
    for j, t in enumerate(np.arange(t0, t1, step)): put(KEYS[j % len(KEYS)], t, g)
SFXT = []
def S_(k, t, g): SFXT.append((k, round(t, 3), g)); put(U[k], t, g)
S_("title_hit", 0.3, 0.26); S_("click", T["or"], 0.22)
for k in ("before", "plan1", "plan2", "breast"): S_("click", T[k] + 0.3, 0.22)
S_("card", T["res"], 0.35)
for k in ("col1", "col2", "col3", "col4"): S_("snap", T[k] + 0.3, 0.28)
S_("roll", T["col3"] + 0.8, 0.2)
S_("card", T["split"], 0.35); typing(T["split"] + 0.2, T["split"] + 1.0)
dd = np.convolve(act, np.ones(int(0.25 * SR)) / int(0.25 * SR), "same")
mix = vo + sfx[:n] * 0.24 * (1 - 0.5 * np.clip(dd, 0, 1))
mix /= max(1, np.abs(mix).max() / 0.95)
tmp = os.path.join(PUB, "audio.raw.wav")
with wave.open(tmp, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())
run("ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ac", "2", "-ar", str(SR), os.path.join(PUB, "audio.wav")); os.remove(tmp)

json.dump({"dur": DUR, "fps": 30, "scenes": {k: round(v, 3) for k, v in T.items()}, "lines": lines, "src": {k: a for k, (f, a, b) in VID.items()},
           "pieces": [{"f": f, "a": a, "b": b, "t": round(t, 3)} for f, a, b, t in PIECES], "sfx": SFXT},
          open(os.path.join(PUB, "timeline.json"), "w"), ensure_ascii=False, indent=1)
print("pieces", [(f[:8], a, b, round(t, 2)) for f, a, b, t in PIECES]); print("ok", DUR, {k: round(v, 2) for k, v in T.items()})
