# Patient voice change with kNN-VC (github.com/bshall/knn-vc, run with the user's approval).
# Only the patient's phrases (found by speaker ID vs her interview + burnt-in subtitles) are converted to the
# timbre of the reference video (ref.mp4); the surgeon and staff stay untouched. Needs knnvc_src/ and the
# WavLM-Large / prematch_g checkpoints in ~/.cache/torch/hub/checkpoints. Run from the working folder.
import sys, subprocess, numpy as np, torch, librosa
sys.path.insert(0, "knnvc_src")
from hubconf import knn_vc
SEGS = [(0.0, 2.2), (2.95, 3.45), (13.55, 15.05), (35.2, 38.25), (40.3, 43.45)]   # patient's phrases in target.mp4 (speaker ID + subtitles)
def load(f, sr):
    return np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i",f,"-ac","1","-ar",str(sr),"-f","f32le","-"],capture_output=True).stdout,np.float32).copy()
m = knn_vc(pretrained=True, prematched=True, device="cpu")
ref = torch.from_numpy(load("ref.mp4", 16000))[None]
match = m.get_matching_set([ref])
x = load("target.mp4", 16000); out = x.copy()
for a, b in SEGS:
    pa, pb = max(int((a - 0.15) * 16000), 0), int((b + 0.15) * 16000)
    src = librosa.effects.pitch_shift(x[pa:pb], sr=16000, n_steps=-2.5)   # her pitch down to the reference voice
    q = m.get_features(torch.from_numpy(src.astype(np.float32))[None])
    y = m.match(q, match, topk=8).numpy()
    y = y[: pb - pa]; y = np.pad(y, (0, pb - pa - len(y)))
    y *= (np.sqrt((x[pa:pb] ** 2).mean()) + 1e-6) / (np.sqrt((y ** 2).mean()) + 1e-6)
    w = np.ones(pb - pa, np.float32); f = int(0.04 * 16000); w[:f] = np.linspace(0, 1, f); w[-f:] = np.linspace(1, 0, f)
    out[pa:pb] = x[pa:pb] * (1 - w) + y * w
    print("converted", a, b, flush=True)
np.clip(out, -1, 1).astype(np.float32).tofile("new_audio.f32")
