#!/usr/bin/env python3
"""Reel «На себя было жалко денег. Так прошло 3 года» (a breast lift without implants, the result a year on) — asset prep
for the Remotion project motion/lift.

Story (the producer's brief): her voice over the surgeon's marking (she spared the money on herself), three years ago she did
not dare, then one message from the clinic's administrator, the surgeon on the asymmetric chest and «only a lift, no implants»,
the check-up a year later (the surgeon asks if the volume suits her), the clinic's three collages under her answer, her advice.
The interview is used as a voice only (her face is not shown); her face is blurred on the check-up video; tattoos and voices
are left as they are. Every phrase is whole.

Writes into <pub>:
  v9642.mp4 v9641.mp4 v5093.mp4 v9659.mp4   the clips, 1080x1920 30 fps, no audio
  v5100.mp4                                 the check-up a year later, her face blurred (tools/face_blur_track.py, made beforehand
                                            as <pub>/blur5100.mp4)
  col_front.png col_q.png col_side.png      the clinic's collages (ПОСЛЕ on top, ДО below), as they are
  timeline.json, audio.wav                  the voices and quiet sounds from the client's pack (no music, no whooshes)

usage: python3 tools/prep_lift_motion.py <drive dir> <sound pack dir (sounds.wav, keys/, sfx_ref/)> <asr dir (IMG_xxxx.json)> <pub dir>
"""
import os, sys, json, subprocess, wave, shutil, numpy as np

SRC, PACK, ASR, PUB = sys.argv[1:5]
os.makedirs(PUB, exist_ok=True)
SR = 48000
def run(*a): subprocess.run(list(a), check=True)
FI, FCH, F42, F41, F59, F93 = "IMG_5115.MOV", "IMG_5100.MP4", "IMG_9642.MP4", "IMG_9641.MP4", "IMG_9659.MP4", "IMG_5093.MP4"

# ---------------------------------------------------------------- voice pieces: (file, a, b, at); each rings out to its natural pause
PIECES = []
def _rms(f, a, b):
    cmd = ["ffmpeg", "-v", "error", "-ss", str(max(0, a)), "-t", str(b - max(0, a)), "-i", os.path.join(SRC, f), "-map", "0:a:0", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    x = np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).astype(np.float64)
    hop, win = SR // 100, SR // 25
    return np.array([np.sqrt(np.mean(x[i:i + win] ** 2)) for i in range(0, max(1, len(x) - win), hop)])
def breath(f, a, b, max_end):
    """the word timings end too early: let the last word ring out to the first real pause (≤0.6 s, never past max_end)"""
    r = _rms(f, b - 0.5, b + 0.7); ref = np.percentile(r[:50], 90) + 1e-9; quiet = r < 0.1 * ref
    e = b + 0.6
    for i in range(45, len(r) - 6):
        if quiet[i:i + 6].all(): e = b - 0.5 + i / 100 + 0.06; break
    st = a - 0.02
    if a > 0.35:
        r2 = _rms(f, a - 0.3, a + 0.2); ref2 = np.percentile(r2[25:], 90) + 1e-9
        for i in range(30, 5, -1):
            if (r2[i - 6:i] < 0.1 * ref2).all(): st = a - 0.3 + i / 100 - 0.03; break
    return round(max(0, min(st, a)), 3), round(min(max(e, b + 0.12), max_end), 3)
FADE = {}   # piece index → (fade in, fade out) when not the default
def piece(f, a, b, at, max_end=1e9):
    a2, b2 = breath(f, a, b, max_end); a2 = max(a2, a - at + 0.01); t = at - (a - a2); PIECES.append((f, a2, b2, t)); return t + (b2 - a2)
def chain(f, parts, at, gap=0.12, tail=0.12):
    """one long answer with her hesitations taken out: the parts (cut inside real silences) follow each other with a short breath"""
    t = at
    for k, (a, b) in enumerate(parts):
        FADE[len(PIECES)] = (0.015, tail if k == len(parts) - 1 else 0.02); PIECES.append((f, a, b, t)); t += (b - a) + gap
    return t - gap

T = {}
T["hook"] = 0.0
e = piece(FI, 15.04, 20.64, 0.45, 20.66)       # «Пожалела на себя денег, так скажем, и решила, что есть более важные какие-то вещи, чем моя красивая грудь.»
T["recog"] = e + 0.4
e = piece(FI, 5.48, 10.56, T["recog"] + 0.2, 11.6)   # «Первый раз была у Анны Романовны на консультации 3 года назад, но тогда не решилась на операцию.»
T["msg"] = e + 0.4
e = piece(FI, 20.64, 31.80, T["msg"] + 0.5, 31.88)   # «Но через 3 года внезапно получила сообщение от администратора с напоминанием об Анне Романовне, об операции.
                                                     #   И как раз в этот момент я думала о том, что всё-таки операцию нужно делать.»
T["prep"] = T["msg"] + 0.5 + (27.84 - 20.64)
T["med"] = e + 0.4
e = piece(F42, 0.0, 11.58, T["med"] + 0.15, 11.80)   # «У нас подтяжка груди, у девушки достаточно сложная грудь … строение грудной клетки и асимметрия груди.»
T["or"] = e + 0.35
e = piece(F59, 13.08, 17.72, T["or"] + 0.15, 17.95)   # «Пациентка грудь не хочет увеличивать, у нас только подтяжка.»
T["year"] = e + 0.5
e = piece(FCH, 0.10, 10.30, T["year"] + 0.3, 10.62)  # «Сегодня хочу представить нашу замечательную пациентку. Мы год назад и делали подтяжку груди.
                                                     #   Посмотрите, какой хороший, естественный результат получили.» (from her first word, to the pause after it)
T["ask"] = e + 0.35
e = piece(FCH, 17.64, 19.76, T["ask"] + 0.1, 20.0)   # «Объём груди устраивает вас?»
T["col1"] = e + 0.35                                # the collages carry her answer (the brief: her voice under the collages)
e = piece(FCH, 45.34, 51.32, T["col1"] + 0.55, 51.9) # «Да, меня полностью всё устраивает. У меня грудь приобрела форму настоящей красивой женской груди.»
T["col2"] = T["col1"] + 3.7; T["col3"] = T["col2"] + 3.7
T["fin"] = T["col3"] + 3.5                           # her advice starts on the last collage, right after her answer, and runs on
e = chain(FI, [(50.26, 53.30), (53.84, 56.52), (57.18, 59.24), (59.50, 61.50), (61.80, 64.12), (64.48, 68.75)], e + 0.35)
#   «Я всем советую не экономить на себе | и не откладывать такие вещи, как | украшения самой себя любимой. | Вот, ничего не бойтесь, всё очень |
#    быстро. От наркоза отошло легко, | всё замечательно. И большое спасибо всем, кто участвовал в моей операции.» — cut in her pauses only
T["last"] = e + 0.4
DUR = round(T["last"] + 4.2, 2)

def at(f, s):
    for f_, a, b, t in PIECES:
        if f_ == f and a - 0.01 <= s <= b + 0.01: return round(t + s - a, 3)
    near = [(min(abs(s - a), abs(s - b)), t + (0 if abs(s - a) < abs(s - b) else b - a)) for f_, a, b, t in PIECES if f_ == f]
    d, t = min(near)
    if d > 1.0: raise ValueError((f, s))
    return round(t, 3)                                   # inside a pause that was taken out: its nearest edge

# the spoken lines (clean wording, as said); who = a small label above the line
LINES = [
    (FI, 15.04, 16.92, "пациентка", "Пожалела на себя денег, так скажем,"), (FI, 16.94, 18.92, "", "и решила, что есть более важные вещи,"),
    (FI, 18.98, 20.64, "", "чем моя красивая грудь."),
    (FI, 5.48, 7.56, "", "Первый раз была у Анны Романовны"), (FI, 7.56, 8.80, "", "на консультации 3 года назад,"), (FI, 8.88, 10.56, "", "но тогда не решилась на операцию."),
    (FI, 20.70, 23.54, "", "Но через 3 года внезапно получила"), (FI, 23.54, 26.00, "", "сообщение от администратора с напоминанием"),
    (FI, 26.00, 27.84, "", "об Анне Романовне, об операции."), (FI, 27.84, 29.50, "", "И как раз в этот момент я думала о том,"),
    (FI, 29.50, 31.80, "", "что всё-таки операцию нужно делать."),
    (F42, 0.0, 1.04, "хирург", "У нас подтяжка груди."), (F42, 1.06, 3.04, "", "У девушки достаточно сложная грудь,"),
    (F42, 3.04, 5.78, "", "связанная с тем, что у неё немножко"), (F42, 5.78, 8.76, "", "определённое строение грудной клетки"), (F42, 8.76, 11.58, "", "и асимметрия груди."),
    (F59, 13.08, 15.04, "хирург", "Пациентка грудь не хочет увеличивать,"), (F59, 15.04, 17.72, "", "у нас только подтяжка."),
    (FCH, 0.10, 4.06, "хирург", "Сегодня хочу представить нашу замечательную пациентку."), (FCH, 4.06, 6.22, "", "Мы год назад и делали подтяжку груди."), (FCH, 6.22, 8.18, "", "Посмотрите, какой хороший,"), (FCH, 8.18, 10.30, "", "естественный результат получили."),
    (FCH, 17.64, 19.76, "хирург", "Объём груди устраивает вас?"),
    (FCH, 45.34, 47.12, "пациентка", "Да, меня полностью всё устраивает."), (FCH, 47.12, 49.36, "", "У меня грудь приобрела форму"),
    (FCH, 49.36, 51.32, "", "настоящей красивой женской груди."),
    (FI, 50.26, 53.30, "пациентка", "Я всем советую не экономить на себе"), (FI, 53.84, 56.52, "", "и не откладывать такие вещи, как"),
    (FI, 57.18, 59.24, "", "украшения самой себя любимой."), (FI, 59.50, 62.30, "", "Вот, ничего не бойтесь, всё очень быстро."),
    (FI, 62.30, 64.12, "", "От наркоза отошло легко,"), (FI, 64.48, 65.40, "", "всё замечательно."),
    (FI, 65.40, 68.75, "", "И большое спасибо всем, кто участвовал в моей операции."),
]
ASRW = {}
def asr_words(f):
    if f not in ASRW:
        ASRW[f] = [(w[0], w[1]) for sg in json.load(open(os.path.join(ASR, f.split(".")[0] + ".json"))) for w in sg["words"]]
    return ASRW[f]
def word_times(f, a, b, text):
    """when each caption word is said, from the sound itself (the recogniser's word times drift by up to half a second): the line's
    voiced time is shared out over its words by their letters, so a word lights up when her voice gets to it, pauses skipped"""
    ws = text.split(); r = _rms(f, a, b); voiced = r > 0.12 * (np.percentile(r, 90) + 1e-9)
    cum = np.concatenate([[0], np.cumsum(voiced)]); L = np.cumsum([0] + [len(w.strip(",.?!«»")) + 1.5 for w in ws])
    ts = [a + np.searchsorted(cum, cum[-1] * L[j] / L[-1], side="right") / 100 - 0.01 for j in range(len(ws))]
    return [at(f, min(max(t, a), b)) for t in ts]
lines = [{"t": at(f, a), "e": at(f, b), "who": w, "text": x, "w": word_times(f, a, b, x)} for f, a, b, w, x in LINES]

# ---------------------------------------------------------------- videos, 1080x1920
def seg(src, a, b, out, path=None):
    o = os.path.join(PUB, out)
    if os.path.exists(o): return
    run("ffmpeg", "-v", "error", "-y", "-ss", str(a), "-t", str(b - a), "-i", path or os.path.join(SRC, src), "-an", "-vf", "scale=1080:1920:flags=lanczos,fps=30",
        "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p", o)
VID = {"v9642.mp4": (F42, 0.0, 31.0), "v9641.mp4": (F41, 0.0, 19.4), "v5093.mp4": (F93, 14.0, 37.5), "v9659.mp4": (F59, 9.0, 22.6)}
BLUR = {"v9642.mp4": "blur9642.mp4", "v9641.mp4": "blur9641.mp4", "v9659.mp4": "blur9659.mp4"}   # her face / her body on the table (sigma 40),
                                                     #   from tools/face_blur_keys.py (made beforehand, from 0 s)
for o, (f, a, b) in VID.items(): seg(f, a, b, o, os.path.join(PUB, BLUR[o]) if o in BLUR else None)
seg(FCH, 0.0, 63.3, "v5100.mp4", os.path.join(PUB, "blur5100.mp4"))
for k, f in (("front", "IMG_2771.PNG"), ("q", "IMG_2772.PNG"), ("side", "IMG_2773.PNG")):
    o = os.path.join(PUB, f"col_{k}.png")
    if not os.path.exists(o): shutil.copy(os.path.join(SRC, f), o)

# ---------------------------------------------------------------- audio: the voices (each piece brought to one level) and the pack's quiet accents
def load_audio(path, a=None, b=None):
    cmd = ["ffmpeg", "-v", "error"] + (["-ss", str(a), "-t", str(b - a)] if a is not None else []) + ["-i", path, "-map", "0:a:0", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).astype(np.float64)
def hp(x, fc):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(X * (f / np.sqrt(f ** 2 + fc ** 2)), len(x))
n = int(DUR * SR); vo = np.zeros(n); act = np.zeros(n); GCH = {}
for k, (f, a, b, t) in enumerate(PIECES):
    x = hp(load_audio(os.path.join(SRC, f), a, b), 80)
    fi, fo = (int(v * SR) for v in FADE.get(k, (0.06, 0.28))); x[:fi] *= np.linspace(0, 1, fi); x[-fo:] *= np.linspace(1, 0, fo)
    r = np.sqrt(np.mean(x[:len(x) // 960 * 960].reshape(-1, 960) ** 2, 1)); g = 0.1 / (np.sqrt(np.mean(np.sort(r)[-max(1, len(r) * 2 // 5):] ** 2)) + 1e-6)
    if k in FADE: g = GCH.setdefault(f, g)          # the parts of one answer share one level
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
# each sound is placed so that its loudest point (measured in the pack) lands on the frame of the thing it marks
PEAK = {"snap": 0.047, "card": 0.246, "roll": 0.022, "click": 0.047, "bloom": 0.142, "squish": 0.022, "title_hit": 0.085, "flutter": 0.216}
SFXT = []
def S_(k, t, g): SFXT.append((k, round(t, 3), g)); put(U[k], t - PEAK[k], g)
EV = {"msg_head": at(FI, 23.54), "years": at(FI, 20.74), "note": at(FI, 23.1), "pill1": at(F42, 7.2), "pill2": at(F42, 9.68),
      "or_head": at(F59, 13.08), "year_head": at(FCH, 6.22)}                # the graphics in Reel.tsx come in on these
def kw(word, after=0.0):
    """the reel time a caption word is said (its first occurrence after `after`)"""
    for l in lines:
        for x, w in zip(l["text"].split(), l["w"]):
            if w >= after - 0.01 and x.lower().strip(",.?!«»").startswith(word): return w
    raise ValueError(word)
STYLE = os.environ.get("STYLE") == "refs"    # the version cut after the client's liked reels (motion/lift/src/Style.tsx)
if STYLE:
    EV.update({"h_word2": 1.0, "h_script": 1.9, "slozh": kw("сложная"), "nodes": T["or"] + 0.35, "strike": EV["or_head"] + 0.9,
               "wave": T["year"] + 0.5, "ekon": kw("экономить"), "boites": kw("бойтесь"), "spasibo": kw("спасибо"), "logo": T["last"] + 0.5,
               "prep2": T["prep"] + 1.45, "prep3": T["prep"] + 2.9, "recog2": T["recog"] + 3.0, "ask2": T["ask"] + 0.25})
# only dry, untuned sounds: the pack's bloom and title hit carry a little tune, so they are not used
if STYLE:
    S_("click", 0.12, 0.22); S_("snap", 0.3, 0.3); S_("snap", EV["h_word2"], 0.26); S_("click", EV["h_script"], 0.22)
    S_("card", T["recog"], 0.33); S_("snap", EV["recog2"], 0.26)
    S_("card", T["msg"], 0.33); S_("snap", EV["years"], 0.3); S_("click", EV["note"], 0.3); typing(EV["note"] + 0.25, EV["note"] + 1.3, g=0.11)
    S_("click", EV["msg_head"], 0.3)
    for k in ("prep", "prep2", "prep3"): S_("snap", T[k] if k in T else EV[k], 0.26)
    S_("card", T["med"], 0.3); S_("click", EV["slozh"], 0.28); S_("click", EV["pill1"], 0.28); S_("click", EV["pill2"], 0.28)
    S_("snap", T["or"], 0.28); S_("click", EV["nodes"], 0.25); S_("click", EV["nodes"] + 0.5, 0.25); S_("snap", EV["strike"], 0.28)
    S_("snap", T["year"], 0.28)
    for j in range(5): S_("click", EV["wave"] + 0.32 * j, 0.2)
    S_("snap", EV["year_head"], 0.28)
    S_("card", T["ask"], 0.32); S_("card", EV["ask2"], 0.3)
    for k in ("col1", "col2", "col3"): S_("card", T[k], 0.36); S_("snap", T[k] + 0.2, 0.28)
    S_("card", T["fin"], 0.3); S_("click", EV["ekon"], 0.26); S_("snap", EV["boites"], 0.28); S_("click", EV["spasibo"], 0.24)
    S_("card", T["last"], 0.3); S_("snap", EV["logo"], 0.34); typing(T["last"] + 1.0, T["last"] + 2.0, g=0.12)
else:
  S_("snap", 0.3, 0.30)                                                    # the hook headline
  S_("card", T["recog"], 0.35); typing(T["recog"] + 0.35, T["recog"] + 1.2, g=0.12)
  S_("roll", EV["years"], 0.3)                                             # the years roll by
  S_("click", EV["note"], 0.3); S_("click", EV["msg_head"], 0.3)          # the message lands, then its headline
  S_("snap", T["prep"], 0.3)
  S_("card", T["med"], 0.35); S_("click", EV["pill1"], 0.3); S_("click", EV["pill2"], 0.3)
  S_("snap", T["or"], 0.3); S_("click", EV["or_head"], 0.3)
  S_("snap", T["year"], 0.3); S_("click", EV["year_head"], 0.28)
  for k in ("col1", "col2", "col3"): S_("card", T[k], 0.4); S_("snap", T[k] + 0.2, 0.3)
  S_("card", T["fin"], 0.3); S_("card", T["last"], 0.3); S_("snap", T["last"] + 0.35, 0.3); typing(T["last"] + 0.4, T["last"] + 1.4, g=0.13)
dd = np.convolve(act, np.ones(int(0.25 * SR)) / int(0.25 * SR), "same")
mix = vo + sfx[:n] * 0.32 * (1 - 0.5 * np.clip(dd, 0, 1))
mix /= max(1, np.abs(mix).max() / 0.95)
tmp = os.path.join(PUB, "audio.raw.wav")
with wave.open(tmp, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())
run("ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", "loudnorm=I=-15:TP=-1.5:LRA=11", "-ac", "2", "-ar", str(SR), os.path.join(PUB, "audio_style.wav" if STYLE else "audio.wav")); os.remove(tmp)

src_t = {k: a for k, (f, a, b) in VID.items()}; src_t["v5100.mp4"] = 0.0
json.dump({"dur": DUR, "fps": 30, "scenes": {k: round(v, 3) for k, v in T.items()}, "lines": lines, "src": src_t,
           "pieces": [{"f": f, "a": a, "b": b, "t": round(t, 3)} for f, a, b, t in PIECES], "sfx": SFXT, "ev": {k: round(v, 3) for k, v in EV.items()}},
          open(os.path.join(PUB, "timeline_style.json" if STYLE else "timeline.json"), "w"), ensure_ascii=False, indent=1)
print("pieces", [(f[:8], a, b, round(t, 2)) for f, a, b, t in PIECES]); print("ok", DUR, {k: round(v, 2) for k, v in T.items()})
