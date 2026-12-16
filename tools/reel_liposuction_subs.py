"""Liposuction clip: cut pauses / «а» / «ну» / «вот», burn thin Montserrat subtitles (bottom centre).

usage: python3 tools/reel_liposuction_subs.py SRC.mov OUT.mp4 [WORDS.json]
WORDS.json = word timestamps from faster-whisper large-v3 (tools/liposuction_words.json);
cut points were refined with a wav2vec2 CTC pass and the loudness envelope.
"""
import json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC, OUT = sys.argv[1], sys.argv[2]
WORDS = sys.argv[3] if len(sys.argv) > 3 else os.path.join(HERE, "liposuction_words.json")

# kept source ranges (seconds). Everything between them is a pause or a filler.
KEEP = [(0.60, 6.32),    # начинаем липосакцию. канюли я использую достаточно тоненькие, поэтому, когда пациенты переживают,
                         # cut: pause + «а-а» 6.32-7.39
        (7.39, 10.60),   # как будут неровности, такими канюлями получить неровности,
                         # cut: «ну / э» 10.60-10.98
        (10.98, 12.22),  # практически нереально.
                         # cut: long pause + «вот» + pause 12.22-14.98
        (14.98, 21.78),  # зато попадает сюда достаточно мелкий жир, который потом легко вводить. это очень важно, особенно для лица и для груди.
                         # cut: pause 21.78-23.56
        (23.56, 25.82),  # жир у нас идёт жёлтенький, хорошенький,
                         # cut: pause 25.82-26.60
        (26.60, 27.70)]  # бескровный.   (the rest is silence; «продолжение следует» was an ASR hallucination)
DROP = {"а", "ну", "вот", "продолжение", "следует"}
FIX = {"конюлю": "канюли", "конюлями": "канюлями", "идет": "идёт", "желтенький": "жёлтенький"}
FADE = 0.012  # tiny audio fades at every cut: no clicks


def out_time(t):
    acc = 0.0
    for a, b in KEEP:
        if t < a: return acc
        if t <= b: return acc + t - a
        acc += b - a
    return acc


def font():
    from fontTools.ttLib import TTFont
    from fontTools.varLib.instancer import instantiateVariableFont
    d = tempfile.mkdtemp(); f = instantiateVariableFont(TTFont(os.path.join(ROOT, "fonts/Montserrat-VariableFont_wght.ttf")), {"wght": 300})
    for r in f["name"].names:
        if r.nameID in (1, 4, 16): r.string = "Montserrat Sub"
        elif r.nameID in (2, 17): r.string = "Regular"
        elif r.nameID == 6: r.string = "MontserratSub"
    f["OS/2"].usWeightClass = 400; f.save(os.path.join(d, "MontserratSub.ttf")); return d


def seg_of(s, e):                                   # the kept range a word overlaps most (None = cut word)
    best, ov = None, 0.0
    for a, b in KEEP:
        o = min(b, e) - max(a, s)
        if o > ov: best, ov = (a, b), o
    return best if ov >= 0.12 or (ov > 0 and ov >= 0.5 * (e - s)) else None


def phrases():
    ws = []
    for w in json.load(open(WORDS)):
        raw = w["w"].strip(); key = raw.lower().strip(".,!?…")
        g = seg_of(w["s"], w["e"])
        if key in DROP or g is None: continue
        end = raw.endswith((".", "!", "?", "…", ","))
        core = raw.lower().strip(".,!?…"); txt = FIX.get(core, core)
        ws.append([out_time(max(w["s"], g[0])), out_time(min(w["e"], g[1])), txt, end])
    out, cur = [], []
    for w in ws:                                     # 1-3 words per line, <= 22 chars, break after , and .
        if cur and (len(" ".join(x[2] for x in cur + [w])) > 22 or len(cur) == 3): out.append(cur); cur = []
        cur.append(w)
        if w[3]: out.append(cur); cur = []
    if cur: out.append(cur)
    res = []
    for i, p in enumerate(out):
        a = p[0][0]; b = out[i + 1][0][0] if i + 1 < len(out) else p[-1][1] + 0.5
        res.append((a, b, " ".join(x[2] for x in p)))
    return res


def ts(t): return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def ass(path):
    hdr = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,Montserrat Sub,66,&H00FFFFFF,&H00FFFFFF,&H64000000,&H8C000000,0,0,0,0,100,100,1,0,1,1.2,2.5,2,80,80,330,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    with open(path, "w") as f:
        f.write(hdr)
        for a, b, t in phrases():
            f.write(f"Dialogue: 0,{ts(a)},{ts(b)},Sub,,0,0,0,,{{\\blur0.8\\fad(60,40)}}{t}\n")


if __name__ == "__main__":
    tmp = tempfile.mkdtemp(); sub = os.path.join(tmp, "subs.ass"); ass(sub); fd = font()
    fc, parts = [], []
    for i, (a, b) in enumerate(KEEP):
        fc.append(f"[0:v]trim={a}:{b},setpts=PTS-STARTPTS[v{i}]")
        fc.append(f"[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS,afade=t=in:d={FADE},afade=t=out:st={b - a - FADE:.3f}:d={FADE}[a{i}]")
        parts.append(f"[v{i}][a{i}]")
    fc.append(f"{''.join(parts)}concat=n={len(KEEP)}:v=1:a=1[vc][ac]")
    fc.append(f"[vc]scale=1080:1920:flags=lanczos,subtitles='{sub}':fontsdir='{fd}'[vo]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", SRC, "-filter_complex", ";".join(fc), "-map", "[vo]", "-map", "[ac]",
                    "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p", "-r", "30",
                    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", OUT], check=True)
    print(open(sub).read().split("[Events]")[1])
