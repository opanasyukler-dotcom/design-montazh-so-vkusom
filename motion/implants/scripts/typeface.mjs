// font file -> three.js typeface JSON (the format FontLoader / drei Text3D read), like facetype.js
import fs from 'fs';
import opentype from 'opentype.js';
const [src, dst, chars] = process.argv.slice(2);
const font = opentype.loadSync(src);
const scale = (1000 * 100) / ((font.unitsPerEm || 2048) * 72);
const r = (v) => Math.round(v * scale);
const glyphs = {};
for (const ch of chars) {
  const g = font.charToGlyph(ch); let o = '';
  for (const c of g.path.commands) {
    if (c.type === 'M') o += `m ${r(c.x)} ${r(c.y)} `;
    else if (c.type === 'L') o += `l ${r(c.x)} ${r(c.y)} `;
    else if (c.type === 'Q') o += `q ${r(c.x)} ${r(c.y)} ${r(c.x1)} ${r(c.y1)} `;
    else if (c.type === 'C') o += `b ${r(c.x)} ${r(c.y)} ${r(c.x1)} ${r(c.y1)} ${r(c.x2)} ${r(c.y2)} `;
  }
  glyphs[ch] = {ha: r(g.advanceWidth), x_min: r(g.xMin || 0), x_max: r(g.xMax || 0), o};
}
const bb = font.tables.head;
fs.writeFileSync(dst, JSON.stringify({glyphs, familyName: font.names.fontFamily?.en || 'f', ascender: r(font.ascender), descender: r(font.descender),
  underlinePosition: 0, underlineThickness: 0, boundingBox: {yMin: r(bb.yMin), xMin: r(bb.xMin), yMax: r(bb.yMax), xMax: r(bb.xMax)}, resolution: 1000,
  original_font_information: {}, cssFontWeight: 'normal', cssFontStyle: 'normal'}));
console.log('glyphs', Object.keys(glyphs).length);
