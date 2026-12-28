"""Stories «Чуть не ушла с операционного стола»: three whole clips with subtitles only (no headlines, no other text).
- interview_full.mp4 — the whole ward interview IMG_4771 (anonymised by anon_ds.py, the patient's voice disguised by voice_ds.py):
  only the hesitations ("а-а", "э-э" — whisper leaves them out, so they sit in the gaps between words) and long pauses cut out:
  every gap longer than 0.45 s shrunk to 0.24 s; the words themselves all stay;
- surgeon_preop.mp4 — Anna Romanovna on the day of the operation telling what we will do (IMG_4638, pushed in: the patient at the
  left edge cropped off);
- or_result.mp4 — the result in the operating room (IMG_4519, the monitor with her ДО photos blurred).
The subtitles: the real words one at a time, over a light veil (white text on a white robe would not read).

usage: python3 full_ds.py UP_DIR OUT_DIR   (UP_DIR as for stories_ds.py)
"""
import os, sys
import numpy as np
sys.argv = sys.argv[:3]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stories_ds as D  # noqa: E402
from stories_ds import F, W, FPS, canvas, shade, done, render, words_in, speech, tighten, zoomed, ease, dur  # noqa: E402


def clean(name, a, b, gap=0.45, keep=0.24, pad=0.12):
    """[a, b] of `name` without the hesitations and long pauses between the words -> [(name, s0, s1)] on the 30 fps grid"""
    ws = [w for w in F.WORDS[name] if a <= w[0] < b]
    segs, s0 = [], max(a, ws[0][0] - pad)
    for w0, w1 in zip(ws, ws[1:]):
        if w1[0] - w0[1] > gap:
            segs.append((s0, w0[1] + keep / 2)); s0 = w1[0] - keep / 2
    segs.append((s0, min(b, ws[-1][1] + pad + 0.2)))
    q = lambda x: round(x * FPS) / FPS
    return [(name, q(x), q(y)) for x, y in segs if q(y) - q(x) >= 2 / FPS]


def veil(sy):
    im, dr = canvas(); shade(im, (-100, sy - 55, W + 100, sy + 55), 0.62, blur=55); return done(im)


SY = 1380                                                     # the subtitles: low, inside the safe area


def interview():
    segs = clean("4771", 0.0, 411.7)
    print("interview", round(dur(segs), 1), "s,", len(segs), "pieces")
    parts, cur = [], []                                        # rendered in parts of ~60 s (the subtitle cache stays small)
    for sg in segs:
        cur.append(sg)
        if dur(cur) > 60: parts.append(cur); cur = []
    if cur: parts.append(cur)
    names = []
    for i, p in enumerate(parts):
        nm = f"interview_part{i}.mp4"; names.append(os.path.join(F.OUT, nm));
        render(0, F.sync(p), speech(100 + i, p, fo=0.02), veil(SY), words_in(p), SY, name=nm)
    lst = os.path.join(F.TMP, "parts.txt"); open(lst, "w").write("".join(f"file '{n}'\n" for n in names))
    import subprocess
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", os.path.join(F.OUT, "interview_full.mp4")], check=True)
    for n in names: os.remove(n)
    print("done interview", round(dur(segs), 1))


def surgeon():
    a = tighten("4638", 0.75, 24.95, keep=0.45)
    gen = zoomed(F.sync(a), lambda i: (1.16 + 0.06 * ease(i / (dur(a) * FPS)), 620, 760))
    render(0, gen, speech(91, a), veil(SY), words_in(a), SY, name="surgeon_preop.mp4")


def operating_room():
    a = tighten("4519", 0.0, 22.45, keep=0.45)
    render(0, F.sync(a), speech(92, a), veil(SY), words_in(a), SY, name="or_result.mp4")


if __name__ == "__main__":
    if len(sys.argv) < 4: surgeon(); operating_room()
    interview()
