# «Я год думала об операции» — reel

Remotion (+ @remotion/three) project for the patient-story reel: fast cuts, kinetic headlines, UI moments (chat, a week
strip, the choice cards, before/after wipes) and 3D scenes with a realistic female figure (MakeHuman, CC0): the mirror,
the breast losing its shape, the hip dips, the implants in X-ray, lipofilling.

Prepare the media (not in git: patient material), then render:

```
python3 tools/body_mh.py <mh base.obj> <makehuman targets dir> $PUB/body.json
python3 tools/prep_mirror_motion.py "<drive folder>/Сторис" <asr words.json> <yunet.onnx> $PUB
python3 tools/sticker_track.py $PUB/or82.mp4 $PUB/or82s.mp4 2.0 150,745,70 "0:840:730/0.4:810:740/0.8:800:780/1.2:850:820/1.6:950:920/2.0:1010:980@62"
cd motion/mirror && ln -s $PUB public && mkdir -p src/gen && cp public/timeline.json src/gen/
node scripts/typeface.mjs public/fonts/bebas-neue-700-normal.woff src/gen/bebas.json "ДОПСЛЕ0123456789"
npx remotion render src/index.ts Reel out/reel.mp4 --gl=angle --concurrency=4 --crf=17
npx remotion still src/index.ts Cover out/cover.png --gl=angle
```

Audio: her voice only, with quiet CapCut-style accents (pops, clicks, a ding, a shutter, typing); no music, no whooshes.
