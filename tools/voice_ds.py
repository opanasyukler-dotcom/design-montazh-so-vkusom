"""Stories «Чуть не ушла с операционного стола»: the patient's voice disguised beyond recognition in the interview IMG_4771 —
pitch and formants lowered together (rubberband, ×0.72 ≈ −5.7 semitones, well below Anna Romanovna's voice too, the tempo kept: the lips and subtitles stay in sync);
Anna Romanovna's questions keep her own voice. Who speaks when: by what is said (the questions are hers), checked against a voice
print (spectral shape + pitch) per word; an unclear short reply counts as the patient's.

usage: python3 voice_ds.py IN.MP4 OUT.MP4   (IN: the anonymised IMG_4771; the video stream is copied)
"""
import os, sys, subprocess, tempfile
import numpy as np

SR = 48000
PATIENT = [(13.3, 41.2), (265.4, 271.6), (276.8, 281.9), (283.6, 285.0), (285.88, 293.5), (327.1, 341.1), (347.1, 360.5),
           (367.5, 399.5)]                                       # source seconds; the rest (her questions, silence) as it is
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
    m = np.zeros(n, np.float32)
    for a, b in PATIENT: m[int(a * SR):int(b * SR)] = 1
    k = int(XF * SR); m = np.convolve(m, np.ones(k) / k, "same")[:, None]
    z = x * (1 - m) + y * m * (np.abs(x).max() / max(1e-6, np.abs(y).max()))
    with tempfile.TemporaryDirectory() as td:
        raw = os.path.join(td, "a.f32"); z.astype(np.float32).tofile(raw)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", raw, "-map", "0:v",
                        "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", out], check=True)
    print("done", out)


if __name__ == "__main__":
    main(*sys.argv[1:3])
