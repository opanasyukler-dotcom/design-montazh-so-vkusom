"""Cut take 2 (IMG_1973) into the script phrases for the cosmetologist reel.

usage: python3 reel_cosmetologist_self_cut.py OUT_DIR
Writes OUT_DIR/fc.txt (ffmpeg filter for src1080.mov -> base.mov) and OUT_DIR/sections.json.
Cut points (seconds in IMG_1973) were set on a Whisper word-level transcript and checked by
transcribing the assembled voice: no clipped words, «Второе/Третье/Четвертое это» left out
as in the script. Voice is sped up 1.1x (pitch kept). The final phrase keeps ~1 s of tail.
"""
import json, os, sys
OUT = sys.argv[1]
SP = 1.1
SEGS = [("hook", 2.68, 6.70),     # Какие процедуры я делаю себе как врач-косметолог, и вот почему.
        ("10k", 7.00, 13.00),     # Я приняла уже более десяти тысяч пациентов и точно знаю…
        ("bio", 13.30, 19.54),    # Себе я делаю курс биоревитализации с пептидным комплексом…
        ("botox", 21.22, 26.88),  # Ботокс в верхней трети по показаниям…
        ("lum", 28.15, 33.15),    # Фототерапия на аппарате Lumecca…
        ("home", 34.64, 38.32),   # Грамотный домашний уход с активами, строго по показаниям.
        ("final", 38.62, 45.20)]  # Напиши мне «консультация»… + tail
v, a, t, starts = [], [], 0.0, {}
for i, (n, s, e) in enumerate(SEGS):
    v.append(f"[0:v]trim={s}:{e},setpts=PTS-STARTPTS[v{i}]")
    a.append(f"[0:a]atrim={s}:{e},asetpts=PTS-STARTPTS,afade=t=in:d=0.015,afade=t=out:st={e - s - 0.03:.3f}:d=0.03[a{i}]")
    starts[n] = (round(t / SP, 3), round((t + e - s) / SP, 3), s, e); t += e - s
cat = "".join(f"[v{i}][a{i}]" for i in range(len(SEGS)))
open(os.path.join(OUT, "fc.txt"), "w").write(";".join(v + a) + f";{cat}concat=n={len(SEGS)}:v=1:a=1[cv][ca];"
                                             f"[cv]setpts=PTS/{SP},fps=30[ov];[ca]atempo={SP}[oa]")
json.dump({"sections": starts}, open(os.path.join(OUT, "sections.json"), "w"), indent=1)
print(starts, round(t / SP, 3))
