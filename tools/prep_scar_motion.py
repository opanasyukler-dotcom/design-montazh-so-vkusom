#!/usr/bin/env python3
"""Reel «Новая операция уберёт старый рубец?» (the producer's brief): the surgeon in camera, the patient's old scar (appendicitis in
pregnancy, a wound that opened), the weight counter, a timeline of what happened, the layers of the abdominal wall in 3D, the surgeon's
tablet, the abdominoplasty taking the old scar away with the skin, three scar types, the question at the end.
No music, no sound effects (the client asked): the surgeon's voice alone, whole sentences.

Writes into <pub>:
  f768.mp4      the surgeon talking, 1080x1920, flipped later in the reel (her selfie video is mirrored)
  f768cut.webm  the same, cut out of her room (VP9 with alpha, 720x1280)
  v0312.mp4, v4581.mp4   the patient / the tablet (her face not blurred: the client asked)
  ph_3559.jpg   the photo where she shows the scar, 1080x1920
  timeline.json, audio.wav, cover.jpg

usage: python3 tools/prep_scar_motion.py <drive dir> <models dir> <pub dir> <asr words.json>
"""
import os, sys, json, subprocess, wave, numpy as np, cv2
SRC, MODELS, PUB = sys.argv[1:4]
WORDS = json.load(open(sys.argv[4]))
os.makedirs(PUB, exist_ok=True)
SR = 48000
def run(*a): subprocess.run(list(a), check=True)
F768, F4581 = "768EC74F-78A4-49DE-868F-52814922D811.MP4", "IMG_4581.MP4"
WK = {F768: "f768", F4581: "i4581"}

# ---------------------------------------------------------------- the voice
def clean(f):
    o = os.path.join(PUB, "_dn", f + ".wav")
    if not os.path.exists(o):
        os.makedirs(os.path.dirname(o), exist_ok=True)
        run("ffmpeg", "-v", "error", "-y", "-i", os.path.join(SRC, f), "-map", "0:a:0", "-ac", "1", "-ar", str(SR),
            "-af", "highpass=f=80,afftdn=nr=8:nf=-45:tn=1,equalizer=f=3000:t=q:w=1.2:g=2,lowpass=f=11000", o)
    return o
def load_audio(path, a, b):
    cmd = ["ffmpeg", "-v", "error", "-ss", str(a), "-t", str(b - a), "-i", path, "-map", "0:a:0", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).astype(np.float64)

P, FADE, T, L = [], {}, {}, []
def piece(f, a, b, at, fi=0.04, fo=0.2, text=()):
    """whole sentences a..b of file f heard from reel time at; the edges set by hand in the silences between words"""
    FADE[len(P)] = (fi, fo); P.append((f, round(a, 3), round(b, 3), round(at, 3)))
    L.extend((f, *x) for x in text)
    return at + b - a
def at(x, f=F768):
    best = None
    for g, a, b, t in P:
        if g != f: continue
        d = 0 if a <= x <= b else min(abs(x - a), abs(x - b))
        if best is None or d < best[0]: best = (d, round(t + min(max(x, a), b) - a, 3))
    if best[0] > 0.35: raise ValueError(x)
    return best[1]

# 0–6 the hook: «Можно ли после снижения веса убрать живот и одновременно убрать послеоперационные рубцы?»
T["hook"] = 0.0
e = piece(F768, 0.0, 6.15, 0.25, fi=0.02, text=[(0.0, 2.88, "хирург", "Можно ли после снижения веса"), (2.88, 5.88, "", "убрать живот и одновременно убрать послеоперационные рубцы?")])
T["photo"] = at(2.88)                                   # the cut to her scar, on «убрать живот»
T["line"] = at(4.84)                                    # the scar outlined on «послеоперационные рубцы»
# 6–13 she lost weight: «Девушка снизила вес со 106 до 97 килограмм. Это огромная работа.»
T["girl"] = e + 0.6
e = piece(F768, 7.15, 13.4, T["girl"], fo=0.15, text=[(7.32, 9.72, "хирург", "Девушка снизила вес со 106"), (9.72, 13.18, "", "до 97 килограмм. Это огромная работа.")])
T["kg0"], T["kg1"], T["kg9"] = at(9.24), at(10.26), at(10.9)
T["girl2"] = at(11.0)                                   # the second fragment: she turns
T["kgout"] = at(12.7)                                   # the counter shrinks and leaves
# 13–25 what happened: «На 14 неделе беременности девушке удалили аппендицит. После этого у неё ещё разошёлся шов…»
T["story"] = e + 0.6
e = piece(F768, 14.3, 25.98, T["story"], fo=0.15, text=[(14.38, 17.1, "хирург", "На 14 неделе беременности"), (17.1, 19.56, "", "девушке удалили аппендицит."),
                                                         (19.66, 21.8, "", "После этого у неё ещё разошёлся шов,"), (21.8, 23.8, "", "поэтому у неё очень некрасивый шов,"),
                                                         (23.84, 25.56, "", "который, конечно же, ей не нравится.")])
T["st1"], T["st2"], T["st3"] = at(14.38), at(17.1), at(20.84)
T["scar"] = at(22.58)                                   # back to the real photo on «очень некрасивый шов»
# 25–40 what the surgeon weighs, her whole thought: «Почему для меня, как для хирурга, это очень важно? Потому что при коррекции…»
T["why"] = e + 0.6
e = piece(F768, 26.75, 41.45, T["why"], text=[(26.86, 29.96, "хирург", "Почему для меня, как для хирурга, это очень важно?"),
                                             (30.24, 34.36, "", "Потому что при коррекции передней брюшной стенки мы должны учитывать"),
                                             (34.36, 38.26, "", "не только диастаз, избытки кожи, избытки жировых тканей,"), (38.3, 41.26, "", "но и рубцы после перенесённых операций.")])
T["layers"] = at(33.08)                                 # the 3D layers of the wall, on «мы должны учитывать»
T["lD"], T["lS"], T["lF"], T["lR"] = at(34.76), at(35.58), at(36.68), at(38.68)
# 40–48 the plan (over her tablet, then the 3D), her whole sentence, silence on both sides:
# «Натянув живот, можно убрать, скорее всего, этот рубец, у нас идёт в горизонтальный, поэтому, скорее всего, его не будет вообще.»
T["tab"] = e + 0.6
e = piece(F768, 45.55, 53.66, T["tab"], fo=0.25, text=[(45.78, 48.36, "хирург", "Натянув живот, можно убрать, скорее всего,"),
                                            (48.76, 50.38, "", "этот рубец, у нас идёт в горизонтальный,"), (51.08, 52.72, "", "поэтому, скорее всего, его не будет вообще.")])
T["abdo"] = at(48.4)                                    # the 3D: the old scar inside the skin that goes, the new low scar
T["close"] = at(50.18)
# the other women, to the end of her thought: «Если у вас также есть рубцы… Наоборот, мы от этих рубцов… можем ещё избавиться.»
T["you"] = e + 0.7
e = piece(F768, 86.65, 102.25, T["you"], fo=0.3, text=[(86.76, 89.7, "хирург", "Если у вас также есть рубцы"), (89.7, 92.4, "", "от аппендицита, от кесарева сечения"),
                                                      (92.4, 94.6, "", "или от каких-либо других операций,"), (94.6, 98.02, "", "это не является противопоказанием для абдоминопластики."),
                                                      (98.02, 101.96, "", "Наоборот, мы от этих рубцов во время абдоминопластики можем ещё избавиться.")])
T["rid"] = at(98.02)
T["c1"], T["c2"], T["c3"] = at(90.24), at(91.38), at(93.48)
T["indiv"] = at(95.04)
T["vend"] = e
T["ask"] = e + 0.3                                      # the question, in two steps, then the highlight «РУБЦЫ»
DUR = round(e + 3.4, 2)

# ---------------------------------------------------------------- the audio: each file levelled on its own, then together
n = int(DUR * SR); vo = np.zeros(n)
for f in (F768, F4581):
    XS = []
    for k, (g, a, b, t) in enumerate(P):
        if g != f: continue
        x = load_audio(clean(f), a, b)[:int((b - a) * SR)]
        fi, fo = (int(v * SR) for v in FADE[k]); x[:fi] *= np.linspace(0, 1, fi); x[-fo:] *= np.linspace(1, 0, fo); XS.append((x, t))
    if not XS: continue
    allx = np.concatenate([x for x, _ in XS]); r = np.sqrt(np.mean(allx[:len(allx) // 960 * 960].reshape(-1, 960) ** 2, 1))
    gain = 0.1 / (np.sqrt(np.mean(np.sort(r)[-len(r) * 2 // 5:] ** 2)) + 1e-6)
    for x, t in XS:
        i = int(t * SR); vo[i:i + len(x)] += x[:n - i] * gain
vo = np.tanh(vo * 2.2) / 2.2; vo /= max(1, np.abs(vo).max() / 0.95)
tmp = os.path.join(PUB, "audio.raw.wav")
with wave.open(tmp, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((vo * 32767).astype(np.int16).tobytes())
run("ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ac", "2", "-ar", str(SR), os.path.join(PUB, "audio.wav")); os.remove(tmp)

# ---------------------------------------------------------------- the pictures
o = os.path.join(PUB, "f768.mp4")
if not os.path.exists(o):
    run("ffmpeg", "-v", "error", "-y", "-i", os.path.join(SRC, F768), "-an", "-vf", "scale=1080:1920:flags=lanczos,fps=30,unsharp=5:5:0.4",
        "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p", o)
o = os.path.join(PUB, "f768cut.webm")
if not os.path.exists(o):
    import mediapipe as mp
    from mediapipe.tasks.python import vision, BaseOptions
    seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
        base_options=BaseOptions(model_asset_path=os.path.join(MODELS, "selfie_multiclass.tflite")), output_confidence_masks=True))
    W_, H_ = 720, 1280
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", os.path.join(SRC, F768), "-vf", "fps=30", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W_}x{H_}", "-r", "30", "-i", "-",
                            "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-b:v", "3M", "-auto-alt-ref", "0", "-row-mt", "1", "-deadline", "realtime", "-cpu-used", "5", o], stdin=subprocess.PIPE)
    prev = None
    while True:
        b = dec.stdout.read(W_ * H_ * 3)
        if len(b) < W_ * H_ * 3: break
        im = np.frombuffer(b, np.uint8).reshape(H_, W_, 3)
        r = seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(im)))
        a = (1 - r.confidence_masks[0].numpy_view()).reshape(H_, W_).astype(np.float32)
        a = a if prev is None else 0.6 * a + 0.4 * prev; prev = a
        m = (a > 0.5).astype(np.uint8); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))   # solid inside, no see-through patches
        a = cv2.GaussianBlur(np.maximum(m.astype(np.float32), np.clip((a - 0.45) / 0.15, 0, 1)), (0, 0), 1.3)
        enc.stdin.write(np.dstack([im, (a * 255).astype(np.uint8)]).tobytes())
    enc.stdin.close(); enc.wait(); seg.close()
for name, f in (("v0312.mp4", "IMG_0312.MOV"), ("v4581.mp4", F4581)):
    o = os.path.join(PUB, name)
    if not os.path.exists(o):
        run("ffmpeg", "-v", "error", "-y", "-i", os.path.join(SRC, f), "-an", "-vf", "scale=1080:1920:flags=lanczos,fps=30",
            "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p", o)
for f in ("IMG_3559.JPG",):
    o = os.path.join(PUB, "ph_" + f[4:8] + ".jpg")
    if not os.path.exists(o):
        im = cv2.imread(os.path.join(SRC, f)); h, w = im.shape[:2]; s = max(1080 / w, 1920 / h)
        im = cv2.resize(im, (round(w * s), round(h * s)), interpolation=cv2.INTER_LANCZOS4); h, w = im.shape[:2]
        cv2.imwrite(o, im[(h - 1920) // 2:(h - 1920) // 2 + 1920, (w - 1080) // 2:(w - 1080) // 2 + 1080], [cv2.IMWRITE_JPEG_QUALITY, 94])
o = os.path.join(PUB, "cover.jpg")
if not os.path.exists(o): run("ffmpeg", "-v", "error", "-y", "-ss", "8.0", "-i", os.path.join(PUB, "f768.mp4"), "-frames:v", "1", "-q:v", "2", o)

# ---------------------------------------------------------------- the captions: each word lit as she says it (the ASR word times)
def words_of(f, a, b, text):
    ws = [w for w in WORDS[WK[f]] if w[0] >= a - 0.15 and w[1] <= b + 0.25]; tok = text.split()
    if not ws: return None
    if len(ws) == len(tok): return [round(at(max(a, w[0]), f), 3) for w in ws]
    s0, s1 = at(max(a, ws[0][0]), f), at(min(b, ws[-1][1]), f)
    return [round(s0 + (s1 - s0) * k / len(tok), 3) for k in range(len(tok))]
lines = []
for f, a, b, w, x in L:
    ws = words_of(f, a, b, x)
    lines.append({"t": ws[0] if ws else at(a, f), "e": at(b, f), "who": w, "text": x, **({"w": ws} if ws else {})})
lines.sort(key=lambda l: l["t"])
SRCMAP = {"f768.mp4": F768, "f768cut.webm": F768, "v4581.mp4": F4581}
json.dump({"kind": "scar", "audio": "audio.wav", "dur": DUR, "fps": 30, "scenes": {k: round(v, 3) for k, v in T.items()}, "lines": lines,
           "src": {k: 0 for k in SRCMAP}, "pieces": [{"f": f, "a": a, "b": b, "t": t} for f, a, b, t in P], "blips": []},
          open(os.path.join(PUB, "timeline.json"), "w"), ensure_ascii=False, indent=1)
print("ok", DUR, {k: round(v, 2) for k, v in T.items()})
