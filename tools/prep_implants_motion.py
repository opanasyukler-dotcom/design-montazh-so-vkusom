#!/usr/bin/env python3
"""Assets for the Remotion reel «Импланты выбирает хирург» (motion/implants).

From the Drive folder: IMG_2041.MOV (the surgeon's edited take, with burned-in subtitles low in the frame),
IMG_2037.MOV (an anatomical implant in hand), IMG_2038.MOV (a round implant squeezed), IMG_2569/2570/2571.JPG
(the result collages: after on top, before below; front, three-quarter, profile).

Writes to <pub>: surgeon_tl.mp4 (the take cut to the voice timeline, zoomed 1.32x from the top so the burned-in
subtitles fall out of the frame), anat.mp4 / round.mp4 (the implant shots, slowed from 100 fps), col_1..3.jpg
(the collages with ПОСЛЕ / ДО labels), timeline.json (scenes, keys, words), audio.wav (the voice only, a few
quiet chimes and clicks: no music, no whooshes), logo.png.

usage: python3 tools/prep_implants_motion.py <dir with the Drive files> <words json of IMG_2041> <logo.png> <pub dir>
"""
import os, sys, json, subprocess, wave, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

SRC, WORDS_JSON, LOGO, PUB = [os.path.abspath(a) for a in sys.argv[1:5]]
os.makedirs(PUB, exist_ok=True)
SR, FPS = 48000, 30
TAKE = os.path.join(SRC, "IMG_2041.MOV")
def run(*a): subprocess.run(list(a), check=True)

# ---- the voice: whole sentences of the take (source seconds) and where they start in the reel
#  P1 «Пациент выбирает, какую он форму груди хочет, но не импланты. Пациент ставит задачу. Хочет он верхний склон, ... более натуральный.»
#  P3 «Есть особенности у анатомических имплантов. Во-первых, это формообразующий имплант.»
#  P4 «Если пациентка опять же хочет более естественный вид внешний, ... тогда тоже выбираем анатомический имплант.»
#  P5 «Круглые же импланты, они помягче.»   P6 «Это тоже будет достаточно естественно, но всё-таки пуш-ап эффект будет немножко побольше.»
#  P7 «Поэтому ваша задача – прийти на консультацию и рассказать, ... а задача уже моя –»   P8 «выбрать уже, какой имплант ставить ... в вашем воображении, который вы подставляете.»
SPANS = [(7.38, 16.24), (21.12, 24.52), (39.32, 46.96), (72.04, 74.08), (85.56, 89.34), (90.50, 96.50), (98.12, 106.02)]
GAPS = [0.20, 0.32, 0.30, 0.34, 0.30, 2.4, 0.16]          # silence before each part; 2.4 s before P7: the result collages
PARTS, t = [], 0.0
for (a, b), g in zip(SPANS, GAPS):
    t += g; PARTS.append((a, b, round(t, 3))); t += b - a
VEND = t; DUR = round(VEND + 1.9, 2)

def src_t(x):
    """the take's time at reel time x: inside a part, its source; in a gap, the take keeps running from the part before"""
    s = PARTS[0][0] - PARTS[0][2]
    for a, b, t0 in PARTS:
        if x >= t0: s = a - t0
    return min(x + s, 106.2)                                 # the take's very last frames decode black: hold before them

FIX = {"пушапи": "пуш-ап", "push": "пуш", "все": "всё", "подставляете.": "представляете."}
raw = json.load(open(WORDS_JSON, encoding="utf-8"))
WORDS = []
for a, b, t0 in PARTS:
    for s, e, w in raw:
        if a - 0.05 <= s < b:
            w = w.strip()
            if w.startswith("-") and WORDS:                # «Во -первых», «push -up»: glued to the word before
                p = WORDS[-1]; WORDS[-1] = (p[0], round(e - a + t0, 3), p[2] + w); continue
            if w == "–" and WORDS:                              # a dash: kept on the word before
                p = WORDS[-1]; WORDS[-1] = (p[0], p[1], p[2] + " –"); continue
            WORDS.append((round(s - a + t0, 3), round(min(e, b) - a + t0, 3), FIX.get(w, w)))
# «какой он форму в груди» → «какую он форму груди»: the burned-in subtitles of the take read it so
WORDS[2] = (WORDS[2][0], WORDS[2][1], "какую")
WORDS = [w for i, w in enumerate(WORDS) if not (w[2] == "в" and i + 1 < len(WORDS) and WORDS[i + 1][2] == "груди")]
WORDS = [(a, b, "пуш-ап" if w == "пуш-up" else w) for a, b, w in WORDS]

def wt(word, n=0, after=0.0):
    k = [a for a, b, w in WORDS if w.lower().strip(",.?!– ") == word and a >= after]
    return k[n]
P = {f"p{i + 1}": PARTS[i][2] for i in range(len(PARTS))}
K = {"task": wt("пациент", 1), "verh": wt("верхний"), "vyr": wt("выраженный"), "nat": wt("натуральный"),
     "anat": wt("анатомических"), "form": wt("формообразующий"), "estv": wt("естественный"), "push1": wt("пуш-ап"),
     "anat2": wt("анатомический"), "kru": wt("круглые"), "myag": wt("помягче"), "push2": wt("пуш-ап", 1), "bolshe": wt("побольше"),
     "zad": wt("задача"), "kons": wt("консультацию"), "kart": wt("картинках"), "moya": wt("моя"), "vybr": wt("выбрать"),
     "met": wt("методику"), "rez": wt("результат", 0, P["p7"]), "voob": wt("воображении")}
# parts p1..p7 = P1, P3, P4, P5, P6, P7, P8
SCN = {"hook": 0.0, "task": K["task"] - 0.15, "anatv": P["p2"] - 0.15, "anat3d": K["form"] - 0.55, "surg2": K["estv"] - 0.6,
       "anatx": wt("внешний") + 0.3, "round": P["p4"] - 0.15, "roundx": P["p5"] - 0.15, "result": K["push2"] - 0.25,
       "surg3": P["p6"] + 0.6, "you": K["kart"] - 0.7, "doc": K["vybr"] - 0.2, "final": K["rez"] - 0.6, "end": VEND + 0.1}

# ---- the surgeon: the take cut to the timeline, scaled 1.32x from the top (the burned-in subtitles at y 1440+ leave the frame)
ZOOM = 1.32; ZW, ZH = int(round(1080 * ZOOM)) // 2 * 2, int(round(1920 * ZOOM)) // 2 * 2; X0 = (ZW - 1080) // 2
out = os.path.join(PUB, "surgeon_tl.mp4")
if not os.path.exists(out):
    cap = cv2.VideoCapture(TAKE); cur, frame = -1, None
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "1080x1920", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for i in range(int(round(DUR * FPS))):
        j = int(round(src_t(i / FPS) * cap.get(cv2.CAP_PROP_FPS)))
        if j < cur: cap.set(cv2.CAP_PROP_POS_FRAMES, j); cur = j - 1
        while cur < j:
            ok, f = cap.read()
            if not ok: break
            cur += 1; frame = f
        z = cv2.resize(frame, (ZW, ZH), interpolation=cv2.INTER_LANCZOS4)
        p.stdin.write(np.ascontiguousarray(z[:1920, X0:X0 + 1080]).tobytes())
    p.stdin.close(); p.wait()

# ---- the implants in hand, from 100 fps slowed 1.5x (ffmpeg applies the phone's rotation)
for name, f, ss, d in (("anat.mp4", "IMG_2037.MOV", 10.6, 3.2), ("round.mp4", "IMG_2038.MOV", 5.4, 3.6)):
    out = os.path.join(PUB, name)
    if not os.path.exists(out):
        run("ffmpeg", "-v", "error", "-y", "-ss", str(ss), "-t", str(d), "-i", os.path.join(SRC, f), "-an",
            "-vf", "setpts=1.5*PTS,fps=30,scale=1080:1920:flags=lanczos,eq=saturation=1.05", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", out)

# ---- the collages, with ПОСЛЕ (top) and ДО (bottom)
MONT = "/home/user/design-montazh-so-vkusom/fonts/Montserrat-VariableFont_wght.ttf"
for i, f in enumerate(("IMG_2569.JPG", "IMG_2570.JPG", "IMG_2571.JPG"), 1):
    im = Image.open(os.path.join(SRC, f)).convert("RGB").resize((1080, 1920), Image.LANCZOS); d = ImageDraw.Draw(im, "RGBA")
    ft = ImageFont.truetype(MONT, 46); ft.set_variation_by_axes([600])
    for txt, y in (("ПОСЛЕ", 40), ("ДО", 1000)):
        w = d.textlength(txt, font=ft); x = 1080 - 48 - w - 36
        d.rounded_rectangle([x, y, x + w + 72, y + 84], radius=42, fill=(0, 12, 40, 200), outline=(233, 197, 193, 220), width=3)
        d.text((x + 36, y + 42), txt, font=ft, fill=(255, 255, 255), anchor="lm")
    d.line([(0, 960), (1080, 960)], fill=(233, 197, 193, 255), width=4)
    im.save(os.path.join(PUB, f"col_{i}.jpg"), quality=93)
run("cp", LOGO, os.path.join(PUB, "logo.png"))

json.dump({"dur": DUR, "fps": FPS, "scenes": SCN, "keys": {**K, **P}, "vend": VEND,
           "words": [{"t": a, "e": b, "w": w} for a, b, w in WORDS]},
          open(os.path.join(PUB, "timeline.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# ---- sound: the voice, and a few quiet accents (no music, no whooshes: the client asked)
rng = np.random.default_rng(5)
def lp(x, fc): X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(X / np.sqrt(1 + (f / fc) ** 4), len(x))
def hp(x, fc): return x - lp(x, fc)
def env(n, a, d): tt = np.arange(n) / SR; return np.minimum(1, tt / max(a, 1e-4)) * np.exp(-tt / d)
def chime(f=2093, dur=1.6):
    n = int(dur * SR); tt = np.arange(n) / SR
    x = sum(a * np.sin(2 * np.pi * f * r * tt) * np.exp(-tt / d) for r, a, d in [(1, 1, 0.7), (2.0, 0.25, 0.35), (2.76, 0.18, 0.25)])
    return x * np.minimum(1, tt / 0.004) / 1.4
def click():
    n = int(0.035 * SR); x = lp(hp(rng.standard_normal(n), 1800), 6000) * env(n, 0.0003, 0.004); tt = np.arange(n) / SR
    return (x / (np.abs(x).max() + 1e-9) + 0.4 * np.sin(2 * np.pi * 1400 * tt) * env(n, 0.0005, 0.006)) / 1.4
def pop():
    n = int(0.09 * SR); tt = np.arange(n) / SR; f = 520 + 380 * np.exp(-tt / 0.012)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 0.03)

n = int(DUR * SR); vo = np.zeros(n); fx = np.zeros(n)
s48 = os.path.join(PUB, "..", "take48.wav")
if not os.path.exists(s48): run("ffmpeg", "-v", "error", "-y", "-i", TAKE, "-ac", "1", "-ar", str(SR), s48)
w = wave.open(s48); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64) / 32768
for a, b, t0 in PARTS:
    seg = x[int(a * SR):int(b * SR)].copy(); f = int(0.03 * SR); g = int((0.15 if b == SPANS[-1][1] else 0.03) * SR)
    seg[:f] *= np.linspace(0, 1, f); seg[-g:] *= np.linspace(1, 0, g)          # the last word dies away
    i = int(t0 * SR); vo[i:i + len(seg)] += seg[:n - i]
vo /= np.abs(vo).max()
def put(s, tt, g):
    i = int(tt * SR)
    if 0 <= i < n: fx[i:i + len(s)] += s[:n - i] * g
put(chime(1568, 1.8), 0.35, 0.035)
put(pop(), K["vyr"], 0.06); put(pop(), K["nat"], 0.06)
put(chime(2093, 1.4), SCN["anat3d"] + 0.2, 0.03)
put(click(), K["push1"] + 0.2, 0.05)
put(pop(), SCN["round"] + 0.3, 0.06)
for j in range(3): put(click(), SCN["result"] + 0.5 + j * 1.25, 0.05)
put(chime(1760, 1.4), SCN["you"] + 0.3, 0.03); put(chime(2349, 1.4), SCN["doc"] + 0.3, 0.03)
put(chime(1318, 2.2), SCN["end"] + 0.2, 0.035)
mix = vo.copy(); mix /= np.abs(mix).max() * 1.05          # the voice only: the client asked for no sound effects (the accents above are not mixed in)
rawf = os.path.join(PUB, "..", "imp_mix_raw.wav")
with wave.open(rawf, "w") as o:
    o.setnchannels(1); o.setsampwidth(2); o.setframerate(SR); o.writeframes((mix * 32767).astype(np.int16).tobytes())
run("ffmpeg", "-v", "error", "-y", "-i", rawf, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", str(SR), "-ac", "2", os.path.join(PUB, "audio.wav"))
print("ok", DUR, json.dumps({k: round(v, 2) for k, v in SCN.items()}, ensure_ascii=False))
