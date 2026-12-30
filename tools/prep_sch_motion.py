#!/usr/bin/env python3
"""Reel «Грудь после кормления» (the producer's brief: patient Shch., two children, a breast lift with round implants 325, the result after 4 months):
the patient's story in her own words, the surgeon's comment at the examination, three before/after pairs, the honest moment about the scars,
the patient's verdict, a call to book. Edited in the house style (.claude/skills/reel-montage-style): a headline from the first frame,
words and badges springing in on the very word, white flashes between blocks, synthesized sound accents under the voices; no music.
Whole sentences only, each edge in the quietest moment between words; the patient's face comes blurred in the footage itself.

Writes into <pub>: seg*.mp4 (the synced pieces), v4617.mp4, v4737.mp4 (1080x1920, 30 fps), ph_*.jpg (the photos, 1080x1920),
timeline.json, audio.wav

usage: python3 tools/prep_sch_motion.py <drive dir> <pub dir> <asr words.json>
"""
import os, sys, json, subprocess, wave, numpy as np
SRC, PUB = sys.argv[1:3]
WORDS = {k: [(w["s"], w["e"], w["w"]) for w in v] for k, v in json.load(open(sys.argv[3])).items()}
os.makedirs(PUB, exist_ok=True)
SR = 48000
def run(*a): subprocess.run(list(a), check=True)
def src(f): return next(os.path.join(SRC, f + e) for e in (".MOV", ".MP4", ".mov", ".mp4") if os.path.exists(os.path.join(SRC, f + e)))

# ---------------------------------------------------------------- the voices
def clean(f):
    o = os.path.join(PUB, "_dn", f + ".wav")
    if not os.path.exists(o):
        os.makedirs(os.path.dirname(o), exist_ok=True)
        run("ffmpeg", "-v", "error", "-y", "-i", src(f), "-map", "0:a:0", "-ac", "1", "-ar", str(SR),
            "-af", "highpass=f=80,afftdn=nr=10:nf=-42:tn=1,equalizer=f=3000:t=q:w=1.2:g=2,lowpass=f=11000", o)
    return o
_RAW = {}
def raw(f):
    if f not in _RAW:
        _RAW[f] = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", clean(f), "-f", "f32le", "-"], capture_output=True, check=True).stdout,
                                np.float32).astype(np.float64)
    return _RAW[f]

P, FADE, T, L = [], {}, {}, []
def piece(f, a, b, at, fi=0.05, fo=0.12, text=(), who=""):
    """edges set by hand on the level: each in the quiet between two sentences"""
    FADE[len(P)] = (fi, fo); P.append((f, a, b, round(at, 3)))
    L.extend((f, x[0], x[1], who if i == 0 else "", x[2]) for i, x in enumerate(text))
    return at + b - a
def at(x, f):
    """the reel time at which source second x of file f is heard"""
    for g, a, b, t in P:
        if g == f and a - 0.3 <= x <= b + 0.3: return round(t + min(max(x, a), b) - a, 3)
    raise ValueError((f, x))

PT, OR = "пациентка", "хирург"
# 1  the surgeon first, at the examination, to the end of her thought (she talks on without a pause until 15.25):
#    «Мы делали подтяжку груди с имплантами круглыми, 325. Посмотрите, какой мы получили естественный результат. Многие пациенты спрашивают,
#    анатомический имплант. Посмотрите, имплант выглядит как анатомический, несмотря на то, что мы ставили круглый.»
T["surg"] = 0.0
e = piece("IMG_4737", 0.04, 15.25, 0.3, fo=0.08, who=OR, text=[(0.1, 4.95, "Мы делали подтяжку груди с имплантами круглыми, 325."),
                                                             (5.3, 8.48, "Посмотрите, какой мы получили естественный результат."),
                                                             (8.54, 10.9, "Многие пациенты спрашивают, анатомический имплант."),
                                                             (10.94, 15.2, "Посмотрите, имплант выглядит как анатомический, несмотря на то, что мы ставили круглый.")])
T["lift"] = at(0.62, "IMG_4737"); T["impl"] = at(1.86, "IMG_4737"); T["n325"] = at(3.3, "IMG_4737")
T["reveal"] = at(5.25, "IMG_4737")                      # the before/after slider, full screen
T["r2"], T["r3"] = T["reveal"] + 1.1, T["reveal"] + 2.2
T["ask"] = at(8.54, "IMG_4737")                         # «Многие пациенты спрашивают…»: a comment card
T["looks"] = at(11.26, "IMG_4737")                      # «имплант выглядит как анатомический»: the two shapes drawn
T["round"] = at(14.68, "IMG_4737")                      # «…ставили круглый»
# 2  a hard cut to her story: «У меня двое детей, и после того, как я откормила второго ребенка, грудь ушла вместе с моим молоком, как говорится.
#    И я очень хотела себе красивую грудь, которая была до родов.»
T["hook"] = e + 0.3
e = piece("IMG_4729", 15.82, 30.22, T["hook"], who=PT, text=[(15.94, 21.08, "У меня двое детей, и после того, как я откормила второго ребёнка,"),
                                                     (21.12, 25.25, "грудь ушла вместе с моим молоком, как говорится."),
                                                     (25.38, 30.2, "И я очень хотела себе красивую грудь, которая была до родов.")])
T["kids"] = at(16.96, "IMG_4729")                       # «двое детей»
T["gone"] = at(21.12, "IMG_4729")                       # «грудь ушла»: the before photo
T["want"] = at(25.38, "IMG_4729")                       # «И я очень хотела…»: the before video, turning
T["prenatal"] = at(28.5, "IMG_4729")                    # «которая была до родов»: the three-quarter photo
# 3  her decision: «Придя на консультацию, [увидя её вживую, поговорив с ней,] я поняла, что я нашла своего врача.» — the cut covered
T["consult"] = e + 0.4
e = piece("IMG_4729", 44.25, 46.0, T["consult"], who=PT, text=[(44.25, 46.0, "Придя на консультацию,")])
T["cut"] = e + 0.12
# starts in the 10 ms dip after «…поговорив с ней» (49.74 still held «ней»)
e = piece("IMG_4729", 49.92, 53.2, T["cut"], fi=0.02, fo=0.1, text=[(49.92, 53.2, "я поняла, что я нашла своего врача.")])
T["mydoc"] = at(51.5, "IMG_4729")                       # «нашла своего врача»
# 4  the honest moment, to the end of her thought (to «…то, что пациентка и хотела.», its last word drawn out to 29.8; 29.92 the first silence)
T["scars"] = e + 0.45
e = piece("IMG_4737", 15.3, 29.92, T["scars"], fo=0.08, who=OR, text=[(15.46, 19.86, "Ещё, конечно, у нас рубцы не совсем побелели, но в этом направлении мы работаем."),
                                                             (19.94, 24.9, "Пациентка мажет кремом и делает определённый массаж, который мы сегодня ей сказали делать."),
                                                             (25.0, 25.9, "Я довольна результатом."),
                                                             (25.99, 29.75, "Получилась очень естественная грудь, то, что пациентка и хотела.")])
T["scar_w"] = at(16.5, "IMG_4737"); T["work"] = at(18.76, "IMG_4737"); T["cream"] = at(20.76, "IMG_4737"); T["massage"] = at(22.32, "IMG_4737")
T["happy"] = at(25.0, "IMG_4737"); T["natural"] = at(26.88, "IMG_4737")
# 5  her verdict: «Грудь мягкая, податливая, ничего не болит, никакого дискомфорта я не испытываю. Результат превзошёл мои ожидания.»
T["final"] = e + 0.5
e = piece("IMG_4729", 1.9, 13.2, T["final"], fo=0.12, who=PT, text=[(2.08, 4.7, "Грудь мягкая, податливая,"), (5.14, 9.3, "ничего не болит, никакого дискомфорта я не испытываю."),
                                                                   (9.89, 13.1, "Результат превзошёл мои ожидания.")])
T["soft"] = at(2.94, "IMG_4729"); T["pliant"] = at(4.06, "IMG_4729"); T["nopain"] = at(5.14, "IMG_4729"); T["nodisc"] = at(6.74, "IMG_4729")
T["verdict"] = at(9.7, "IMG_4729"); T["exceed"] = at(10.32, "IMG_4729")
T["vend"] = e
T["cta"] = e + 0.35
DUR = round(T["cta"] + 4.2, 2)

# ---------------------------------------------------------------- the audio: each source levelled on its own
n = int(DUR * SR); vo = np.zeros(n)
for f in sorted({p[0] for p in P}):
    XS = []
    for k, (g, a, b, t) in enumerate(P):
        if g != f: continue
        x = raw(f)[int(a * SR):int(b * SR)].copy()
        fi, fo = (int(v * SR) for v in FADE[k]); x[:fi] *= np.linspace(0, 1, fi); x[-fo:] *= np.linspace(1, 0, fo); XS.append((x, t))
    allx = np.concatenate([x for x, _ in XS]); r = np.sqrt(np.mean(allx[:len(allx) // 960 * 960].reshape(-1, 960) ** 2, 1))
    gain = 0.1 / (np.sqrt(np.mean(np.sort(r)[-len(r) * 2 // 5:] ** 2)) + 1e-6)
    for x, t in XS:
        i = int(t * SR); vo[i:i + len(x)] += x[:n - i] * gain
# sound accents, synthesized, quiet under the voices (the house style): a soft hit on the headline, pops on the badges and pills,
# whooshes on the flashes and picture changes, a shutter on the photos, a chime on the result, clicks on the words
RNG = np.random.default_rng(7)
def env(n, d): return np.exp(-np.arange(n) / (d * SR))
def pop(f0=900, f1=420, d=0.07, g=0.06):
    n = int(d * SR); ph = 2 * np.pi * np.cumsum(np.linspace(f0, f1, n)) / SR; return g * np.sin(ph) * env(n, d / 4)
def tick(g=0.05):
    n = int(0.014 * SR); r = RNG.standard_normal(n); return g * np.diff(np.concatenate([[0], r])) * env(n, 0.003)
def chime(f=1318.5, d=1.0, g=0.05):
    n = int(d * SR); tt = np.arange(n) / SR
    return g * (np.sin(2 * np.pi * f * tt) + 0.5 * np.sin(2 * np.pi * f * 1.5 * tt) + 0.25 * np.sin(2 * np.pi * f * 2 * tt)) * env(n, d / 5) * np.minimum(1, tt / 0.004)
def thump(g=0.12):
    n = int(0.22 * SR); tt = np.arange(n) / SR; return g * np.sin(2 * np.pi * (120 - 60 * tt / 0.22) * tt) * env(n, 0.06)
def whoosh(d=0.45, g=0.05, f0=300, f1=4000):
    n = int(d * SR); tt = np.arange(n) / n; r = RNG.standard_normal(n)
    fc = f0 + (f1 - f0) * np.sin(np.pi * tt) ** 2; y = np.zeros(n); y1 = y2 = 0.0
    for i in range(n):
        w = 2 * np.pi * fc[i] / SR; q = 0.92; c1, c2 = 2 * q * np.cos(w), -q * q
        y0 = (1 - q) * r[i] + c1 * y1 + c2 * y2; y[i] = y0; y2, y1 = y1, y0
    return g * y / (np.abs(y).max() + 1e-9) * np.sin(np.pi * tt) ** 1.5
def blip(f=1046.5, g=0.045):
    n = int(0.1 * SR); tt = np.arange(n) / SR; return g * np.sin(2 * np.pi * f * tt) * env(n, 0.03) * np.minimum(1, tt / 0.003)
def shutter(g=0.07): return np.concatenate([tick(g), np.zeros(int(0.05 * SR)), tick(g * 0.7)])
W = lambda t, d=0.45: (t - d * 0.6, whoosh(d))
FX = [(0.2, thump()), W(T["lift"], 0.3), (T["lift"], pop()), (T["impl"], pop(1100, 520)), (T["n325"], pop(1300, 600))]
FX += [W(T["reveal"]), (T["reveal"] + 0.1, chime()), W(T["r2"], 0.35), W(T["r3"], 0.35), W(T["ask"]), (T["ask"] + 0.1, blip()), (T["looks"], tick()), (T["round"], pop(1100, 520))]
FX += [W(T["hook"], 0.5), (T["hook"], thump(0.13)), (T["kids"], pop(1100, 520)), W(T["gone"]), (T["gone"] + 0.05, shutter()), W(T["want"], 0.35),
       W(T["prenatal"], 0.35), (T["prenatal"] + 0.05, shutter(0.05))]
FX += [W(T["consult"]), W(T["cut"] - 0.35, 0.3), W(T["cut"] + 0.75, 0.3), (T["mydoc"], thump())]
FX += [W(T["scars"]), (T["scar_w"], pop()), (T["work"], pop()), (T["cream"], pop()), (T["massage"], pop(1100, 520)), (T["happy"], whoosh(0.3, 0.04)), (T["natural"], thump(0.1))]
FX += [W(T["final"]), (T["soft"], tick()), (T["pliant"], tick()), (T["nopain"], pop()), (T["nodisc"], pop(1100, 520)), W(T["verdict"], 0.35), (T["exceed"], thump())]
FX += [W(T["cta"]), (T["cta"] + 0.3, thump(0.1)), (T["cta"] + 1.3, pop(700, 350)), (T["cta"] + 1.6, chime(1568, 1.0, 0.04))]
for t0, x in FX:
    i = int(t0 * SR); vo[max(0, i):i + len(x)] += x[max(0, -i):max(0, n - i) + max(0, -i)][:len(vo[max(0, i):i + len(x)])]
vo = np.tanh(vo * 2.2) / 2.2; vo /= max(1, np.abs(vo).max() / 0.95)
tmp = os.path.join(PUB, "audio.raw.wav")
with wave.open(tmp, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((vo * 32767).astype(np.int16).tobytes())
run("ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ac", "2", "-ar", str(SR), os.path.join(PUB, "audio.wav")); os.remove(tmp)

# ---------------------------------------------------------------- the pictures
def video(name, f, a=None, b=None):
    o = os.path.join(PUB, name)
    if not os.path.exists(o):
        cut = ["-ss", str(a), "-t", str(b - a)] if a is not None else []
        run("ffmpeg", "-v", "error", "-y", *cut, "-i", src(f), "-an", "-vf", "scale=1080:1920:flags=lanczos,fps=30,unsharp=5:5:0.3",
            "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p", o)
    return name
video("v4617.mp4", "IMG_4617"); video("v4737.mp4", "IMG_4737")
# the synced pieces cut into short clips of their own (a long source seeks late), from a fixed second
SEGS = []
for k, (f, a, b, t) in enumerate(P):
    s0 = round(max(0.0, a - 1.0), 3)
    tail = 6.0 if k == len(P) - 1 else 1.5
    SEGS.append({"k": k, "file": video(f"seg{k}_{f[4:]}_{s0:.2f}_{b + tail:.2f}.mp4", f, s0, b + tail), "s0": s0})
from PIL import Image, ImageOps
for f in ("IMG_3668", "IMG_3669", "IMG_3670", "IMG_3671", "IMG_3672", "IMG_3673"):
    o = os.path.join(PUB, "ph_" + f[4:] + ".jpg")
    if not os.path.exists(o):
        im = ImageOps.exif_transpose(Image.open(os.path.join(SRC, f + ".JPG"))).convert("RGB"); w, h = im.size; s = max(1080 / w, 1920 / h)
        im = im.resize((round(w * s), round(h * s)), Image.LANCZOS); w, h = im.size
        im.crop(((w - 1080) // 2, (h - 1920) // 2, (w - 1080) // 2 + 1080, (h - 1920) // 2 + 1920)).save(o, quality=94)

# ---------------------------------------------------------------- the captions: each word lit as it is said
def words_of(f, a, b, text):
    ws = [w for w in WORDS[f] if w[0] >= a - 0.15 and w[1] <= b + 0.25]; tok = text.split()
    if not ws: return None
    if len(ws) == len(tok): return [round(at(max(a, w[0]), f), 3) for w in ws]
    s0, s1 = at(max(a, ws[0][0]), f), at(min(b, ws[-1][1]), f)
    return [round(s0 + (s1 - s0) * k / len(tok), 3) for k in range(len(tok))]
lines = []
for f, a, b, w, x in L:
    ws = words_of(f, a, b, x)
    lines.append({"t": ws[0] if ws else at(a, f), "e": at(b, f), "who": w, "text": x, **({"w": ws} if ws else {})})
lines.sort(key=lambda l: l["t"])
json.dump({"kind": "sch", "audio": "audio.wav", "dur": DUR, "fps": 30, "scenes": {k: round(v, 3) for k, v in T.items()}, "lines": lines, "src": {},
           "pieces": [{"f": f, "a": a, "b": b, "t": t, "seg": SEGS[k]["file"], "s0": SEGS[k]["s0"]} for k, (f, a, b, t) in enumerate(P)]},
          open(os.path.join(PUB, "timeline.json"), "w"), ensure_ascii=False, indent=1)
print("ok", DUR, {k: round(v, 2) for k, v in T.items()})
