# Reel «Бёдра и ягодицы» (hips)

A 34 s reel built on envy, desire and curiosity: the difference first, then the dressing reaction, then the result in motion.

```
python3 tools/prep_hips_motion.py <drive folder> <models dir> <pub dir>   # halves, photos, videos, timeline.json, audio.wav
ln -s <pub dir> motion/hips/public && cp <pub dir>/timeline.json motion/hips/src/gen/
npx remotion render src/index.ts Reel out.mp4 --gl=angle   # + Cover / Cover2 stills
```

* Collages as always: black cut-out, ПОСЛЕ on top, ДО below, centred, on one level (waistband / knees: the photos have no head).
* Nothing is cropped or darkened; no face is in frame (the dressing video hands over to the after video before she turns).
* No music: the two spoken moments plus quiet CapCut-style accents. Normalised to −14 LUFS after the render.
