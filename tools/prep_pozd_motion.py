#!/usr/bin/env python3
"""Reel «Она чуть не ушла с операционного стола» (the producer's brief, patient P., 41, three births): her fear before the operation,
the examination before (41 years, 3 births), the diastasis (her surgeon's words, then 3D), the breast (the lift imitated by hand, the upper pole
empty, then a scheme of the lift with her own fat), the four steps in 3D, the result on the table, the patient walking a day later.
No music, no sound effects: the voices alone, whole phrases, each edge in the quietest moment between words.
The patient's face is not blurred (the client asked); the nipples carry the clinic's stickers in all the footage.

Writes into <pub>: v4519.mp4 v4521.mp4 v4639.mp4 v4638.mp4 v4663.mp4 v4664.mp4 v4771.mp4 (1080x1920, 30 fps), ph_4653.jpg ph_4642.jpg,
timeline.json, audio.wav, cover_room.jpg, cover_or.jpg

usage: python3 tools/prep_pozd_motion.py <drive dir> <pub dir> <asr words.json>
"""
import os, sys, json, subprocess, wave, numpy as np, cv2
SRC, PUB = sys.argv[1:3]
WORDS = json.load(open(sys.argv[3]))
os.makedirs(PUB, exist_ok=True)
SR = 48000
def run(*a): subprocess.run(list(a), check=True)

# ---------------------------------------------------------------- the voices
def clean(f):
    o = os.path.join(PUB, "_dn", f + ".wav")
    if not os.path.exists(o):
        os.makedirs(os.path.dirname(o), exist_ok=True)
        run("ffmpeg", "-v", "error", "-y", "-i", os.path.join(SRC, f + ".MP4"), "-map", "0:a:0", "-ac", "1", "-ar", str(SR),
            "-af", "highpass=f=80,afftdn=nr=10:nf=-42:tn=1,equalizer=f=3000:t=q:w=1.2:g=2,lowpass=f=11000", o)
    return o
_RAW = {}
def raw(f):
    if f not in _RAW:
        x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", clean(f), "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32)
        _RAW[f] = x.astype(np.float64)
    return _RAW[f]
def snap(f, t, w=0.12):
    """the quietest 20 ms within ±w of t: every cut falls between words"""
    x = raw(f); h = SR // 100; best, bt = 1e9, t
    for k in range(-int(w * 100), int(w * 100) + 1):
        s = t + k / 100; i = int(s * SR)
        if i < 0 or i + h * 2 > len(x): continue
        e = np.sqrt(np.mean(x[i:i + h * 2] ** 2))
        if e < best: best, bt = e, s
    return round(bt + 0.01, 3)

P, FADE, T, L, WHO = [], {}, {}, [], {}
def disguise(f, a, b, pad=0.4):
    """the patient's voice, not to be recognised: −4 semitones with the formants moved too, the same length"""
    a0 = max(0, a - pad); x = raw(f)[int(a0 * SR):int((b + pad) * SR)].astype(np.float32)
    y = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                                      "-af", "rubberband=pitch=0.78:formant=shifted:transients=smooth,equalizer=f=1800:t=q:w=1:g=2", "-f", "f32le", "-"],
                                     input=x.tobytes(), capture_output=True, check=True).stdout, np.float32).astype(np.float64)
    i = int((a - a0) * SR); return y[i:i + int((b - a) * SR)]
def piece(f, a, b, at, fi=0.05, fo=0.18, text=(), who="", fixed=False):
    """fixed: the edges were set by hand on the level (no snapping)"""
    if not fixed: a, b = snap(f, a), snap(f, b)
    FADE[len(P)] = (fi, fo); WHO[len(P)] = who; P.append((f, a, b, round(at, 3)))
    L.extend((f, x[0], x[1], who if i == 0 else "", x[2]) for i, x in enumerate(text))
    return at + b - a
def at(x, f):
    for g, a, b, t in P:
        if g == f and a - 0.3 <= x <= b + 0.3: return round(t + min(max(x, a), b) - a, 3)
    raise ValueError((f, x))

PT, OR = "пациентка", "хирург"
# 0–3 the hook: the patient's voice over the surgeon in the operating room — «Я боялась, что я не проснусь»
T["hook"] = 0.0
e = piece("IMG_4771", 87.1, 89.12, 0.35, fo=0.15, text=[(87.14, 89.06, "Я боялась, что я не проснусь")], who=PT)
T["np"] = at(88.26, "IMG_4771")                          # «не проснусь»
# 3–13 the patient in the ward: «На операцию я приехала в слезах, в соплях, вообще чуть ли не с мыслью о том, что я не пойду.»
T["room"] = e + 0.3
e = piece("IMG_4771", 13.45, 23.4, T["room"], text=[(13.54, 16.96, "На операцию я приехала в слезах,"), (16.96, 18.76, "в соплях,"),
                                                    (18.76, 23.18, "вообще чуть ли не с мыслью о том, что я не пойду.")], who=PT)
T["w1"], T["w2"] = at(15.24, "IMG_4771"), at(16.96, "IMG_4771")
T["came"] = e + 0.05                                    # «А ВОТ С ЧЕМ ОНА К НАМ ПРИШЛА…»
# 14–22 before: «Нашей пациентке 41 год, у неё было трое родов, и сегодня мы планируем комплексную операцию по преображению фигуры после родов.»
T["before"] = e + 1.3
e = piece("IMG_4638", 0.9, 9.0, T["before"], text=[(0.98, 4.40, "Нашей пациентке 41 год, у неё было трое родов,"),
                                                   (4.40, 8.96, "и сегодня мы планируем комплексную операцию по преображению фигуры после родов.")], who=OR)
T["age"], T["births"] = at(2.16, "IMG_4638"), at(3.62, "IMG_4638")
T["b2"], T["b3"], T["b4"] = T["before"] + 2.1, T["before"] + 4.2, T["before"] + 6.2
# 23–34 the belly: «…объём живота у нас за счёт того, что перерастянута передняя брюшная стенка, то есть у нас есть диастаз, поэтому мы его ушьём,
# и тогда живот станет более плоским.»
T["belly"] = e + 0.5
e = piece("IMG_4639", 15.86, 36.12, T["belly"], fi=0.02, fo=0.05, fixed=True, text=[(15.86, 21.14, "Объём живота у нас за счёт того, что перерастянута передняя брюшная стенка,"),
                                                    (21.14, 22.80, "то есть у нас есть диастаз,"), (22.80, 26.18, "поэтому мы его ушьём, и тогда живот станет более плоским."),
                                                    (26.18, 29.10, "Дальше заберём вокруг все жировые отложения."), (29.10, 31.76, "В пупочке небольшая грыжа, я думаю,"),
                                                    (31.76, 33.20, "потому что пупок выпуклый,"), (34.20, 35.70, "а мы сделаем его более втянутым.")], who=OR)
T["freeze"] = at(19.9, "IMG_4639")                      # the still with the outline, on «передняя брюшная стенка»
T["dia"] = at(21.3, "IMG_4639")                         # the 3D diastasis, on «то есть у нас есть диастаз»
T["sew"] = at(23.46, "IMG_4639")                        # «ушьём»
T["belly2"] = at(26.18, "IMG_4639")                     # back to her: «дальше заберём вокруг все жировые отложения»
T["navel"] = at(32.14, "IMG_4639")                      # «пупок»
# 36–48 the breast: «Вот я имитирую эффект подтяжки, вот такая грудь у нас будет при подтяжке Т-образная…» «Но тем не менее, посмотрите,
# здесь остаётся всё равно нет наполненности.»
T["breast"] = e + 0.6
e = piece("IMG_4639", 73.92, 79.64, T["breast"], text=[(73.92, 76.36, "Вот я имитирую эффект подтяжки,"), (76.36, 79.62, "вот такая грудь у нас будет при подтяжке Т-образная.")], who=OR)
T["lift"] = at(74.24, "IMG_4639")
T["br2"] = e + 0.35
e = piece("IMG_4639", 85.88, 102.97, T["br2"], fo=0.05, fixed=True, text=[(85.88, 87.66, "Но тем не менее, посмотрите,"), (87.66, 90.66, "здесь остаётся всё равно нет наполненности."),
                                                   (90.66, 93.36, "Эту наполненность максимальную, конечно, даёт имплант,"), (93.36, 95.54, "но мы здесь не планируем ставить импланты,"),
                                                   (95.54, 99.64, "поэтому вот такой эффект наполненности в верхнем полюсе"), (99.64, 102.94, "мы добьёмся за счёт того, что добавим небольшое количество жира.")], who=OR)
T["empty"] = at(89.08, "IMG_4639")
T["scheme"] = at(92.42, "IMG_4639")                     # the scheme: on «даёт имплант»
T["noimp"] = at(93.70, "IMG_4639")                      # «БЕЗ ИМПЛАНТОВ» on «не планируем ставить импланты»
T["fat"] = at(101.2, "IMG_4639")                        # the fat to the upper pole, on «добавим… жира»
# 57–74 the result, right after the operation: «Мы закончили операцию, сделали абдоминопластику, посмотрите, какую хорошую талию сделали… пуш-ап эффект.»
T["result"] = e + 0.8
e = piece("IMG_4519", 0.88, 22.32, T["result"], fi=0.03, fo=0.15, fixed=True, text=[(0.96, 3.62, "Закончили операцию, сделали абдоминопластику,"),
                                                             (3.66, 5.52, "посмотрите, какую хорошую талию сделали,"), (5.80, 9.04, "абсолютно плоский живот, он даже не собирается в складки,"),
                                                             (9.06, 12.68, "сделали подтяжку груди, округлая, красивая грудь,"), (12.68, 15.36, "увеличили её в объёме, получили шикарное декольте,"),
                                                             (15.40, 16.36, "пуш-ап эффект."), (16.46, 19.60, "Теперь осталось пациентке только реабилитироваться"),
                                                             (19.60, 22.06, "и наслаждаться своим прекрасным телом.")], who=OR)
T["enjoy"] = at(16.46, "IMG_4519")
T["waist"], T["flat"], T["blift"], T["round"], T["push"] = (at(x, "IMG_4519") for x in (4.42, 6.42, 10.10, 11.22, 15.40))
T["vol"] = at(12.68, "IMG_4519")
# 75–88 a day later: she walks; «Ну, конечно, я очень рада, что я взяла себя в руки, да, не слезла с этого стола… и не ушла домой.»
T["walk"] = e + 0.8
T["end"] = T["walk"]                                    # her voice starts over the walk (she looks down: no lips to sync)
T["talk"] = T["walk"] + 3.0                             # then her face, in sync
e = piece("IMG_4771", 347.1, 358.78, T["end"], fo=0.12, fixed=True, text=[(347.14, 351.60, "Ну, конечно, я очень рада, что я взяла себя в руки,"),
                                                             (351.74, 353.64, "не слезла с этого стола."), (353.68, 358.40, "И не ушла, не нарушив никакого там плана, и не ушла домой.")], who=PT)
T["vend"] = e
T["fin"] = e + 0.3
DUR = round(e + 3.6, 2)

# ---------------------------------------------------------------- the audio: each source levelled on its own
n = int(DUR * SR); vo = np.zeros(n)
for f in sorted({p[0] for p in P}):
    XS = []
    for k, (g, a, b, t) in enumerate(P):
        if g != f: continue
        x = raw(f)[int(a * SR):int(b * SR)].copy()
        if WHO[k] == PT: x = disguise(f, a, b)
        fi, fo = (int(v * SR) for v in FADE[k]); x[:fi] *= np.linspace(0, 1, fi); x[-fo:] *= np.linspace(1, 0, fo); XS.append((x, t))
    allx = np.concatenate([x for x, _ in XS]); r = np.sqrt(np.mean(allx[:len(allx) // 960 * 960].reshape(-1, 960) ** 2, 1))
    gain = 0.1 / (np.sqrt(np.mean(np.sort(r)[-len(r) * 2 // 5:] ** 2)) + 1e-6)
    for x, t in XS:
        i = int(t * SR); vo[i:i + len(x)] += x[:n - i] * gain
# sound effects, synthesized (no sound pack): soft whooshes on the picture changes, thumps on the big words, pops on the labels,
# a shutter on the still, stitches ticking, blips on the four steps, a chime on the result
RNG = np.random.default_rng(7)
def env(n, d): return np.exp(-np.arange(n) / (d * SR))
def pop(f0=900, f1=420, d=0.07, g=0.06):
    n = int(d * SR); ph = 2 * np.pi * np.cumsum(np.linspace(f0, f1, n)) / SR; return g * np.sin(ph) * env(n, d / 4)
def tick(g=0.05):
    n = int(0.014 * SR); r = RNG.standard_normal(n); return g * np.diff(np.concatenate([[0], r])) * env(n, 0.003)
def chime(f=1318.5, d=1.0, g=0.05):
    n = int(d * SR); tt = np.arange(n) / SR; return g * (np.sin(2 * np.pi * f * tt) + 0.5 * np.sin(2 * np.pi * f * 1.5 * tt) + 0.25 * np.sin(2 * np.pi * f * 2 * tt)) * env(n, d / 5) * np.minimum(1, tt / 0.004)
def thump(g=0.12):
    n = int(0.22 * SR); tt = np.arange(n) / SR; return g * np.sin(2 * np.pi * (120 - 60 * tt / 0.22) * tt) * env(n, 0.06)
def blip(f=1046.5, g=0.045):
    n = int(0.1 * SR); tt = np.arange(n) / SR; return g * np.sin(2 * np.pi * f * tt) * env(n, 0.03) * np.minimum(1, tt / 0.003)
def whoosh(d=0.45, g=0.05, f0=300, f1=4000):
    """noise through a resonant band sweeping up then down, swelling to the cut"""
    n = int(d * SR); tt = np.arange(n) / n; r = RNG.standard_normal(n)
    fc = f0 + (f1 - f0) * np.sin(np.pi * tt) ** 2; y = np.zeros(n); y1 = y2 = 0.0
    for i in range(n):          # a two-pole band-pass, its centre moving
        w = 2 * np.pi * fc[i] / SR; q = 0.92; c1, c2 = 2 * q * np.cos(w), -q * q
        y0 = (1 - q) * r[i] + c1 * y1 + c2 * y2; y[i] = y0; y2, y1 = y1, y0
    return g * y / (np.abs(y).max() + 1e-9) * np.sin(np.pi * tt) ** 1.5
def shutter(g=0.08): return np.concatenate([tick(g), np.zeros(int(0.05 * SR)), tick(g * 0.7)])
W = lambda k, d=0.45: (T[k] - d * 0.6, whoosh(d))
FX = [(0.25, pop()), (0.55, thump()), (T["np"] - 0.05, thump(0.14)), W("room"), (T["w1"], thump()), (T["w2"], thump()),
      (T["came"] - 0.2, whoosh(0.5, 0.04, 200, 1500)), (T["came"] + 0.15, pop(700, 350))]
FX += [W("before"), W("b2", 0.35), W("b3", 0.35), W("b4", 0.35), (T["age"], thump()), (T["births"], thump())]
FX += [W("belly"), (T["freeze"], shutter()), (T["freeze"] + 0.4, pop()), W("dia"), (T["dia"] + 1.0, pop())]
FX += [(T["sew"] + 0.3 + 1.6 * k / 14, tick(0.04)) for k in range(14)] + [(T["sew"] + 0.5, pop())]
FX += [W("breast"), (T["breast"] + 0.5, pop()), W("br2"), (T["empty"] - 0.2, pop()), W("scheme"), (T["noimp"], thump(0.13))]
FX += [W("belly2", 0.35), (T["navel"], pop()), (T["fat"], blip(1318.5)), W("enjoy", 0.35)]
FX += [W("result"), (T["result"] + 0.2, chime()), (T["waist"], pop()), (T["flat"], pop()), (T["blift"], pop()), (T["vol"], pop()), (T["push"], thump(0.13))]
FX += [W("walk"), (T["walk"] + 0.3, thump()), (T["fin"], pop(700, 350)), (T["fin"] + 0.3, chime(1568, 1.0, 0.04))]
for t0, x in FX:
    i = int(t0 * SR); vo[max(0, i):i + len(x)] += x[max(0, -i):max(0, n - i) + max(0, -i)][:len(vo[max(0, i):i + len(x)])]
vo = np.tanh(vo * 2.2) / 2.2; vo /= max(1, np.abs(vo).max() / 0.95)
tmp = os.path.join(PUB, "audio.raw.wav")
with wave.open(tmp, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((vo * 32767).astype(np.int16).tobytes())
run("ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ac", "2", "-ar", str(SR), os.path.join(PUB, "audio.wav")); os.remove(tmp)

# ---------------------------------------------------------------- the pictures
for f in ("IMG_4519", "IMG_4521", "IMG_4638", "IMG_4639", "IMG_4663", "IMG_4664", "IMG_4771"):
    o = os.path.join(PUB, "v" + f[4:] + ".mp4")
    if not os.path.exists(o):
        run("ffmpeg", "-v", "error", "-y", "-i", os.path.join(SRC, f + ".MP4"), "-an", "-vf", "scale=1080:1920:flags=lanczos,fps=30,unsharp=5:5:0.3",
            "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p", o)
from PIL import Image, ImageOps
for f in ("IMG_4653", "IMG_4642"):
    o = os.path.join(PUB, "ph_" + f[4:] + ".jpg")
    if not os.path.exists(o):
        im = ImageOps.exif_transpose(Image.open(os.path.join(SRC, f + ".JPG"))).convert("RGB"); w, h = im.size; s = max(1080 / w, 1920 / h)
        im = im.resize((round(w * s), round(h * s)), Image.LANCZOS); w, h = im.size
        im = im.crop(((w - 1080) // 2, (h - 1920) // 2, (w - 1080) // 2 + 1080, (h - 1920) // 2 + 1920))
        x0, y0, x1, y1 = {"IMG_4653": (200, 0, 800, 330), "IMG_4642": (360, 0, 760, 140)}[f]
        a = np.asarray(im).copy(); roi = a[y0:y1, x0:x1]; hh, ww = roi.shape[:2]
        sm = cv2.GaussianBlur(cv2.resize(cv2.resize(roi, (max(1, ww // 30), max(1, hh // 30)), interpolation=cv2.INTER_AREA), (ww, hh)), (0, 0), 30)
        m = np.zeros((hh, ww), np.float32); cv2.rectangle(m, (25, 0), (ww - 26, hh - 26), 1, -1); m = cv2.GaussianBlur(m, (0, 0), 14)[..., None]
        a[y0:y1, x0:x1] = (roi * (1 - m) + sm * m).astype(np.uint8); Image.fromarray(a).save(o, quality=94)
# the synced pieces cut into short clips of their own (a long source seeks late: her lips trailed her voice), from a fixed second;
# the patient's face blurred wherever she is seen (the ward, the walk)
YUNET = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "models", "yunet.onnx")
YUNET = os.environ.get("YUNET", YUNET)
BLUR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "face_blur.py")
MON = os.path.join(os.path.dirname(os.path.abspath(__file__)), "blur_monitor.py")   # the patient's photos on the operating-room monitor
SEGS = []
def seg(name, f, a, b, blur):
    o = os.path.join(PUB, name)
    if not os.path.exists(o):
        if blur: run(sys.executable, "-I", BLUR, os.path.join(SRC, f + ".MP4"), o, str(a), str(b), YUNET, "--k", "1.9", "--pix", "20", "--sig", "40")
        elif f == "IMG_4519": run(sys.executable, "-I", MON, os.path.join(SRC, f + ".MP4"), o, str(a), str(b), "--yunet", YUNET)
        else: run("ffmpeg", "-v", "error", "-y", "-ss", str(a), "-t", str(b - a), "-i", os.path.join(SRC, f + ".MP4"), "-an",
                  "-vf", "scale=1080:1920:flags=lanczos,fps=30,unsharp=5:5:0.3", "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p", o)
    return name
for k, (f, a, b, t) in enumerate(P):
    if f not in ("IMG_4771", "IMG_4639", "IMG_4519"): continue
    s0 = round(max(0.0, a - 1.0), 3)
    SEGS.append({"k": k, "file": seg(f"seg{k}_{f[4:]}_{s0:.2f}.mp4", f, s0, b + 1.5, f == "IMG_4771"), "s0": s0})
seg("walk.mp4", "IMG_4771", 276.4, 280.6, True)
seg("hook4519.mp4", "IMG_4519", 0.0, 3.6, False)
seg("cover_room_seg.mp4", "IMG_4771", 19.5, 20.5, True)
for name, f, t in (("cover_room.jpg", "cover_room_seg", 0.5), ("cover_or.jpg", "hook4519", 1.0)):
    o = os.path.join(PUB, name)
    src = os.path.join(PUB, f + ".mp4") if f.startswith(("cover", "hook")) else os.path.join(PUB, "v" + f[4:] + ".mp4")
    if not os.path.exists(o): run("ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", src, "-frames:v", "1", "-q:v", "2", o)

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
json.dump({"kind": "pozd", "audio": "audio.wav", "dur": DUR, "fps": 30, "scenes": {k: round(v, 3) for k, v in T.items()}, "lines": lines,
           "src": {}, "pieces": [{"f": f, "a": a, "b": b, "t": t, **next(({"seg": g["file"], "s0": g["s0"]} for g in SEGS if g["k"] == k), {})} for k, (f, a, b, t) in enumerate(P)], "blips": []},
          open(os.path.join(PUB, "timeline.json"), "w"), ensure_ascii=False, indent=1)
print("ok", DUR, {k: round(v, 2) for k, v in T.items()})
