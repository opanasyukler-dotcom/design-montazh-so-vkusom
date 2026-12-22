#!/usr/bin/env python3
"""Reel «Это не жир. Почему тогда выпирает живот?» (diastasis and an umbilical hernia in a slim patient: abdominoplasty,
the diastasis and the hernia sutured, liposuction; the result a year later) — asset prep for the Remotion project motion/diastasis.

Story (the producer's brief): the surgeon shows the tummy (the diastasis is visible, «это не жир, который можно убрать в
тренажёрном зале»), the plan, a short operating-room interlude (the three procedures as text, no voice), the result a year later
on the turntable with her words about the mirror, the before/after collages with her answer about «ту версию себя», the closing
question. The interview is used as a voice only (her face is not shown); every phrase is whole.

Writes into <pub>:
  v0191b.mp4    the exam (IMG_0191: the surgeon's hands on the tummy; her face is out of frame), 1080x1920 30 fps, no audio
  v_before.mp4  IMG_3082 (before, turning), her face blurred (tools/body_clip.py)
  v_after.mp4   IMG_4375 (a year later, turning), her chin at the top edge blurred
  v_or.mp4      the operating room (copy_28DEC6FD…), ph_surgeon.jpg the surgeon at work (IMG_9779)
  ph_<front|q|side>_<before|after>.jpg, hb_*.jpg   collage halves (tools/collage_halves.py): on black, neck to knees, by the shoulders
  timeline.json, audio.wav  the voices (lightly denoised) and quiet sounds from the client's pack (no music, no whooshes)

usage: python3 tools/prep_diastasis_motion.py <drive dir> <models dir> <sound pack dir> <pub dir>
"""
import os, sys, json, subprocess, wave, numpy as np, cv2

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
def piece(f, a, b, at, exact=False, max_end=None, fade=None):
    a2, b2 = breath(f, a, b, max_end); a2 = max(a2, a - at + 0.01)
    if exact: a2 = a; FADE[len(PIECES)] = (0.05, 0.16)
    if fade: FADE[len(PIECES)] = fade
    PIECES.append((f, a2, b2, at - (a - a2))); return at - (a - a2) + (b2 - a2)
T = {}
T["hook"] = 0.0
e = piece(F91, 0.12, 19.70, 0.5, exact=True, max_end=20.2)   # «Какой ярко выраженный диастаз, его даже видно визуально, и пупочная грыжа. Хотя здесь особо
                                                       #   жировых отложений нет, и это не жир, который можно там в тренажёрном зале убрать, как многие
                                                       #   думают. Поэтому мы сделаем сегодня абдоминопластику, ушьём диастаз, пупочную грыжу, натянем
                                                       #   лоскут и сделаем девушке плоский живот.»
T["or"] = e + 0.35                                     # the operating room: no voice, the three procedures as text
T["after"] = T["or"] + 3.8
e = piece(F83, 53.04, 58.48, T["after"] + 0.5)         # «И сейчас, наконец-то, рада своему отражению. В зеркале появилась уверенность в себе, лёгкость.»
T["col1"] = e + 0.35
e = piece(F83, 92.54, 102.42, T["col1"] + 0.3)         # «А вы помните ту версию себя ещё до операции?» — «Да, ту версию себя помню, но хорошо, что она
                                                       #   осталась в прошлом. Сейчас у меня красивая, новая, уверенная версия себя.»
T["col2"] = T["col1"] + 3.5; T["col3"] = T["col2"] + 3.5
T["fin"] = e + 0.35
DUR = round(T["fin"] + 3.6, 2)                          # the closing question, read in silence

def at(f, s):
    for f_, a, b, t in PIECES:
        if f_ == f and a - 0.01 <= s <= b + 0.01: return round(t + s - a, 3)
    raise ValueError((f, s))
T["notfat"] = at(F91, 5.08); T["plan"] = at(F91, 11.94)   # the picture changes with the surgeon's sentences

LINES = [
    (F91, 0.12, 1.94, "хирург", "Какой ярко выраженный диастаз,"), (F91, 1.94, 3.92, "", "его даже видно визуально,"),
    (F91, 3.92, 5.08, "", "и пупочная грыжа."), (F91, 5.08, 7.12, "", "Хотя здесь особо жировых отложений нет,"),
    (F91, 7.12, 9.16, "", "и это не жир, который можно"), (F91, 9.16, 11.94, "", "в тренажёрном зале убрать, как многие думают."),
    (F91, 11.94, 15.66, "", "Поэтому мы сделаем сегодня абдоминопластику,"), (F91, 15.66, 17.54, "", "ушьём диастаз, пупочную грыжу,"),
    (F91, 17.54, 19.70, "", "натянем лоскут и сделаем девушке плоский живот."),
    (F83, 53.04, 55.76, "пациентка", "И сейчас, наконец-то, рада своему отражению."), (F83, 55.84, 58.48, "", "В зеркале появилась уверенность в себе, лёгкость."),
    (F83, 92.54, 96.36, "вопрос", "А вы помните ту версию себя ещё до операции?"),
    (F83, 96.44, 97.88, "пациентка", "Да, ту версию себя помню,"), (F83, 97.90, 99.52, "", "но хорошо, что она осталась в прошлом."),
    (F83, 99.52, 102.42, "", "Сейчас у меня красивая, новая, уверенная версия себя."),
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
VID = {"v0191.mp4": (F91, 0.0, 20.45), "v_or.mp4": (FOR, 0.0, 6.8)}
for o, (f, a, b) in VID.items(): seg(f, a, b, o)
# IMG_0191: the patient's chin (first seconds, top centre) and her lower face (from 14.8 s, top left) touch the top edge — blurred,
# soft-edged boxes in the 1080x1920 frame (the surgeon on the right is not blurred)
BLUR91 = [(0.0, 3.2, 300, 0, 460, 170), (14.8, 20.45, 0, 0, 470, 300)]   # (from, to, x, y, w, h)
o = os.path.join(PUB, "v0191b.mp4")
if not os.path.exists(o):
    cap = cv2.VideoCapture(os.path.join(PUB, "v0191.mp4"))
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "1080x1920", "-r", "30", "-i", "-",
                            "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p", o], stdin=subprocess.PIPE)
    masks = []
    for t0, t1, x, y, w, h in BLUR91:                      # soft edges, open to the frame's edge
        m = np.zeros((1920, 1080), np.float32); m[y:y + h, x:x + w] = 1
        masks.append(cv2.GaussianBlur(m, (0, 0), 14)[..., None] if x else cv2.GaussianBlur(np.pad(m, ((0, 0), (60, 0)), mode="edge"), (0, 0), 14)[:, 60:, None])
    n_ = 0
    while True:
        ok, fr = cap.read()
        if not ok: break
        t = n_ / 30; n_ += 1
        for (t0, t1, *_), m in zip(BLUR91, masks):
            if t0 <= t <= t1:
                bl = cv2.GaussianBlur(cv2.resize(cv2.resize(fr, (54, 96), interpolation=cv2.INTER_AREA), (1080, 1920)), (0, 0), 6)
                fr = (fr * (1 - m) + bl * m).astype(np.uint8)
        enc.stdin.write(fr.tobytes())
    enc.stdin.close(); enc.wait()
VID["v0191b.mp4"] = VID.pop("v0191.mp4")
for o, f, b, head in (("v_before.mp4", F82, 30.3, "0.075"), ("v_after.mp4", F75, 29.3, "0.045")):
    if not os.path.exists(os.path.join(PUB, o)):
        run("python3", os.path.join(HERE, "body_clip.py"), os.path.join(SRC, f), os.path.join(PUB, o), "0", str(b), head)
    VID[o] = (f, 0.0, b)
def photo(src, out, x0=None):
    o = os.path.join(PUB, out)
    if os.path.exists(o): return
    a = cv2.imread(os.path.join(SRC, src)); h, w = a.shape[:2]; s = max(1920 / h, 1080 / w)
    a = cv2.resize(a, (round(w * s), round(h * s)), interpolation=cv2.INTER_AREA)
    x = (a.shape[1] - 1080) // 2 if x0 is None else x0; y = (a.shape[0] - 1920) // 2
    cv2.imwrite(o, a[y:y + 1920, x:x + 1080], [cv2.IMWRITE_JPEG_QUALITY, 93])
photo("IMG_9779.JPG", "ph_surgeon.jpg", x0=110)
PH = {"front_before": "IMG_3082.JPG", "q_before": "IMG_3083.JPG", "side_before": "IMG_3084.JPG",
      "front_after": "IMG_4362.JPG", "q_after": "IMG_4365.JPG", "side_after": "IMG_4368.JPG"}
for k, fn in PH.items(): photo(fn, f"ph_{k}.jpg")       # the halves start at the neck: her face is not in them
if not all(os.path.exists(os.path.join(PUB, f"hb_{v}_{k}.jpg")) for v in ("front", "q", "side") for k in ("before", "after")):
    if os.environ.get("HALVES_LM") is None and os.path.exists(os.path.join(HERE, "halves_lm_diastasis.json")):
        os.environ["HALVES_LM"] = open(os.path.join(HERE, "halves_lm_diastasis.json")).read()
    os.environ["HALVES_BLACK"] = "front_before,q_before,side_before"   # the before photos come already cut out on black
    run("python3", os.path.join(HERE, "collage_halves.py"), os.path.join(MODELS, "pose.task"), os.path.join(MODELS, "seg.tflite"), PUB, "front", "q", "side")

# ---------------------------------------------------------------- audio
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
S_("title_hit", 0.3, 0.26)
S_("click", T["notfat"], 0.22); S_("click", T["plan"], 0.22)
S_("bloom", T["or"], 0.3)
for j in range(3): S_("click", T["or"] + 0.35 + j * 1.0, 0.35)          # the three procedures tick in
S_("card", T["after"], 0.35)
for k in ("col1", "col2", "col3"): S_("snap", T[k] + 0.3, 0.28)
S_("card", T["fin"], 0.35); typing(T["fin"] + 0.2, T["fin"] + 1.0)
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
