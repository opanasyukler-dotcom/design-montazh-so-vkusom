"""Cut segments from a phone video, blur ONE tracked face (the patient) and write a clean intermediate clip.

usage: [BLUR_HEAD=1] python3 face_blur_track.py MODEL.onnx SRC OUT pick a0-b0 [a1-b1 ...]
  pick: "top" = start from the highest face in the first frame (standing patient next to a seated doctor),
        "big" = start from the largest face.
Segments are joined in order; audio is cut the same way.  Missed detections hold the last box.
"""
import subprocess, sys, json
import numpy as np, cv2

MODEL, SRC, OUT, PICK = sys.argv[1:5]
SEGS = [tuple(map(float, s.split("-"))) for s in sys.argv[5:]]
import os
HEAD = os.environ.get('BLUR_HEAD') == '1'                         # BLUR_HEAD=1: blur the whole head, crown to neck


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate",
                        "-of", "json", path], capture_output=True, text=True)
    s = json.loads(r.stdout)["streams"][0]; n, d = map(int, s["r_frame_rate"].split("/"))
    return s["width"], s["height"], n / d


w, h, fps = probe(SRC)
det = cv2.FaceDetectorYN.create(MODEL, "", (w, h), 0.6, 0.3, 50)
tmp_v = OUT + ".v.mp4"
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", f"{fps}",
                        "-i", "-", "-c:v", "libx264", "-crf", "14", "-preset", "fast", "-pix_fmt", "yuv420p", tmp_v], stdin=subprocess.PIPE)
prev = None; misses = 0
for a, b in SEGS:
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(a), "-t", str(b - a), "-i", SRC, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                           stdout=subprocess.PIPE)
    while True:
        buf = dec.stdout.read(w * h * 3)
        if len(buf) < w * h * 3: break
        fr = np.frombuffer(buf, np.uint8).reshape(h, w, 3).copy()
        _, faces = det.detect(fr)
        boxes = [] if faces is None else [f[:4] for f in faces]
        if boxes:
            if prev is None:
                prev = min(boxes, key=lambda bx: bx[1]) if PICK == "top" else max(boxes, key=lambda bx: bx[2] * bx[3])
            else:
                c = np.array([prev[0] + prev[2] / 2, prev[1] + prev[3] / 2])
                best = min(boxes, key=lambda bx: np.linalg.norm(np.array([bx[0] + bx[2] / 2, bx[1] + bx[3] / 2]) - c))
                dist = np.linalg.norm(np.array([best[0] + best[2] / 2, best[1] + best[3] / 2]) - c)
                if dist < max(prev[2], prev[3]) * 1.6 or misses > 20:
                    prev = 0.5 * np.array(prev) + 0.5 * np.array(best); misses = 0
                else:
                    misses += 1
        else:
            misses += 1
        if prev is not None:
            x, y, bw, bh = prev
            if HEAD:                                                      # the whole head: from the crown to the neck
                cx, cy = x + bw / 2, y + bh * 0.42
                ax, ay = bw * 0.95, bh * 1.25
            else:
                cx, cy = x + bw / 2, y + bh / 2.1
                ax, ay = bw * 0.62, bh * 0.82                             # the face itself, not the whole head
            R = int(max(ax, ay) * 1.9)                                    # room for a long soft edge
            x0, y0, x1, y1 = max(int(cx - R), 0), max(int(cy - R), 0), min(int(cx + R), w), min(int(cy + R), h)
            if x1 > x0 and y1 > y0:
                roi = fr[y0:y1, x0:x1].astype(np.float32)
                small = cv2.resize(roi, (10, 10), interpolation=cv2.INTER_AREA)
                bl = cv2.GaussianBlur(cv2.resize(small, (x1 - x0, y1 - y0), interpolation=cv2.INTER_CUBIC), (0, 0), max(6, bw / 7))
                m = np.zeros((y1 - y0, x1 - x0), np.float32)
                cv2.ellipse(m, (int(cx - x0), int(cy - y0)), (int(ax), int(ay)), 0, 0, 360, 1, -1)
                m = cv2.GaussianBlur(m, (0, 0), max(4, bw * 0.16))[..., None]     # soft border, no visible edge
                m = np.clip(m * 1.35, 0, 1)
                fr[y0:y1, x0:x1] = (roi * (1 - m) + bl * m).astype(np.uint8)
        enc.stdin.write(fr.tobytes())
    dec.stdout.close(); dec.wait()
enc.stdin.close(); enc.wait()
# audio cut the same way
parts = "".join(f"[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS[a{i}];" for i, (a, b) in enumerate(SEGS))
parts += "".join(f"[a{i}]" for i in range(len(SEGS))) + f"concat=n={len(SEGS)}:v=0:a=1[a]"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp_v, "-i", SRC, "-filter_complex", parts.replace("[0:a]", "[1:a]"),
                "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", OUT], check=True)
subprocess.run(["rm", "-f", tmp_v]); print("wrote", OUT)
