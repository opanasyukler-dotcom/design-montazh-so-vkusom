#!/usr/bin/env python3
"""Reel «Худеете ради живота?» (the producer's brief): the surgeon in camera, a blogger who lost 22 kg, the 3D body and a cartoon
woman for «we don't lose weight locally», the surgeon's own markup on the photo, the consultation at the end.
The blogger's face is not blurred (the client asked). No music (the standing rule): the surgeon's voice alone.

Writes into <pub>:
  f25.mp4       the surgeon talking, 1080x1920, 30 fps, no audio (source seconds = file seconds)
  f25cut.webm   the same, the background cut out (VP9 with alpha, 720x1280): to lay her over other shots or in a circle
  v7501.mp4     the blogger, 1080x1920 (source seconds = file seconds)
  rec.mp4       the markup being drawn (screen recording 17.5–31 s), the photo only, retimed so each stroke lands on its words
  ph_front.jpg, ph_side.jpg, ph_back.jpg   her photos, 1080x1920
  timeline.json, audio.wav, cover.jpg

usage: python3 tools/prep_lose_motion.py <drive dir> <models dir> <pub dir> [<asr words.json>]
"""
import os, sys, json, subprocess, wave, numpy as np, cv2
SRC, MODELS, PUB = sys.argv[1:4]
# the ASR word timings of the surgeon's file ({"F25129F8-…": [[start, end, word], …]}): the captions light each word as she says it
WORDS = json.load(open(sys.argv[4]))["F25129F8-1BE4-4754-97D3-F6BFAC30B475"] if len(sys.argv) > 4 else []
WITH_FX = False
os.makedirs(PUB, exist_ok=True)
SR = 48000
def run(*a): subprocess.run(list(a), check=True)
F25, V01, REC = "F25129F8-1BE4-4754-97D3-F6BFAC30B475.MP4", "IMG_7501.MOV", "ScreenRecording_12-25-2026 15-13-54_1.MP4"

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
def piece(a, b, at, cuts=(), fi=0.04, fo=0.2, text=()):
    """a whole sentence (or several) a..b of the surgeon's file heard from reel time at; edges set by hand on the word boundaries,
    each in a silence (checked on the level); (c0, c1) spans taken out are long pauses"""
    t = at; edges = [a] + [v for c in cuts for v in c] + [b]
    for k in range(0, len(edges), 2):
        FADE[len(P)] = (fi if k == 0 else 0.03, fo if k + 2 == len(edges) else 0.03)
        P.append((round(edges[k], 3), round(edges[k + 1], 3), round(t, 3))); t += edges[k + 1] - edges[k]
    L.extend(text)
    return t
def at(x):
    best = None
    for a, b, t in P:
        d = 0 if a <= x <= b else min(abs(x - a), abs(x - b))
        if best is None or d < best[0]: best = (d, round(t + min(max(x, a), b) - a, 3))
    if best[0] > 0.35: raise ValueError(x)
    return best[1]

# 0–9 the hook: «А что если в попытках избавиться от большого живота вы потеряете грудь, ягодицы, а живот так и останется?»
T["hook"] = 0.0
e = piece(8.05, 16.2, 0.3, text=[(8.05, 11.44, "хирург", "А что, если в попытках избавиться от большого живота"), (11.44, 14.38, "", "вы потеряете грудь, ягодицы,"),
                                   (14.46, 15.84, "", "а живот так и останется?")])
T["m3d"] = at(12.6)                                      # the 3D body beside her
T["zB"], T["zG"], T["zA"] = at(12.88), at(13.52), at(14.46)   # breast, buttocks, belly lit in turn
# 9–24 the real story and her request: one run, «Посмотрите, девушка похудела со 104 до 82 кг… не устраивает только живот»
T["blog"] = e + 0.45
e = piece(17.45, 31.62, T["blog"], text=[(17.34, 20.3, "хирург", "Посмотрите, девушка похудела со 104"), (20.3, 24.52, "", "до 82 кг и продолжает дальше худеть."),
                                          (24.8, 27.54, "", "Но её в её фигуре устраивает"), (27.54, 29.64, "", "и грудь, и ягодицы,"), (29.76, 31.44, "", "не устраивает только живот.")])
T["z1"], T["z2"], T["z3"] = at(17.4), at(19.9), at(22.4)         # the blogger's shot changes every 2.5 s
T["kg0"], T["kg1"], T["kg22"] = at(19.88), at(21.42), at(21.9)   # the counter 104 → 82, then −22 КГ
T["scan"] = at(24.75)                                    # the scan of her figure
T["sB"], T["sG"], T["sA"] = at(27.9), at(29.02), at(29.94)
T["sideph"] = at(28.8)
# 24–30 what the surgeon sees: «Мы видим достаточно большой кожно-жировой фартук.»
T["prof"] = e + 0.5
e = piece(37.7, 41.64, T["prof"] + 0.1, fo=0.06, text=[(37.8, 41.56, "хирург", "Мы видим достаточно большой кожно-жировой фартук.")])
T["apron"] = at(40.0)                                    # from her profile to the 3D apron
# 30–40 the contradiction: «При этом худеем мы нелокально. Вместе с потерей жира в области живота будут уходить объёмы и также груди, ягодицы…»
T["local"] = e + 0.6
e = piece(47.35, 57.6, T["local"] + 0.1, text=[(47.42, 49.58, "хирург", "При этом худеем мы нелокально."), (49.74, 54.2, "", "Вместе с потерей жира в области живота будут уходить объёмы"),
                                                 (54.2, 57.4, "", "и также груди, ягодиц и всех остальных зон.")])
T["w1"], T["w2"] = at(48.1), at(48.86)                   # ХУДЕЕМ, НЕ ЛОКАЛЬНО
T["rot"] = at(49.74)                                     # the turning 3D body, all the zones lit
T["lA"] = at(51.94)
T["toon"] = at(53.5)                                     # the cartoon woman losing weight everywhere at once
T["lB"], T["lG"] = at(54.44), at(55.14)
# 40–50 the plan, on her own markup: «Вот посмотрите, здесь мы уберём жировой фартук. Сделаем липосакцию 360… Ушьём диастаз. Переместим пупок.»
T["plan"] = e + 0.7
e = piece(105.9, 118.3, T["plan"] + 0.2, cuts=[(109.75, 110.45)], fo=0.12,
          text=[(105.96, 109.5, "хирург", "Вот посмотрите, здесь мы уберём жировой фартук."), (110.6, 114.32, "", "Сделаем липосакцию 360 — и верхней, и нижней зоне."),
                (114.76, 116.02, "", "Ушьём диастаз."), (116.72, 118.14, "", "Переместим пупок.")])
T["p1"], T["p2"], T["p3"], T["p4"] = at(107.84), at(111.24), at(114.76), at(116.72)
T["planEnd"] = e
# 50–60 the end: «Если вы продолжаете худеть ради плоского живота, я вам очень рекомендую сходить на консультацию и выяснить…»
T["fin"] = e + 0.8
T["flat"] = None
e = piece(70.85, 86.4, T["fin"] + 0.15, fo=0.25, text=[(70.9, 74.44, "хирург", "Если вы продолжаете худеть ради плоского живота,"),
                                                          (74.44, 77.12, "", "я вам очень рекомендую сходить на консультацию"), (77.12, 80.0, "", "и выяснить, на каком моменте лучше остановиться,"),
                                                          (80.06, 84.18, "", "для того, чтобы в целом у вас фигура в результате была красивой"), (84.2, 86.0, "", "и гармоничной во всех зонах.")])
T["cons"] = at(76.42)
T["flat"] = at(73.04)                                    # «ради плоского живота»
T["harm"] = at(84.4)                                    # «гармоничной во всех зонах»
DUR = round(e + 1.0, 2)

# ---------------------------------------------------------------- the audio
n = int(DUR * SR); vo = np.zeros(n); XS = []
for k, (a, b, t) in enumerate(P):
    x = load_audio(clean(F25), a, b)[:int((b - a) * SR)]
    fi, fo = (int(v * SR) for v in FADE[k]); x[:fi] *= np.linspace(0, 1, fi); x[-fo:] *= np.linspace(1, 0, fo); XS.append(x)
x = np.concatenate(XS); r = np.sqrt(np.mean(x[:len(x) // 960 * 960].reshape(-1, 960) ** 2, 1)); g = 0.1 / (np.sqrt(np.mean(np.sort(r)[-len(r) * 2 // 5:] ** 2)) + 1e-6)
for x, (a, b, t) in zip(XS, P):
    i = int(t * SR); vo[i:i + len(x)] += x[:n - i] * g
# quiet dry sound effects (synthesized; no music, no whooshes): pops on the titles and labels, ticks on the counter, a soft chime on −22 кг and on the consultation
def env(n, d): return np.exp(-np.arange(n) / (d * SR))
def pop(f0=900, f1=420, d=0.07, g=0.05):
    n = int(d * SR); ph = 2 * np.pi * np.cumsum(np.linspace(f0, f1, n)) / SR; return g * np.sin(ph) * env(n, d / 4)
def tick(g=0.03):
    n = int(0.012 * SR); r = np.random.default_rng(1).standard_normal(n); return g * np.diff(np.concatenate([[0], r])) * env(n, 0.002)
def chime(f=1318.5, d=0.9, g=0.045):
    n = int(d * SR); tt = np.arange(n) / SR; return g * (np.sin(2 * np.pi * f * tt) + 0.5 * np.sin(2 * np.pi * f * 1.5 * tt)) * env(n, d / 5) * np.minimum(1, tt / 0.004)
def thump(g=0.07):
    n = int(0.16 * SR); tt = np.arange(n) / SR; return g * np.sin(2 * np.pi * (110 - 50 * tt / 0.16) * tt) * env(n, 0.04)
def blip(f=1046.5, g=0.035):
    n = int(0.09 * SR); tt = np.arange(n) / SR; return g * np.sin(2 * np.pi * f * tt) * env(n, 0.025) * np.minimum(1, tt / 0.003)
FX = [(0.2, pop()), (0.75, pop(1000, 500)), (T["zB"], blip()), (T["zG"] + 0.25, blip()), (T["zA"], pop()), (T["zA"] + 0.35, pop(1000, 500)), (T["m3d"] + 0.1, pop(700, 350))]
FX += [(T["kg0"] + (T["kg1"] - T["kg0"] + 0.25) * k / 22, tick()) for k in range(23)] + [(T["kg22"], chime(1568, 0.8, 0.04)), (T["blog"] + 0.1, pop(700, 350))]
FX += [(T["scan"] + 0.15, blip(880)), (T["scan"] + 2.05, blip(1318.5)), (T["sB"], blip()), (T["sG"], blip()), (T["sA"], blip(1318.5, 0.045)), (T["scan"] + 0.2, pop())]
FX += [(T["prof"] + 0.2, pop()), (T["prof"] + 0.45, pop(1000, 500)), (T["apron"] + 1.0, pop()), (T["w1"], thump()), (T["w2"], thump(0.06))]
FX += [(T["rot"] + 0.1, pop()), (T["lA"], blip()), (T["toon"] + 0.1, pop()), (T["toon"] + 0.2, blip()), (T["lB"], blip()), (T["lG"], blip())]
FX += [(T[k] - 0.1, pop(950, 450)) for k in ("p1", "p2", "p3", "p4")] + [(T["fin"] + 0.2, pop()), (T["cons"] - 0.45, pop()), (T["cons"] - 0.1, chime())]
if WITH_FX:      # off: the client asked for no sound effects
    for t0, x in FX:
        i = int(t0 * SR); vo[i:i + len(x)] += x[:max(0, n - i)]
vo = np.tanh(vo * 2.2) / 2.2; vo /= max(1, np.abs(vo).max() / 0.95)
tmp = os.path.join(PUB, "audio.raw.wav")
with wave.open(tmp, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((vo * 32767).astype(np.int16).tobytes())
run("ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ac", "2", "-ar", str(SR), os.path.join(PUB, "audio.wav")); os.remove(tmp)

# ---------------------------------------------------------------- the pictures
def up(f, o):     # 720x1280 → 1080x1920
    if not os.path.exists(os.path.join(PUB, o)):
        run("ffmpeg", "-v", "error", "-y", "-i", os.path.join(SRC, f), "-an", "-vf", "scale=1080:1920:flags=lanczos,fps=30,unsharp=5:5:0.4",
            "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p", os.path.join(PUB, o))
up(F25, "f25.mp4"); up(V01, "v7501.mp4")
# the surgeon cut out of her background (MediaPipe selfie segmenter), VP9 with alpha
o = os.path.join(PUB, "f25cut.webm")
if not os.path.exists(o):
    import mediapipe as mp
    from mediapipe.tasks.python import vision, BaseOptions
    seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
        base_options=BaseOptions(model_asset_path=os.path.join(MODELS, "selfie_multiclass.tflite")), output_confidence_masks=True))
    W_, H_ = 720, 1280
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", os.path.join(SRC, F25), "-vf", "fps=30", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W_}x{H_}", "-r", "30", "-i", "-",
                            "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-b:v", "3M", "-auto-alt-ref", "0", "-row-mt", "1", "-deadline", "realtime", "-cpu-used", "5", o], stdin=subprocess.PIPE)
    prev = None
    while True:
        b = dec.stdout.read(W_ * H_ * 3)
        if len(b) < W_ * H_ * 3: break
        im = np.frombuffer(b, np.uint8).reshape(H_, W_, 3)
        r = seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(im)))
        a = (1 - r.confidence_masks[0].numpy_view()).reshape(H_, W_).astype(np.float32)
        a = a if prev is None else 0.6 * a + 0.4 * prev; prev = a                       # steadier edges
        m = (a > 0.5).astype(np.uint8); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))   # solid inside, no see-through patches
        a = cv2.GaussianBlur(np.maximum(m.astype(np.float32), np.clip((a - 0.45) / 0.15, 0, 1)), (0, 0), 1.3)
        enc.stdin.write(np.dstack([im, (a * 255).astype(np.uint8)]).tobytes())
    enc.stdin.close(); enc.wait(); seg.close()
# the markup: the photo only (no toolbars), each stroke timed to its words: the apron 17.5–20, the liposuction 20–25, the diastasis 25–28, the navel 28–31
o = os.path.join(PUB, "rec.mp4")
if True:
    src_k = [17.6, 20.0, 25.8, 28.0, 31.0]
    dst_k = [T["plan"], T["p2"] - 0.35, T["p3"] - 0.3, T["p4"] - 0.3, T["planEnd"] + 0.6]
    parts = []
    for i in range(4):
        sp = (dst_k[i + 1] - dst_k[i]) / (src_k[i + 1] - src_k[i])
        parts.append(f"[0:v]trim={src_k[i]}:{src_k[i + 1]},setpts=(PTS-STARTPTS)*{sp:.4f}[p{i}]")
    fc = ";".join(parts) + ";" + "".join(f"[p{i}]" for i in range(4)) + "concat=n=4:v=1[c];[c]crop=706:1190:120:90,scale=-2:1920:flags=lanczos,crop=1080:1920,fps=30[v]"
    run("ffmpeg", "-v", "error", "-y", "-i", os.path.join(SRC, REC), "-filter_complex", fc, "-map", "[v]", "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", o)
    T["recA"] = dst_k[0]
for f, k in (("IMG_3540.JPG", "front"), ("IMG_3541.JPG", "side"), ("IMG_3542.JPG", "back")):
    o = os.path.join(PUB, f"ph_{k}.jpg")
    if not os.path.exists(o):
        im = cv2.imread(os.path.join(SRC, f)); h, w = im.shape[:2]; s = max(1080 / w, 1920 / h)
        im = cv2.resize(im, (round(w * s), round(h * s)), interpolation=cv2.INTER_LANCZOS4); h, w = im.shape[:2]
        cv2.imwrite(o, im[(h - 1920) // 2:(h - 1920) // 2 + 1920, (w - 1080) // 2:(w - 1080) // 2 + 1080], [cv2.IMWRITE_JPEG_QUALITY, 94])
o = os.path.join(PUB, "cover.jpg")
if not os.path.exists(o): run("ffmpeg", "-v", "error", "-y", "-ss", "9.5", "-i", os.path.join(PUB, "f25.mp4"), "-frames:v", "1", "-q:v", "2", o)

def words_of(a, b, text):
    """the reel time of each word of a caption line: the ASR words inside [a, b] matched by count, else spread over their span"""
    ws = [w for w in WORDS if w[0] >= a - 0.15 and w[1] <= b + 0.25]; tok = text.split()
    if not ws: return None
    if len(ws) == len(tok): return [round(at(max(a, w[0])), 3) for w in ws]
    s0, s1 = at(max(a, ws[0][0])), at(min(b, ws[-1][1]))
    return [round(s0 + (s1 - s0) * k / len(tok), 3) for k in range(len(tok))]
lines = []
for a, b, w, x in L:
    ws = words_of(a, b, x); t0 = ws[0] if ws else at(a)
    lines.append({"t": t0, "e": at(b), "who": w, "text": x, **({"w": ws} if ws else {})})
lines.sort(key=lambda l: l["t"])
json.dump({"kind": "lose", "audio": "audio.wav", "dur": DUR, "fps": 30, "scenes": {k: round(v, 3) for k, v in T.items()}, "lines": lines,
           "src": {"f25.mp4": 0, "f25cut.webm": 0, "v7501.mp4": 0}, "pieces": [{"f": F25, "a": a, "b": b, "t": t} for a, b, t in P], "blips": []},
          open(os.path.join(PUB, "timeline.json"), "w"), ensure_ascii=False, indent=1)
print("ok", DUR, {k: round(v, 2) for k, v in T.items()})
