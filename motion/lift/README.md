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

5. Put the prepared voice mix on the picture in one encode (Remotion's own AAC pass leaves the voice ~50 ms behind the
   lips), at −14 LUFS (X = −14 minus the measured level of `<pub>/audio.wav`):

       ffmpeg -i out/reel.mp4 -i <pub>/audio.wav -map 0:v -map 1:a -c:v copy -af volume=XdB,alimiter=limit=0.89:level=false -c:a aac -b:a 192k -shortest out/Reels_lift.mp4

   Before step 3, blur her face on the marking clips and her body on the operating table (hand-checked keyframes):

       python3 tools/face_blur_keys.py tools/face_keys_lift.json IMG_9642 IMG_9642.MP4 <pub>/blur9642.mp4 0 31
       python3 tools/face_blur_keys.py tools/face_keys_lift.json IMG_9641 IMG_9641.MP4 <pub>/blur9641.mp4 0 19.4
       python3 tools/face_blur_keys.py tools/face_keys_lift.json IMG_9659 IMG_9659.MP4 <pub>/blur9659.mp4 0 22.6 40

Scenes: her voice over the surgeon's marking (hook) → the before video (the author's question) → «3 года спустя» and the
administrator's message (animation) → preparing for surgery → the surgeon on the asymmetric chest → the operating room
(«только подтяжка») → the check-up a year later («Объём груди устраивает вас?») → the clinic's three collages under her
answer → her advice → the closing question on the front collage. No music; quiet SFX from the brand pack.
Her face is blurred, the interview is a voice only; tattoos and voices are left as they are.

## Style version (composition `Style`)

The same voice timeline re-edited in the manner of the reference reels the author liked, in the surgeon's fonts and
colours: glass pills on top, a REC viewfinder on the hook, captions in short chunks with a pink marker on key words,
headlines built word by word, an italic script line, a light kinetic card for «3 года» and the administrator's message,
3D glass pills, a struck-out «импланты» → «только подтяжка», a numbered wave of the story, ДО/ПОСЛЕ rounded cards and a
logo end card. Build it with its own audio and timeline:

    STYLE=refs python3 tools/prep_lift_motion.py <dl> <sfx> <asr> <pub>   # writes <pub>/audio_style.wav, timeline_style.json
    cp <pub>/timeline_style.json motion/lift/src/gen/timeline.json
    npx remotion render src/index.ts Style out/style.mp4 --gl=angle --crf=17

then mux `<pub>/audio_style.wav` exactly as in step 5.
