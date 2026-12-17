# Reel: «На себя было жалко денег. Так прошло 3 года» — подтяжка груди без имплантов

Remotion project (1080×1920, 30 fps). Media is not in git (patient material).

1. Blur her face on the check-up video (the surgeon's face stays):

       python3 tools/face_blur_track.py <yunet.onnx> <drive>/IMG_5100.MP4 <pub>/blur5100.mp4 top 0-63.3

   (`tools/face_blur_track.py` is on the mirror-reel branch.)
2. Word timings: faster-whisper large-v3 JSONs of the clips (`<asr>/IMG_xxxx.json`).
3. Prepare the clips, the collages, the voice mix and the timeline:

       python3 tools/prep_lift_motion.py <drive dir> <sound pack dir> <asr dir> <pub>

4. Link `public` → `<pub>` (plus `fonts/`, `logo.png`), `node_modules` → an installed Remotion 4.0.290 project,
   copy `<pub>/timeline.json` to `src/gen/timeline.json`, then render:

       npx remotion render src/index.ts Reel out/reel.mp4 --gl=angle --crf=17
       npx remotion still  src/index.ts Cover out/cover.jpg --gl=angle --image-format=jpeg

Scenes: her voice over the surgeon's marking (hook) → the before video (the author's question) → «3 года спустя» and the
administrator's message (animation) → preparing for surgery → the surgeon on the asymmetric chest → the operating room
(«только подтяжка») → the check-up a year later («Объём груди устраивает вас?») → the clinic's three collages under her
answer → her advice → the closing question on the front collage. No music; quiet SFX from the brand pack.
Her face is blurred, the interview is a voice only; tattoos and voices are left as they are.
