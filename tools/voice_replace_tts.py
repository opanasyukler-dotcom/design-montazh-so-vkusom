"""Replace the patient's phrases entirely with a different (synthetic) female voice: Piper ru_RU-irina.
Her original audio is muted on those phrases; each new line is fitted to the phrase length. Surgeon untouched."""
import wave, subprocess, numpy as np
from piper import PiperVoice, SynthesisConfig
SR = 48000
D = "../redo/tts/vits-piper-ru_RU-irina-medium/"
LINES = [(0.0, 2.2, "Красота, красота!"), (2.6, 3.7, "Живот."), (13.55, 15.05, "Ну, отличный размер."),
         (35.2, 38.7, "Ну, красота, да! И даже где шрамы, ну..."), (40.3, 43.45, "Я в шоке. Я в шоке!")]
v = PiperVoice.load(D + "ru_RU-irina-medium.onnx", config_path=D + "ru_RU-irina-medium.onnx.json")
x = np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i","target.mp4","-ac","1","-ar",str(SR),"-f","f32le","-"],capture_output=True).stdout,np.float32).copy()
out = x.copy()
for a, b, text in LINES:
    with wave.open("line.wav", "wb") as w: v.synthesize_wav(text, w, syn_config=SynthesisConfig(length_scale=1.0, noise_scale=0.6, noise_w_scale=0.7))
    n = wave.open("line.wav").getnframes() / 22050; d = b - a
    tempo = max(n / (d - 0.05), 0.8)                                     # fit into the phrase, never slower than 0.8x
    af = f"atempo={min(tempo, 2.0):.3f}" + (f",atempo={tempo / 2:.3f}" if tempo > 2 else "")
    y = np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i","line.wav","-af",f"{af},highpass=f=90","-ac","1","-ar",str(SR),"-f","f32le","-"],capture_output=True).stdout,np.float32)
    pa, pb = int(a * SR), int(b * SR); seg = x[pa:pb]
    y = y[: pb - pa]; y = np.pad(y, (0, pb - pa - len(y)))
    y *= (np.sqrt((seg ** 2).mean()) + 1e-6) / (np.sqrt((y[np.abs(y) > 1e-4] ** 2).mean()) + 1e-6) * 0.9
    w = np.ones(pb - pa, np.float32); f = int(0.03 * SR); w[:f] = np.linspace(0, 1, f); w[-f:] = np.linspace(1, 0, f)
    out[pa:pb] = seg * (1 - w) + y * w                                    # her own voice muted on this phrase
    print(f"{a}-{b} '{text}' tts {n:.2f}s tempo {tempo:.2f}", flush=True)
np.clip(out, -1, 1).astype(np.float32).tofile("replaced.f32")
