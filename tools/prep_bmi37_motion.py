#!/usr/bin/env python3
"""Assets for the Remotion version of the «ИМТ 37» reel (motion/bmi37): the surgeon's take cut to the voice timeline
(lip-synced, 1080x1920), the tablet recording cropped below the patient's chin, three stills of her photo, the words
with their timeline times, and the soundtrack (the voice, a soft sound design: glass chimes, UI clicks, soft
pops, no music; none of the hard snaps, booms or scratches).

The timing (voice parts, words) comes from tools/reel_bmi37.py.

usage: REEL_SRC=<dir with surgeon.mp4, screen.mp4, surgeon_words.json, logo.png>  python3 tools/prep_bmi37_motion.py <public dir>
"""
import os, sys, json, subprocess, wave, numpy as np, cv2
sys.argv, ARGS = sys.argv[:1], sys.argv[1:]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reel_bmi37 as B

PUB = os.path.abspath(ARGS[0]); os.makedirs(PUB, exist_ok=True)
SR, FPS = 48000, 30
DUR = round(B.T_VEND + 3.7, 2)
SCN = {"hook": 0.0, "surg1": 2.55, "mark_abd": 7.55, "abd": 10.05, "surg2": 14.62, "mark_br": 16.45, "breast": 18.15,
       "wide": 24.42, "close": 26.62, "decide": 28.86, "split": 31.85, "plan": 33.35, "final": 37.6}
K = {"abd": B.T_ABD, "dia": B.T_DIA, "tal": B.T_TAL, "tobr": B.T_TOBR, "umn": B.T_UMN, "dvo": B.T_DVO, "hud": B.T_HUD, "dva": B.T_DVA,
     "gr1": B.T_GR1, "zh1": B.T_ZH1, "lipo": B.T_LIPO, "first": B.wt("первое"), "second": B.wt("второе"), "pysh": B.wt("пышные")}

def run(*a): subprocess.run(list(a), check=True)

# ---- the surgeon, cut to the timeline
out = os.path.join(PUB, "surgeon_tl.mp4")
if not os.path.exists(out):
    cap = cv2.VideoCapture(B.SURG); cur, frame = -1, None
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "1080x1920", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for i in range(int(round(DUR * FPS))):
        j = int(round(B.src_t(i / FPS) * FPS))
        if j < cur: cap.set(cv2.CAP_PROP_POS_FRAMES, j); cur = j - 1
        while cur < j:
            ok, f = cap.read()
            if not ok: break
            cur += 1; frame = f
        p.stdin.write(cv2.resize(frame, (1080, 1920), interpolation=cv2.INTER_LANCZOS4).tobytes())
    p.stdin.close(); p.wait()

# ---- the tablet recording: the photo only, cut below the chin, scaled to 1080 wide
VF = "crop=%d:%d:%d:%d,scale=1080:1168:flags=lanczos,unsharp=5:5:0.8" % (B.CROP[2], B.CROP[3], B.CROP[0], B.CROP[1])
out = os.path.join(PUB, "screen_crop.mp4")
if not os.path.exists(out): run("ffmpeg", "-v", "error", "-y", "-i", B.SCREEN, "-an", "-vf", VF, "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", out)
FULL_UP = 210
VF_FULL = "crop=%d:%d:%d:%d,scale=1080:1682:flags=lanczos,unsharp=5:5:0.8" % (B.CROP[2], B.CROP[3] + FULL_UP, B.CROP[0], B.CROP[1] - FULL_UP)
out = os.path.join(PUB, "screen_full.mp4")                          # the tablet recording head to knees, for the full-screen shots
if not os.path.exists(out): run("ffmpeg", "-v", "error", "-y", "-i", B.SCREEN, "-an", "-vf", VF_FULL, "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", out)                                                       # source px above the usual crop: the head
for name, t in (("photo_clean", 10.0), ("photo_marked", 149.0), ("photo_final", 156.5)):
    out = os.path.join(PUB, name + ".png")
    if not os.path.exists(out): run("ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", B.SCREEN, "-frames:v", "1", "-vf", VF, out)
    # the whole photo, head to knees (the client asked for the face too): the same columns and scale, 210 px of source higher; the cut-out of it on black
    full = os.path.join(PUB, name + "_full.png")
    if not os.path.exists(full):
        run("ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", B.SCREEN, "-frames:v", "1", "-vf",
            "crop=%d:%d:%d:%d,scale=1080:1681:flags=lanczos,unsharp=5:5:0.8" % (B.CROP[2], B.CROP[3] + FULL_UP, B.CROP[0], B.CROP[1] - FULL_UP), full)
    cut = os.path.join(PUB, name + "_full_cut.png")
    if not os.path.exists(cut):
        from rembg import remove, new_session
        from PIL import Image
        remove(Image.open(full).convert("RGB"), session=new_session("u2net_human_seg"), post_process_mask=True).save(cut)
run("cp", os.path.join(B.SRC, "logo.png"), os.path.join(PUB, "logo.png"))

# ---- timeline for the composition
json.dump({"dur": DUR, "fps": FPS, "scenes": SCN, "keys": K, "vend": B.T_VEND,
           "words": [{"t": round(a, 3), "e": round(b, 3), "w": w} for a, b, w in B.WORDS]},
          open(os.path.join(PUB, "timeline.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# ---- sound: the voice and a soft sound design
rng = np.random.default_rng(3)
def lp(x, fc): X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(X / np.sqrt(1 + (f / fc) ** 4), len(x))
def hp(x, fc): return x - lp(x, fc)
def env(n, a, d): t = np.arange(n) / SR; return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)
def whoosh(dur=0.7):
    """air moving past: band-limited noise with a slow swell and a falling tone"""
    n = int(dur * SR); t = np.arange(n) / SR; x = lp(hp(rng.standard_normal(n), 250), 2200); e = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 3
    return x * e / (np.abs(x * e).max() + 1e-9)
def chime(f=2093, dur=1.6):
    n = int(dur * SR); t = np.arange(n) / SR
    x = sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / d) for r, a, d in [(1, 1, 0.7), (2.0, 0.25, 0.35), (2.76, 0.18, 0.25)])
    return x * np.minimum(1, t / 0.004) / 1.4
def click():
    n = int(0.035 * SR); x = lp(hp(rng.standard_normal(n), 1800), 6000) * env(n, 0.0003, 0.004); t = np.arange(n) / SR
    return (x / (np.abs(x).max() + 1e-9) + 0.4 * np.sin(2 * np.pi * 1400 * t) * env(n, 0.0005, 0.006)) / 1.4
def pop():
    n = int(0.09 * SR); t = np.arange(n) / SR; f = 520 + 380 * np.exp(-t / 0.012)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 0.03)
def pad(n):
    """a quiet, warm pad: a slow major-seventh chord that breathes"""
    t = np.arange(n) / SR; x = np.zeros(n)
    for f, a in ((110.0, 1.0), (164.8, 0.7), (207.7, 0.5), (277.2, 0.35), (329.6, 0.25)):
        x += a * np.sin(2 * np.pi * f * t + 3 * np.sin(2 * np.pi * 0.07 * t)) * (0.75 + 0.25 * np.sin(2 * np.pi * 0.11 * t + f))
    x = lp(x, 900); fi = np.minimum(1, t / 2.0) * np.minimum(1, (t[-1] - t) / 1.5); return x * fi / np.abs(x).max()

n = int(DUR * SR); vo = np.zeros(n); fx = np.zeros(n)
s48 = os.path.join(B.WORK, "surgeon48.wav")
if not os.path.exists(s48): run("ffmpeg", "-v", "error", "-y", "-i", B.SURG, "-ac", "1", "-ar", str(SR), s48)
w = wave.open(s48); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64) / 32768
for a, o, t0 in B.PARTS:
    seg = x[int(a * SR):int(o * SR)].copy(); f = int(0.02 * SR); seg[:f] *= np.linspace(0, 1, f); seg[-f:] *= np.linspace(1, 0, f)
    i = int(t0 * SR); vo[i:i + len(seg)] += seg[:n - i]
vo /= np.abs(vo).max()
def put(s, t, g):
    i = int(t * SR)
    if 0 <= i < n: fx[i:i + len(s)] += s[:n - i] * g
S = SCN
put(chime(1568, 2.0), 0.95, 0.05)                                       # the 37 lands (no whooshes on the transitions: the client asked)
for t in (K["first"], K["second"]): put(chime(2093), t + 0.25, 0.045)
put(pop(), K["abd"] + 0.3, 0.12)
for j in range(3): put(click(), K["dia"] + 0.5 + j * 0.18, 0.08)
put(pop(), K["tal"] + 0.3, 0.12)
put(chime(2349, 1.2), K["tobr"], 0.035); put(click(), K["tobr"] + 0.3, 0.08); put(click(), K["umn"] + 0.2, 0.08); put(chime(1760, 1.4), K["dvo"], 0.05)
put(pop(), K["hud"] - 0.1, 0.10); put(click(), S["close"] + 1.15, 0.10); put(click(), S["close"] + 1.25, 0.06)
put(pop(), S["decide"] + 0.35, 0.10)
put(chime(1568, 1.6), K["dva"] - 0.05, 0.05); put(chime(2093, 1.6), K["dva"] + 0.12, 0.04)
put(click(), K["gr1"] - 0.1, 0.09); put(click(), K["lipo"] - 0.05, 0.09)
put(chime(1318, 2.4), S["final"] + 0.5, 0.05)

mix = vo + fx
mix /= np.abs(mix).max() * 1.05
raw = os.path.join(B.WORK, "motion_mix_raw.wav")
with wave.open(raw, "w") as o:
    o.setnchannels(1); o.setsampwidth(2); o.setframerate(SR); o.writeframes((mix * 32767).astype(np.int16).tobytes())
run("ffmpeg", "-v", "error", "-y", "-i", raw, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", str(SR), "-ac", "2", os.path.join(PUB, "audio.wav"))
print("ok", DUR, json.dumps({k: round(v, 2) for k, v in K.items()}, ensure_ascii=False))
