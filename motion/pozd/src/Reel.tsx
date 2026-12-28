import React, {useEffect, useState} from 'react';
import {AbsoluteFill, Audio, Freeze, Img, OffthreadVideo, Sequence, continueRender, delayRender, staticFile, useCurrentFrame} from 'remotion';
import {AUDIO, BEBAS, DUR, FPS, LINES, MONT, NAVY, NAVY2, PIECES, PINK, S, WHITE, clamp, eo, io, lerp, spr, win} from './lib';
import {Words} from './ui';
import {Body3D, BodyData, Diastasis3D, buildBody} from './scenes3d';

/* Reel «Она чуть не ушла с операционного стола»: the patient's fear before the operation, the examination before, the diastasis in 3D,
   the breast (the lift imitated, a scheme of the lift with her own fat), the four steps on a turning 3D body, the result right after the operation,
   the patient walking a day later. The patient's face is not blurred (the client asked); no music, no sound effects. */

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
const LAYERS = ['hook', 'room', 'before', 'b2', 'b3', 'b4', 'belly', 'dia', 'breast', 'br2', 'scheme', 'ops', 'result', 'blift', 'round', 'push', 'walk', 'talk'];
/** which source file each clip shows (its voice pieces keep its lips in sync) */
const SRCF: Record<string, string> = {};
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
      style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 1920, ...style}} />
  </Sequence>
);
/** the surgeon talking (her selfie video flipped back, so the print on her shirt reads), her lips in sync with the voice over [a, b): one clip per voice piece */
const Talk: React.FC<{file: string; a: number; b: number; style?: React.CSSProperties; transparent?: boolean}> = ({file, a, b, style, transparent}) => {
  const ps = PIECES.filter((p) => p.f === SRCF[file]).sort((x, y) => x.t - y.t), cuts = [a, ...ps.map((p) => p.t).filter((x) => x > a && x < b), b];
  return <>{cuts.slice(0, -1).map((s, i) => {
    const e = cuts[i + 1], p = ps.find((q) => s < q.t + (q.b - q.a) - 0.01) ?? ps[ps.length - 1];
    return <Clip key={i} file={file} a={s} from={p.a + (s - p.t)} dur={e - s} style={{transform: 'scaleX(-1)', ...style}} transparent={transparent} />;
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
    <AbsoluteFill style={{opacity: 0.16, backgroundImage: 'linear-gradient(rgba(232,200,202,0.6) 1px, transparent 1px), linear-gradient(90deg, rgba(232,200,202,0.6) 1px, transparent 1px)',
      backgroundSize: '90px 90px', backgroundPosition: `0px ${(t * 14) % 90}px`}} />
    <div style={{position: 'absolute', left: 140, top: 760, width: 800, height: 800, borderRadius: 400, background: 'radial-gradient(closest-side, rgba(232,200,202,0.35), rgba(232,200,202,0))'}} />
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
        background: 'radial-gradient(50% 50% at 50% 50%, rgba(8,53,74,0.6) 0%, rgba(8,53,74,0.25) 55%, rgba(8,53,74,0) 100%)'}} />}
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
  return <div style={{position: 'absolute', ...(right === undefined ? {left: x} : {right}), top: y, padding: '6px 28px 2px', borderRadius: 40, background: dark ? 'rgba(8,53,74,0.82)' : PINK,
    border: dark ? `2px solid ${PINK}` : 'none', fontFamily: BEBAS, fontSize: size, lineHeight: 1.05, color: dark ? WHITE : NAVY, opacity: o * clamp(s * 2), transform: `scale(${lerp(0.7, 1, s)})`,
    transformOrigin: right === undefined ? '0% 50%' : '100% 50%', whiteSpace: 'nowrap'}}>{text}</div>;
};

/* ------------------------------------------------------------------ the captions: low, centred; not over the markup */
const Captions: React.FC<{t: number}> = ({t}) => {
  if (t >= S.fin) return null;
  const i = LINES.findIndex((c, k) => t >= c.t - 0.06 && t < Math.min(c.e + 0.3, k + 1 < LINES.length ? LINES[k + 1].t - 0.06 : 99));
  if (i < 0) return null; const c = LINES[i];
  const p = spr(t, c.t - 0.06, 14, 0.8, 200);
  const ws = c.text.split(' '), dur = Math.max(0.3, c.e - c.t);
  return (
    <div style={{position: 'absolute', left: 144, width: 792, top: 1462, display: 'flex', flexDirection: 'column', alignItems: 'center', transform: `translateY(-50%) scale(${lerp(0.88, 1, p)})`, opacity: clamp(p * 2)}}>
      <div style={{display: 'flex', flexWrap: 'wrap', justifyContent: 'center', columnGap: 10, padding: '9px 24px', borderRadius: 999, background: 'rgba(8,53,74,0.58)',
        backdropFilter: 'blur(12px)', WebkitBackdropFilter: 'blur(12px)', maxWidth: 792}}>
        {ws.map((w, j) => {
          const wt = c.w ? c.w[j] : c.t + (j / ws.length) * dur, said = t >= wt - 0.05;
          return <span key={j} style={{fontFamily: MONT, fontWeight: 400, fontSize: 33, color: said ? WHITE : 'rgba(255,255,255,0.45)', display: 'inline-block', transform: `translateY(${said ? 0 : 4}px)`}}>{w}</span>;
        })}
      </div>
    </div>
  );
};


/* ------------------------------------------------------------------ helpers for this reel */
/** the source second shown at reel time t, so that a clip plays in step with its own voice piece */
const pieceOf = (f: string, t: number) => {
  const ps = PIECES.filter((p) => p.f === f);
  const p = ps.find((q) => t >= q.t - 0.5 && t <= q.t + (q.b - q.a) + 1.5) ?? ps[0];
  return p;
};
/** a source clip in step with its voice */
const Sync: React.FC<{f: string; a: number; dur?: number; style?: React.CSSProperties}> = ({f, a, dur, style}) =>
  { const p = pieceOf(f, a) as {a: number; t: number; seg?: string; s0?: number};
    return p.seg ? <Clip file={p.seg} a={a} from={p.a + (a - p.t) - (p.s0 ?? 0)} dur={dur} style={style} /> : <Clip file={`v${f.slice(4)}.mp4`} a={a} from={p.a + (a - p.t)} dur={dur} style={style} />; };
/** a picture moved by a camera: scale about (ox, oy) in frame pixels, then a shift */
const Cam: React.FC<{t: number; a: number; d: number; s0: number; s1: number; ox: number; oy: number; dx0?: number; dx1?: number; dy0?: number; dy1?: number; children: React.ReactNode}> =
  ({t, a, d, s0, s1, ox, oy, dx0 = 0, dx1 = 0, dy0 = 0, dy1 = 0, children}) => {
  const p = io(t, a, d);
  return <AbsoluteFill style={{transform: `translate(${lerp(dx0, dx1, p)}px, ${lerp(dy0, dy1, p)}px) scale(${lerp(s0, s1, p)})`, transformOrigin: `${ox}px ${oy}px`}}>{children}</AbsoluteFill>;
};
/** a word that hits: springs in big */
const Hit: React.FC<{t: number; a: number; b: number; text: string; x?: number; y: number; size?: number; pink?: boolean; rot?: number; align?: 'left' | 'center' | 'right'}> =
  ({t, a, b, text, x = 72, y, size = 150, pink, rot = 0, align = 'left'}) => {
  const s = spr(t, a, 9, 0.6, 220), o = 1 - io(t, b - 0.2, 0.2); if (s <= 0.001 || t > b) return null;
  return <div style={{position: 'absolute', left: x, width: 936, top: y, textAlign: align, fontFamily: BEBAS, fontSize: size, lineHeight: 0.92, color: pink ? PINK : WHITE, opacity: clamp(s * 2) * o,
    transform: `rotate(${rot}deg) scale(${lerp(1.6, 1, s)})`, transformOrigin: align === 'left' ? '0% 50%' : align === 'right' ? '100% 50%' : '50% 50%',
    textShadow: '0 8px 30px rgba(0,10,20,0.55)', whiteSpace: 'nowrap'}}>{text}</div>;
};
const Shade: React.FC<{top?: boolean; bottom?: boolean; k?: number}> = ({top, bottom, k = 1}) => <AbsoluteFill style={{background: [
  top ? `linear-gradient(180deg, rgba(8,53,74,${0.75 * k}) 0%, rgba(8,53,74,0) 30%)` : '', bottom ? `linear-gradient(0deg, rgba(8,53,74,${0.8 * k}) 0%, rgba(8,53,74,0) 38%)` : ''].filter(Boolean).join(', ') || 'none'}} />;

/* ------------------------------------------------------------------ the breast, a scheme in profile: the lift (the gland goes up), then the upper pole
   is filled with her own fat (particles flow in). p: 0..1 the lift; f: 0..1 the fat */
const BreastScheme: React.FC<{t: number; a: number; p: number; f: number}> = ({t, a, p, f}) => {
  const L = (u: number, v: number) => lerp(u, v, p);
  // the chest wall at x≈330; the breast: the upper pole from (330, y0) out to the nipple, down and back to the fold
  const y0 = L(330, 300), nx = L(560, 585), ny = L(640, 545), fy = L(720, 650), up = lerp(L(400, 395), 360, f), ux = lerp(L(450, 480), 545, f);
  const d = `M 330 ${y0} C ${ux - 60} ${up - 40}, ${ux + 40} ${up + 40}, ${nx} ${ny} C ${nx + 10} ${ny + 60}, ${L(470, 500)} ${fy + 30}, 330 ${fy}`;
  const N = 26, parts = Array.from({length: N}, (_, k) => {
    const q = clamp(f * 1.6 - (k / N) * 0.6), x = lerp(150 + (k * 37) % 120, ux - 20 + ((k * 53) % 60), q), y = lerp(860 + (k * 29) % 140, up + 30 + ((k * 31) % 70), q);
    return {x, y, o: q > 0 && q < 1 ? 1 : q >= 1 ? 0.55 : 0, r: 7 + (k % 3) * 2};
  });
  return (
    <AbsoluteFill style={{background: `radial-gradient(70% 50% at 50% 42%, #0f5674 0%, ${NAVY} 72%)`}}>
      <svg width={1080} height={1920} viewBox="0 0 1080 1920" style={{position: 'absolute', left: 0, top: 0}}>
        <defs>
          <linearGradient id="skin" x1="0" x2="1"><stop offset="0" stopColor="#f0c8b0" /><stop offset="1" stopColor="#d99e86" /></linearGradient>
          <radialGradient id="pole" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stopColor="#ffe9a8" stopOpacity="0.9" /><stop offset="1" stopColor="#ffe9a8" stopOpacity="0" /></radialGradient>
        </defs>
        <mask id="fadeTB"><linearGradient id="tb" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stopColor="#000" /><stop offset="0.16" stopColor="#fff" /><stop offset="0.82" stopColor="#fff" /><stop offset="1" stopColor="#000" /></linearGradient>
          <rect x="-200" y="-100" width="1400" height="1500" fill="url(#tb)" /></mask>
        <g transform="translate(80, 330)" mask="url(#fadeTB)">
          {/* the body in profile, facing right: the back on the left, the neck, the chest wall, the belly */}
          <path d={`M 205 0 C 225 110, 300 190, 330 ${y0} L 330 ${fy} C 335 790, 395 880, 398 990 C 400 1080, 360 1170, 350 1260 L 95 1260 C 80 1120, 135 1010, 120 880 C 100 720, 60 560, 70 400 C 80 250, 120 120, 115 0 Z`}
            fill="url(#skin)" stroke="rgba(232,200,202,0.6)" strokeWidth={3} />
          <path d={d + ' Z'} fill="url(#skin)" stroke={PINK} strokeWidth={4} />
          <ellipse cx={ux - 10} cy={up + 70} rx={110} ry={80} fill="url(#pole)" opacity={0.85 * f} />
          <circle cx={nx - 6} cy={ny - 2} r={14} fill="#b9786a" />
          {p > 0.02 && p < 0.98 && <path d={`M ${nx + 40} ${lerp(640, 600, p) + 40} l 0 -90`} stroke={WHITE} strokeWidth={6} markerEnd="url(#ar)" opacity={0.9} />}
          {parts.map((q, k) => <circle key={k} cx={q.x} cy={q.y} r={q.r} fill="#ffd66b" opacity={q.o} />)}
          {/* the arrow up while it lifts */}
          <path d={`M ${nx + 70} ${L(700, 620)} L ${nx + 70} ${L(600, 520)} M ${nx + 52} ${L(620, 540)} L ${nx + 70} ${L(600, 520)} L ${nx + 88} ${L(620, 540)}`} stroke={WHITE} strokeWidth={6} strokeLinecap="round" fill="none"
            opacity={win(t, a + 0.2, a + 2.2, 0.2, 0.3)} />
        </g>
      </svg>
      <div style={{position: 'absolute', left: 790, top: 700, width: 270}}>
        <div style={{fontFamily: MONT, fontWeight: 500, fontSize: 28, color: p > 0.05 ? WHITE : 'rgba(255,255,255,0.4)', marginBottom: 18}}>1 · подтяжка</div>
        <div style={{fontFamily: MONT, fontWeight: 500, fontSize: 28, color: f > 0.05 ? PINK : 'rgba(255,255,255,0.4)', lineHeight: 1.3}}>2 · липофилинг<br />верхнего полюса<br /><span style={{fontWeight: 300, fontSize: 26}}>собственным жиром</span></div>
      </div>
    </AbsoluteFill>
  );
};

/* ------------------------------------------------------------------ the result: a small «before» card (standing), so the two are not taken for the same view */
const Before: React.FC<{t: number; a: number; b: number}> = ({t, a, b}) => {
  const s = spr(t, a, 12, 0.7, 170), o = 1 - io(t, b - 0.3, 0.3); if (s <= 0.001 || t > b) return null;
  return (
    <div style={{position: 'absolute', left: 72, top: 520, width: 300, opacity: clamp(s * 2) * o, transform: `translateX(${(1 - s) * -60}px)`}}>
      <div style={{width: 270, height: 480, borderRadius: 24, overflow: 'hidden', border: `3px solid ${PINK}`, boxShadow: '0 16px 40px rgba(0,10,20,0.45)', position: 'relative'}}>
        <Img src={staticFile('ph_4642.jpg')} style={{position: 'absolute', width: 270, height: 480, left: 0, top: 0}} />
      </div>
      <div style={{marginTop: 10, fontFamily: BEBAS, fontSize: 46, color: WHITE, textShadow: '0 3px 12px rgba(0,10,20,0.8)', lineHeight: 1}}>ДО · <span style={{fontFamily: MONT, fontWeight: 300, fontSize: 24}}>стоя</span></div>
    </div>
  );
};
const AFTER = 'СРАЗУ ПОСЛЕ ОПЕРАЦИИ';
const OPS = [['01', 'АБДОМИНОПЛАСТИКА', 'o1'], ['02', 'ЛИПОСАКЦИЯ 360°', 'o2'], ['03', 'ПОДТЯЖКА ГРУДИ', 'o3'], ['04', 'ЛИПОФИЛИНГ ГРУДИ', 'o4']];

/* ------------------------------------------------------------------ the reel */
const Pozd: React.FC<{t: number; clean: boolean; body: BodyData | null}> = ({t, clean, body}) => {
  const T = !clean;
  const h1 = end('hook');
  const k = OPS.filter(([, , key]) => t >= S[key] - 0.1).length - 1;
  return (
    <>
      {/* 0 — the hook: the surgeon in the operating room, close (the patient's body out of the frame); the patient's voice */}
      <Layer t={t} a={0} b={h1} drift={0}>
        <Cam t={t} a={0} d={2.7} s0={1.28} s1={1.4} ox={670} oy={600} dx0={-130} dx1={-130}><Clip file="v4519.mp4" a={0} from={0.4} /></Cam>
        <Shade bottom k={1.1} />
        {T && <>
          <Hit t={t} a={0.25} b={h1 + 0.3} text="ПЕРЕД ОПЕРАЦИЕЙ" y={1060} size={84} align="center" />
          <Hit t={t} a={0.55} b={h1 + 0.3} text="Я БОЯЛАСЬ," y={1140} size={140} align="center" />
          <Hit t={t} a={S.np - 0.05} b={h1 + 0.3} text="ЧТО НЕ ПРОСНУСЬ" y={1265} size={140} pink align="center" />
        </>}
      </Layer>

      {/* 3 — she came in tears: the ward, pushed in 100 → 115 %, «В СЛЕЗАХ», «В СОПЛЯХ» as she says them */}
      <Layer t={t} a={S.room} b={end('room')} drift={0}>
        <Cam t={t} a={S.room} d={S.came - S.room + 0.5} s0={1.0} s1={1.15} ox={470} oy={380}><Sync f="IMG_4771" a={S.room} /></Cam>
        {T && <>
          <Hit t={t} a={S.w1} b={S.came + 0.2} text="В СЛЕЗАХ," x={72} y={240} size={112} rot={-3} />
          <Hit t={t} a={S.w2} b={S.came + 0.2} text="В СОПЛЯХ" x={72} y={250} size={112} pink rot={3} align="right" />
        </>}
        {T && <AbsoluteFill style={{background: `rgba(8,53,74,${0.82 * io(t, S.came, 0.3)})`}} />}
        {T && <Stack t={t} a={S.came + 0.15} b={end('room') + 0.2} y={760} align="center" glow={false} lines={[{text: 'А ВОТ С ЧЕМ', size: 120}, {text: 'ОНА К НАМ *ПРИШЛА…*', size: 120, a: S.came + 0.45}]} />}
      </Layer>

      {/* 14 — before, a new picture every two seconds: the bend, the belly, the profile, the surgeon's hands */}
      <Layer t={t} a={S.before} b={end('before')} drift={0}>
        <Cam t={t} a={S.before} d={2.2} s0={1.0} s1={1.12} ox={540} oy={1150}><Clip file="v4664.mp4" a={S.before} from={5.9} /></Cam>
      </Layer>
      <Layer t={t} a={S.b2} b={end('b2')} drift={0}>
        <Cam t={t} a={S.b2} d={2.2} s0={1.05} s1={1.3} ox={560} oy={1080}><Clip file="v4663.mp4" a={S.b2} from={2.4} /></Cam>
      </Layer>
      <Layer t={t} a={S.b3} b={end('b3')} drift={0}>
        <Cam t={t} a={S.b3} d={2.2} s0={1.0} s1={1.12} ox={560} oy={1000}><Img src={staticFile('ph_4653.jpg')} style={{position: 'absolute', width: 1080, height: 1920}} /></Cam>
      </Layer>
      <Layer t={t} a={S.b4} b={end('b4')} drift={0}>
        <Cam t={t} a={S.b4} d={2.4} s0={1.05} s1={1.22} ox={520} oy={900}><Clip file="v4639.mp4" a={S.b4} from={3.0} /></Cam>
      </Layer>
      {T && <>
        <Hit t={t} a={S.age} b={S.belly} text="41 ГОД" x={72} y={260} size={170} />
        <Hit t={t} a={S.births} b={S.belly} text="3 РОДОВ" x={72} y={420} size={170} pink />
      </>}

      {/* 23 — why the belly sticks out: her hands on it, a still with the outline, then the diastasis in 3D */}
      <Layer t={t} a={S.belly} b={end('belly')} drift={0}>
        {t < S.freeze ? <Sync f="IMG_4639" a={S.belly} /> : <Freeze frame={Math.round(S.freeze * FPS)}><Sync f="IMG_4639" a={S.belly} /></Freeze>}
        <AbsoluteFill style={{background: `rgba(8,53,74,${0.35 * eo(t, S.freeze, 0.3)})`}} />
        {t >= S.freeze && <svg width={1080} height={1920} style={{position: 'absolute', left: 0, top: 0}}>
          <ellipse cx={500} cy={905} rx={250} ry={190} fill="none" stroke={PINK} strokeWidth={5} strokeDasharray={1400} strokeDashoffset={1400 * (1 - io(t, S.freeze, 0.6))}
            style={{filter: 'drop-shadow(0 0 8px rgba(232,200,202,0.9))'}} />
        </svg>}
        {T && <Tag t={t} a={S.freeze + 0.4} text="ПЕРЕРАСТЯНУТА БРЮШНАЯ СТЕНКА" x={72} y={260} size={60} />}
      </Layer>
      <Layer t={t} a={S.dia} b={end('dia')} tr="fade" drift={0}>
        <AbsoluteFill style={{background: `radial-gradient(70% 50% at 50% 45%, #0f5674 0%, ${NAVY} 75%)`}} />
        <Diastasis3D d={body} op={lerp(1, 0.28, io(t, S.dia + 0.2, 0.9))} g={1 - io(t, S.sew + 0.3, 1.6)} sew={io(t, S.sew + 0.3, 1.6)} rotY={lerp(0.12, -0.04, io(t, S.dia, 4))} />
        <Shade top bottom k={0.9} />
        {T && <>
          <Stack t={t} a={S.dia + 0.2} b={end('dia') + 0.2} y={250} glow={false} lines={[{text: 'ДЕЛО НЕ ВСЕГДА', size: 116}, {text: 'В *ЛИШНЕМ ЖИРЕ*', size: 116, a: S.dia + 0.5}]} />
          <Tag t={t} a={S.dia + 1.0} b={S.sew + 0.2} text="ДИАСТАЗ" x={620} y={980} size={58} />
          <Tag t={t} a={S.sew + 0.5} text="ШВЫ НА МЫШЦАХ" x={560} y={980} size={58} />
          <Note t={t} a={S.dia + 0.6} b={end('dia')} text="схема: кожа показана полупрозрачной, прямые мышцы живота и белая линия" y={1340} size={24} />
        </>}
      </Layer>

      {/* 36 — the breast: the lift imitated by hand (a thin line along it), then the upper pole she points at, then a scheme */}
      <Layer t={t} a={S.breast} b={end('breast')} drift={0}>
        <Cam t={t} a={S.breast} d={5} s0={1.15} s1={1.35} ox={600} oy={560}><Sync f="IMG_4639" a={S.breast} /></Cam>
        {T && <svg width={1080} height={1920} style={{position: 'absolute', left: 0, top: 0}}>
          <path d="M 250 520 C 290 380, 520 360, 600 470" fill="none" stroke={PINK} strokeWidth={5} strokeLinecap="round" strokeDasharray={600} strokeDashoffset={600 * (1 - io(t, S.lift + 0.6, 0.9))}
            style={{filter: 'drop-shadow(0 0 6px rgba(232,200,202,0.9))'}} />
        </svg>}
        {T && <Tag t={t} a={S.lift + 0.3} text="ИМИТАЦИЯ ПОДТЯЖКИ" x={72} y={260} size={62} />}
      </Layer>
      <Layer t={t} a={S.br2} b={end('br2')} drift={0}>
        <Cam t={t} a={S.br2} d={3} s0={1.2} s1={1.4} ox={600} oy={520}><Sync f="IMG_4639" a={S.br2} /></Cam>
        {T && <svg width={1080} height={1920} style={{position: 'absolute', left: 0, top: 0}}>
          <ellipse cx={600} cy={430} rx={300} ry={120} fill="rgba(255,233,168,0.12)" stroke={PINK} strokeWidth={4} strokeDasharray="16 12" opacity={eo(t, S.empty - 0.3, 0.4)} />
        </svg>}
        {T && <Tag t={t} a={S.empty - 0.2} text="ВЕРХНИЙ ПОЛЮС ПУСТОЙ" x={72} y={260} size={62} />}
      </Layer>
      <Layer t={t} a={S.scheme} b={end('scheme')} tr="fade" drift={0}>
        <BreastScheme t={t} a={S.scheme} p={io(t, S.scheme + 0.3, 1.2)} f={io(t, S.scheme + 1.6, 1.6)} />
        {T && <>
          <Stack t={t} a={S.noimp} b={end('scheme') + 0.2} y={250} glow={false} lines={[{text: 'И ВСЁ ЭТО', size: 120}, {text: '*БЕЗ ИМПЛАНТОВ*', size: 140, a: S.noimp + 0.3}]} />
          <Note t={t} a={S.scheme + 0.4} b={end('scheme')} text="условная схема" y={1340} size={24} />
        </>}
      </Layer>

      {/* 50 — the four steps on a turning 3D body */}
      <Layer t={t} a={S.ops} b={end('ops')} tr="fade" drift={0}>
        <AbsoluteFill style={{background: `radial-gradient(70% 50% at 60% 45%, #0f5674 0%, ${NAVY} 75%)`}} />
        <div style={{position: 'absolute', left: 230, top: 0, width: 1080, height: 1920}}>
          <Body3D d={body} rotY={lerp(-0.7, 0.9, io(t, S.ops - 0.3, end('ops') - S.ops + 0.6))} dist={10.5} fy={2.7} breast={-0.15} sag={lerp(0.7, 0.15, io(t, S.o1, 1))}
            zA={k === 0 || k === 1 ? 1 : 0.35 * (k > 1 ? 1 : 0)} zG={k === 1 ? 1 : 0} zB={k >= 2 ? 1 : 0} />
        </div>
        {T && <div style={{position: 'absolute', left: 72, top: 520}}>
          {OPS.map(([n, name, key], i) => {
            const p = spr(t, S[key] - 0.1, 12, 0.7, 180); if (p <= 0.001) return null;
            return <div key={i} style={{marginBottom: 26, opacity: clamp(p * 2) * (i === k ? 1 : 0.6), transform: `translateX(${(1 - p) * -60}px)`}}>
              <div style={{fontFamily: BEBAS, fontSize: 60, color: PINK, lineHeight: 1}}>{n}</div>
              <div style={{fontFamily: BEBAS, fontSize: i === k ? 76 : 60, color: WHITE, lineHeight: 1, textShadow: '0 4px 16px rgba(0,10,20,0.6)'}}>{name}</div>
            </div>;
          })}
          <div style={{fontFamily: MONT, fontWeight: 300, fontSize: 28, color: WHITE, marginTop: 10, opacity: eo(t, S.o4 + 0.4, 0.4)}}>за одну операцию</div>
        </div>}
      </Layer>

      {/* 57 — the result right after the operation: the waist, the flat belly, the breast (from the head end), the upper pole */}
      <Layer t={t} a={S.result} b={end('result')} tr="fade" drift={0}>
        <Cam t={t} a={S.flat - 0.2} d={1.2} s0={1.0} s1={1.55} ox={600} oy={1280}><Sync f="IMG_4519" a={S.result} /></Cam>
        {T && <svg width={1080} height={1920} style={{position: 'absolute', left: 0, top: 0, opacity: win(t, S.waist, S.flat - 0.1, 0.3, 0.3)}}>
          <path d="M 380 1150 C 450 1200, 560 1200, 640 1150" fill="none" stroke={PINK} strokeWidth={5} strokeLinecap="round" />
          <path d="M 380 1430 C 450 1380, 560 1380, 640 1430" fill="none" stroke={PINK} strokeWidth={5} strokeLinecap="round" />
        </svg>}
        {T && <Tag t={t} a={S.waist} b={S.flat} text="ТАЛИЯ" x={72} y={980} size={64} />}
        {T && <Tag t={t} a={S.flat + 0.2} b={S.blift} text="ПЛОСКИЙ ЖИВОТ" x={72} y={420} size={64} />}
        {T && <Before t={t} a={S.flat + 1.0} b={S.blift - 0.1} />}
      </Layer>
      <Layer t={t} a={S.blift} b={end('blift')} drift={0}>
        <Cam t={t} a={S.blift} d={1.4} s0={1.4} s1={1.6} ox={200} oy={1230}><Sync f="IMG_4519" a={S.blift} /></Cam>
        {T && <Tag t={t} a={S.blift + 0.2} text="ПОДТЯЖКА ГРУДИ" x={72} y={420} size={64} />}
      </Layer>
      <Layer t={t} a={S.round} b={end('round')} drift={0}>
        <Cam t={t} a={S.round} d={3} s0={1.0} s1={1.12} ox={400} oy={1300}><Clip file="v4521.mp4" a={S.round} from={1.0} /></Cam>
        {T && <Tag t={t} a={S.vol} text="БОЛЬШЕ ОБЪЁМ" x={72} y={420} size={64} />}
        {T && <Before t={t} a={S.round + 0.6} b={end('round') - 0.1} />}
      </Layer>
      <Layer t={t} a={S.push} b={end('push')} drift={0}>
        <Cam t={t} a={S.push - 0.3} d={1.2} s0={1.3} s1={1.75} ox={230} oy={1200}><Sync f="IMG_4519" a={S.push} /></Cam>
        {T && <svg width={1080} height={1920} style={{position: 'absolute', left: 0, top: 0}}>
          <path d="M 140 1020 C 260 900, 430 920, 520 1040" fill="none" stroke={PINK} strokeWidth={6} strokeLinecap="round" strokeDasharray={600} strokeDashoffset={600 * (1 - io(t, S.push, 0.6))}
            style={{filter: 'drop-shadow(0 0 8px rgba(232,200,202,0.9))'}} />
        </svg>}
        {T && <Hit t={t} a={S.push} b={end('push') + 0.2} text="ПУШ-АП ЭФФЕКТ" x={72} y={420} size={120} pink />}
      </Layer>
      {T && t >= S.result && t < end('push') && <Tag t={t} a={S.result + 0.2} b={end('push')} text={AFTER} x={72} y={260} size={58} dark />}

      {/* 75 — a day later: she walks; her words, in step with her face; held on her last frame */}
      <Layer t={t} a={S.walk} b={end('walk')} tr="fade" drift={0}>
        <Cam t={t} a={S.walk} d={3.2} s0={1.0} s1={1.08} ox={540} oy={900}><Clip file="walk.mp4" a={S.walk} from={0} /></Cam>
        {T && <Stack t={t} a={S.walk + 0.3} b={end('walk') + 0.2} y={1020} align="center" glow lines={[{text: '24 ЧАСА', size: 190}, {text: 'ПОСЛЕ *ОПЕРАЦИИ*', size: 100, a: S.walk + 0.6}]} />}
      </Layer>
      <Layer t={t} a={S.talk} b={DUR} drift={0}>
        <Cam t={t} a={S.talk} d={DUR - S.talk} s0={1.12} s1={1.25} ox={480} oy={680}>
          {t < S.vend ? <Sync f="IMG_4771" a={S.talk} /> : <Freeze frame={Math.round(S.vend * FPS) - 2}><Sync f="IMG_4771" a={S.talk} /></Freeze>}
        </Cam>
        {T && <AbsoluteFill style={{background: `rgba(8,53,74,${0.55 * io(t, S.fin, 0.5)})`}} />}
        {T && <Stack t={t} a={S.fin} b={DUR + 1} y={980} align="center" glow={false} lines={[{text: 'ВЧЕРА ХОТЕЛА', size: 120}, {text: 'ОТКАЗАТЬСЯ ОТ *ОПЕРАЦИИ…*', size: 96, a: S.fin + 0.4}]} />}
        {T && <Note t={t} a={S.fin + 1.4} b={DUR + 1} text="Подписывайтесь, чтобы увидеть результат моей пациентки после восстановления" y={1250} x={120} w={840} size={32} center />}
      </Layer>
    </>
  );
};

export const Reel: React.FC<{clean?: boolean}> = ({clean = false}) => {
  const t = useCurrentFrame() / FPS;
  const body = useBody();
  return (
    <AbsoluteFill style={{background: NAVY}}>
      <Fonts />
      <Audio src={staticFile(AUDIO)} />
      <Pozd t={t} clean={clean} body={body} />
      {!clean && <Captions t={t} />}
      <Logo />
    </AbsoluteFill>
  );
};
