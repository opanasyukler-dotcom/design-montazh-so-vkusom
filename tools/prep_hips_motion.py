#!/usr/bin/env python3
"""Assets for the Remotion reel «Бёдра и ягодицы» (motion/hips): a hips/buttocks contour result, told through envy, desire
and curiosity: the difference first, then the dressing-room reaction, then the result in motion.

Inputs (the Drive folder): IMG_2627/2629/2634/2636.JPG before photos (back, back, three quarters, profile), IMG_2650/2652/2653.JPG
after photos (back, three quarters, profile), IMG_2641.mov before on the turntable, IMG_2668.mov the dressing (the surgeon and
the patient talk), IMG_3733.mov / IMG_3742.mov after (3742: on the turntable, the surgeon praises her figure).

Writes to <pub>:
  ph_<name>.jpg      the photos full screen (3:4 -> 9:16: only background trimmed at the sides)
  hb_<view>_<before|after>.jpg  collage halves 1080x960 as always: cut out on black, from the waist to the knees, strictly
                     centred, the waistline and the knees on the same lines in both photos of a pair
  v_<name>.mp4       the videos upright, 1080x1920, 30 fps, no sound
  audio.wav          the two spoken moments (the dressing dialogue, the surgeon's praise) and quiet CapCut-style accents
                     (pops, clicks, a shutter); no music, no whooshes
  timeline.json      scenes and caption lines

usage: python3 tools/prep_hips_motion.py <drive dir> <models dir: seg.tflite> <pub dir>
"""
import os, sys, json, subprocess, numpy as np, cv2
from PIL import Image, ImageOps

SRC, MD, PUB = [os.path.abspath(a) for a in sys.argv[1:4]]
os.makedirs(PUB, exist_ok=True)
SR, FPS = 48000, 30
def run(*a): subprocess.run(list(a), check=True)

# ---- the timeline (s)
DRESS = (0.40, 8.50)            # IMG_2668: «Попа стала покрасивше, да?» … «Да.» (the whole dialogue)
PRAISE = (30.10, 37.45)         # IMG_3742: «Всё прекрасно у вас, вообще фигура просто пушка, у вас ещё талия такая узкая.»
SCN = {"hook": 0.0, "bef1": 3.2, "bef2": 5.8, "cmp1": 8.6, "cmp2": 11.4}
SCN["dress"] = 14.2
SCN["dress2"] = SCN["dress"] + (4.00 - DRESS[0])              # her front would come into view: the after video takes over
SCN["res"] = SCN["dress"] + (DRESS[1] - DRESS[0]) + 0.5
PR_T = SCN["res"] + 0.6                                          # the praise starts here
SCN["c1"] = PR_T + 2.3; SCN["r2"] = SCN["c1"] + 1.3; SCN["c2"] = SCN["r2"] + 1.4; SCN["r3"] = SCN["c2"] + 1.3
SCN["fin"] = PR_T + (PRAISE[1] - PRAISE[0]) + 0.1
DUR = round(SCN["fin"] + 3.0, 2)
LINES = [  # the spoken lines as captions: (start, end, who, text)
    (SCN["dress"] + 0.68 - DRESS[0], SCN["dress"] + 3.05 - DRESS[0], "хирург", "Попа стала покрасивше, да?"),
    (SCN["dress"] + 3.20 - DRESS[0], SCN["dress"] + 4.60 - DRESS[0], "пациентка", "Да вообще нет слов!"),
    (SCN["dress"] + 4.70 - DRESS[0], SCN["dress"] + 6.70 - DRESS[0], "хирург", "Вон какая попочка хорошенькая."),
    (SCN["dress"] + 6.70 - DRESS[0], SCN["dress"] + 7.60 - DRESS[0], "хирург", "Судя по всему, на пляж!"),
    (SCN["dress"] + 7.70 - DRESS[0], SCN["dress"] + 8.50 - DRESS[0], "пациентка", "Да."),
    (PR_T + 0.0, PR_T + 2.3, "хирург", "Не-не-не, всё прекрасно у вас вообще."),
    (PR_T + 4.1, PR_T + 5.3, "хирург", "Фигура просто пушка,"),
    (PR_T + 5.35, PR_T + 7.3, "хирург", "у вас ещё талия такая узкая."),
]

# ---- the photos, full screen
PHOTOS = {"b_back": "IMG_2627.JPG", "b_q": "IMG_2634.JPG", "b_side": "IMG_2636.JPG", "a_back": "IMG_2650.JPG", "a_q": "IMG_2652.JPG", "a_side": "IMG_2653.JPG"}
def load(f): return np.asarray(ImageOps.exif_transpose(Image.open(os.path.join(SRC, f))).convert("RGB"))[:, :, ::-1].copy()
for k, f in PHOTOS.items():
    o = os.path.join(PUB, f"ph_{k}.jpg")
    if os.path.exists(o): continue
    a = load(f); h, w = a.shape[:2]; s = 1920 / h; a = cv2.resize(a, (round(w * s), 1920), interpolation=cv2.INTER_AREA)
    x0 = (a.shape[1] - 1080) // 2; cv2.imwrite(o, a[:, x0:x0 + 1080], [cv2.IMWRITE_JPEG_QUALITY, 93])

# ---- the collage halves: cut out on black, waist to knees, centred, waistline and knees on the same lines
# (waistband y, knee y, body centre x) as fractions of the photo, read off the photos
LM = {"back_before": ("IMG_2627.JPG", 0.264, 0.660, 0.52), "back_after": ("IMG_2650.JPG", 0.236, 0.625, 0.50),
      "q_before": ("IMG_2634.JPG", 0.250, 0.650, 0.49), "q_after": ("IMG_2652.JPG", 0.117, 0.570, 0.48),
      "side_before": ("IMG_2636.JPG", 0.210, 0.625, 0.50), "side_after": ("IMG_2653.JPG", 0.167, 0.570, 0.52)}
WY, KY = 190, 850                                                  # the waistline and the knees in each 1080x960 half
need = [k for k in LM if not os.path.exists(os.path.join(PUB, f"hb_{k}.jpg"))]
if need:
    import mediapipe as mp
    from mediapipe.tasks.python import vision, BaseOptions
    seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(base_options=BaseOptions(model_asset_path=os.path.join(MD, "seg.tflite")), output_category_mask=True))
    for k in need:
        f, wy, ky, cx = LM[k]; a = load(f); h, w = a.shape[:2]
        small = cv2.resize(a, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
        cat = seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(small[:, :, ::-1]))).category_mask.numpy_view()
        m = cv2.resize((cat != 0).astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR)
        s = (KY - WY) / ((ky - wy) * h)
        M = np.float32([[s, 0, 540 - cx * w * s], [0, s, WY - wy * h * s]])
        img = cv2.warpAffine(a.astype(np.float32), M, (1080, 960), flags=cv2.INTER_AREA, borderValue=(0, 0, 0))
        mm = cv2.warpAffine(m, M, (1080, 960), flags=cv2.INTER_LINEAR, borderValue=0)
        mm = cv2.GaussianBlur(np.clip((mm - 0.3) / 0.4, 0, 1), (0, 0), 1.5)
        y = np.arange(960, dtype=np.float32)[:, None]
        cut = np.clip((KY + 60 - y) / 30 + 0.5, 0, 1)                 # just under the knees, a soft edge
        out = img * (mm * cut)[..., None]
        cv2.imwrite(os.path.join(PUB, f"hb_{k}.jpg"), np.clip(out, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 94])

# ---- the videos, upright 1080x1920 (ffmpeg applies the phone's rotation)
for n in ("IMG_2641", "IMG_2668", "IMG_3733", "IMG_3742"):
    o = os.path.join(PUB, f"v_{n}.mp4")
    if not os.path.exists(o):
        run("ffmpeg", "-v", "error", "-y", "-i", os.path.join(SRC, f"{n}.mov"), "-an", "-vf", "scale=1080:1920:flags=lanczos,fps=30",
            "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", o)

json.dump({"dur": DUR, "fps": FPS, "scenes": SCN, "prT": PR_T, "praise": PRAISE, "dress": DRESS,
           "lines": [{"t": a, "e": b, "who": who, "text": t} for a, b, who, t in LINES]},
          open(os.path.join(PUB, "timeline.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# ---- sound: the two spoken moments; quiet CapCut-style accents (no music, no whooshes)
def voice(f, a, b):
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(a), "-t", str(b - a), "-i", os.path.join(SRC, f), "-ac", "1", "-ar", str(SR),
                        "-af", "highpass=f=80,afftdn=nf=-30", "-f", "f32le", "-"], capture_output=True, check=True)
    x = np.frombuffer(r.stdout, np.float32).copy(); n = int(0.03 * SR); x[:n] *= np.linspace(0, 1, n); x[-n:] *= np.linspace(1, 0, n); return x
rng = np.random.default_rng(5)
def env(n, a, d): tt = np.arange(n) / SR; return np.minimum(1, tt / max(a, 1e-4)) * np.exp(-tt / d)
def lp(x, fc): X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(X / np.sqrt(1 + (f / fc) ** 4), len(x))
def pop():
    n = int(0.08 * SR); tt = np.arange(n) / SR; f = 380 + 900 * (1 - np.exp(-tt / 0.015)); return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 0.022)
def click():
    n = int(0.03 * SR); x = rng.standard_normal(n); x = lp(x - lp(x, 2000), 7000) * env(n, 0.0002, 0.003); return x / (np.abs(x).max() + 1e-9)
def shutter():
    o = np.zeros(int(0.16 * SR))
    for t0, g in ((0.0, 1.0), (0.075, 0.7)):
        n = int(0.04 * SR); x = rng.standard_normal(n); x = lp(x - lp(x, 900), 5000) * env(n, 0.0003, 0.008); i = int(t0 * SR); o[i:i + n] += g * x / np.abs(x).max()
    return o
mix = np.zeros(int((DUR + 0.5) * SR))
def put(x, t, g=1.0): i = int(t * SR); mix[i:i + len(x)] += g * x[:len(mix) - i]
put(voice("IMG_2668.mov", *DRESS), SCN["dress"], 1.0)
put(voice("IMG_3742.mov", *PRAISE), PR_T, 1.6)
put(shutter(), 0.05, 0.08); put(pop(), 0.6, 0.08); put(pop(), 1.6, 0.07)
put(click(), SCN["bef1"], 0.07); put(pop(), SCN["bef1"] + 0.9, 0.07); put(click(), SCN["bef2"], 0.07); put(pop(), SCN["bef2"] + 0.9, 0.07)
put(shutter(), SCN["cmp1"], 0.07); put(pop(), SCN["cmp1"] + 0.6, 0.07); put(shutter(), SCN["cmp2"], 0.07); put(pop(), SCN["cmp2"] + 0.6, 0.07)
put(click(), SCN["dress"], 0.06); put(click(), SCN["res"], 0.06)
for k in ("c1", "c2", "fin"): put(shutter(), SCN[k], 0.06)
pk = np.abs(mix).max(); mix = mix / pk * 0.89 if pk > 0.89 else mix
import wave
with wave.open(os.path.join(PUB, "audio.wav"), "wb") as wf:
    wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes())
print("ok", DUR, json.dumps({k: round(v, 2) for k, v in SCN.items()}))
