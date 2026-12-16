# «Я год думала об операции» — reel

Remotion (+ @remotion/three) project for the patient-story reel: fast cuts, word-by-word headlines placed low (below the
chest, never over the face) or at the top of UI scenes, UI moments (chat, a week
strip, the choice cards, before/after wipes) and medical 3D scenes on plain navy (MakeHuman figure, CC0): the figure, then one calm camera glide to the spot, with round windows opened through skin, fat/gland
and muscle, labels on small navy plates and arrows — the breast losing volume, the hip dips, the implant under
the gland. Patient footage and photos untouched (own framing, nothing cut or blacked out): only the face and the tattoos blurred;
the interview with the whole head blurred, brand stickers on nipples in the operating-room shot; ends on before/after collages as always: cut out on black, neck to knees, ПОСЛЕ on top, ДО below, strictly centred and
aligned by the shoulders (tools/collage_halves.py, MediaPipe pose + selfie segmenter), any text on the seam.

Prepare the media (not in git: patient material), then render:

```
python3 tools/body_mh.py <mh base.obj> <makehuman targets dir> $PUB/body.json
D="<drive folder>/Сторис"   # prep also builds b58n/b59n with tools/body_clip.py
python3 tools/prep_mirror_motion.py "$D" <asr words.json> <yunet.onnx> $PUB <brand sticker rgba.png>
cd motion/mirror && ln -s $PUB public && mkdir -p src/gen && cp public/timeline.json src/gen/
node scripts/typeface.mjs public/fonts/bebas-neue-700-normal.woff src/gen/bebas.json "ДОПСЛЕ0123456789"
npx remotion render src/index.ts Reel out/reel.mp4 --gl=angle --concurrency=4 --crf=17
npx remotion still src/index.ts Cover out/cover.png --gl=angle
```

Audio: her voice only, with quiet CapCut-style accents (pops, clicks, a ding, a shutter, typing); no music, no whooshes.
