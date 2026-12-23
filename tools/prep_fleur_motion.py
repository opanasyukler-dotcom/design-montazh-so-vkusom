#!/usr/bin/env python3
"""Reel «Минус 48 кг. А кожа осталась» (abdominoplasty fleur-de-lis, a lower body lift, a breast lift; the first stage after a big
weight loss) — asset prep for the Remotion project motion/fleur.

Story (the producer's second brief): her first reaction at the mirror after the operation («Ой, мама, это я?!» — «Что такое,
дыхание перехватило?») as the hook; back to before (the weight lost, the skin left); the method (fleur-de-lis, two directions of
tightening — a 3D scheme while the surgeon explains it); the operating room (the breast lift, no implants yet); the dressing
(«шкура не висит, уже кайф»); the mirror again (the waist, the back); the promise to show how the result changes while she recovers.
Every phrase is whole; the patient's face and groin are blurred and her nipples carry the clinic sticker (tools/censor_keys.py), the surgeon's face is not blurred.

Writes into <pub>:
  v4498.mp4   the exam (IMG_4498: her body, the surgeon's hands; her face is out of frame), 1080x1920 30 fps, no audio
  v4531.mp4   the operating room (IMG_4531), no audio
  v4558.mp4   the first look in the mirror (IMG_4558), her face, groin and nipples covered
  v4559.mp4   the dressing, lying (IMG_4559), her face blurred, nipples covered
  v_before.mp4  IMG_4494 (before, turning), her head blurred (tools/body_clip.py); cover_bg.jpg its front frame
  timeline.json, audio.wav  the voices and quiet sounds from the client's pack (no music, no whooshes)

usage: python3 tools/prep_fleur_motion.py <drive dir> <sound pack dir (sounds.wav, keys/, sfx_ref/)> <pub dir> <yunet.onnx>
"""
import os, sys, json, subprocess, wave, numpy as np

SRC, PACK, PUB, YUNET = sys.argv[1:5]
HERE = os.path.dirname(os.path.abspath(__file__))
os.makedirs(PUB, exist_ok=True)
SR = 48000
def run(*a): subprocess.run(list(a), check=True)

F96, F98, F31, F94, F58, F59 = "IMG_4496.MP4", "IMG_4498.MP4", "IMG_4531.MP4", "IMG_4494.MP4", "IMG_4558.MP4", "IMG_4559.MP4"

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
e = piece(F58, 4.62, 5.85, 0.15, exact=True, max_end=6.05)   # «Ой, мама, это я?!» (her own voice, at the mirror) — the reel opens on it
FADE[len(PIECES) - 1] = (0.02, 0.12)                     #   (the «Класс!» before it, at 2.2 s, is left out)
T["hook2"] = e + 0.45                                    # a breath, then the surgeon
e = piece(F58, 22.72, 26.62, T["hook2"], max_end=27.4)   # «Что такое? Дыхание перехватило?»
T["kg"] = e + 0.4
e = piece(F96, 1.12, 4.24, T["kg"] + 0.3)               # «Пациентка похудела на 47 кг за полтора года.»
T["fdl"] = e + 0.3
e = piece(F98, 4.26, 8.10, T["fdl"] + 0.1)              # «Мы сегодня делаем абдоминопластику флёр-де-лис.»
T["d3"] = e + 0.25
e = piece(F98, 13.72, 18.18, T["d3"] + 0.7, max_end=18.32)   # «Потому что здесь достаточно большие избытки, только горизонтального не хватит.»
                                                        #   (the medical part shortened: the 3D shows the two directions itself)
T["or"] = e + 0.3
e = piece(F31, 35.94, 38.22, T["or"] + 0.1, exact=True, max_end=38.9)   # «Также делаем подтяжку груди.»
T["why"] = e + 0.2
e = piece(F31, 39.20, 41.03, T["why"], max_end=41.03)   # «Импланты мы пока не ставим.» (her slip after it is left out)
FADE[len(PIECES) - 1] = (0.03, 0.03)
T["dress"] = e + 0.35
e = piece(F59, 6.08, 10.42, T["dress"] + 0.2, max_end=10.45)   # «У меня шкура не висит, уже кайф. Мне кажется, я и швов не боюсь.»
FADE[len(PIECES) - 1] = (0.03, 0.08)                     #   «…которые…» follows at once: cut right after «боюсь»
T["mir"] = e + 0.35
e = piece(F58, 30.1, 32.6, T["mir"] + 0.2, max_end=32.85)   # «Никогда не было, правда, талии и груди.»
T["back"] = e + 0.3
e = piece(F58, 34.2, 38.1, T["back"], max_end=38.6)      # «Вот, здесь ещё отёк. Вот, посмотрите, как у вас всё сзади.»
T["fin"] = e + 0.35
e = piece(F31, 43.88, 46.18, T["fin"] + 0.3, exact=True)   # «Результатами обязательно поделимся.»
DUR = round(e + 2.4, 2)                                  # a moment to read the promise after the last word

def at(f, s):
    for f_, a, b, t in PIECES:
        if f_ == f and a - 0.01 <= s <= b + 0.01: return round(t + s - a, 3)
    raise ValueError((f, s))

# the spoken lines (clean wording, as said); who = a small label above the line
LINES = [
    (F58, 22.72, 26.62, "хирург", "Что такое? Дыхание перехватило?"),
    (F96, 1.12, 4.24, "", "Пациентка похудела на 47 кг за полтора года."),
    (F98, 4.26, 5.94, "", "Мы сегодня делаем"), (F98, 5.94, 8.10, "", "абдоминопластику флёр-де-лис."),
    (F98, 13.72, 16.62, "", "Потому что здесь большие избытки,"),
    (F98, 16.62, 18.18, "", "только горизонтального не хватит."),
    (F31, 35.94, 38.22, "", "Также делаем подтяжку груди."),
    (F31, 39.20, 41.03, "", "Импланты мы пока не ставим."),
    (F59, 6.08, 8.20, "пациентка", "У меня шкура не висит, уже кайф."), (F59, 8.40, 10.42, "", "Мне кажется, я и швов не боюсь."),
    (F58, 30.1, 32.6, "", "Никогда не было, правда, талии и груди."),
    (F58, 34.2, 36.2, "хирург", "Вот, здесь ещё отёк."), (F58, 36.2, 38.1, "", "Посмотрите, как у вас всё сзади."),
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
# the new clips: her face and groin blurred and the clinic stickers on the nipples, all along hand-placed keys refined
# frame by frame (tools/censor_keys.py, tools/censor_keys_*.json -> censor_dense_*.json, keys every 0.1 s), then the reel's frame
for f, o in ((F58, "v4558.mp4"), (F59, "v4559.mp4")):
    n = f.split("_")[1].split(".")[0]
    cz = os.path.join(PUB, "_cz", f)
    if not os.path.exists(cz):
        os.makedirs(os.path.dirname(cz), exist_ok=True)
        run("python3", os.path.join(HERE, "censor_keys.py"), os.path.join(SRC, f), cz, os.path.join(HERE, f"censor_keys_{n}.json"),
            os.path.join(PACK, "sticker.png"), os.path.join(HERE, f"censor_dense_{n}.json"))
    if not os.path.exists(os.path.join(PUB, o)):
        run("ffmpeg", "-v", "error", "-y", "-i", cz, "-an", "-vf", "scale=1080:1920:flags=lanczos,fps=30", "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p", os.path.join(PUB, o))
    VID[o] = (f, 0.0, None)
if not os.path.exists(os.path.join(PUB, "cover_mirror.jpg")):   # the cover: her at the mirror, the surgeon beside her (her face blurred)
    run("ffmpeg", "-v", "error", "-y", "-ss", "50.5", "-i", os.path.join(PUB, "v4558.mp4"), "-frames:v", "1", "-q:v", "2", os.path.join(PUB, "cover_mirror.jpg"))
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
HAVE_PACK = os.path.exists(os.path.join(PACK, "sounds.wav"))   # without the client's sound pack: the voices alone, no accents
if HAVE_PACK:
    pack = wav(os.path.join(PACK, "sounds.wav"))
    def cut(a, b):
        x = pack[int(a * SR):int(b * SR)].copy(); f_ = int(0.008 * SR); x[:f_] *= np.linspace(0, 1, f_); x[-f_:] *= np.linspace(1, 0, f_); return x / (np.abs(x).max() + 1e-9)
    U = {"snap": cut(0.58, 0.72), "card": cut(3.15, 3.58), "roll": cut(3.98, 4.56)}
    for k in ("click", "bloom", "squish", "title_hit", "flutter"): U[k] = wav(os.path.join(PACK, "sfx_ref", f"{k}.wav"))
    KEYS = [wav(os.path.join(PACK, "keys", f)) for f in sorted(os.listdir(os.path.join(PACK, "keys")))]
else:
    U = {k: np.zeros(1) for k in ("snap", "card", "roll", "click", "bloom", "squish", "title_hit", "flutter")}; KEYS = [np.zeros(1)]
sfx = np.zeros(n + 4 * SR)
def put(x, t, g): i = int(max(0, t) * SR); s = sfx[i:i + len(x)]; s += x[:len(s)] * g
def typing(t0, t1, step=0.075, g=0.18):
    for j, t in enumerate(np.arange(t0, t1, step)): put(KEYS[j % len(KEYS)], t, g)
SFXT = []
def S_(k, t, g): SFXT.append((k, round(t, 3), g)); put(U[k], t, g)
# the hook: nothing under her first words; then quiet accents on the turns of the story
S_("card", T["kg"], 0.3)
for j in (1, 2): S_("click", T["kg"] + j * 1.3, 0.2)                 # the soft angle changes on the before clip
S_("card", T["fdl"], 0.35); typing(T["fdl"] + 2.0, T["fdl"] + 2.8)
S_("bloom", T["d3"], 0.3)
S_("squish", T["d3"] + 1.85, 0.3); S_("squish", T["d3"] + 2.85, 0.3); S_("click", T["d3"] + 4.1, 0.35)
for j in range(3): S_("click", T["or"] + 0.3 + j * 0.7, 0.38)       # the operating room: the three procedures tick in (a little louder here)
S_("snap", T["dress"], 0.3); S_("snap", T["mir"], 0.3)
S_("card", T["fin"], 0.4); typing(T["fin"] + 2.4, T["fin"] + 3.2); S_("flutter", T["fin"] + 3.6, 0.2)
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
