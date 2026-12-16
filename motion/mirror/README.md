# «Я год думала об операции» — reel

Remotion (+ @remotion/three) project for the patient-story reel: fast cuts, word-by-word headlines placed low (below the
chest, never over the face) or at the top of UI scenes, UI moments (chat, a week
strip, the choice cards, before/after wipes) and medical 3D scenes on plain navy (MakeHuman figure, CC0): the body from the neck to the knees with round windows opened through skin, fat/gland
and muscle, a magnified callout, labelled layers and arrows — the breast losing volume, the hip dips, the implant under
the gland. Patient footage: native framing (body clip with a black band over the face, shoulder tattoo blurred), the
interview with the whole head blurred, photos full screen from the chin down (ph_*) and aligned pairs for collages (pc_*), brand stickers on nipples in the operating-room shot; ends on before/after collages.

Prepare the media (not in git: patient material), then render:

```
python3 tools/body_mh.py <mh base.obj> <makehuman targets dir> $PUB/body.json
D="<drive folder>/Сторис"
python3 tools/body_clip.py "$D/IMG_6358.MOV" $PUB/b58n.mp4 0 21.7 0.055 915,200,55
python3 tools/body_clip.py "$D/IMG_6359.MOV" $PUB/b59n.mp4 13.5 24.5 0.175
python3 tools/prep_mirror_motion.py "$D" <asr words.json> <yunet.onnx> $PUB <brand sticker rgba.png>
cd motion/mirror && ln -s $PUB public && mkdir -p src/gen && cp public/timeline.json src/gen/
node scripts/typeface.mjs public/fonts/bebas-neue-700-normal.woff src/gen/bebas.json "ДОПСЛЕ0123456789"
npx remotion render src/index.ts Reel out/reel.mp4 --gl=angle --concurrency=4 --crf=17
npx remotion still src/index.ts Cover out/cover.png --gl=angle
```

Audio: her voice only, with quiet CapCut-style accents (pops, clicks, a ding, a shutter, typing); no music, no whooshes.
