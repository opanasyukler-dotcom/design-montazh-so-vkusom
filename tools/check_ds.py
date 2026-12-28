"""Checks anon_ds.py: in every span of a clip, faces found by OpenCV (Haar frontal + profile, both ways) in the ORIGINAL frames must
lie under the blur mask (>= 0.9 over the middle half of the face box). Prints the uncovered detections (some are false alarms on the robe: look at them).

usage: python3 check_ds.py NORM_DIR 4771 [a b]
"""
import os, sys, subprocess, numpy as np, cv2
sys.argv, args = sys.argv[:1], sys.argv[1:]
import anon_ds as A  # noqa: E402
src = os.path.join(args[0], f"IMG_{args[1]}.MP4"); name = args[1]
spans = [tuple(map(float, args[2:4]))] if len(args) > 3 else A.K["spans"][name]
cas = [cv2.CascadeClassifier(cv2.data.haarcascades + f) for f in ("haarcascade_frontalface_default.xml", "haarcascade_profileface.xml")]
bad = 0
for a, b in spans:
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{a}", "-to", f"{b}", "-i", src, "-vf", "scale=540:960", "-f", "rawvideo",
                          "-pix_fmt", "gray", "-"], stdout=subprocess.PIPE)
    i = 0
    while True:
        buf = p.stdout.read(540 * 960)
        if len(buf) < 540 * 960: break
        t = a + i / 30; i += 1
        if i % 3: continue
        g = cv2.equalizeHist(np.frombuffer(buf, np.uint8).reshape(960, 540)); found = []
        for c in cas:
            found += list(c.detectMultiScale(g, 1.1, 6, minSize=(36, 36)))
        found += [(540 - x - w, y, w, h) for x, y, w, h in cas[1].detectMultiScale(cv2.flip(g, 1), 1.1, 6, minSize=(36, 36))]
        if not found: continue
        m = A.mask(name, t)
        for x, y, w, h in found:
            q = w // 4; cov = m[(y + q) * 2:(y + h - q) * 2, (x + q) * 2:(x + w - q) * 2].min()     # the middle of the face box
            if cov < 0.9: bad += 1; print(f"t={t:.2f} face box {x*2},{y*2},{w*2}x{h*2} min cover {cov:.2f}")
print("uncovered:", bad)
