"""Stories «Чуть не ушла с операционного стола»: the patient's voice disguised beyond recognition in the interview IMG_4771 —
pitch and formants lowered together (rubberband, ×0.72 ≈ −5.7 semitones, well below Anna Romanovna's voice too, the tempo kept: the lips and subtitles stay in sync);
only Anna Romanovna's own questions keep her voice (SURGEON, word-tight: a boundary right before the patient's reply falls on the
patient's side); everything else, every reply, interjection and murmur, is disguised.

usage: python3 voice_ds.py IN.MP4 OUT.MP4   (IN: the anonymised IMG_4771; the video stream is copied)
"""
import os, sys, subprocess, tempfile
import numpy as np

SR = 48000
SURGEON = [(0.40, 9.60), (9.70, 13.30), (51.90, 53.40), (54.10, 55.30), (131.10, 135.86), (154.45, 158.85), (224.00, 228.30),
           (259.50, 265.30), (271.75, 273.90), (281.95, 283.54), (285.02, 285.84), (323.45, 327.05), (341.25, 347.08),
           (365.75, 367.60), (398.40, 410.48)]                    # source seconds: only Anna Romanovna's own words, word-tight
FACTOR, XF = 0.72, 0.03


def pcm(src, filt=None):
    cmd = ["ffmpeg", "-v", "error", "-i", src] + (["-af", filt] if filt else []) + ["-ac", "2", "-ar", str(SR), "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).reshape(-1, 2)


def main(src, out):
    x = pcm(src); y = pcm(src, f"rubberband=pitch={FACTOR}:formant=shifted:pitchq=quality")
    n = min(len(x), len(y)); x, y = x[:n], y[:n]
    # rubberband's delay, if any: align the shifted track on the original by the envelope
    env = lambda a: np.abs(a[: SR * 60].mean(1)).reshape(-1, 480).mean(1)
    ex, ey = env(x), env(y); lag = int(np.argmax(np.correlate(ey - ey.mean(), ex - ex.mean(), "full")) - (len(ex) - 1))
    if lag: y = np.roll(y, -lag * 480, 0)
    print("lag (10 ms steps):", lag)
    m = np.ones(n, np.float32)                                      # everything disguised but her questions
    for a, b in SURGEON: m[int(a * SR):int(b * SR)] = 0
    k = int(XF * SR); m = np.maximum(m, np.convolve(m, np.ones(k) / k, "same"))[:, None]   # the fade inside her spans only
    z = x * (1 - m) + y * m * (np.abs(x).max() / max(1e-6, np.abs(y).max()))
    with tempfile.TemporaryDirectory() as td:
        raw = os.path.join(td, "a.f32"); z.astype(np.float32).tofile(raw)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", raw, "-map", "0:v",
                        "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", out], check=True)
    print("done", out)


if __name__ == "__main__":
    main(*sys.argv[1:3])
