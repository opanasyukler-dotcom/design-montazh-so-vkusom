"""Anonymise the clips of the 'natural breast' patient (stories_natural_breast.py).

Her face is hidden everywhere (the ward interview IMG_2027 already comes blurred from the clinic):
hand-marked head centres (t from the clip start, x, y in px of the upright clip) -> strong head blur;
in the first dressing (IMG_7980) the side view of the breast 16.4-19.0 s gets the brand sticker on the nipple.
The dark-blue dressings of IMG_2022 cover the areolas already (the clinic's own collages show the same) and stay.

usage: python3 anon_natural.py UP_DIR OUT_DIR     (UP_DIR: upright cuts c7980/c2022a/c2022b/c1991.mp4)
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from anonymize_clip import clean  # noqa: E402

STICKER = os.path.join(HERE, "..", "assets", "brand_sticker.png")

# IMG_7980 0-20 s, 720x1280
H7980 = [(0.0, 307, 360), (0.5, 421, 360), (1.0, 427, 360), (1.5, 467, 360), (2.0, 493, 360), (2.5, 493, 373), (3.0, 480, 387),
         (3.5, 427, 400), (4.0, 427, 373), (4.5, 427, 387), (5.0, 480, 373), (5.5, 507, 373), (6.0, 493, 400), (6.5, 453, 427),
         (7.0, 413, 427), (7.5, 413, 427), (8.0, 373, 440), (8.5, 387, 440), (9.0, 387, 440), (9.5, 413, 440), (10.0, 440, 440),
         (10.5, 493, 427), (11.0, 573, 427), (11.5, 587, 427), (12.0, 613, 427), (12.5, 587, 400), (13.0, 533, 400),
         (13.5, 427, 400), (14.0, 373, 400), (14.5, 347, 400), (15.0, 347, 400), (15.5, 320, 400), (16.0, 293, 440),
         (16.5, 307, 440), (17.0, 293, 453), (17.5, 293, 467), (18.0, 293, 453), (18.5, 293, 453), (19.0, 293, 427),
         (19.5, 320, 427), (20.0, 320, 427)]
N7980 = [(16.4, 208, 650), (16.6, 225, 680), (16.8, 205, 685), (17.0, 190, 690), (17.2, 178, 690), (17.4, 180, 690),
         (17.6, 180, 685), (17.8, 178, 690), (18.0, 180, 690), (18.2, 185, 695), (18.4, 195, 690), (18.6, 205, 690),
         (18.8, 205, 690), (19.0, 195, 690)]
# IMG_2022 14.6-21.6 s (close-up) and 49.4-56.0 s (two-shot), 1080x1920
H2022A = [(0.0, 520, 220), (0.5, 520, 180), (1.0, 500, 160), (1.5, 500, 140), (2.0, 520, 180), (2.5, 500, 200), (3.0, 460, 180),
          (3.5, 400, 160), (4.0, 400, 200), (4.5, 440, 200), (5.0, 400, 180), (5.5, 420, 180), (6.0, 420, 200), (6.5, 420, 200),
          (7.0, 420, 200)]
H2022B = [(0.0, 100, 560), (0.5, 120, 560), (1.0, 120, 560), (1.5, 140, 560), (2.0, 160, 580), (2.5, 220, 580), (3.0, 220, 580),
          (3.5, 180, 580), (4.0, 220, 600), (4.5, 220, 600), (5.0, 200, 600), (5.5, 200, 600), (6.0, 140, 600), (6.5, 120, 600),
          (6.7, 120, 600)]
# IMG_1991 0-10 s: only the chin/lips come into the top of the frame while she adjusts the straps
H1991 = [(1.8, 525, 0), (2.5, 525, 25), (3.0, 545, 25), (3.5, 565, 50), (4.0, 535, 75), (4.5, 530, 75), (5.0, 525, 30),
         (5.5, 545, 0), (6.0, 540, 0), (6.5, 540, 0), (7.0, 530, 0), (7.4, 530, 0)]

JOBS = {
    "c7980": [("head_keys_vis", H7980, None, 200, 240), ("nipple_keys", N7980, None, 62, 62)],
    "c2022a": [("head_keys_vis", H2022A, None, 400, 500)],
    "c2022b": [("head_keys_vis", H2022B, None, 280, 350)],
    "c1991": [("head_keys_vis", H1991, None, 460, 400)],
}

if __name__ == "__main__":
    up, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True)
    only = set(sys.argv[3:])
    for name, objs in JOBS.items():
        if only and name not in only: continue
        clean(os.path.join(up, name + ".mp4"), 0, 30, objs, os.path.join(out, name + "_anon.mp4"), STICKER)
        print("done", name, flush=True)
