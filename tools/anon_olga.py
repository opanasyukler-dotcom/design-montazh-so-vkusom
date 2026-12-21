"""Anonymise the clips of patient Ольга (abdominoplasty, stories_olga.py): the patient's head from the crown to the neck blurred.

o4383 interview: Haar-detected face, median-smoothed, keys every 0.2 s; o3082 / o4375 (ДО / ПОСЛЕ on the turntable, the frame
cuts at the chin or the nose): hand keys every second; o0191 (the surgeon's ДО examination): hand keys only where her chin is in
frame — the surgeon is not blurred. Nipples in o3082 / o0191 are already covered by the clinic's stickers.
Keys: anon_olga_keys.json (t, x, y, w, h). Uses anon_births.run.

usage: python3 anon_olga.py UP_DIR OUT_DIR [o4383 o3082 o4375 o0191]   (UP_DIR: IMG_NNNN.mp4 upright 1080x1920 30 fps)
"""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from anon_births import run  # noqa: E402

KEYS = json.load(open(os.path.join(HERE, "anon_olga_keys.json")))

if __name__ == "__main__":
    up, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True)
    for name in sys.argv[3:] or list(KEYS):
        run(os.path.join(up, "IMG_" + name[1:] + ".mp4"), os.path.join(out, name + ".mp4"), KEYS[name])
