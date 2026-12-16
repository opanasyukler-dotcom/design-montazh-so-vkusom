#!/usr/bin/env python3
"""Assets for the Remotion reel «Я год думала об операции» (motion/mirror): a patient after two births tells
her story (breast augmentation with implants + lipofilling of the buttocks).

Inputs (the Drive folder «Сторис»): IMG_1616.MP4 the interview, IMG_6358.MOV / IMG_6359.MOV the before videos,
IMG_6382 / 6395 / 6418.MP4 the operating room, IMG_63xx.heic before photos, IMG_15xx.JPG after photos (4.5 months).

Writes to <pub>:
  int.mp4     the interview 14.5-151 s with the patient's face blurred (tools/face_blur_track.py), 720x1280
  b58n.mp4, b59n.mp4  the before videos at their own framing, face and tattoos blurred (tools/body_clip.py)
  or82.mp4, or18.mp4, or82s.mp4  the operating room clips, 1080x1920 (or82s: the clinic's stickers on the nipples)
  ph_<view>_<before|after>.jpg  the whole photos, face and tattoos blurred
  timeline.json (scenes, keys, words), audio.wav (her voice and quiet CapCut-style accents: pops, clicks, a ding, a
  shutter, typing; no music, no whooshes)

usage: python3 tools/prep_mirror_motion.py <drive dir> <words json of IMG_1616> <yunet.onnx> <pub dir> <sticker.png>
"""
import os, sys, json, subprocess, wave, numpy as np, cv2
from PIL import Image, ImageOps
import pillow_heif
pillow_heif.register_heif_opener()

SRC, WORDS_JSON, YUNET, PUB, STICKER = [os.path.abspath(a) for a in sys.argv[1:6]]   # STICKER: the clinic's round sticker (RGBA png)
os.makedirs(PUB, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))
SR, FPS = 48000, 30
INT = os.path.join(SRC, "IMG_1616.MP4"); INT0 = 14.5
def run(*a): subprocess.run(list(a), check=True)

# ---- the voice: whole sentences; small inner cuts drop a «конечно», a «такая», an «обхаживала»
GROUPS = [  # (name, [(src a, src b), ...]) — the pieces of one sentence play back to back
    ("A", [(143.96, 150.25)]),                                     # Очень хотела видеть себя в зеркале такой, какой я раньше видела, с красивой грудью.
    ("B", [(15.10, 16.58), (17.86, 20.58)]),                       # После вторых родов, качество тела совершенно другое стало,
    ("C", [(20.60, 22.12), (22.50, 24.22), (24.74, 29.45, 1.6)]),      # грудь немножечко потеряла форму, и всегда меня беспокоила попа. У меня были такие ямки глубокие.
    ("D", [(39.62, 41.50), (47.88, 49.34), (50.24, 52.30)]),       # Смотрела, наверное, где-то полгода, потом с этой мыслью выхаживала, где-то год.
    ("E", [(55.36, 60.18), (60.26, 64.00)]),                       # Всё собралась, написала, говорю: наверное, надо, всё, я готова. И в течение недели мы всё организовали уже.
    ("F", [(115.68, 116.85), (117.30, 120.45), (120.62, 123.70)]), # Мы ещё думали, как сделать липофилинг или импланты. И всё-таки сделали импланты и не прогадали.
    ("G", [(101.34, 102.60), (104.10, 106.14), (106.18, 109.40)]), # Первые дни, конечно, думаю: а надо было, а надо было? А потом, как я всё легче стала, говорю: да, конечно, надо было.
    ("H", [(112.14, 115.20)]),                                     # Мне очень нравится сейчас грудь, как я хотела.
]
GAP = {"A": 0.2, "B": 0.35, "C": 0.25, "D": 1.3, "E": 0.3, "F": 1.0, "G": 2.8, "H": 0.3}   # pauses that let the 3D scenes and the first collage breathe
INNER = 0.06
PARTS, t = [], 0.0
for name, pieces in GROUPS:
    t += GAP[name]
    for i, pc in enumerate(pieces):
        a, b = pc[:2]
        if i: t += pc[2] if len(pc) > 2 else INNER                 # a third number: a longer pause before this piece (a 3D scene holds)
        PARTS.append((a, b, round(t, 3), name)); t += b - a
VEND = t; DUR = round(VEND + 5.6, 2)                               # the end card holds after the last words

FIX = {"видеться": "видеть себя", "попом.": "попа.", "яминки": "ямки", "немножечко": "немножечко", "все": "всё", "еще": "ещё",
       "все-таки": "всё-таки", "думаю,": "думаю:", "говорю,": "говорю:", "было.": "было?", "беспокоило": "беспокоила", "все,": "всё,"}
raw = json.load(open(WORDS_JSON, encoding="utf-8"))
WORDS = []
for a, b, t0, name in PARTS:
    for s, e, w in raw:
        if a - 0.04 <= s < b - 0.05:
            w = w.strip()
            if w.startswith("-") and WORDS: p = WORDS[-1]; WORDS[-1] = (p[0], round(min(e, b) - a + t0, 3), p[2] + w); continue
            WORDS.append((round(s - a + t0, 3), round(min(e, b) - a + t0, 3), FIX.get(w, w)))
WORDS = [(a, b, {"всё-таки": "всё-таки"}.get(w, w)) for a, b, w in WORDS]
# the punctuation of the cut sentences
def setw(i, w): WORDS[i] = (WORDS[i][0], WORDS[i][1], w)
for i, (a, b, w) in enumerate(WORDS):
    if w == "форму": setw(i, "форму,")
    if i == 0 or (WORDS[i][0] - WORDS[i - 1][1] > 0.25 and WORDS[i - 1][2][-1:] in ".?"): setw(i, WORDS[i][2][:1].upper() + WORDS[i][2][1:])
    if i and WORDS[i - 1][2].endswith(".") and w[:1].islower(): setw(i, w[:1].upper() + w[1:])   # a sentence starts
# «а надо было?» twice, then «да, конечно, надо было.»
idx = [i for i, x in enumerate(WORDS) if x[2].startswith("было")]
if idx: setw(idx[-1], "было.")
def wt(word, n=0, after=0.0):
    k = [a for a, b, w in WORDS if w.lower().strip(",.?!:– ") == word and a >= after]
    return k[n]
GS = {}
for a, b, t0, name in PARTS: GS.setdefault(name, t0)
K = {**{"g" + n: v for n, v in GS.items()}, "zerk": wt("зеркале"), "krasiv": wt("красивой"), "rodov": wt("родов"), "kach": wt("качество"),
     "grud": wt("грудь"), "poter": wt("потеряла"), "vseg": wt("всегда"), "popa": wt("попа"), "yamki": wt("ямки"),
     "polg": wt("полгода"), "mysl": wt("мыслью"), "god": wt("год"), "sobr": wt("собралась"), "napis": wt("написала"),
     "gotova": wt("готова"), "techen": wt("течение"), "nedeli": wt("недели"), "organ": wt("организовали"),
     "dumali": wt("думали"), "lipo": wt("липофилинг"), "impl": wt("импланты"), "sdelali": wt("сделали"), "progad": wt("прогадали"),
     "pervye": wt("первые"), "nado1": wt("надо"), "nado2": wt("надо", 1), "apotom": wt("потом", 0, GS["G"]), "da": wt("да"),
     "nado3": wt("надо", 2), "nrav": wt("нравится"), "hotela": wt("хотела", 0, GS["H"]), "vend": VEND}
SCN = {"hook": 0.0, "bv1": K["zerk"] + 0.45, "int1": GS["B"] - 0.1, "b59": K["kach"] + 0.2,
       "deflate": K["poter"] - 0.05, "backv": K["vseg"] - 0.1, "dips": K["yamki"] - 0.55,
       "int2": GS["D"] - 0.1, "fear": K["polg"] + 0.9, "chat": GS["E"] - 0.15, "week": K["techen"] - 0.25, "or82": K["organ"] + 0.35,
       "choice": GS["F"] - 0.15, "xray": K["sdelali"] - 0.2,
       "col0": K["progad"] + 1.5, "int3": GS["G"] - 0.1, "yes": K["apotom"] - 0.1,
       "res1": GS["H"] - 0.15, "res2": GS["H"] + 2.2, "res3": VEND + 1.2, "end": VEND + 3.4}

# ---- the interview with her face blurred
out = os.path.join(PUB, "int.mp4")
if not os.path.exists(out): run("env", "BLUR_HEAD=1", "python3", os.path.join(HERE, "face_blur_track.py"), YUNET, INT, out, "big", f"{INT0}-151.0")

# ---- the before videos, the top cut off (her chin and face), 1080x1920
def vclip(name, src, top, extra=""):
    o = os.path.join(PUB, name)
    if os.path.exists(o): return
    # the phone's 4K portrait -> 1080 wide; cut `top` of the height, scale back up to fill 1080x1920 (centre crop)
    h = 1920 * (1 - top); k = 1920 / h
    vf = f"scale=1080:1920,crop=1080:{int(h)}:0:{int(1920 * top)},scale={int(1080 * k) // 2 * 2}:1920:flags=lanczos,crop=1080:1920{extra}"
    run("ffmpeg", "-v", "error", "-y", "-i", os.path.join(SRC, src), "-an", "-vf", vf + ",fps=30", "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", o)
for n, f in (("or82.mp4", "IMG_6382.MP4"), ("or18.mp4", "IMG_6418.MP4")):
    vclip(n, f, 0.0, ",eq=brightness=0.03:saturation=1.05")

# ---- the photos as they are (all 9:16: the whole photo fills the screen, nothing cut, nothing blacked out);
#      only her face is blurred (generously, hair to chin) and her tattoos
PH = {"front_before": "IMG_6325.heic", "front_after": "IMG_1590.JPG", "q_before": "IMG_6332.heic", "q_after": "IMG_1593.JPG",
      "back_before": "IMG_6344.heic", "back_after": "IMG_1599.JPG", "side_after": "IMG_1595.JPG"}
# her face: (x, y, rx, ry) as fractions of the photo width / height (the backs show only her hair)
FACE = {"front_before": (0.48, 0.0, 0.16, 0.055), "front_after": (0.43, 0.025, 0.15, 0.075), "q_before": (0.47, 0.0, 0.16, 0.05),
        "q_after": (0.56, 0.10, 0.16, 0.095), "side_after": (0.54, 0.03, 0.16, 0.075)}
# her tattoos: (x, y, radius) as fractions of the photo width / height / width
TAT = {"front_before": [(0.72, 0.125, 0.06)], "front_after": [(0.71, 0.11, 0.05)],
       "back_before": [(0.645, 0.172, 0.095)], "back_after": [(0.64, 0.13, 0.085)]}
def soft_blur(src, cx, cy, rx, ry, sigma):
    bl = cv2.GaussianBlur(src, (0, 0), sigma)
    m = np.zeros(src.shape[:2], np.float32); cv2.ellipse(m, (int(cx), int(cy)), (int(rx), int(ry)), 0, 0, 360, 1, -1)
    m = np.clip(cv2.GaussianBlur(m, (0, 0), max(rx, ry) * 0.2) * 1.5, 0, 1)[..., None]
    return (src * (1 - m) + bl * m).astype(np.uint8)
for k, f in PH.items():
    o = os.path.join(PUB, f"ph_{k}.jpg")
    if os.path.exists(o): continue
    im = ImageOps.exif_transpose(Image.open(os.path.join(SRC, f))).convert("RGB").resize((1080, 1920), Image.LANCZOS)
    a = np.asarray(im)[:, :, ::-1].copy()
    for fx, fy, fr in TAT.get(k, []): a = soft_blur(a, fx * 1080, fy * 1920, fr * 1080, fr * 1080 * 1.15, fr * 1080 * 0.4)
    if k in FACE: fx, fy, rx, ry = FACE[k]; a = soft_blur(a, fx * 1080, fy * 1920, rx * 1080, ry * 1920, 38)
    cv2.imwrite(o, a, [cv2.IMWRITE_JPEG_QUALITY, 93])
# ---- the before/after collage halves (1080x960; ПОСЛЕ on top, ДО below), aligned by the shoulders: the shoulder line at
#      the same height and the shoulder-to-crotch length the same in both; the photo's own background carried out to the sides
LM = {"front_before": (0.062, 0.640, 0.50), "front_after": (0.092, 0.520, 0.50), "q_before": (0.060, 0.622, 0.50),
      "q_after": (0.185, 0.62, 0.55), "back_before": (0.080, 0.665, 0.50), "back_after": (0.060, 0.552, 0.50)}
HS, HT = 150, 640                                                  # the shoulders at y 150 of the half, the crotch 640 px lower
for k, (ys, yc, cx) in LM.items():
    o = os.path.join(PUB, f"hb_{k}.jpg")
    if os.path.exists(o): continue
    a = cv2.imread(os.path.join(PUB, f"ph_{k}.jpg"))
    sc = HT / ((yc - ys) * 1920)
    M = np.float32([[sc, 0, 540 - cx * 1080 * sc], [0, sc, HS - ys * 1920 * sc]])
    h = cv2.warpAffine(a, M, (1080, 960), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)
    # soften the carried-out background so its streaks do not show
    x0, x1 = 540 - cx * 1080 * sc, 540 + (1 - cx) * 1080 * sc
    xx = np.arange(1080, dtype=np.float32)[None, :, None]
    y0 = HS - ys * 1920 * sc; yy = np.arange(960, dtype=np.float32)[:, None, None]
    m = np.clip(np.minimum(xx - x0, x1 - xx) / 40 + 0.5, 0, 1) * np.clip((yy - y0) / 30 + 0.5, 0, 1)
    h = (h * m + cv2.GaussianBlur(h, (0, 0), 30) * (1 - m)).astype(np.uint8)
    cv2.imwrite(o, h, [cv2.IMWRITE_JPEG_QUALITY, 93])
# ---- the before videos at their own framing, the face blurred (tools/body_clip.py), the tattoos blurred
D = SRC
for o, args in (("b58n.mp4", ["IMG_6358.MOV", "0", "21.7", "0.075", "915,200,55"]),
                ("b59n.mp4", ["IMG_6359.MOV", "13.5", "24.5", "0.11", "2.5:812:288/4.0:832:280/5.0:840:280/6.0:820:280/7.0:800:282/8.0:760:300/9.0:680:300/10.0:660:300/11.0:600:300@60"])):
    if not os.path.exists(os.path.join(PUB, o)):
        run("python3", os.path.join(HERE, "body_clip.py"), os.path.join(D, args[0]), os.path.join(PUB, o), *args[1:])
# the operating-table clip: her nipples under the clinic's round stickers (tracked; the right one placed by hand)
o = os.path.join(PUB, "or82s.mp4")
if not os.path.exists(o):
    run("env", f"STICKER={STICKER}", "python3", os.path.join(HERE, "sticker_track.py"), os.path.join(PUB, "or82.mp4"), o, "2.0", "150,745,70",
        "0:840:730/0.4:810:740/0.8:800:780/1.2:850:820/1.6:950:920/2.0:1010:980@62")
run("cp", os.path.join(os.path.dirname(PUB), "pub_imp", "logo.png"), os.path.join(PUB, "logo.png")) if not os.path.exists(os.path.join(PUB, "logo.png")) else None

json.dump({"dur": DUR, "fps": FPS, "scenes": SCN, "keys": K, "vend": VEND, "int0": INT0,
           "parts": [{"a": a, "b": b, "t": t0} for a, b, t0, _ in PARTS],
           "words": [{"t": a, "e": b, "w": w} for a, b, w in WORDS]},
          open(os.path.join(PUB, "timeline.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# ---- sound: her voice; quiet CapCut-style accents (no music, no whooshes)
rng = np.random.default_rng(7)
def lp(x, fc): X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(X / np.sqrt(1 + (f / fc) ** 4), len(x))
def hp(x, fc): return x - lp(x, fc)
def env(n, a, d): tt = np.arange(n) / SR; return np.minimum(1, tt / max(a, 1e-4)) * np.exp(-tt / d)
def pop():                                                         # a bubble pop: a fast upward blip
    n = int(0.08 * SR); tt = np.arange(n) / SR; f = 380 + 900 * (1 - np.exp(-tt / 0.015))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 0.022)
def click():
    n = int(0.03 * SR); x = lp(hp(rng.standard_normal(n), 2000), 7000) * env(n, 0.0002, 0.003); tt = np.arange(n) / SR
    return (x / (np.abs(x).max() + 1e-9) + 0.5 * np.sin(2 * np.pi * 1800 * tt) * env(n, 0.0004, 0.005)) / 1.5
def ding(f=1760):                                                  # a bright notification ding
    n = int(1.1 * SR); tt = np.arange(n) / SR
    x = sum(a * np.sin(2 * np.pi * f * r * tt) * np.exp(-tt / d) for r, a, d in [(1, 1, 0.45), (2.0, 0.35, 0.25), (3.0, 0.15, 0.15)])
    return x * np.minimum(1, tt / 0.002) / 1.5
def shutter():                                                     # a camera shutter: two short clacks
    o = np.zeros(int(0.16 * SR))
    for t0, g in ((0.0, 1.0), (0.075, 0.7)):
        n = int(0.04 * SR); x = lp(hp(rng.standard_normal(n), 900), 5000) * env(n, 0.0003, 0.008); i = int(t0 * SR); o[i:i + n] += g * x / np.abs(x).max()
    return o
def typing(dur):                                                   # soft keyboard ticks
    o = np.zeros(int(dur * SR)); tt = 0.0
    while tt < dur - 0.05:
        c = click() * rng.uniform(0.5, 1.0); i = int(tt * SR); o[i:i + len(c)] += c[:len(o) - i]; tt += rng.uniform(0.07, 0.14)
    return o
def sent():                                                        # a message sent: a soft rising two-note bloop
    n = int(0.22 * SR); tt = np.arange(n) / SR; f = np.where(tt < 0.08, 700, 1050)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 0.07)

n = int(DUR * SR); vo = np.zeros(n); fx = np.zeros(n)
s48 = os.path.join(os.path.dirname(PUB), "int48.wav")
if not os.path.exists(s48): run("ffmpeg", "-v", "error", "-y", "-i", INT, "-ac", "1", "-ar", str(SR), s48)
w = wave.open(s48); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64) / 32768
for a, b, t0, _ in PARTS:
    seg = x[int(a * SR):int(b * SR)].copy(); f = int(0.025 * SR); seg[:f] *= np.linspace(0, 1, f); seg[-f:] *= np.linspace(1, 0, f)
    i = int(t0 * SR); vo[i:i + len(seg)] += seg[:n - i]
vo /= np.abs(vo).max()
def put(s, tt, g):
    i = int(tt * SR)
    if 0 <= i < n: fx[i:i + len(s)] += s[:n - i] * g
S = SCN
put(pop(), 0.15, 0.10); put(click(), S["bv1"], 0.07)
put(pop(), S["int1"] + 0.35, 0.08); put(click(), S["b59"], 0.07)
put(click(), S["backv"], 0.07); put(pop(), S["dips"] + 1.6, 0.07); put(pop(), S["deflate"] + 1.6, 0.07)
put(click(), K["polg"], 0.08); put(click(), K["god"], 0.08); put(pop(), S["fear"] + 0.3, 0.08)
put(typing(1.2), K["sobr"], 0.05); put(sent(), K["napis"] + 0.55, 0.09); put(typing(0.8), K["napis"] + 0.8, 0.05)
put(sent(), K["nado1"] - 0.05, 0.08); put(sent(), K["gotova"] + 0.45, 0.10)
for j in range(7): put(click(), S["week"] + 0.25 + j * 0.22, 0.06)
put(shutter(), S["or82"], 0.08)
put(pop(), S["choice"] + 0.3, 0.07); put(pop(), S["choice"] + 0.55, 0.07); put(ding(1760), K["impl"] + 0.15, 0.03)
put(pop(), S["xray"] + 1.5, 0.07); put(shutter(), S["col0"], 0.07)
put(pop(), K["nado2"], 0.06); put(ding(2349), K["da"], 0.035)
put(shutter(), S["res1"], 0.07); put(click(), S["res2"], 0.07); put(click(), S["res3"], 0.07); put(ding(1568), S["end"] + 0.2, 0.035)
mix = vo + fx; mix /= np.abs(mix).max() * 1.05
rawf = os.path.join(os.path.dirname(PUB), "mir_mix_raw.wav")
with wave.open(rawf, "w") as o:
    o.setnchannels(1); o.setsampwidth(2); o.setframerate(SR); o.writeframes((mix * 32767).astype(np.int16).tobytes())
run("ffmpeg", "-v", "error", "-y", "-i", rawf, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", str(SR), "-ac", "2", os.path.join(PUB, "audio.wav"))
print("ok", DUR, json.dumps({k: round(v, 2) for k, v in SCN.items()}, ensure_ascii=False))
