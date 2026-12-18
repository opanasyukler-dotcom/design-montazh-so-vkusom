# Reel: «Синдром водопада» — повторная подтяжка груди

Remotion project (1080×1920, 30 fps). Media is not in git.

1. Prepare media and the timeline (videos, blurred photos, before/after halves, voice + SFX mix):

       python3 tools/prep_waterfall_motion.py <materials> <models> <sfx pack> <body.json> <public dir>

2. Link `public` → `<public dir>`, `node_modules` → an installed Remotion 4.0.290 project,
   copy `<public dir>/timeline.json` to `src/gen/timeline.json`.
3. Render:

       npx remotion render src/index.ts Reel out/reel.mp4 --gl=angle --crf=17
       npx remotion still  src/index.ts Cover out/cover.jpg --gl=angle --image-format=jpeg

Scenes: hook (surgeon's waterfall gesture) → her story (voice over the before video) → 3D waterfall →
"why not just a new implant" card → measurement with big numbers → 3D lift → what was done (checklist) →
first reaction → three before/after collages (after on top) → final question.
No music; quiet SFX from the brand pack. Faces and tattoos are blurred, nothing is cropped.

The three collages are the author's own (after 8 days on top, «8 дней после операции» on the seam, before below), put into
`<public dir>` as `uc_front.jpg`, `uc_q.jpg`, `uc_side.jpg` (scaled to 1080×1920); the captions sit just above their seam text.
