# Reel «Жир убрали с талии. А куда его перенесли?»

Abdominoplasty, liposuction 360, the fat moved into the breasts and the buttocks; the result on the turntable and four ready-made collages.

1. `python3 tools/prep_lipomodel_motion.py <drive dir> <models dir> <sound pack dir> <pub dir>`: clips with her face blurred, the collages, the voice and `timeline.json`.
2. Link `public` to the pub dir and `node_modules` to an installed Remotion 4.0.290, then copy `<pub>/timeline.json` to `src/gen/timeline.json`.
3. Render with `npx remotion render src/index.ts Reel out.mp4` (`ReelClean`: the same without the headlines).
4. Mux the result with `<pub>/audio.wav` at −14 LUFS.

The cover is rendered with `npx remotion still src/index.ts Cover cover.jpg --image-format=jpeg`.
