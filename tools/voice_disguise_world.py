"""Make the patient's voice unrecognisable without copying anyone's voice: WORLD vocoder re-synthesis of her
phrases only, pitch lowered and the vocal-tract (formant) envelope warped, so timbre and pitch both change."""
import subprocess, numpy as np, pyworld as pw
SR = 48000
SEGS = [(0.0, 2.2), (2.95, 3.45), (13.55, 15.05), (35.2, 38.25), (40.3, 43.45)]
PITCH = 1.22      # ~ +3.4 semitones: a lighter, higher voice (lowering gave a rasp)
FORMANT = 1.12    # shorter vocal tract: a different, younger timbre
x = np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i","target.mp4","-ac","1","-ar",str(SR),"-f","f64le","-"],capture_output=True).stdout,np.float64).copy()
out = x.copy()
for a, b in SEGS:
    pa, pb = max(int((a - 0.1) * SR), 0), int((b + 0.1) * SR); seg = x[pa:pb]
    f0, t = pw.harvest(seg, SR, f0_floor=70, f0_ceil=600, frame_period=2.0)
    sp = pw.cheaptrick(seg, f0, t, SR); ap = pw.d4c(seg, f0, t, SR)
    n = sp.shape[1]; idx = np.arange(n); src = np.clip(idx * FORMANT, 0, n - 1)   # warp the envelope along frequency
    sp2 = np.array([np.interp(src, idx, r) for r in sp]); ap2 = np.where(f0[:, None] > 0, ap ** 1.6, ap)   # cleaner voiced sound: less breath noise = no rasp
    y = pw.synthesize(f0 * PITCH, sp2, ap2, SR, 2.0)[: pb - pa]; y = np.pad(y, (0, pb - pa - len(y)))
    y *= (np.sqrt((seg ** 2).mean()) + 1e-9) / (np.sqrt((y ** 2).mean()) + 1e-9)
    w = np.ones(pb - pa); f = int(0.03 * SR); w[:f] = np.linspace(0, 1, f); w[-f:] = np.linspace(1, 0, f)
    out[pa:pb] = seg * (1 - w) + y * w
    print("done", a, b, flush=True)
np.clip(out, -1, 1).astype(np.float32).tofile("disguised.f32")
