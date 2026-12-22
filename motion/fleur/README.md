# Reel «Минус 48 кг. А кожа осталась» — abdominoplasty fleur-de-lis (Remotion)

Assets: `python3 tools/prep_fleur_motion.py <drive dir> <sound pack dir> <pub dir>`, then link `public` to the pub dir,
`node_modules` to an installed copy, and copy `<pub>/timeline.json` to `src/gen/timeline.json`.

- `src/scenes3d.tsx` — the 3D scheme (MakeHuman base mesh, CC0): the torso after a big weight loss, the fleur-de-lis
  marking (the low transverse lens and the midline lens), the skin pulled down (the horizontal scar), then from the sides
  (the vertical scar), timed to the surgeon's words.
- `src/Reel.tsx` — the reel; `src/Cover.tsx` — the cover.

Render: `npx remotion render src/index.ts Reel out.mp4 --gl=angle`, then mux with `<pub>/audio.wav` at −14 LUFS.
