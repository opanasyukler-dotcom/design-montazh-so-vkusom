#!/usr/bin/env python3
"""Reel «Имплант на месте, а грудь опустилась» (revision: a repeat breast lift, new implants, a tummy tuck) — asset prep
for the Remotion project motion/waterfall.

Story (the producer's brief): the surgeon shows the «waterfall» (the implant high, the gland slid down), the patient's
voice (the first operation in another clinic), why a bigger implant is not the answer (the areola-to-fold distance),
what was done, her first look in the dressing room (the live exchange kept whole), the collages, the closing question.
The interview is used as a voice only (her blurred face is not shown); every phrase is whole.

Writes into <pub>:
  v_hook.mp4 v_meas.mp4 v_big.mp4 v_roll.mp4   IMG_1596 pieces (the surgeon at the patient), 1080x1920 30 fps, no audio
  v_dress1.mp4 v_dress2.mp4 v_dress3.mp4        the dressing room (copy_531104AF), no audio
  v_before.mp4                                  IMG_3239 (before, turning), her head blurred (tools/body_clip.py)
  ph_<front|q|side>_<before|after>.jpg          the photos 1080x1920, the face blurred
  hb_<front|q|side>_<before|after>.jpg          collage halves (tools/collage_halves.py): on black, neck to knees, by the shoulders
  body.json                                     the 3D body (copied from the mirror reel's pub; MakeHuman base mesh, CC0)
  timeline.json, audio.wav                      the voices and quiet sounds from the client's pack (no music, no whooshes)

usage: python3 tools/prep_waterfall_motion.py <drive dir> <models dir> <sound pack dir (sounds.wav, keys/, sfx_ref/)> <body.json> <pub dir>
"""
import os, sys, json, subprocess, wave, numpy as np, cv2

SRC, MODELS, PACK, BODY, PUB = sys.argv[1:6]
HERE = os.path.dirname(os.path.abspath(__file__))
os.makedirs(PUB, exist_ok=True)
SR = 48000
def run(*a): subprocess.run(list(a), check=True)

F1596, FDR, FINT, FBEF = "IMG_1596.MOV", "copy_531104AF-D2C6-46CA-ADE8-D9FEC8C6C50A.mov", "IMG_1595.MOV", "IMG_3239.MOV"

# ---------------------------------------------------------------- the timeline (reel seconds); voice pieces: (file, a, b, at)
PIECES = []
def _rms(f, a, b):
    cmd = ["ffmpeg", "-v", "error", "-ss", str(a), "-t", str(b - a), "-i", os.path.join(SRC, f), "-map", "0:a:0", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    x = np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).astype(np.float64)
    hop, win = SR // 100, SR // 25
    return np.array([np.sqrt(np.mean(x[i:i + win] ** 2)) for i in range(0, max(1, len(x) - win), hop)])
def breath(f, a, b, splice_end=False):
    """the word timings end too early: let the last word ring out to the first real pause (≤0.6 s), start from the pause before"""
    r = _rms(f, b - 0.5, b + 0.7); ref = np.percentile(r[:50], 90) + 1e-9; quiet = r < 0.1 * ref
    e = b + 0.6
    for i in range(45, len(r) - 6):                     # 10 ms steps from b-0.05; a pause = 60 ms below 10 %
        if quiet[i:i + 6].all(): e = b - 0.5 + i / 100 + 0.06; break
    st = a - 0.02
    if a > 0.35:                                        # (a piece from the clip's very start has no pause before it)
        r2 = _rms(f, a - 0.3, a + 0.2); ref2 = np.percentile(r2[25:], 90) + 1e-9
        for i in range(30, 5, -1):
            if (r2[i - 6:i] < 0.1 * ref2).all(): st = a - 0.3 + i / 100 - 0.03; break
    if splice_end: e = min(e, b + 0.15)
    return round(max(0, min(st, a)), 3), round(max(e, b + (0.02 if splice_end else 0.12)), 3)
FADE = {}   # piece index → (fade in, fade out) for pieces cut inside a phrase
def piece(f, a, b, at, splice_end=False, exact=False, hard_end=False):
    a2, b2 = breath(f, a, b, splice_end); a2 = max(a2, a - at + 0.01)
    if exact: a2 = a; FADE[len(PIECES)] = (0.015, 0.16)          # starts exactly on the cut, rings out as usual
    if hard_end: b2 = b; FADE[len(PIECES)] = (0.03, 0.02)
    PIECES.append((f, a2, b2, at - (a - a2))); return at - (a - a2) + (b2 - a2)
T = {}
T["hook"] = 0.0
e = piece(F1596, 0.0, 7.62, 0.02)                        # «У нас комплексная операция по подтяжке груди, реимплантации груди и абдоминопластику мы будем делать.»
e = piece(F1596, 14.0, 23.62, e + 0.25)                  # «Что касается молочной железы, мы здесь видим синдром водопада, когда у нас имплант стоит сверху
                                                         #   и опускается сама птозированная железа» (the plain words on the tummy tuck between them are left out)
T["story"] = e + 0.3
e = piece(FINT, 24.44, 28.62, T["story"] + 0.05)         # «Но мой выбор остановился на другой известной московской клинике.»
T["w3d"] = e + 0.3
e = piece(FINT, 31.60, 39.44, T["w3d"])                  # «На протяжении некоторого времени меня результат не устраивал, и спустя несколько лет я обратилась к Анне Романовне.»
T["why"] = e + 0.35                                      # the question on a card
T["meas"] = T["why"] + 2.5
e = piece(F1596, 92.54, 97.02, T["meas"] + 0.1)          # «Здесь норма вот этого расстояния обычно 5,5, ну, 6 сантиметров.»
T["meas2"] = e + 0.25
e = piece(F1596, 97.18, 97.94, T["meas2"], splice_end=True)               # «У вас примерно,»
e = piece(F1596, 101.66, 104.04, e + 0.08)               # «три сантиметра здесь и четыре здесь вымерили.»
T["big"] = e + 0.35
e = piece(F1596, 123.02, 127.54, T["big"] + 0.1)         # «Чем я больше поставлю имплант, тем выше у меня задерется вот этот рубец.»
T["fix3d"] = e + 0.3
T["done"] = T["fix3d"] + 2.6
e = piece(FDR, 20.52, 24.72, T["done"] + 0.1, hard_end=True)   # «Я опустила складки, видите, здесь, перешили ареолы, у вас»
e = piece(FDR, 25.08, 26.00, e + 0.04, exact=True)       # «не будут смотреть вниз.» — the word «соски» between them is left out
T["react"] = e + 0.3
e = piece(FDR, 8.04, 10.80, T["react"] + 0.1)            # «Вы на грудь смотрите, чтобы вам нравилось то, что мы сделали.»
T["react2"] = e + 0.2
e = piece(FDR, 38.10, 44.55, T["react2"])                # «Ну, похвалите меня уже.» — «Я в шоке… У меня нет слов.» — «У вас нет слов.»
T["col1"] = e + 0.4
e = piece(FINT, 48.30, 57.74, T["col1"] + 0.3)           # «Вернулась, не пожалела … живот получился идеально.»
T["col2"] = T["col1"] + 3.3; T["col3"] = T["col2"] + 3.3
DUR = round(e + 0.9, 2)                                  # the reel ends on the last collage, as her voice ends (no closing card)
T["fin"] = DUR

def at(f, s):
    """reel time of source second s of file f (inside a placed piece)"""
    for f_, a, b, t in PIECES:
        if f_ == f and a - 0.01 <= s <= b + 0.01: return round(t + s - a, 3)
    raise ValueError((f, s))

# the spoken lines (clean wording, as said); who = a small label above the line
LINES = [
    (F1596, 0.0, 1.32, "хирург", "У нас комплексная операция"), (F1596, 1.32, 3.70, "", "по подтяжке груди,"),
    (F1596, 3.88, 5.44, "", "реимплантации груди"), (F1596, 5.44, 7.62, "", "и абдоминопластику мы будем делать."),
    (F1596, 14.0, 16.10, "", "Что касается молочной железы,"), (F1596, 16.10, 18.82, "", "мы здесь видим синдром водопада:"),
    (F1596, 18.82, 20.74, "", "когда у нас имплант стоит сверху"),
    (F1596, 20.74, 23.62, "", "и опускается сама железа."),
    (FINT, 24.44, 26.06, "пациентка", "Но мой выбор остановился"), (FINT, 26.06, 28.62, "", "на другой известной московской клинике."),
    (FINT, 31.60, 33.94, "", "На протяжении некоторого времени"), (FINT, 33.94, 35.78, "", "меня результат не устраивал,"),
    (FINT, 36.02, 38.16, "", "и спустя несколько лет"), (FINT, 38.16, 39.44, "", "я обратилась к Анне Романовне."),
    (F1596, 92.54, 94.98, "хирург", "Здесь норма этого расстояния"), (F1596, 94.98, 97.02, "", "обычно 5,5–6 сантиметров."),
    (F1596, 97.18, 97.94, "", "У вас примерно"), (F1596, 101.66, 102.66, "", "три сантиметра здесь"), (F1596, 102.66, 104.04, "", "и четыре здесь."),
    (F1596, 123.02, 124.82, "хирург", "Чем больше я поставлю имплант,"), (F1596, 124.84, 127.54, "", "тем выше задерётся этот рубец."),
    (FDR, 20.52, 22.76, "хирург", "Я опустила складки, видите,"), (FDR, 22.78, 24.72, "", "перешили ареолы, у вас"), (FDR, 25.08, 26.00, "", "не будут смотреть вниз."),
    (FDR, 8.04, 8.70, "хирург", "Вы на грудь смотрите,"), (FDR, 9.06, 10.80, "", "чтобы вам нравилось то, что мы сделали."),
    (FDR, 38.30, 39.44, "хирург", "Ну, похвалите меня уже!"), (FDR, 39.58, 40.50, "пациентка", "Я в шоке…"), (FDR, 40.82, 41.68, "пациентка", "У меня нет слов!"),
    (FDR, 42.74, 44.50, "хирург", "У вас нет слов!"),
    (FINT, 48.30, 49.62, "пациентка", "Вернулась, не пожалела,"), (FINT, 49.62, 51.46, "", "потому что сегодняшний результат"), (FINT, 51.46, 52.98, "", "более чем достойный."),
    (FINT, 53.16, 54.96, "", "Он превысил все мои ожидания,"), (FINT, 55.16, 56.30, "", "грудь получилась идеально,"), (FINT, 56.48, 57.74, "", "живот получился идеально."),
]
lines = [{"t": at(f, a), "e": at(f, b), "who": w, "text": x} for f, a, b, w, x in LINES]

# ---------------------------------------------------------------- videos
def seg(src, a, b, out, extra=""):
    o = os.path.join(PUB, out)
    if os.path.exists(o): return
    vf = "scale=1080:1920:flags=lanczos,fps=30" + extra
    run("ffmpeg", "-v", "error", "-y", "-ss", str(a), "-t", str(b - a), "-i", os.path.join(SRC, src), "-an", "-vf", vf,
        "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p", o)
VID = {"v_hook.mp4": (F1596, 0.0, 24.5), "v_meas.mp4": (F1596, 92.0, 104.6), "v_big.mp4": (F1596, 122.5, 128.2), "v_roll.mp4": (F1596, 32.5, 39.0),
       "v_dress1.mp4": (FDR, 19.8, 27.0), "v_dress2.mp4": (FDR, 7.5, 11.3), "v_dress3.mp4": (FDR, 37.5, 45.2)}
for o, (f, a, b) in VID.items(): seg(f, a, b, o)
if not os.path.exists(os.path.join(PUB, "v_before.mp4")):
    run("python3", os.path.join(HERE, "body_clip.py"), os.path.join(SRC, FBEF), os.path.join(PUB, "v_before.mp4"), "14.6", "23.0", "0.085")

# ---------------------------------------------------------------- photos: whole, the face blurred
PH = {"front_before": ("conv/IMG_3227.jpg", (0.52, 0.0, 0.13, 0.045)), "q_before": ("conv/IMG_3229.jpg", (0.60, 0.03, 0.14, 0.07)),
      "side_before": ("conv/IMG_3231.jpg", (0.69, 0.03, 0.13, 0.065)), "front_after": ("IMG_2731.JPG", (0.50, 0.0, 0.13, 0.04)),
      "q_after": ("IMG_2732.JPG", (0.62, 0.035, 0.14, 0.075)), "side_after": ("IMG_2733.JPG", (0.70, 0.025, 0.13, 0.065))}
def soft_blur(src, cx, cy, rx, ry, sigma):
    bl = cv2.GaussianBlur(src, (0, 0), sigma)
    m = np.zeros(src.shape[:2], np.float32); cv2.ellipse(m, (int(cx), int(cy)), (int(rx), int(ry)), 0, 0, 360, 1, -1)
    m = np.clip(cv2.GaussianBlur(m, (0, 0), max(rx, ry) * 0.2) * 1.5, 0, 1)[..., None]
    return (src * (1 - m) + bl * m).astype(np.uint8)
if any(not os.path.exists(os.path.join(PUB, f"ph_{k}.jpg")) for k in PH):
    from PIL import Image, ImageOps
    try:
        from pillow_heif import register_heif_opener; register_heif_opener()
    except ImportError: pass
    os.makedirs(os.path.join(SRC, "conv"), exist_ok=True)
    for n in ("3227", "3229", "3231"):
        c = os.path.join(SRC, "conv", f"IMG_{n}.jpg")
        if not os.path.exists(c): ImageOps.exif_transpose(Image.open(os.path.join(SRC, f"IMG_{n}.heic"))).convert("RGB").save(c, quality=95)
    for k, (fn, (fx, fy, rx, ry)) in PH.items():
        a = cv2.imread(os.path.join(SRC, fn)); h, w = a.shape[:2]; s = 1920 / h; a = cv2.resize(a, (round(w * s), 1920), interpolation=cv2.INTER_AREA)
        x0 = (a.shape[1] - 1080) // 2; a = a[:, x0:x0 + 1080]
        a = soft_blur(a, fx * 1080, fy * 1920, rx * 1080, ry * 1920, 40)
        cv2.imwrite(os.path.join(PUB, f"ph_{k}.jpg"), a, [cv2.IMWRITE_JPEG_QUALITY, 93])
if not all(os.path.exists(os.path.join(PUB, f"hb_{v}_{k}.jpg")) for v in ("front", "q", "side") for k in ("before", "after")):
    os.environ["HALVES_LM"] = json.dumps({"side_before": [250, 1000, 1580, 560], "side_after": [240, 1060, 1900, 600]})   # profiles: measured by hand
    run("python3", os.path.join(HERE, "collage_halves.py"), os.path.join(MODELS, "pose.task"), os.path.join(MODELS, "seg.tflite"), PUB, "front", "q", "side")
if not os.path.exists(os.path.join(PUB, "body.json")): run("cp", BODY, os.path.join(PUB, "body.json"))

# ---------------------------------------------------------------- audio: the voices (each piece brought to one level) and the pack's quiet accents
def load_audio(path, a=None, b=None):
    cmd = ["ffmpeg", "-v", "error"] + (["-ss", str(a), "-t", str(b - a)] if a is not None else []) + ["-i", path, "-map", "0:a:0", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).astype(np.float64)
def hp(x, fc):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(X * (f / np.sqrt(f ** 2 + fc ** 2)), len(x))
n = int(DUR * SR); vo = np.zeros(n); act = np.zeros(n)
GAIN = {F1596: 1.0, FDR: 1.0, FINT: 1.0}
for k_, (f, a, b, t) in enumerate(PIECES):
    x = hp(load_audio(os.path.join(SRC, f), a, b), 80)
    fi, fo = (int(v * SR) for v in FADE.get(k_, (0.03, 0.16))); x[:fi] *= np.linspace(0, 1, fi); x[-fo:] *= np.linspace(1, 0, fo)
    r = np.sqrt(np.mean(x[:len(x) // 960 * 960].reshape(-1, 960) ** 2, 1)); g = 0.1 / (np.sqrt(np.mean(np.sort(r)[-max(1, len(r) * 2 // 5):] ** 2)) + 1e-6)
    i = int(t * SR); vo[i:i + len(x)] += (x * g * GAIN[f])[:n - i]; act[max(0, i - int(0.2 * SR)):i + len(x) + int(0.1 * SR)] = 1
vo = np.tanh(vo * 2.2) / 2.2

def wav(fn):
    w = wave.open(fn); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64) / 32768
    if w.getnchannels() == 2: x = x.reshape(-1, 2).mean(1)
    if w.getframerate() != SR: x = np.interp(np.arange(int(len(x) * SR / w.getframerate())) * w.getframerate() / SR, np.arange(len(x)), x)
    return x / (np.abs(x).max() + 1e-9)
pack = wav(os.path.join(PACK, "sounds.wav"))
def cut(a, b):
    x = pack[int(a * SR):int(b * SR)].copy(); f_ = int(0.008 * SR); x[:f_] *= np.linspace(0, 1, f_); x[-f_:] *= np.linspace(1, 0, f_); return x / (np.abs(x).max() + 1e-9)
U = {"snap": cut(0.58, 0.72), "card": cut(3.15, 3.58), "roll": cut(3.98, 4.56)}
for k in ("click", "bloom", "squish", "title_hit", "flutter"): U[k] = wav(os.path.join(PACK, "sfx_ref", f"{k}.wav"))
KEYS = [wav(os.path.join(PACK, "keys", f)) for f in sorted(os.listdir(os.path.join(PACK, "keys")))]
sfx = np.zeros(n + 4 * SR)
def put(x, t, g): i = int(max(0, t) * SR); s = sfx[i:i + len(x)]; s += x[:len(s)] * g
def typing(t0, t1, step=0.075, g=0.18):
    for j, t in enumerate(np.arange(t0, t1, step)): put(KEYS[j % len(KEYS)], t, g)
SFXT = []    # (name, t, gain) — also handed to the timeline for reference
def S_(k, t, g): SFXT.append((k, round(t, 3), g)); put(U[k], t, g)
S_("title_hit", 0.25, 0.30)
S_("card", T["story"], 0.35); S_("squish", T["story"] + 0.9, 0.3)
S_("bloom", T["w3d"], 0.30); S_("click", T["w3d"] + 2.2, 0.35); S_("click", T["w3d"] + 2.9, 0.35); S_("snap", at(FINT, 36.6), 0.3)
S_("card", T["why"], 0.45); typing(T["why"] + 0.15, T["why"] + 1.1)
S_("snap", T["meas"], 0.35); S_("roll", T["meas"] + 1.5, 0.3); S_("click", T["meas2"] + 0.1, 0.35); S_("click", at(F1596, 101.7), 0.35); S_("click", at(F1596, 102.9), 0.35)
S_("snap", T["big"], 0.35); S_("squish", T["big"] + 2.6, 0.3)
S_("bloom", T["fix3d"], 0.3)
for j in range(3): S_("click", T["fix3d"] + 0.6 + j * 1.25, 0.4)
S_("card", T["done"], 0.35); S_("card", T["react"], 0.35); S_("flutter", T["react2"] + 2.2, 0.22)
for k in ("col1", "col2", "col3"): S_("card", T[k], 0.4); S_("snap", T[k] + 0.35, 0.3)
dd = np.convolve(act, np.ones(int(0.25 * SR)) / int(0.25 * SR), "same")
mix = vo + sfx[:n] * 0.32 * (1 - 0.5 * np.clip(dd, 0, 1))
mix /= max(1, np.abs(mix).max() / 0.95)
tmp = os.path.join(PUB, "audio.raw.wav")
with wave.open(tmp, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())
run("ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ac", "2", "-ar", str(SR), os.path.join(PUB, "audio.wav")); os.remove(tmp)

src_t = {k: a for k, (f, a, b) in VID.items()}
# where each clip's own audio has speech (clip-file seconds): the clips carry burnt-in word captions there, which our captions
# (or a soft frosted patch) cover
speech = {}
for k, (f, a, b) in VID.items():
    x = load_audio(os.path.join(SRC, f), a, b); hop = SR // 20; r = np.sqrt(np.mean(x[:len(x) // hop * hop].reshape(-1, hop) ** 2, 1))
    on = r > max(0.2 * np.percentile(r, 95), 1e-4); on = np.convolve(on.astype(float), np.ones(9), "same") > 0   # ±0.2 s
    iv, st = [], None
    for i, v in enumerate(list(on) + [False]):
        if v and st is None: st = i
        if not v and st is not None: iv.append([round(st / 20 - 0.15, 2), round(i / 20 + 0.25, 2)]); st = None
    speech[k] = iv
json.dump({"dur": DUR, "fps": 30, "scenes": {k: round(v, 3) for k, v in T.items()}, "lines": lines, "src": src_t, "speech": speech,
           "pieces": [{"f": f, "a": a, "b": b, "t": round(t, 3)} for f, a, b, t in PIECES], "sfx": SFXT},
          open(os.path.join(PUB, "timeline.json"), "w"), ensure_ascii=False, indent=1)
print("pieces", [(f[:8], a, b, round(t, 2)) for f, a, b, t in PIECES]); print("ok", DUR, {k: round(v, 2) for k, v in T.items()})
