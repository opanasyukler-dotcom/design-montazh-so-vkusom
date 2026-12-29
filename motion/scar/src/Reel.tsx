import React, {useEffect, useState} from 'react';
import {AbsoluteFill, Audio, Freeze, Img, OffthreadVideo, Sequence, continueRender, delayRender, staticFile, useCurrentFrame} from 'remotion';
import {AUDIO, BEBAS, DUR, FPS, LINES, MONT, NAVY, NAVY2, PIECES, PINK, S, WHITE, clamp, eo, io, lerp, spr, win} from './lib';
import {Words} from './ui';
import {Abdo3D, BodyData, Layers3D, buildBody} from './scenes3d';

/* Reel «Новая операция уберёт старый рубец?»: the surgeon in camera (in her room; cut out in a corner over the other shots),
   the patient (her face blurred), the old scar on her photo, a timeline, the layers of the wall in 3D, the tablet, the abdominoplasty in 3D,
   three scar types, the question at the end. No music, no sound effects. */

/* ------------------------------------------------------------------ the brand: fonts, the mark, the 3D body */
export const Logo: React.FC = () => (
  <div style={{position: 'absolute', left: 390, top: 1545, width: 300, height: 60, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 12, opacity: 0.92}}>
    <div style={{width: 40, height: 40, borderRadius: 20, border: `2px solid ${WHITE}`, display: 'flex', alignItems: 'center', justifyContent: 'center', boxSizing: 'border-box',
      fontFamily: MONT, fontWeight: 300, fontSize: 22, color: WHITE, lineHeight: 1}}>A</div>
    <div style={{fontFamily: MONT, fontWeight: 300, fontSize: 30, letterSpacing: 0.5, color: WHITE, whiteSpace: 'nowrap', lineHeight: 1}}>ANNA TVAURI</div>
  </div>
);
export const Fonts: React.FC = () => {
  const [h] = useState(() => delayRender('fonts'));
  useEffect(() => {
    const css = `@font-face{font-family:'${BEBAS}';src:url('${staticFile('fonts/bebas-neue-700-normal.woff')}') format('woff');}
      @font-face{font-family:'${MONT}';src:url('${staticFile('fonts/Montserrat-VariableFont_wght.ttf')}') format('truetype');font-weight:100 900;font-style:normal;}`;
    const st = document.createElement('style'); st.innerHTML = css; document.head.appendChild(st);
    Promise.all([document.fonts.load(`80px ${BEBAS}`), document.fonts.load(`300 40px ${MONT}`), document.fonts.load(`600 40px ${MONT}`)]).then(() => continueRender(h));
  }, []);
  return null;
};
const useBody = () => {
  const [d, set] = useState<BodyData | null>(null);
  const [h] = useState(() => delayRender('body'));
  useEffect(() => { fetch(staticFile('body.json')).then((r) => r.json()).then((j) => { set(buildBody(j)); continueRender(h); }); }, []);
  return d;
};

/* ------------------------------------------------------------------ scenes, clips */
const LAYERS = ['hook', 'photo', 'girl', 'girl2', 'story', 'scar', 'why', 'layers', 'tab', 'abdo', 'you'];
/** which source file each clip shows (its voice pieces keep its lips in sync) */
const SRCF: Record<string, string> = {'f768.mp4': '768EC74F-78A4-49DE-868F-52814922D811.MP4', 'f768cut.webm': '768EC74F-78A4-49DE-868F-52814922D811.MP4', 'v4581.mp4': 'IMG_4581.MP4'};
const SC: Record<string, number> = {...S};
/** the voice ends here: after it, the surgeon is held on her last frame (no lips moving without sound) */
const VEND = Math.max(...PIECES.map((p) => p.t + p.b - p.a));
const ORDER = Object.entries(SC).filter(([k]) => LAYERS.includes(k)).sort((a, b) => a[1] - b[1]);
function end(name: string) { const i = ORDER.findIndex(([n]) => n === name); return i + 1 < ORDER.length ? ORDER[i + 1][1] : DUR; }
type Tr = 'cut' | 'zoom' | 'slide' | 'fade' | 'up' | 'out';
const Layer: React.FC<{t: number; a: number; b: number; tr?: Tr; drift?: number; children: React.ReactNode}> = ({t, a, b, tr = 'cut', drift = 0.04, children}) => {
  if (t < a || t >= b + 0.5) return null;
  const p = io(t, a, 0.42), q = eo(t, a, 0.45);
  let style: React.CSSProperties = {};
  if (tr === 'fade') style = {opacity: io(t, a, 0.5)};
  if (tr === 'zoom') style = {transform: `scale(${lerp(1.3, 1, q)})`, opacity: clamp(p * 2.2)};
  if (tr === 'out') style = {transform: `scale(${lerp(0.7, 1, q)})`, opacity: clamp(p * 2.2)};
  if (tr === 'slide') style = {transform: `translateX(${lerp(100, 0, q)}%)`};
  if (tr === 'up') style = {transform: `translateY(${lerp(100, 0, q)}%)`};
  return <AbsoluteFill style={style}><AbsoluteFill style={{transform: `scale(${lerp(1.0, 1 + drift, clamp((t - a) / Math.max(1, b - a)))})`}}>{children}</AbsoluteFill></AbsoluteFill>;
};
const Clip: React.FC<{file: string; a: number; from: number; dur?: number; style?: React.CSSProperties; transparent?: boolean}> = ({file, a, from, dur, style, transparent}) => (
  <Sequence from={Math.round(a * FPS)} durationInFrames={dur ? Math.round(dur * FPS) + 1 : undefined} layout="none">
    <OffthreadVideo src={staticFile(file)} muted transparent={transparent} startFrom={Math.max(0, Math.round(from * FPS))}
      style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 1920, ...style, ...(MIR.on && PEOPLE.includes(file) ? {scale: '-1 1'} : {})}} />
  </Sequence>
);
/** the mirror version: only the videos of the people turn left to right (the patient, the tablet scene, the surgeon); the text, the 3D, the graphics stay */
const MIR = {on: false};
const PEOPLE = ['v0312.mp4', 'v4581.mp4'];
/** the surgeon talking (her selfie video flipped back, so the print on her shirt reads), her lips in sync with the voice over [a, b): one clip per voice piece */
const Talk: React.FC<{file: string; a: number; b: number; style?: React.CSSProperties; transparent?: boolean}> = ({file, a, b, style, transparent}) => {
  const ps = PIECES.filter((p) => p.f === SRCF[file]).sort((x, y) => x.t - y.t), cuts = [a, ...ps.map((p) => p.t).filter((x) => x > a && x < b), b];
  return <>{cuts.slice(0, -1).map((s, i) => {
    const e = cuts[i + 1], p = ps.find((q) => s < q.t + (q.b - q.a) - 0.01) ?? ps[ps.length - 1];
    return <Clip key={i} file={file} a={s} from={p.a + (s - p.t)} dur={e - s} style={{transform: MIR.on ? 'none' : 'scaleX(-1)', ...style}} transparent={transparent} />;
  })}</>;
};
/** a clip pushed in on a point */
const Push: React.FC<{t: number; a: number; b: number; s0?: number; s1?: number; ox?: string; oy?: string; children: React.ReactNode}> = ({t, a, b, s0 = 1, s1 = 1.08, ox = '50%', oy = '50%', children}) =>
  <AbsoluteFill style={{transform: `scale(${lerp(s0, s1, io(t, a, Math.max(0.5, b - a)))})`, transformOrigin: `${ox} ${oy}`}}>{children}</AbsoluteFill>;
const Flash: React.FC<{t: number; a: number; d?: number; o?: number}> = ({t, a, d = 0.3, o = 0.7}) => {
  if (t < a - d || t > a + d) return null;
  return <AbsoluteFill style={{background: '#fffaf2', opacity: o * (1 - Math.abs(t - a) / d)}} />;
};
/** the brand backdrop for the cut-out surgeon: navy, a soft pink light behind her, a fine medical grid */
const Backdrop: React.FC<{t: number}> = ({t}) => (
  <AbsoluteFill style={{background: `radial-gradient(60% 42% at 50% 62%, #1d3277 0%, ${NAVY2} 45%, ${NAVY} 100%)`}}>
    <AbsoluteFill style={{opacity: 0.16, backgroundImage: 'linear-gradient(rgba(233,197,193,0.6) 1px, transparent 1px), linear-gradient(90deg, rgba(233,197,193,0.6) 1px, transparent 1px)',
      backgroundSize: '90px 90px', backgroundPosition: `0px ${(t * 14) % 90}px`}} />
    <div style={{position: 'absolute', left: 140, top: 760, width: 800, height: 800, borderRadius: 400, background: 'radial-gradient(closest-side, rgba(233,197,193,0.35), rgba(233,197,193,0))'}} />
  </AbsoluteFill>
);
/** the surgeon cut out of her room, lower in the frame so the text has the top */
const Cutout: React.FC<{a: number; b: number; y?: number; x?: number; s?: number}> = ({a, b, y = 380, x = 0, s = 1}) => (
  <AbsoluteFill style={{transform: `translate(${x}px, ${y}px) scale(${s})`, transformOrigin: '50% 100%'}}>
    <Talk file="f768cut.webm" a={a} b={b} transparent />
  </AbsoluteFill>
);
/** the surgeon in a circle: her face centred, a pink ring */
const Circle: React.FC<{t: number; a: number; b: number; x: number; y: number; d?: number}> = ({t, a, b, x, y, d = 270}) => {
  const s = spr(t, a + 0.15, 12, 0.7, 160), o = 1 - io(t, b - 0.25, 0.25); if (s <= 0.001) return null;
  const k = d / 900;
  return (
    <div style={{position: 'absolute', left: x, top: y, width: d, height: d, borderRadius: d / 2, overflow: 'hidden', border: `6px solid ${PINK}`, boxShadow: '0 16px 40px rgba(0,5,20,0.45)',
      transform: `scale(${lerp(0.3, 1, s)})`, opacity: clamp(s * 2) * o, background: NAVY}}>
      <div style={{position: 'absolute', left: d / 2 - 560 * k, top: d * 0.45 - 660 * k, width: 1080 * k, height: 1920 * k}}>
        <div style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 1920, transform: `scale(${k})`, transformOrigin: '0 0'}}><Talk file="f768.mp4" a={a} b={b} /></div>
      </div>
    </div>
  );
};

/** the surgeon cut out of her room, small in a corner (side 'r' or 'l'): her head and shoulders, the rest fading out */
const Corner: React.FC<{t: number; a: number; b: number; side?: 'l' | 'r'; s?: number; y?: number}> = ({t, a, b, side = 'r', s = 0.58, y = 820}) => {
  const p = eo(t, a + 0.1, 0.5), o = 1 - io(t, b - 0.25, 0.25); if (p <= 0.001) return null;
  const w = 1080 * s, h = 1150 * s, x = side === 'r' ? 1080 - w + 40 : -40;
  return (
    <div style={{position: 'absolute', left: x, top: y, width: w, height: h, overflow: 'hidden', opacity: clamp(p * 2) * o, transform: `translateX(${(1 - p) * (side === 'r' ? 120 : -120)}px)`,
      WebkitMaskImage: 'linear-gradient(180deg, #000 84%, transparent 100%)', maskImage: 'linear-gradient(180deg, #000 84%, transparent 100%)',
      filter: 'drop-shadow(0 10px 30px rgba(0,5,20,0.5))'}}>
      <div style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 1920, transform: `scale(${s})`, transformOrigin: '0 0'}}>
        <Talk file="f768cut.webm" a={a} b={b} transparent />
      </div>
    </div>
  );
};

/* ------------------------------------------------------------------ text */
type Ln = {text: string; size: number; thin?: boolean; a?: number};
const Stack: React.FC<{t: number; a: number; b: number; lines: Ln[]; x?: number; y: number; w?: number; align?: 'left' | 'center'; glow?: boolean}> =
  ({t, a, b, lines, x = 72, y, w = 936, align = 'left', glow = true}) => {
  if (t < a - 0.02 || t >= b) return null;
  const o = 1 - io(t, b - 0.25, 0.25);
  return (
    <div style={{position: 'absolute', left: x, width: w, top: y, opacity: o}}>
      {glow && <div style={{position: 'absolute', left: -160, right: -160, top: -90, bottom: -90, opacity: 0.6 * eo(t, a, 0.3),
        background: 'radial-gradient(50% 50% at 50% 50%, rgba(0,12,40,0.6) 0%, rgba(0,12,40,0.25) 55%, rgba(0,12,40,0) 100%)'}} />}
      {lines.map((L, i) => (
        <div key={i} style={{position: 'relative', marginTop: i ? -L.size * 0.1 : 0}}>
          <Words t={t} a={L.a ?? a + i * 0.3} text={L.text} size={L.size} align={align} font={L.thin ? MONT : BEBAS} weight={L.thin ? 300 : 400} gap={L.thin ? 0.28 : 0.22} lh={L.thin ? 1.2 : 0.95} />
        </div>
      ))}
    </div>
  );
};
const Note: React.FC<{t: number; a: number; b: number; text: string; x?: number; y: number; w?: number; size?: number; center?: boolean}> = ({t, a, b, text, x = 72, y, w = 936, size = 26, center}) => {
  const o = win(t, a, b, 0.4, 0.25); if (o <= 0) return null;
  return <div style={{position: 'absolute', left: x, top: y, width: w, fontFamily: MONT, fontWeight: 300, fontSize: size, lineHeight: 1.3, color: WHITE, opacity: o * 0.85, textAlign: center ? 'center' : 'left',
    textShadow: '0 2px 12px rgba(0,5,20,0.9), 0 0 3px rgba(0,5,20,0.7)'}}>{text}</div>;
};
/** a pink pill that springs in */
const Tag: React.FC<{t: number; a: number; b?: number; text: string; x?: number; y: number; size?: number; right?: number; dark?: boolean}> = ({t, a, b = 999, text, x = 72, y, size = 56, right, dark}) => {
  const o = win(t, a, b, 0.2, 0.25); if (o <= 0) return null; const s = spr(t, a, 12, 0.7, 180);
  return <div style={{position: 'absolute', ...(right === undefined ? {left: x} : {right}), top: y, padding: '6px 28px 2px', borderRadius: 40, background: dark ? 'rgba(0,12,40,0.82)' : PINK,
    border: dark ? `2px solid ${PINK}` : 'none', fontFamily: BEBAS, fontSize: size, lineHeight: 1.05, color: dark ? WHITE : NAVY, opacity: o * clamp(s * 2), transform: `scale(${lerp(0.7, 1, s)})`,
    transformOrigin: right === undefined ? '0% 50%' : '100% 50%', whiteSpace: 'nowrap'}}>{text}</div>;
};

/* ------------------------------------------------------------------ the captions: low, centred; not over the markup */
const Captions: React.FC<{t: number}> = ({t}) => {
  if (t >= S.ask) return null;
  const i = LINES.findIndex((c, k) => t >= c.t - 0.06 && t < Math.min(c.e + 0.3, k + 1 < LINES.length ? LINES[k + 1].t - 0.06 : 99));
  if (i < 0) return null; const c = LINES[i];
  const p = spr(t, c.t - 0.06, 14, 0.8, 200);
  const ws = c.text.split(' '), dur = Math.max(0.3, c.e - c.t);
  return (
    <div style={{position: 'absolute', left: 144, width: 792, top: 1462, display: 'flex', flexDirection: 'column', alignItems: 'center', transform: `translateY(-50%) scale(${lerp(0.88, 1, p)})`, opacity: clamp(p * 2)}}>
      <div style={{display: 'flex', flexWrap: 'wrap', justifyContent: 'center', columnGap: 10, padding: '9px 24px', borderRadius: 999, background: 'rgba(0,12,40,0.58)',
        backdropFilter: 'blur(12px)', WebkitBackdropFilter: 'blur(12px)', maxWidth: 792}}>
        {ws.map((w, j) => {
          const wt = c.w ? c.w[j] : c.t + (j / ws.length) * dur, said = t >= wt - 0.05;
          return <span key={j} style={{fontFamily: MONT, fontWeight: 400, fontSize: 33, color: said ? WHITE : 'rgba(255,255,255,0.45)', display: 'inline-block', transform: `translateY(${said ? 0 : 4}px)`}}>{w}</span>;
        })}
      </div>
    </div>
  );
};

/* ------------------------------------------------------------------ the old scar on her photo: a moderate push-in, a thin line drawn beside it */
// in the photo (1080x1920): the scar runs from high on her right side down and inward
const SCAR: [number, number][] = [[268, 1418], [282, 1478], [300, 1515], [336, 1538], [380, 1552]];
const ScarPhoto: React.FC<{t: number; a: number; line: number; k?: number; dx?: number; dy?: number; label?: string; la?: number; clean?: boolean}> =
  ({t, a, line, k = 1.5, dx = 160, dy = -205, label, la = 0, clean}) => {
  const z = lerp(1, k, io(t, a, 1.2)), mx = lerp(0, MIR.on ? -dx : dx, io(t, a, 1.2)), my = lerp(0, dy, io(t, a, 1.2));
  const p = io(t, line, 0.9), L = 420;
  const d = SCAR.map(([x, y], i) => `${i ? 'L' : 'M'} ${x - 2} ${y + 14}`).join(' ');
  return (
    <AbsoluteFill style={{transform: `translate(${mx}px, ${my}px) scale(${z})`, transformOrigin: MIR.on ? '750px 1500px' : '330px 1500px'}}>
      <AbsoluteFill style={MIR.on ? {scale: '-1 1'} : undefined}>
      <Img src={staticFile('ph_3559.jpg')} style={{position: 'absolute', width: 1080, height: 1920}} />
      {!clean && <svg width={1080} height={1920} style={{position: 'absolute', left: 0, top: 0}}>
        <path d={d} fill="none" stroke={PINK} strokeWidth={4 / z} strokeLinecap="round" strokeDasharray={L} strokeDashoffset={L * (1 - p)} style={{filter: 'drop-shadow(0 0 6px rgba(233,197,193,0.9))'}} />
        {p > 0.95 && <circle cx={SCAR[0][0] - 2} cy={SCAR[0][1] + 14} r={7 / z} fill={PINK} />}
      </svg>}
      </AbsoluteFill>
      {!clean && label && <div style={{position: 'absolute', ...(MIR.on ? {right: 120} : {left: 120}), top: 1335, transform: `scale(${1 / z})`, transformOrigin: MIR.on ? '100% 100%' : '0 100%', opacity: eo(t, la, 0.4)}}>
        <div style={{padding: '4px 22px 0', borderRadius: 24, background: PINK, fontFamily: BEBAS, fontSize: 64, color: NAVY, lineHeight: 1.05, whiteSpace: 'nowrap'}}>{label}</div>
      </div>}
    </AbsoluteFill>
  );
};

/* ------------------------------------------------------------------ the weight counter: 106 → 97, then −9 КГ; then the plate shrinks and leaves */
const Counter: React.FC<{t: number; a: number; b: number}> = ({t, a, b}) => {
  if (t < a - 0.3 || t > b + 0.6) return null;
  const p = io(t, S.kg0, S.kg1 - S.kg0 + 0.25), kg = Math.round(lerp(106, 97, p));
  const s9 = spr(t, S.kg9, 10, 0.7, 200), out = io(t, b, 0.55), inn = eo(t, a - 0.3, 0.45);
  return (
    <div style={{position: 'absolute', right: 72, top: 250, opacity: inn, transform: `translateX(${out * 700}px) scale(${lerp(1, 0.55, out)})`, transformOrigin: '100% 0%',
      display: 'flex', flexDirection: 'column', alignItems: 'flex-end'}}>
      <div style={{display: 'flex', alignItems: 'baseline', gap: 12, padding: '6px 30px 0', borderRadius: 30, background: 'rgba(0,12,40,0.74)', border: '2px solid rgba(233,197,193,0.7)',
        backdropFilter: 'blur(10px)'}}>
        <div style={{fontFamily: BEBAS, fontSize: 150, lineHeight: 1, color: p >= 1 ? PINK : WHITE, fontVariantNumeric: 'tabular-nums', width: 200, textAlign: 'right'}}>{kg}</div>
        <div style={{fontFamily: BEBAS, fontSize: 70, color: WHITE, lineHeight: 1}}>КГ</div>
      </div>
      <div style={{marginTop: 10, fontFamily: MONT, fontWeight: 300, fontSize: 28, color: WHITE, textShadow: '0 2px 10px rgba(0,5,20,0.9)', opacity: eo(t, S.kg0, 0.4)}}>было 106 кг · сейчас 97 кг</div>
      {s9 > 0.001 && <div style={{marginTop: 12, padding: '8px 28px 0', borderRadius: 36, background: PINK, fontFamily: BEBAS, fontSize: 96, color: NAVY, lineHeight: 1,
        transform: `scale(${lerp(0.3, 1, s9)})`, transformOrigin: '100% 0%', opacity: clamp(s9 * 2), boxShadow: '0 14px 40px rgba(0,5,20,0.4)'}}>−9 КГ</div>}
    </div>
  );
};

/* ------------------------------------------------------------------ what happened: a timeline, and a medical line drawing for each step */
const LINE = 'rgba(233,197,193,0.95)';
/** a pregnant woman in profile, medical line art */
const Pregnant: React.FC<{p: number}> = ({p}) => {
  const L = 2400;
  return (
    <svg width={600} height={760} viewBox="0 0 600 760">
      <path d="M 300 60 C 250 60 236 110 244 150 C 250 180 272 196 292 200 C 296 222 290 240 280 252 C 244 270 232 320 236 370 C 240 420 250 450 262 470 C 270 500 268 540 262 580 C 256 640 258 700 262 740"
        fill="none" stroke={LINE} strokeWidth={5} strokeLinecap="round" strokeDasharray={L} strokeDashoffset={L * (1 - p)} />
      <path d="M 300 60 C 346 62 362 110 352 150 C 346 176 330 190 316 198 C 318 214 324 228 336 240 C 372 262 380 300 372 330 C 430 360 486 420 486 486 C 486 556 430 590 370 590 C 356 640 350 700 346 740"
        fill="none" stroke={LINE} strokeWidth={5} strokeLinecap="round" strokeDasharray={L} strokeDashoffset={L * (1 - p)} />
      <ellipse cx={410} cy={486} rx={60} ry={70} fill="rgba(233,197,193,0.12)" stroke="rgba(233,197,193,0.5)" strokeWidth={3} strokeDasharray="10 10" opacity={clamp(p * 2 - 1)} />
    </svg>
  );
};
/** the abdomen front on, medical line art: the appendix region lit low on her right (the viewer's left) */
const Belly: React.FC<{p: number; spot: number; seam: number}> = ({p, spot, seam}) => {
  const L = 2600;
  return (
    <svg width={600} height={760} viewBox="0 0 600 760">
      <path d="M 150 40 C 140 140 120 220 126 300 C 132 380 108 460 110 560 C 112 640 150 720 180 750" fill="none" stroke={LINE} strokeWidth={5} strokeLinecap="round" strokeDasharray={L} strokeDashoffset={L * (1 - p)} />
      <path d="M 450 40 C 460 140 480 220 474 300 C 468 380 492 460 490 560 C 488 640 450 720 420 750" fill="none" stroke={LINE} strokeWidth={5} strokeLinecap="round" strokeDasharray={L} strokeDashoffset={L * (1 - p)} />
      <path d="M 196 160 Q 300 210 404 160" fill="none" stroke="rgba(233,197,193,0.45)" strokeWidth={3} opacity={clamp(p * 2 - 0.6)} />
      <ellipse cx={300} cy={400} rx={9} ry={14} fill="none" stroke={LINE} strokeWidth={4} opacity={clamp(p * 2 - 0.8)} />
      <path d="M 170 640 Q 300 690 430 640" fill="none" stroke="rgba(233,197,193,0.45)" strokeWidth={3} opacity={clamp(p * 2 - 0.8)} />
      {spot > 0 && <>
        <circle cx={205} cy={540} r={80 + 6 * Math.sin(spot * 12)} fill="rgba(233,120,135,0.22)" stroke="#ff8d9a" strokeWidth={4} strokeDasharray="14 10" opacity={spot} />
        <path d="M 168 498 L 236 578" stroke="#ff8d9a" strokeWidth={7} strokeLinecap="round" opacity={spot} />
      </>}
      {seam > 0 && <path d="M 168 498 Q 180 520 190 528 Q 204 548 214 552 Q 226 566 236 578" stroke="#ff8d9a" strokeWidth={12 + 6 * seam} strokeLinecap="round" fill="none" opacity={0.6 * seam} />}
    </svg>
  );
};
const STEPS = [['14-Я НЕДЕЛЯ БЕРЕМЕННОСТИ', 'st1'], ['ОПЕРАЦИЯ ПО ПОВОДУ АППЕНДИЦИТА', 'st2'], ['РАЗОШЁЛСЯ ШОВ', 'st3']];
const Story: React.FC<{t: number; a: number; b: number; clean?: boolean}> = ({t, a, b, clean}) => {
  const k = STEPS.filter(([, key]) => t >= S[key] - 0.1).length - 1;
  const ill = (i: number) => win(t, i ? S[STEPS[i][1]] - 0.1 : a, i < 2 ? S[STEPS[i + 1][1]] : b + 0.5, 0.35, 0.3);
  return (
    <AbsoluteFill style={{background: `radial-gradient(70% 50% at 50% 38%, #17307a 0%, ${NAVY} 75%)`}}>
      <div style={{position: 'absolute', left: 40, top: 560, opacity: ill(0), transform: `scale(${lerp(0.78, 0.86, eo(t, a, 0.6))})`, transformOrigin: '0 0'}}><Pregnant p={io(t, a + 0.1, 1.4)} /></div>
      <div style={{position: 'absolute', left: 40, top: 560, opacity: Math.max(ill(1), ill(2)), transform: 'scale(0.86)', transformOrigin: '0 0'}}>
        <Belly p={io(t, S.st2 - 0.1, 1.1)} spot={eo(t, S.st2 + 0.5, 0.4)} seam={eo(t, S.st3, 0.5)} />
      </div>
      {!clean && <div style={{position: 'absolute', left: 72, top: 250}}>
        {STEPS.map(([text, key], i) => {
          const p = eo(t, S[key] - 0.1, 0.45), on = i === k;
          if (p <= 0) return null;
          return <div key={i} style={{display: 'flex', alignItems: 'center', gap: 22, marginBottom: 16, opacity: clamp(p * 2) * (on ? 1 : 0.5), transform: `translateX(${(1 - p) * -40}px)`}}>
            <div style={{width: 26, height: 26, borderRadius: 13, background: on ? PINK : 'transparent', border: `3px solid ${PINK}`, flexShrink: 0}} />
            <div style={{fontFamily: BEBAS, fontSize: on ? 80 : 56, color: on ? WHITE : 'rgba(255,255,255,0.8)', lineHeight: 1.02, whiteSpace: 'nowrap'}}>{text}</div>
          </div>;
        })}
        <div style={{position: 'absolute', left: 11, top: 26, width: 4, height: Math.max(0, k) * 88, background: 'rgba(233,197,193,0.5)'}} />
      </div>}
    </AbsoluteFill>
  );
};

/* ------------------------------------------------------------------ the layers of the wall, their names lit as she says them */
const LAY = [['ДИАСТАЗ', 'lD', '#c4484f'], ['ИЗБЫТКИ КОЖИ', 'lS', '#e7b096'], ['ИЗБЫТКИ ЖИРА', 'lF', '#efc96e'], ['РУБЦЫ', 'lR', PINK]];
const LayerNames: React.FC<{t: number}> = ({t}) => {
  const fin = eo(t, S.lR, 0.5);
  return (
    <div style={{position: 'absolute', left: 72, top: 400}}>
      {LAY.map(([name, key, c], i) => {
        const p = eo(t, S[key] - 0.1, 0.4); if (p <= 0) return null;
        const last = i === 3, dim = last ? 1 : 1 - 0.55 * fin;
        return <div key={i} style={{display: 'flex', alignItems: 'center', gap: 16, marginBottom: 10, opacity: clamp(p * 2) * dim, transform: `translateX(${(1 - p) * -40}px) scale(${last ? lerp(1, 1.25, fin) : 1})`,
          transformOrigin: '0 50%'}}>
          <div style={{width: 30, height: 30, borderRadius: 8, background: c}} />
          <div style={{fontFamily: BEBAS, fontSize: 70, color: last ? PINK : WHITE, lineHeight: 1, textShadow: '0 4px 18px rgba(0,5,20,0.7)'}}>{name}</div>
        </div>;
      })}
    </div>
  );
};

/* ------------------------------------------------------------------ three scar types on small abdomen drawings */
const Mini: React.FC<{kind: 0 | 1 | 2; p: number}> = ({kind, p}) => {
  const L = 300, scar = [<path key="a" d="M 70 128 L 104 168" />, <path key="c" d="M 66 196 Q 110 210 154 196" />, <path key="o" d="M 110 70 L 110 170" />][kind];
  return (
    <svg width={220} height={250} viewBox="0 0 220 250">
      <path d="M 52 10 C 46 60 38 100 40 140 C 42 180 34 210 46 245 M 168 10 C 174 60 182 100 180 140 C 178 180 186 210 174 245" fill="none" stroke={LINE} strokeWidth={4} strokeLinecap="round" />
      <ellipse cx={110} cy={120} rx={5} ry={8} fill="none" stroke={LINE} strokeWidth={3} />
      <g stroke="#ff8d9a" strokeWidth={7} strokeLinecap="round" fill="none" strokeDasharray={L} strokeDashoffset={L * (1 - p)}>{scar}</g>
    </svg>
  );
};
const MINI = [['ПОСЛЕ', 'АППЕНДЭКТОМИИ', 'c1'], ['ПОСЛЕ КЕСАРЕВА', 'СЕЧЕНИЯ', 'c2'], ['ПОСЛЕ ДРУГИХ', 'ОПЕРАЦИЙ', 'c3']];
const Minis: React.FC<{t: number; b: number}> = ({t, b}) => {
  const o = 1 - io(t, b - 0.3, 0.3);
  return (
    <div style={{position: 'absolute', left: 72, width: 936, top: 1000, display: 'flex', justifyContent: 'space-between', opacity: o}}>
      {MINI.map(([l1, l2, key], i) => {
        const s = spr(t, S[key] - 0.15, 12, 0.7, 170); if (s <= 0.001) return <div key={i} style={{width: 296}} />;
        return <div key={i} style={{width: 296, padding: '14px 0 16px', borderRadius: 28, background: 'rgba(0,12,40,0.8)', border: '2px solid rgba(233,197,193,0.6)', display: 'flex', flexDirection: 'column',
          alignItems: 'center', transform: `scale(${lerp(0.5, 1, s)}) translateY(${(1 - s) * 40}px)`, opacity: clamp(s * 2)}}>
          <div style={{transform: 'scale(0.9)', height: 230}}><Mini kind={i as 0 | 1 | 2} p={io(t, S[key], 0.6)} /></div>
          <div style={{fontFamily: MONT, fontWeight: 500, fontSize: 24, color: WHITE, textAlign: 'center', lineHeight: 1.25}}>{l1}<br />{l2}</div>
        </div>;
      })}
    </div>
  );
};

/* ------------------------------------------------------------------ the end: the question in two steps, then the highlight «РУБЦЫ» */
const Highlight: React.FC<{t: number; a: number}> = ({t, a}) => {
  const s = spr(t, a, 11, 0.7, 170); if (s <= 0.001) return null;
  const ring = (t - a) % 1.2 / 1.2, tap = eo(t, a + 0.9, 0.25) * (1 - eo(t, a + 1.25, 0.3));
  return (
    <div style={{position: 'absolute', left: 540, top: 1265, transform: `translateX(-50%) scale(${lerp(0.4, 1, s)})`, opacity: clamp(s * 2), display: 'flex', alignItems: 'center', gap: 26}}>
      <div style={{position: 'relative', width: 150, height: 150}}>
        <div style={{position: 'absolute', inset: -10 - 24 * ring, borderRadius: '50%', border: `3px solid ${PINK}`, opacity: 1 - ring}} />
        <div style={{position: 'absolute', inset: 0, borderRadius: '50%', padding: 6, background: `conic-gradient(${PINK}, #f7e1de, ${PINK})`}}>
          <div style={{width: '100%', height: '100%', borderRadius: '50%', background: NAVY, border: `4px solid ${NAVY}`, boxSizing: 'border-box', display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
            <svg width={80} height={80} viewBox="0 0 80 80"><path d="M 16 54 Q 40 64 64 54" stroke={PINK} strokeWidth={6} strokeLinecap="round" fill="none" />
              <path d="M 22 32 C 22 20 58 20 58 32" stroke="rgba(233,197,193,0.6)" strokeWidth={4} fill="none" /></svg>
          </div>
        </div>
        <div style={{position: 'absolute', left: 92, top: 96, width: 56, height: 56, borderRadius: 28, background: 'rgba(255,255,255,0.85)', transform: `scale(${1 - 0.25 * tap})`, opacity: eo(t, a + 0.6, 0.3),
          boxShadow: '0 6px 18px rgba(0,5,20,0.4)'}} />
      </div>
      <div>
        <div style={{fontFamily: MONT, fontWeight: 400, fontSize: 30, color: WHITE, whiteSpace: 'nowrap', textShadow: '0 2px 10px rgba(0,5,20,0.9)'}}>больше о рубцах — в актуальном</div>
        <div style={{fontFamily: BEBAS, fontSize: 96, color: PINK, lineHeight: 1}}>«РУБЦЫ»</div>
      </div>
    </div>
  );
};

/* ------------------------------------------------------------------ the reel */
const Scar: React.FC<{t: number; clean: boolean; body: BodyData | null}> = ({t, clean, body}) => {
  const L = (n: string) => [SC[n], end(n)] as const;
  const T = !clean;
  const [h0, h1] = L('hook');
  const up = eo(t, h0 + 1.55, 0.5);                 // «НОВОГО» rises, «А ЧТО БУДЕТ СО СТАРЫМ?» comes in below
  const [a0] = L('abdo');
  return (
    <>
      {/* 0 — the hook: the surgeon alone, then the cut to the old scar */}
      <Layer t={t} a={h0} b={h1} drift={0}>
        <Push t={t} a={h0} b={h1} s0={1.0} s1={1.06} oy="35%"><Talk file="f768.mp4" a={h0} b={h1 + 0.5} /></Push>
        {T && <div style={{position: 'absolute', left: 72, width: 936, top: 985, textAlign: 'center'}}>
          <div style={{transform: `translateY(${-up * 30}px) scale(${lerp(1, 0.78, up)})`, transformOrigin: '50% 0%'}}>
            <Words t={t} a={h0 + 0.25} text="БОИТЕСЬ" size={118} align="center" stagger={0} />
            <div style={{marginTop: -14}}><Words t={t} a={h0 + 0.5} text="*НОВОГО* РУБЦА?" size={118} align="center" /></div>
          </div>
          <div style={{position: 'absolute', left: 0, width: 936, top: 175, opacity: up}}><Words t={t} a={h0 + 1.65} text="А ЧТО БУДЕТ СО *СТАРЫМ?*" size={86} align="center" /></div>
        </div>}
      </Layer>
      <Layer t={t} a={S.photo} b={end('photo')} drift={0}>
        <ScarPhoto t={t} a={S.photo} line={S.line} label="СТАРЫЙ РУБЕЦ" la={S.line + 0.5} clean={clean} />
        <Corner t={t} a={S.photo + 0.2} b={end('photo')} side="r" s={0.46} y={960} />
      </Layer>

      {/* 6 — she lost weight: the patient, her face blurred; the counter, then it leaves */}
      <Layer t={t} a={S.girl} b={end('girl')} tr="fade" drift={0.05}><Clip file="v0312.mp4" a={S.girl} from={5.0} /></Layer>
      <Layer t={t} a={S.girl2} b={end('girl2')} tr="slide" drift={0}>
        <Push t={t} a={S.girl2} b={end('girl2')} s0={1.08} s1={1.16} oy="40%"><Clip file="v0312.mp4" a={S.girl2} from={20.0} /></Push>
      </Layer>
      {T && <Counter t={t} a={S.kg0} b={S.kgout} />}

      {/* 13 — what happened: the timeline, then the real scar */}
      <Layer t={t} a={S.story} b={end('story')} tr="up" drift={0}>
        <Story t={t} a={S.story} b={end('story')} clean={clean} />
        <Corner t={t} a={S.story} b={end('story')} side="r" s={0.5} y={900} />
      </Layer>
      <Layer t={t} a={S.scar} b={end('scar')} tr="fade" drift={0}>
        <ScarPhoto t={t} a={S.scar - 1.2} line={S.scar + 0.2} k={2.0} dx={220} dy={-300} clean={clean} />
        {T && <Stack t={t} a={S.scar + 0.2} b={end('scar') + 0.2} y={260} lines={[{text: 'ОЧЕНЬ *НЕКРАСИВЫЙ*', size: 110}, {text: 'ШОВ', size: 110, a: S.scar + 0.5}]} />}
        <Corner t={t} a={S.scar} b={end('scar')} side="r" />
      </Layer>

      {/* 25 — what the surgeon weighs: her question, then the layers of the wall in 3D */}
      <Layer t={t} a={S.why} b={end('why')} tr="zoom" drift={0.05}>
        <Talk file="f768.mp4" a={S.why} b={end('why') + 0.5} />
        {T && <Stack t={t} a={S.why + 0.3} b={end('why') + 0.2} y={1010} align="center" lines={[{text: 'ПОЧЕМУ ЭТО', size: 130}, {text: '*ВАЖНО?*', size: 170, a: S.why + 2.2}]} />}
      </Layer>
      <Layer t={t} a={S.layers} b={end('layers')} tr="out" drift={0}>
        <Layers3D t={t} a={S.layers} lD={S.lD} lS={S.lS} lF={S.lF} lR={S.lR} />
        {T && <>
          <Stack t={t} a={S.layers + 0.1} b={end('layers') + 0.1} y={250} glow={false} lines={[{text: 'ЧТО УЧИТЫВАЕТ *ХИРУРГ*', size: 100}]} />
          <LayerNames t={t} />
          <Note t={t} a={S.layers + 0.5} b={end('layers')} text="схема: условное расположение тканей и рубца" y={1310} x={72} w={500} size={24} />
        </>}
        <Corner t={t} a={S.layers} b={end('layers')} side="r" s={0.5} y={900} />
      </Layer>

      {/* 40 — the plan on her tablet (its own voice), then the abdominoplasty in 3D */}
      <Layer t={t} a={S.tab} b={end('tab')} tr="slide" drift={0}>
        <Push t={t} a={S.tab} b={end('tab')} s0={1.35} s1={1.5} ox={MIR.on ? "78%" : "22%"} oy="45%"><Clip file="v4581.mp4" a={S.tab} from={21.0} /></Push>
        {T && <Tag t={t} a={S.tab + 0.3} b={end('tab')} text="ПЛАН КОРРЕКЦИИ" x={72} y={260} size={70} />}
      </Layer>
      <Layer t={t} a={a0} b={end('abdo')} tr="fade" drift={0}>
        <Abdo3D d={body} p={io(t, a0, 0.9)} c={io(t, S.close + 0.2, 1.6)} old={eo(t, a0 + 0.1, 0.3)} />
        {T && <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(0,12,40,0.92) 0%, rgba(0,12,40,0.75) 17%, rgba(0,12,40,0) 27%, rgba(0,12,40,0) 64%, rgba(0,12,40,0.82) 72%)'}} />}
        {T && <>
          <Stack t={t} a={a0 + 0.2} b={S.close + 0.9} y={250} glow={false} lines={[{text: 'СТАРЫЙ РУБЕЦ МОЖЕТ ПОПАСТЬ', size: 76}, {text: 'В ЗОНУ *УДАЛЯЕМЫХ ТКАНЕЙ*', size: 76, a: a0 + 0.5}]} />
          <Tag t={t} a={a0 + 0.5} b={S.close + 0.6} text="СТАРЫЙ РУБЕЦ" x={72} y={980} size={56} />
          <Stack t={t} a={S.close + 1.0} b={end('abdo') + 0.2} y={250} glow={false} lines={[{text: 'НОВЫЙ РУБЕЦ —', size: 96}, {text: '*НИЗКО И ГОРИЗОНТАЛЬНО*', size: 76, a: S.close + 1.3}]} />
          <Note t={t} a={a0 + 0.4} b={end('abdo')} text="условная схема: возможность удаления старого рубца зависит от его расположения" y={1300} x={72} w={560} size={26} />
        </>}
        <Corner t={t} a={a0} b={end('abdo')} side="r" s={0.42} y={1000} />
      </Layer>

      {/* 48 — the other women: three scar types; then the end, held on her last frame */}
      <Layer t={t} a={S.you} b={DUR} tr="fade" drift={0}>
        <Push t={t} a={S.you} b={DUR} s0={1.0} s1={1.1} oy="35%">
          {t < VEND ? <Talk file="f768.mp4" a={S.you} b={DUR} /> : <Freeze frame={Math.round(VEND * FPS) - 2}><Talk file="f768.mp4" a={S.you} b={DUR} /></Freeze>}
        </Push>
        {T && <>
          <Minis t={t} b={S.indiv} />
          <Stack t={t} a={S.indiv} b={S.rid} y={1040} align="center" lines={[{text: 'ВОЗМОЖНОСТЬ КОРРЕКЦИИ', size: 92}, {text: 'ОЦЕНИВАЕТСЯ *ИНДИВИДУАЛЬНО*', size: 80, a: S.indiv + 0.4}]} />
          <Stack t={t} a={S.rid} b={S.ask} y={1010} align="center" lines={[{text: 'ОТ СТАРЫХ РУБЦОВ', size: 110}, {text: 'МОЖНО *ИЗБАВИТЬСЯ*', size: 110, a: S.rid + 2.8}]} />
          <Stack t={t} a={S.ask} b={DUR + 1} y={1000} align="center" lines={[{text: 'А У ВАС ЕСТЬ РУБЕЦ НА ЖИВОТЕ,', size: 76}, {text: 'КОТОРЫЙ ВЫ ХОТЕЛИ БЫ', size: 76, a: S.ask + 0.7},
            {text: '*СКОРРЕКТИРОВАТЬ?*', size: 100, a: S.ask + 0.95}]} />
          <Highlight t={t} a={S.ask + 1.6} />
        </>}
      </Layer>
    </>
  );
};

export const Reel: React.FC<{clean?: boolean; mirror?: boolean}> = ({clean = false, mirror = false}) => {
  MIR.on = mirror;
  const t = useCurrentFrame() / FPS;
  const body = useBody();
  return (
    <AbsoluteFill style={{background: NAVY}}>
      <Fonts />
      <Audio src={staticFile(AUDIO)} />
      <Scar t={t} clean={clean} body={body} />
      {!clean && <Captions t={t} />}
      <Logo />
    </AbsoluteFill>
  );
};
