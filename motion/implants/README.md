# Reels «Импланты выбирает хирург» — Remotion + React Three Fiber

1. Assets (kept out of git — patient images): download the Drive folder, then
   `python3 tools/prep_implants_motion.py <drive dir> <words json of IMG_2041> <logo.png> <pub>` (the words: faster-whisper, word timestamps, `[[start, end, word], …]`),
   `ln -s <pub> motion/implants/public`, copy `fonts/bebas-neue-700-normal.woff` and `fonts/Montserrat-VariableFont_wght.ttf` to `public/fonts/`.
2. `npm install`; `mkdir -p src/gen && cp public/timeline.json src/gen/ && node scripts/typeface.mjs public/fonts/bebas-neue-700-normal.woff src/gen/bebas.json "ВЫХИРУГ"`.
3. Stills: `node scripts/stills.mjs <outdir> 1.5,6,12`; video:
   `npx remotion render src/index.ts Reel out.mp4 --browser-executable=<chrome-headless-shell> --gl=angle`;
   cover: `npx remotion still src/index.ts Cover cover.png --browser-executable=<chrome-headless-shell>`.

3D: the implants (a lathe dome; the anatomical one deformed into a teardrop), the torso in profile whose upper pole
morphs from full to smooth, the cut with the implant inside, the result collages on a turning ring, the ВЫ / ХИРУРГ tiles.

The torso: `python3 tools/torso_mh.py <makehuman base.obj> <makehuman/data/targets> public/torso.json` (MakeHuman base mesh and
targets, CC0, from github.com/makehumancommunity/makehuman): a young female body, the head and arms removed, the openings
capped, the nipples smoothed away; two breast states (smooth / full upper pole) as a morph target. In the cut scenes it turns
to «X-ray» (bluish see-through) with the implant inside.
