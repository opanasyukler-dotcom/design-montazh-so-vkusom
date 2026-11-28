"""4 stories 9:16 'А вдруг после повторной операции станет ещё хуже?' (1080x1920, 30 fps).

Same look as the stories 'Хочу увеличить грудь…': three powder dots + bold caps Montserrat headline,
thin lines, static text straight on the footage with a soft dark halo and light gradients.
Every shot keeps its own synced sound; quotes were located with Whisper (sherpa-onnx), cuts sit in pauses.

usage: python3 stories_redo_breast.py WORK_DIR OUT_DIR [story numbers...]
WORK_DIR holds the source videos, clean/ (anonymised clips) and voice/ (synthesised patient lines)
"""
import os, sys, subprocess, tempfile
import numpy as np
from PIL import Image, ImageFilter

SRC, OUT = sys.argv[1:3]
ONLY = {int(a) for a in sys.argv[3:]}
TMP = tempfile.mkdtemp()
first = os.path.join(TMP, "f.png")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "1", "-i", os.path.join(SRC, "clean", "F.mp4"), "-frames:v", "1", first], check=True)
sys.argv = [sys.argv[0], first, TMP]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from surgeon_style import Slide, mont, POWDER, NAVY, DEEP, WHITE, S  # noqa: E402

W, H, FPS, X = 1080, 1920, 30, 78
BOLD, THIN = 700, 300

# shots: (file, from, to, keep sound, push_down px) — push_down moves the frame down so a face clears the headline
# Anonymised version: video comes from the cleaned clips (face blurred, nipples under the brand sticker,
# groin blurred — tools/anonymize_clip.py); the patient's own voice is removed and her lines are re-voiced
# with a soft synthetic female voice (Piper ru_RU-irina). The surgeon's voice stays original.
# shots: (clean clip, from, to, push_down px)   audio: (kind, file, from, to, place at s)
CLEAN = "clean/"; VOICE = "voice/"
STORIES = [
    dict(shots=[("A.mp4", 0, 4.0, 0), ("B.mp4", 0, 6.5, 330)],
         audio=[("tts", "p1.wav", None, None, 4.6)],
         head=["7 ЛЕТ НАЗАД ОНА", "СДЕЛАЛА ГРУДЬ.", "НО РЕЗУЛЬТАТ ПЕРЕСТАЛ", "ЕЁ УСТРАИВАТЬ…"],
         lines=[("Моя пациентка уже проходила через увеличение груди в другой клинике.", BOLD),
                ("Со временем форма изменилась, и она начала задумываться о повторной операции.", THIN)]),
    dict(shots=[("C.mp4", 0, 8.0, 0)],
         audio=[("orig", "IMG_3241.MP4", 25.0, 33.0, 0.0)],
         head=["ПОЧЕМУ ТАК", "ПРОИЗОШЛО?"], size=92,
         lines=[("Имплант располагается выше, а собственные ткани груди опустились.", BOLD),
                ("Также после предыдущей операции осталось очень короткое расстояние от ареолы до подгрудной складки.", THIN),
                ("Поэтому повторная коррекция требовала особенно тщательного планирования.", THIN)]),
    dict(shots=[("D.mp4", 0, 3.2, 0), ("E.mp4", 0, 5.2, 0)],
         audio=[("orig", "IMG_3281.MP4", 28.3, 35.1, 0.0), ("tts", "p3.wav", None, None, 6.72)],
         head=["А ВОТ И ПЕРВЫЙ", "РЕЗУЛЬТАТ"], size=92,
         lines=[("Выполнили повторную подтяжку груди, замену имплантов и абдоминопластику.", BOLD)],
         note="Это первые сутки после операции, восстановление ещё впереди."),
    dict(shots=[("F.mp4", 0, 12.1, 0)],
         audio=[("tts", "p4a.wav", None, None, 0.3), ("orig", "IMG_3309.MP4", 130.2, 131.75, 8.0), ("tts", "p4b.wav", None, None, 9.6)],
         head=[], lines=[], cta=True),
]


def wrap(text, f, width):
    out, line = [], ""
    for w in text.split():
        t = (line + " " + w).strip()
        if f.getlength(t) / S <= width or not line: line = t
        else: out.append(line); line = w
    return out + [line]


def overlay(st, path):
    sl = Slide(W, H, Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)))
    for i in range(3):
        cx = X + 6 + i * 24; sl.d.ellipse(((cx - 6) * S, 164 * S, (cx + 6) * S, 176 * S), fill=POWDER + (255,))
    if st["head"]:
        size = st.get("size", 76)
        while max(mont(size, BOLD).getlength(l) / S for l in st["head"]) > W - 2 * X - 20: size -= 2
        lh = int(size * 1.1)
        for i, r in enumerate(st["head"]): sl.text((X, 230 + i * lh), r, mont(size, BOLD), WHITE)
    rows = []
    for t, w in st.get("lines", []):
        f = mont(40 if w == BOLD else 38, w if w == BOLD else 400)
        rows += [(r, f) for r in wrap(t, f, W - 2 * X)] + [(None, 14)]
    note = st.get("note"); fn = mont(30, 400); nrows = wrap(note, fn, W - 2 * X) if note else []
    if st.get("cta"):
        # story 4: the message and the button sit in the lower half, under the patient's face
        hf = mont(44, BOLD); hrows = wrap("ЕСЛИ ВАС НЕ УСТРАИВАЕТ РЕЗУЛЬТАТ ПРЕДЫДУЩЕЙ ОПЕРАЦИИ, ЭТО ЕЩЁ НЕ ЗНАЧИТ, ЧТО НИЧЕГО НЕЛЬЗЯ ИЗМЕНИТЬ.", hf, W - 2 * X)
        bf = mont(34, 400); brows = wrap("На консультации я оценю состояние тканей, расположение имплантов и рубцов, расскажу, "
                                         "какие варианты повторной коррекции возможны в вашем случае.", bf, W - 2 * X)
        y = 1590 - 120 - 30 - len(brows) * 44 - 24 - len(hrows) * 52
        for r in hrows: sl.text((X, y), r, hf, WHITE); y += 52
        y += 24
        for r in brows: sl.text((X, y), r, bf, WHITE); y += 44
        y += 30
        bt = "Записаться на консультацию"; fb = mont(38, BOLD); bw = fb.getlength(bt) / S
        sl.rrect((W / 2 - bw / 2 - 50, y, W / 2 + bw / 2 + 50, y + 96), 48, POWDER)
        sl.text((W / 2, y + 48), bt, fb, NAVY, "mm")
    else:
        hgt = sum(14 if r is None else f.size / S * 1.3 for r, f in rows) + (14 + len(nrows) * 40 if nrows else 0)
        y = 1590 - hgt
        for r, f in rows:
            if r is None: y += 14; continue
            sl.text((X, y), r, f, WHITE); y += f.size / S * 1.3
        if nrows:
            y += 14
            for r in nrows: sl.text((X, y), r, fn, POWDER); y += 40
    im = sl.im.resize((W, H), Image.LANCZOS)
    a = im.split()[3].filter(ImageFilter.GaussianBlur(9)).point(lambda v: int(min(255, v * 2.0) * 0.7))
    halo = Image.new("RGBA", im.size, DEEP + (0,)); halo.putalpha(a)
    ys = np.arange(H, dtype=np.float32)
    top = np.clip(1 - ys / 820, 0, 1) ** 1.4 * (0.6 if st["head"] else 0.25)
    bot = np.clip((ys - 900) / (1600 - 900), 0, 1) ** 1.1 * 0.82
    arr = np.zeros((H, W, 4), np.uint8); arr[..., :3] = DEEP; arr[..., 3] = (np.maximum(top, bot) * 255)[:, None]
    base = Image.fromarray(arr, "RGBA"); base.alpha_composite(halo); base.alpha_composite(im)
    base.save(path)


def shot(fn, a, b, push, path):
    d = b - a
    if push:
        vf = (f"[0:v]scale={W}:{H}:flags=lanczos,split[p][q];[q]crop={W}:{push}:0:0,scale={W}:{push},gblur=sigma=40,"
              f"eq=brightness=-0.15[top];[p]pad={W}:{H + push}:0:{push}[pp];[pp][top]overlay=0:0,crop={W}:{H}:0:0,fps={FPS},setsar=1[v]")
    else:
        vf = f"[0:v]scale={W}:{H}:flags=lanczos,fps={FPS},setsar=1[v]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a}", "-t", f"{d}", "-i", os.path.join(SRC, CLEAN, fn),
                    "-filter_complex", vf, "-map", "[v]", "-an", "-t", f"{d}", "-c:v", "libx264", "-crf", "15", "-preset", "fast",
                    "-pix_fmt", "yuv420p", path], check=True)
    return d


def render(n, st):
    parts, dur = [], 0.0
    for j, s_ in enumerate(st["shots"]):
        p = os.path.join(TMP, f"s{n}_{j}.mp4"); dur += shot(*s_, p); parts.append(p)
    ov = os.path.join(TMP, f"ov{n}.png"); overlay(st, ov)
    k = len(parts); ins = sum((["-i", p] for p in parts), []) + ["-loop", "1", "-i", ov]
    fc = "".join(f"[{i}:v]" for i in range(k)) + f"concat=n={k}:v=1:a=0[cv];[cv][{k}:v]overlay=0:0:shortest=1,format=yuv420p[v];"
    labels = []
    for j, (kind, f, a, b, at) in enumerate(st["audio"]):
        idx = k + 1 + j
        if kind == "orig":
            ins += ["-ss", f"{a}", "-t", f"{b - a}", "-i", os.path.join(SRC, f)]
            chain = f"[{idx}:a]afade=in:d=0.05,afade=out:st={b - a - 0.1}:d=0.1"
        else:   # synthetic patient voice: soft, warm, a little air around it
            ins += ["-i", os.path.join(SRC, VOICE, f)]
            chain = (f"[{idx}:a]aresample=48000,highpass=f=90,lowpass=f=8500,equalizer=f=3000:t=q:w=1:g=-2,"
                     f"aecho=0.8:0.5:40:0.12,volume=1.6")
        fc += chain + f",aresample=48000,aformat=channel_layouts=stereo,adelay={int(at * 1000)}|{int(at * 1000)}[a{j}];"
        labels.append(f"[a{j}]")
    fc += "".join(labels) + f"amix=inputs={len(labels)}:normalize=0:duration=longest,apad,atrim=duration={dur}[a]"
    out = os.path.join(OUT, f"{n:02d}.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y"] + ins + ["-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-t", f"{dur}",
                    "-r", str(FPS), "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", out], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-sseof", "-0.5", "-i", out, "-frames:v", "1", "-q:v", "2",
                    os.path.join(OUT, f"{n:02d}_last.jpg")], check=True)
    print("done", n, round(dur, 2), flush=True)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for i, st in enumerate(STORIES, 1):
        if not ONLY or i in ONLY: render(i, st)
