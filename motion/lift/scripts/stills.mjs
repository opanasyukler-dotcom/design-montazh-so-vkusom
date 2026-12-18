// render chosen frames (seconds) as JPEGs: node scripts/stills.mjs <outdir> 1.5,3,... [composition id, default Reel]
import {bundle} from '@remotion/bundler';
import {renderStill, selectComposition} from '@remotion/renderer';
import path from 'path';
const [out, list, comp = 'Reel'] = process.argv.slice(2);
const browserExecutable = '/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell';
const serveUrl = await bundle({entryPoint: path.resolve('src/index.ts')});
const chromiumOptions = {gl: 'angle'};
const composition = await selectComposition({serveUrl, id: comp, browserExecutable, chromiumOptions});
for (const s of list.split(',')) {
  const frame = Math.round(parseFloat(s) * 30);
  await renderStill({serveUrl, composition, frame, output: path.join(out, `st_${s.padStart(5, '0')}.jpeg`), imageFormat: 'jpeg', jpegQuality: 85, browserExecutable, chromiumOptions});
  console.log('ok', s);
}
