#!/usr/bin/env python3
"""Two reels on one patient (abdominoplasty + liposuction, a large skin-and-fat apron; the producer's brief):
  main    «Меня годами принимали за беременную» (55–65 s): the hook in the operating room, the apron, why she decided, why it is
          physiology, the operation, the trousers three weeks on, the before/after slider, the happiest woman.
  friend  «Ты мне теперь не подруга!» (40–45 s): the friend's joke, back to before, what was done, life after, side-by-side
          photos, the surgeon's «аппетит приходит во время операции».
Her face is blurred everywhere (tools/face_blur.py, YuNet): the brief's consent for her face is not confirmed. No music (the
standing rule); the message bubbles get a soft synthesized blip.

Writes into <pub>: v<NNNN>.mp4 (1080x1920, 30 fps, no audio; v_rew.mp4 the rewind), sl_<front|q|side>_<before|after>.jpg
(1080x1440, the original photos aligned by the shoulders, her face blurred), main.json/main.wav, friend.json/friend.wav
(timeline + voice per reel; copy one to src/gen/timeline.json before rendering it), cover_main.jpg, cover_friend.jpg.

usage: python3 tools/prep_belly_motion.py <drive dir> <models dir> <pub dir>   (run after tools/make_belly_clips.sh)
"""
import os, sys, json, subprocess, wave, numpy as np, cv2
SRC, MODELS, PUB = sys.argv[1:4]
HERE = os.path.dirname(os.path.abspath(__file__))
SR = 48000
def run(*a): subprocess.run(list(a), check=True)
F40, F78, F79, F35, F36 = "IMG_9040.mov", "IMG_9178.mov", "IMG_9179.mov", "IMG_9435.mov", "IMG_9436.mov"
# the clips (tools/face_blur.py): each file starts at this source second
VSRC = {"v9029.mp4": 0, "v9030.mp4": 0, "v9039.mp4": 0, "v9040.mp4": 0, "v9041.mp4": 0, "v9042.mp4": 0, "v9048.mp4": 0,
        "v9178.mp4": 28, "v9179.mp4": 36, "v9435.mp4": 22, "v9436.mp4": 0, "v_rew.mp4": 0}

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
_ENV = {}
def _env(f):
    """the clean voice's level, dB, in 20 ms windows every 5 ms, and its loud level"""
    if f not in _ENV:
        x = load_audio(clean(f)); hop, win = SR // 200, SR // 50
        e = np.array([np.sqrt(np.mean(x[i:i + win] ** 2)) for i in range(0, len(x) - win, hop)])
        e = 20 * np.log10(e + 1e-9); _ENV[f] = (e, np.percentile(e[e > -70], 95))
    return _ENV[f]
def snap(f, s, kind, lo, hi):
    """an edge moved into the pause next to it so no word is cut: an end forward (≤hi), a start back (≥lo); else the quietest spot"""
    e, ref = _env(f); q = ref - 32
    i0, i1 = int(max(lo, 0) * 200), int(hi * 200)
    idx = range(int(s * 200), i1) if kind == "end" else range(int(s * 200), i0, -1)
    for i in idx:
        if i + 2 < len(e) and e[i] < q and e[i + (1 if kind == "end" else -1)] < q: return i / 200 + (0.03 if kind == "end" else -0.03)
    seg = e[i0:i1]; return (i0 + int(np.argmin(seg))) / 200

def breathe(f, s, kind, room):
    """from an edge already in a pause, take more of that pause (up to room seconds) so a phrase dies away instead of stopping:
    walk on while it stays quiet, stop 60 ms short of the next sound"""
    e, ref = _env(f); q = ref - 30; i0 = int(s * 200); step = 1 if kind == "end" else -1
    n = 0
    while n < int(room * 200):
        i = i0 + step * (n + 12)                            # look 60 ms ahead
        if i < 0 or i >= len(e) or e[i] >= q: break
        n += 1
    return s + step * n / 200

class Reel:
    def __init__(s): s.P, s.FADE, s.T, s.L = [], {}, {}, []
    def piece(s, f, a, b, at, cuts=(), lo=None, hi=None, text=(), exact=False, fi=0.04, fo=0.25):
        """the phrase a..b heard from reel time at, (c0, c1) spans taken out; every edge in a pause; text: (a, b, who, words) caption lines"""
        if exact:   # edges set by hand on the word boundaries: whole sentences, never cut by a pause search in a noisy room
            t = at; edges = [a] + [v for c in cuts for v in c] + [b]
            for k in range(0, len(edges), 2):
                s.FADE[len(s.P)] = (fi if k == 0 else 0.03, fo if k + 2 == len(edges) else 0.03)
                s.P.append((f, round(edges[k], 3), round(edges[k + 1], 3), round(t, 3))); t += edges[k + 1] - edges[k]
            for la, lb, who, words in text: s.L.append((f, la, lb, who, words))
            return t
        a2 = snap(f, a, "start", lo if lo is not None else a - 0.3, a + 0.06); b2 = snap(f, b, "end", b - 0.06, hi if hi is not None else b + 0.3)
        a1, b1 = a2, b2
        a2 = max(a2 - 0.03, breathe(f, a2, "start", 0.14)) if lo is None else max(lo, breathe(f, a2, "start", 0.14))
        b2 = breathe(f, b2, "end", 0.32) if hi is None else min(max(hi, b2), breathe(f, b2, "end", 0.32))
        cs = []
        for c0, c1 in cuts:
            h = min(0.25, (c1 - c0) / 2); cs.append((snap(f, c0, "end", c0, c0 + h), snap(f, c1, "start", c1 - h, c1 + 0.06)))
        t = at - (a - a2); edges = [a2] + [v for c in cs for v in c] + [b2]
        for k in range(0, len(edges), 2):
            # a slow fade out at a phrase's end, but only over the pause taken after it: never over the last word
            fi = min(0.09, max(0.04, a1 - a2 + 0.04)); fo = min(0.26, max(0.07, b2 - b1 + 0.07))
            s.FADE[len(s.P)] = (fi if k == 0 else 0.03, fo if k + 2 == len(edges) else 0.03)
            s.P.append((f, round(edges[k], 3), round(edges[k + 1], 3), round(t, 3))); t += edges[k + 1] - edges[k]
        for la, lb, who, words in text: s.L.append((f, la, lb, who, words))
        return t
    def at(s, f, x):
        best = None
        for f_, a, b, t in s.P:
            if f_ != f: continue
            d = 0 if a <= x <= b else min(abs(x - a), abs(x - b))
            if best is None or d < best[0]: best = (d, round(t + min(max(x, a), b) - a, 3))
        if best is None or best[0] > 0.35: raise ValueError((f, x))
        return best[1]
    def write(s, name, dur, blips=()):
        n = int(dur * SR); vo = np.zeros(n)
        XS, GRP = [], []
        for k, (f, a, b, t) in enumerate(s.P):
            x = load_audio(clean(f), max(0, a - 0.02), b + 0.02)[int(min(a, 0.02) * SR):][:max(1, int((b - a) * SR))]
            fi, fo = (int(v * SR) for v in s.FADE[k]); x[:fi] *= np.linspace(0, 1, fi); x[-fo:] *= np.linspace(1, 0, fo)
            joined = k and abs(t - (s.P[k - 1][3] + s.P[k - 1][2] - s.P[k - 1][1])) < 2e-3
            GRP.append(GRP[-1] if joined else k); XS.append(x)
        G = {}
        for g in set(GRP):
            x = np.concatenate([XS[k] for k in range(len(XS)) if GRP[k] == g])
            r = np.sqrt(np.mean(x[:len(x) // 960 * 960].reshape(-1, 960) ** 2, 1)); G[g] = 0.1 / (np.sqrt(np.mean(np.sort(r)[-max(1, len(r) * 2 // 5):] ** 2)) + 1e-6)
        for k, (f, a, b, t) in enumerate(s.P):
            i = int(t * SR); x = XS[k] * G[GRP[k]]; vo[i:i + len(x)] += x[:n - i]
        vo = np.tanh(vo * 2.2) / 2.2
        # the message blip: two soft sine notes, quiet and dry
        def blip():
            tt = np.arange(int(0.07 * SR)) / SR; env = np.sin(np.pi * tt / tt[-1]) ** 2
            return np.concatenate([np.sin(2 * np.pi * 1046 * tt) * env, np.zeros(int(0.015 * SR)), np.sin(2 * np.pi * 1568 * tt) * env]) * 0.05
        for bt in blips:
            x = blip(); i = int(bt * SR); vo[i:i + len(x)] += x[:max(0, n - i)]
        vo /= max(1, np.abs(vo).max() / 0.95)
        tmp = os.path.join(PUB, name + ".raw.wav")
        with wave.open(tmp, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((vo * 32767).astype(np.int16).tobytes())
        run("ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ac", "2", "-ar", str(SR), os.path.join(PUB, name + ".wav")); os.remove(tmp)
        lines = sorted([{"t": s.at(f, a), "e": s.at(f, b), "who": w, "text": x} for f, a, b, w, x in s.L], key=lambda l: l["t"])
        json.dump({"kind": name, "audio": name + ".wav", "dur": dur, "fps": 30, "scenes": {k: round(v, 3) for k, v in s.T.items()}, "lines": lines, "src": VSRC,
                   "pieces": [{"f": f, "a": a, "b": b, "t": t} for f, a, b, t in s.P], "blips": list(blips)},
                  open(os.path.join(PUB, name + ".json"), "w"), ensure_ascii=False, indent=1)
        print(name, "ok", dur, {k: round(v, 2) for k, v in s.T.items()})

# ================================================================ REEL 1: «Меня годами принимали за беременную»
# every voice piece is a whole sentence, its edges on the word boundaries (exact), its end fading out in the silence after it
R = Reel(); T = R.T
T["hook"] = 0.0
e = R.piece(F79, 74.42, 78.3, 0.35, exact=True, fo=0.3, text=[(74.48, 77.98, "пациентка", "Мне говорили: думали, что я всё время в положении.")])
T["hook2"] = 1.5                                         # the surgeon, close
T["title"] = 1.7                                         # «Тяжело даже нагнуться, когда такой живот» убираю его за одну операцию:
# her story, one run: «Эта проблема беспокоит меня много лет. Как мне говорили, что у меня кожа не эластичная, и четверо родов…»
T["apron"] = e + 0.4                                     # the before clip: she lifts the apron
e = R.piece(F78, 31.16, 43.62, T["apron"] + 0.2, exact=True, fo=0.3,
            text=[(31.18, 34.0, "пациентка", "Эта проблема беспокоит меня много лет."), (34.78, 37.54, "", "Как мне говорили, у меня кожа не эластичная,"),
                  (37.54, 41.2, "", "и четверо родов, и постоянные диеты, похудение,"), (41.2, 43.28, "", "а живот не уходил.")])
T["iv"] = R.at(F78, 34.6)                                # the interview
T["dyn"] = R.at(F78, 37.5)                               # before frames: «4 РОДОВ», «ГОДЫ ДИЕТ И ПОХУДЕНИЙ», «А ЖИВОТ НЕ УХОДИЛ»
T["n4"], T["ndiet"], T["nbelly"] = R.at(F78, 37.78), R.at(F78, 39.92), R.at(F78, 42.02)
# the surgeon, one sentence, with a breath added at its last comma so the movements can be seen
T["why"] = e + 0.5
e = R.piece(F40, 0.0, 19.56, T["why"], cuts=[(0.96, 1.74)], exact=True, fi=0.02, fo=0.04,
            text=[(0.0, 4.36, "хирург", "У нас сегодня пациентка с большим животом,"), (4.36, 7.84, "", "она, кстати, не такая полная, именно весь жир собрался на животе."),
                  (7.84, 10.42, "", "Вот этот фартук будем убирать и избавлять человека"), (10.42, 13.44, "", "от тяжёлых, можно сказать, мук,"),
                  (13.44, 15.88, "", "потому что это уже даже не красота, а физиология:"), (15.9, 19.5, "", "человеку трудно нагнуться, ходить и вообще что-то делать,")])
T["bend"] = R.at(F40, 7.84)                              # she bends: «вот этот фартук»
T["m3d"] = R.at(F40, 9.95)                               # the apron as a neutral 3D profile
T["why2"] = R.at(F40, 13.44)                             # the surgeon again: not beauty, physiology
T["moves"] = R.at(F40, 15.9) - 0.1                       # the movements: bend, walk, sit
T["mv1"] = T["moves"] + 0.2; T["mv2"] = T["mv1"] + 2.5; T["mv3"] = T["mv2"] + 2.5   # 2.5 s a movement: time to see it
T["op"] = T["mv3"] + 1.6                                 # the operation, on «поэтому постараемся облегчить ей жизнь»
e = R.piece(F40, 19.56, 23.36, T["op"] + 0.2, exact=True, fi=0.04, fo=0.25, text=[(19.62, 23.16, "", "поэтому постараемся облегчить ей жизнь.")])
T["lamp"], T["mark"] = T["op"] + 1.6, T["op"] + 3.1
T["zones"] = max(e + 0.2, T["mark"] + 1.6)               # 01 АБДОМИНОПЛАСТИКА, 02 ЛИПОСАКЦИЯ on the 3D torso
T["pants"] = T["zones"] + 5.0                            # three weeks on, the trousers: the whole sentence, «прила-» out
e = R.piece(F35, 58.33, 72.0, T["pants"] + 0.15, cuts=[(62.66, 62.83)], exact=True, fi=0.03, fo=0.28,
            text=[(58.32, 61.26, "пациентка", "Эти брюки были очень сильно мне в обтяг,"), (61.26, 65.42, "", "и приходилось прикладывать много усилий,"),
                  (65.42, 67.88, "", "чтобы застегнуть, и ходить практически не дышать,"), (67.88, 69.42, "", "сидеть некомфортно."),
                  (69.42, 71.68, "", "А сейчас вот это всё, конечно, свободно.")])
T["then"] = R.at(F35, 66.52)
T["loose"] = R.at(F35, 69.42); T["now"] = R.at(F35, 70.5)
T["res"] = e + 0.4                                       # the slider, three angles
e = R.piece(F79, 37.90, 42.6, T["res"] + 0.6, exact=True, fo=0.35, text=[(37.96, 41.94, "", "Подхожу к зеркалу, смотрюсь, и мне пока даже не верится, что это я.")])
# the end, as she said it, in one run: «Я просто вот живу теперь и радуюсь. Я могу сказать…»
e2 = R.piece(F35, 80.70, 88.75, e + 1.2, exact=True, fi=0.04, fo=0.3,
             text=[(80.76, 83.64, "", "Я просто вот живу теперь и радуюсь."), (83.84, 88.38, "", "Я могу сказать, что я самая счастливая женщина, наверное, из всех женщин на свете.")])
T["fin"] = R.at(F35, 83.84) - 0.1
for i, k in enumerate(("sl1", "sl2", "sl3")): T[k] = T["res"] + i * (T["fin"] - T["res"]) / 3
R.write("main", round(e2 + 0.9, 2), blips=(0.3, 1.05))        # it ends on her words

# ================================================================ REEL 2: «Ты мне теперь не подруга!»
R = Reel(); T = R.T
T["hook"] = 0.0
e = R.piece(F36, 11.98, 21.40, 0.3, hi=21.75, text=[(11.98, 15.0, "пациентка", "Одна подруга сказала: «Ты мне теперь не подруга!"),
            (15.06, 19.72, "", "Мы вместе с животами ходили, а теперь ты такая стройная, красивая."), (19.74, 21.4, "", "Я как тут буду на фоне тебя?»")])
T["msg"] = R.at(F36, 13.36); T["p1"] = R.at(F36, 15.06); T["p2"] = R.at(F36, 17.52); T["zoom"] = R.at(F36, 19.74)
T["rew"] = e + 0.25                                      # the rewind
T["before"] = T["rew"] + 0.7                             # «ДО ОПЕРАЦИИ»
e = R.piece(F78, 37.78, 43.28, T["before"] + 0.3, lo=37.7, text=[(37.78, 41.2, "", "Четверо родов, постоянные диеты, похудение,"), (41.2, 43.28, "", "а живот не уходил.")])
T["a1"], T["a2"], T["a3"] = R.at(F78, 37.78), R.at(F78, 39.92), R.at(F78, 42.16)
T["before2"] = R.at(F78, 40.6)
T["op"] = e + 0.35
e = R.piece(F40, 19.62, 23.16, T["op"], lo=19.56, text=[(19.62, 23.16, "хирург", "Поэтому постараемся облегчить ей жизнь.")])
T["lamp"] = R.at(F40, 21.26)
T["scheme"] = e + 0.1
T["work"] = T["scheme"] + 4.0
e = R.piece(F35, 24.95, 28.08, T["work"] + 0.25, lo=24.9, hi=28.1, text=[(24.66, 28.08, "пациентка", "Через две недели после операции я вышла на работу.")])
T["loose"] = e + 0.3
e = R.piece(F35, 69.56, 71.68, T["loose"] + 0.1, lo=69.56, text=[(69.56, 71.68, "", "А сейчас всё свободно.")])
T["res"] = e + 0.4
for i, k in enumerate(("sb1", "sb2", "sb3")): T[k] = T["res"] + i * 3.2
e = R.piece(F35, 80.76, 83.64, T["res"] + 1.6, text=[(80.76, 83.64, "", "Я просто вот живу теперь и радуюсь.")])
T["fin"] = max(T["res"] + 9.6, e + 0.3)
e = R.piece(F36, 42.80, 47.54, T["fin"] + 0.2, lo=42.76, text=[(42.8, 47.54, "пациентка", "А мне не нравятся мои руки, ну и заодно, наверное, грудь.")])
e = R.piece(F36, 58.0, 59.95, e + 0.15, lo=57.95, hi=59.98, text=[(58.14, 59.72, "хирург", "Видите, как аппетит приходит во время операции!")])
T["q"] = e + 0.2
R.write("friend", round(T["q"] + 3.2, 2), blips=(R.at(F36, 13.36) - 0.15,))

# ================================================================ photos: the original before/after pairs, aligned, her face blurred
def strong_blur(img, cx, cy, rx, ry):
    h, w = img.shape[:2]
    sm = cv2.resize(cv2.resize(img, (w // 18, h // 18), interpolation=cv2.INTER_AREA), (w, h), interpolation=cv2.INTER_LINEAR)
    sm = cv2.GaussianBlur(sm, (0, 0), 14)
    m = np.zeros((h, w), np.float32); cv2.ellipse(m, (int(cx), int(cy)), (int(rx), int(ry)), 0, 0, 360, 1, -1)
    m = cv2.GaussianBlur(m, (0, 0), 8)[..., None]
    return (img * (1 - m) + sm * m).astype(np.uint8)
def photo(fn):
    from PIL import Image, ImageOps
    import pillow_heif; pillow_heif.register_heif_opener()
    im = np.array(ImageOps.exif_transpose(Image.open(os.path.join(SRC, fn))).convert("RGB"))[..., ::-1]
    return cv2.resize(im, (1080, 1440), interpolation=cv2.INTER_AREA)
#        angle: before, after, the after photo's (scale, dx, dy) onto the before one, the face (cx, cy, rx, ry)
PAIRS = {"front": ("IMG_9019.JPG", "IMG_3335.HEIC", (1.06, -68, 0), (515, 10, 300, 170)),
         "q":     ("IMG_9025.JPG", "IMG_3336.HEIC", (1.0, 27, 0), (650, 10, 310, 180)),
         "side":  ("IMG_9028.JPG", "IMG_3337.HEIC", (1.0, 147, 135), (620, 110, 290, 260))}
for k, (fb, fa, (s, dx, dy), face) in PAIRS.items():
    for which, fn in (("before", fb), ("after", fa)):
        o = os.path.join(PUB, f"sl_{k}_{which}.jpg")
        if os.path.exists(o): continue
        im = photo(fn)
        if which == "after":
            cx = 540; M = np.float32([[s, 0, cx - cx * s + dx], [0, s, dy]])
            im = cv2.warpAffine(im, M, (1080, 1440), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        cv2.imwrite(o, strong_blur(strong_blur(im, *face), face[0], face[1], face[2] * 0.8, face[3] * 0.8), [cv2.IMWRITE_JPEG_QUALITY, 95])
# the rewind: her before clip run backwards, fast
if not os.path.exists(os.path.join(PUB, "v_rew.mp4")) and os.path.exists(os.path.join(PUB, "v9030.mp4")):
    run("ffmpeg", "-v", "error", "-y", "-ss", "6", "-t", "8", "-i", os.path.join(PUB, "v9030.mp4"), "-vf", "reverse,setpts=0.12*PTS,fps=30",
        "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", os.path.join(PUB, "v_rew.mp4"))
for o, f, t in (("cover_main.jpg", "v9040.mp4", 6.0), ("cover_friend.jpg", "v9436.mp4", 14.0)):
    if not os.path.exists(os.path.join(PUB, o)) and os.path.exists(os.path.join(PUB, f)): run("ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", os.path.join(PUB, f), "-frames:v", "1", "-q:v", "2", os.path.join(PUB, o))
print("ok")
