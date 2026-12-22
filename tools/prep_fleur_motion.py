#!/usr/bin/env python3
"""Reel «Минус 48 кг. А кожа осталась» (abdominoplasty fleur-de-lis, a lower body lift, a breast lift; the first stage after a big
weight loss) — asset prep for the Remotion project motion/fleur.

Story (the producer's brief): the skin excess on the exam (her hands move it), the weight lost, the method (fleur-de-lis, two
directions of tightening — shown as a 3D scheme while the surgeon explains it), the first stage (tummy, lower body lift, breast lift),
why not everything at once (the second stage: arms, legs, implants), the promise of the result. Every phrase is whole.
The weight: the surgeon says «48 кг» in the operating room (on the exam she says 47), so the hook takes the operating-room line and
the headline matches it.

Writes into <pub>:
  v4498.mp4   the exam (IMG_4498: her body, the surgeon's hands; her face is out of frame), 1080x1920 30 fps, no audio
  v4531.mp4   the operating room (IMG_4531), no audio
  v_before.mp4  IMG_4494 (before, turning), her head blurred (tools/body_clip.py); cover_bg.jpg its front frame
  timeline.json, audio.wav  the voices and quiet sounds from the client's pack (no music, no whooshes)

usage: python3 tools/prep_fleur_motion.py <drive dir> <sound pack dir (sounds.wav, keys/, sfx_ref/)> <pub dir>
"""
import os, sys, json, subprocess, wave, numpy as np

SRC, PACK, PUB = sys.argv[1:4]
HERE = os.path.dirname(os.path.abspath(__file__))
os.makedirs(PUB, exist_ok=True)
SR = 48000
def run(*a): subprocess.run(list(a), check=True)

F96, F98, F31, F94 = "IMG_4496.MP4", "IMG_4498.MP4", "IMG_4531.MP4", "IMG_4494.MP4"

# ---------------------------------------------------------------- the timeline (reel seconds); voice pieces: (file, a, b, at)
PIECES = []
def _rms(f, a, b):
    cmd = ["ffmpeg", "-v", "error", "-ss", str(max(0, a)), "-t", str(b - max(0, a)), "-i", os.path.join(SRC, f), "-map", "0:a:0", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    x = np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).astype(np.float64)
    hop, win = SR // 100, SR // 25
    return np.array([np.sqrt(np.mean(x[i:i + win] ** 2)) for i in range(0, max(1, len(x) - win), hop)])
def breath(f, a, b, max_end=None):
    """the word timings end too early: let the last word ring out to the first real pause (≤0.6 s), start from the pause before"""
    r = _rms(f, b - 0.5, b + 0.7); ref = np.percentile(r[:50], 90) + 1e-9; quiet = r < 0.1 * ref
    e = b + 0.6
    for i in range(45, len(r) - 6):                     # 10 ms steps from b-0.05; a pause = 60 ms below 10 %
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
def piece(f, a, b, at, exact=False, max_end=None):
    a2, b2 = breath(f, a, b, max_end); a2 = max(a2, a - at + 0.01)
    if exact: a2 = a; FADE[len(PIECES)] = (0.015, 0.16)
    PIECES.append((f, a2, b2, at - (a - a2))); return at - (a - a2) + (b2 - a2)
T = {}
T["hook"] = 0.0
e = piece(F31, 18.78, 21.08, 0.8, exact=True, max_end=21.08)         # «Пациентка сбросила 48 килограмм.» — after a calm start: the picture and the headline first;
FADE[len(PIECES) - 1] = (0.06, 0.10)                     #   «килограмм» said whole, it ends in the pause before «Смотрите…» (from 21.1)
T["ex"] = 3.42                                           # (fixed: the picture was cut to it)
e = piece(F96, 4.80, 9.72, T["ex"] + 0.05)              # «Появились большие избытки на животе, груди, руках, ногах.»
T["fdl"] = e + 0.3
e = piece(F98, 4.26, 8.10, T["fdl"] + 0.1)              # «Мы сегодня делаем абдоминопластику флёр-де-лис.»
T["d3"] = e + 0.25
e = piece(F98, 8.22, 18.18, T["d3"] + 0.45, max_end=18.32)   # «Это когда мы натягиваем живот в горизонтальной плоскости и ещё вертикальной.
                                                        #   Потому что здесь достаточно большие избытки, только горизонтального не хватит.»
T["lift"] = e + 0.3
e = piece(F98, 18.36, 20.94, T["lift"] + 0.1)           # «И также делаем нижний бодилифт.»
T["or"] = e + 0.25
e = piece(F31, 35.94, 38.22, T["or"] + 0.1, exact=True, max_end=38.9)   # «Также делаем подтяжку груди.»
T["why"] = e + 0.2
e = piece(F31, 39.20, 41.03, T["why"], max_end=41.03)   # «Импланты мы пока не ставим.» (her slip after it — «будем ставить следующий имплант…» — is left out)
FADE[len(PIECES) - 1] = (0.03, 0.03)                     # «ставим» runs straight into «будем»: cut between them, a 30 ms fade
T["st2"] = e + 0.8                                       # a moment to read the question
e = piece(F98, 57.27, 62.74, T["st2"] + 0.1, exact=True)   # «И на втором этапе мы уже будем делать руки, ноги и увеличение груди имплантами.»
FADE[len(PIECES) - 1] = (0.02, 0.16)                     # starts on «И»: the tail of «…подтяжку груди» before it is left out
T["fin"] = e + 0.3
e = piece(F31, 43.88, 46.18, T["fin"] + 0.1, exact=True)   # «Результатами обязательно поделимся.»
DUR = round(e + 0.6, 2)                                  # the reel ends as her last word ends

def at(f, s):
    for f_, a, b, t in PIECES:
        if f_ == f and a - 0.01 <= s <= b + 0.01: return round(t + s - a, 3)
    raise ValueError((f, s))

# the spoken lines (clean wording, as said); who = a small label above the line
LINES = [
    (F31, 18.78, 21.08, "хирург", "Пациентка сбросила 48 килограмм."),
    (F96, 4.80, 6.64, "", "Появились большие избытки"), (F96, 6.64, 9.72, "", "на животе, груди, руках, ногах."),
    (F98, 4.26, 5.94, "", "Мы сегодня делаем"), (F98, 5.94, 8.10, "", "абдоминопластику флёр-де-лис."),
    (F98, 8.22, 10.74, "", "Это когда мы натягиваем живот"), (F98, 10.74, 12.36, "", "в горизонтальной плоскости"),
    (F98, 12.36, 13.50, "", "и ещё вертикальной."), (F98, 13.72, 16.62, "", "Потому что здесь большие избытки,"),
    (F98, 16.62, 18.18, "", "только горизонтального не хватит."),
    (F98, 18.36, 20.94, "", "И также делаем нижний бодилифт."),
    (F31, 35.94, 38.22, "", "Также делаем подтяжку груди."),
    (F31, 39.20, 41.03, "", "Импланты мы пока не ставим."),
    (F98, 57.27, 59.12, "", "И на втором этапе"), (F98, 59.12, 61.00, "", "мы будем делать руки, ноги"), (F98, 61.00, 62.74, "", "и увеличение груди имплантами."),
    (F31, 43.88, 46.18, "", "Результатами обязательно поделимся."),
]
lines = [{"t": at(f, a), "e": at(f, b), "who": w, "text": x} for f, a, b, w, x in LINES]
lines.sort(key=lambda l: l["t"])

# ---------------------------------------------------------------- videos
def seg(src, a, b, out):
    o = os.path.join(PUB, out)
    if os.path.exists(o): return
    run("ffmpeg", "-v", "error", "-y", "-ss", str(a), "-t", str(b - a), "-i", os.path.join(SRC, src), "-an", "-vf", "scale=1080:1920:flags=lanczos,fps=30",
        "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p", o)
VID = {"v4498.mp4": (F98, 0.0, 63.7), "v4531.mp4": (F31, 0.0, 48.8)}
for o, (f, a, b) in VID.items(): seg(f, a, b, o)
if not os.path.exists(os.path.join(PUB, "v_before.mp4")):
    run("python3", os.path.join(HERE, "body_clip.py"), os.path.join(SRC, F94), os.path.join(PUB, "v_before.mp4"), "0", "34.9", "0.085")
VID["v_before.mp4"] = (F94, 0.0, 34.9)
if not os.path.exists(os.path.join(PUB, "cover_bg.jpg")):   # the cover: the before clip, front on (her head already blurred)
    run("ffmpeg", "-v", "error", "-y", "-ss", "21.0", "-i", os.path.join(PUB, "v_before.mp4"), "-frames:v", "1", "-q:v", "2", os.path.join(PUB, "cover_bg.jpg"))

# ---------------------------------------------------------------- audio: the voices (each piece brought to one level) and the pack's quiet accents
def clean(f):
    """the voice, lightly denoised and a touch brighter (FFT noise reduction that follows the room noise; the operating room the most), cached"""
    o = os.path.join(PUB, "_dn", f + ".wav")
    if not os.path.exists(o):
        os.makedirs(os.path.dirname(o), exist_ok=True)
        nr = 14 if f == F31 else 10
        run("ffmpeg", "-v", "error", "-y", "-i", os.path.join(SRC, f), "-map", "0:a:0", "-ac", "1", "-ar", str(SR),
            "-af", f"highpass=f=80,afftdn=nr={nr}:nf=-40:tn=1,equalizer=f=3000:t=q:w=1.2:g=3,lowpass=f=11000", o)   # + a little presence: the words read clearer
    return o
def load_audio(path, a=None, b=None):
    cmd = ["ffmpeg", "-v", "error"] + (["-ss", str(a), "-t", str(b - a)] if a is not None else []) + ["-i", path, "-map", "0:a:0", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).astype(np.float64)
def hp(x, fc):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(X * (f / np.sqrt(f ** 2 + fc ** 2)), len(x))
n = int(DUR * SR); vo = np.zeros(n); act = np.zeros(n)
for k_, (f, a, b, t) in enumerate(PIECES):
    x = hp(load_audio(clean(f), a, b), 80)
    fi, fo = (int(v * SR) for v in FADE.get(k_, (0.03, 0.16))); x[:fi] *= np.linspace(0, 1, fi); x[-fo:] *= np.linspace(1, 0, fo)
    r = np.sqrt(np.mean(x[:len(x) // 960 * 960].reshape(-1, 960) ** 2, 1)); g = 0.1 / (np.sqrt(np.mean(np.sort(r)[-max(1, len(r) * 2 // 5):] ** 2)) + 1e-6)
    i = int(t * SR); vo[i:i + len(x)] += (x * g)[:n - i]; act[max(0, i - int(0.2 * SR)):i + len(x) + int(0.1 * SR)] = 1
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
SFXT = []
def S_(k, t, g): SFXT.append((k, round(t, 3), g)); put(U[k], t, g)
# the hook: one calm push-in on the skin, the number
S_("title_hit", 0.3, 0.26)
for j in (1, 2): S_("click", T["ex"] + j * 1.75, 0.22)               # the soft angle changes on the before clip
S_("card", T["fdl"], 0.35); typing(T["fdl"] + 2.0, T["fdl"] + 2.8)
# the 3D scheme: the marking draws, the two closures
S_("bloom", T["d3"], 0.3)
S_("squish", at(F98, 11.0), 0.3); S_("squish", at(F98, 12.8), 0.3); S_("click", at(F98, 16.9), 0.35)
S_("snap", T["lift"], 0.35); S_("click", at(F98, 18.9), 0.35); S_("click", at(F98, 20.0), 0.35); S_("click", T["or"] + 0.4, 0.35)
S_("card", T["why"], 0.4); typing(T["why"] + 0.1, T["why"] + 0.9)
S_("snap", T["st2"], 0.35)
for j in range(3): S_("click", at(F98, [59.84, 60.46, 61.14][j]), 0.3)
S_("card", T["fin"], 0.4); S_("flutter", T["fin"] + 2.4, 0.2)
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
