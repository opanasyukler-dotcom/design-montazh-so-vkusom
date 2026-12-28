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

P, FADE, T, L = [], {}, {}, []
def piece(f, a, b, at, fi=0.05, fo=0.18, text=(), who="", fixed=False):
    """fixed: the edges were set by hand on the level (no snapping)"""
    if not fixed: a, b = snap(f, a), snap(f, b)
    FADE[len(P)] = (fi, fo); P.append((f, a, b, round(at, 3)))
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
e = piece("IMG_4639", 15.86, snap("IMG_4639", 26.2), T["belly"], fi=0.02, fixed=True, text=[(15.86, 21.14, "Объём живота у нас за счёт того, что перерастянута передняя брюшная стенка,"),
                                                    (21.14, 22.80, "то есть у нас есть диастаз,"), (22.80, 26.18, "поэтому мы его ушьём, и тогда живот станет более плоским.")], who=OR)
T["freeze"] = at(19.9, "IMG_4639")                      # the still with the outline, on «передняя брюшная стенка»
T["dia"] = at(21.3, "IMG_4639")                         # the 3D diastasis, on «то есть у нас есть диастаз»
T["sew"] = at(23.46, "IMG_4639")                        # «ушьём»
# 36–48 the breast: «Вот я имитирую эффект подтяжки, вот такая грудь у нас будет при подтяжке Т-образная…» «Но тем не менее, посмотрите,
# здесь остаётся всё равно нет наполненности.»
T["breast"] = e + 0.6
e = piece("IMG_4639", 73.92, 79.64, T["breast"], text=[(73.92, 76.36, "Вот я имитирую эффект подтяжки,"), (76.36, 79.62, "вот такая грудь у нас будет при подтяжке Т-образная.")], who=OR)
T["lift"] = at(74.24, "IMG_4639")
T["br2"] = e + 0.35
e = piece("IMG_4639", 85.88, 90.68, T["br2"], text=[(85.88, 87.66, "Но тем не менее, посмотрите,"), (87.66, 90.66, "здесь остаётся всё равно нет наполненности.")], who=OR)
T["empty"] = at(89.08, "IMG_4639")
T["scheme"] = at(88.6, "IMG_4639")                      # the scheme of the lift with her own fat; «БЕЗ ИМПЛАНТОВ»
T["noimp"] = e + 0.5
# 50–55 the four steps: «…абдоминопластика с липосакцией, подтяжка груди с липофилингом.»
T["ops"] = e + 2.4
e = piece("IMG_4771", 5.73, 9.6, T["ops"], fixed=True, text=[(6.18, 7.40, "Абдоминопластика с липосакцией,"), (7.46, 9.40, "подтяжка груди с липофилингом.")], who=OR)
T["o1"], T["o2"], T["o3"], T["o4"] = at(6.18, "IMG_4771"), at(6.76, "IMG_4771"), at(7.46, "IMG_4771"), at(8.58, "IMG_4771")
# 57–74 the result, right after the operation: «Мы закончили операцию, сделали абдоминопластику, посмотрите, какую хорошую талию сделали… пуш-ап эффект.»
T["result"] = e + 1.2
e = piece("IMG_4519", 0.0, 16.45, T["result"], fi=0.03, text=[(0.0, 3.62, "Мы закончили операцию, сделали абдоминопластику,"),
                                                             (3.66, 5.52, "посмотрите, какую хорошую талию сделали,"), (5.80, 9.04, "абсолютно плоский живот, он даже не собирается в складки,"),
                                                             (9.06, 12.68, "сделали подтяжку груди, округлая, красивая грудь,"), (12.68, 15.36, "увеличили её в объёме, получили шикарное декольте,"),
                                                             (15.40, 16.36, "пуш-ап эффект.")], who=OR)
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
        fi, fo = (int(v * SR) for v in FADE[k]); x[:fi] *= np.linspace(0, 1, fi); x[-fo:] *= np.linspace(1, 0, fo); XS.append((x, t))
    allx = np.concatenate([x for x, _ in XS]); r = np.sqrt(np.mean(allx[:len(allx) // 960 * 960].reshape(-1, 960) ** 2, 1))
    gain = 0.1 / (np.sqrt(np.mean(np.sort(r)[-len(r) * 2 // 5:] ** 2)) + 1e-6)
    for x, t in XS:
        i = int(t * SR); vo[i:i + len(x)] += x[:n - i] * gain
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
        im.crop(((w - 1080) // 2, (h - 1920) // 2, (w - 1080) // 2 + 1080, (h - 1920) // 2 + 1920)).save(o, quality=94)
for name, f, t in (("cover_room.jpg", "IMG_4771", 20.0), ("cover_or.jpg", "IMG_4519", 1.0)):
    o = os.path.join(PUB, name)
    if not os.path.exists(o): run("ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", os.path.join(PUB, "v" + f[4:] + ".mp4"), "-frames:v", "1", "-q:v", "2", o)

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
           "src": {}, "pieces": [{"f": f, "a": a, "b": b, "t": t} for f, a, b, t in P], "blips": []},
          open(os.path.join(PUB, "timeline.json"), "w"), ensure_ascii=False, indent=1)
print("ok", DUR, {k: round(v, 2) for k, v in T.items()})
