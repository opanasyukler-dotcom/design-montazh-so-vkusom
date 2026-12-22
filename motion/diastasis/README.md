# Reel «Это не жир. Почему тогда выпирает живот?»

Diastasis and an umbilical hernia in a slim patient; abdominoplasty, the diastasis and the hernia sutured, liposuction; the result a year later.

1. `python3 tools/prep_diastasis_motion.py <drive dir> <models dir> <sound pack dir> <pub dir>`: clips with faces blurred, collage halves, the voice and `timeline.json`.
2. Link `public` to the pub dir and `node_modules` to an installed Remotion 4.0.290, then copy `<pub>/timeline.json` to `src/gen/timeline.json`.
3. Render with `npx remotion render src/index.ts Reel out.mp4`.
4. Mux the result with `<pub>/audio.wav` at −14 LUFS.

The cover is rendered with `npx remotion still src/index.ts Cover cover.jpg --image-format=jpeg`.
