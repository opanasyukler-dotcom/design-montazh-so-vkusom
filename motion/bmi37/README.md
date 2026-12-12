# Reels «ИМТ 37» — Remotion + React Three Fiber

1. Assets (kept out of git — patient images): `REEL_SRC=<dir> python3 tools/prep_bmi37_motion.py <pub>`,
   then `ln -s <pub> motion/bmi37/public`, copy `fonts/bebas-neue-700-normal.woff` and `fonts/Montserrat-VariableFont_wght.ttf` to `public/fonts/`.
2. `npm install`; `mkdir -p src/gen && cp public/timeline.json src/gen/ && node scripts/typeface.mjs public/fonts/bebas-neue-700-normal.woff src/gen/bebas.json "0123456789ИМТЭАПОРЕЦЯ≈+%"`.
3. Stills: `node scripts/stills.mjs <outdir> 1.5,6,12`; video:
   `npx remotion render src/index.ts Reel out.mp4 --browser-executable=<chrome-headless-shell> --gl=angle`.
