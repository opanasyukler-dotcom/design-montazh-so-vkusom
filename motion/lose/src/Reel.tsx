import React, {useEffect, useState} from 'react';
import {AbsoluteFill, Audio, Freeze, Img, OffthreadVideo, Sequence, continueRender, delayRender, staticFile, useCurrentFrame} from 'remotion';
import {AUDIO, BEBAS, DUR, FPS, LINES, MONT, NAVY, NAVY2, PIECES, PINK, S, WHITE, clamp, eo, io, lerp, spr, win} from './lib';
import {Words} from './ui';
import {Apron3D, Body3D, BodyData, buildBody} from './scenes3d';

/* Reel «Худеете ради живота?»: the surgeon in camera (cut out of her background, or in a circle), the blogger full screen,
   the 3D body, a cartoon woman on the scales, the surgeon's own markup. The blogger's face is not blurred (the client asked). */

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
const LAYERS = ['hook', 'm3d', 'blog', 'z2', 'z3', 'scan', 'prof', 'apron', 'local', 'rot', 'toon', 'plan', 'fin'];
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
const MIR = {on: false};
const Talk: React.FC<{file: string; a: number; b: number; style?: React.CSSProperties; transparent?: boolean}> = ({file, a, b, style, transparent}) => {
  const ps = [...PIECES].sort((x, y) => x.t - y.t), cuts = [a, ...ps.map((p) => p.t).filter((x) => x > a && x < b), b];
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
    <Talk file="f25cut.webm" a={a} b={b} transparent />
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
        <div style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 1920, transform: `scale(${k})`, transformOrigin: '0 0'}}><Talk file="f25.mp4" a={a} b={b} /></div>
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
        <Talk file="f25cut.webm" a={a} b={b} transparent />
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
    <div data-txt style={{position: 'absolute', left: x, width: w, top: y, opacity: o}}>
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
  if ((t >= S.plan - 0.1 && t < S.fin) || (t >= S.sB - 0.6 && t < S.prof)) return null;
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

/* ------------------------------------------------------------------ the weight counter: 104 → 82, then −22 КГ */
const Counter: React.FC<{t: number; a: number; b: number}> = ({t, a, b}) => {
  const o = win(t, a - 0.3, b, 0.3, 0.3); if (o <= 0) return null;
  const p = io(t, S.kg0, S.kg1 - S.kg0 + 0.25), kg = Math.round(lerp(104, 82, p));
  const s22 = spr(t, S.kg22, 10, 0.7, 200), pop = 1 + 0.08 * Math.sin(clamp((t - S.kg1) / 0.3) * Math.PI);
  return (
    <div data-txt style={{position: 'absolute', left: 72, top: 250, width: 936, opacity: o, transform: `translateY(${(1 - eo(t, a - 0.3, 0.4)) * -30}px)`}}>
      <div style={{display: 'inline-flex', alignItems: 'baseline', gap: 16, padding: '6px 34px 0', borderRadius: 34, background: 'rgba(0,12,40,0.72)', border: `2px solid rgba(233,197,193,0.7)`,
        backdropFilter: 'blur(10px)', transform: `scale(${pop})`, transformOrigin: '0% 50%'}}>
        <div style={{fontFamily: BEBAS, fontSize: 170, lineHeight: 1, color: p >= 1 ? PINK : WHITE, fontVariantNumeric: 'tabular-nums', width: 230}}>{kg}</div>
        <div style={{fontFamily: BEBAS, fontSize: 80, color: WHITE, lineHeight: 1}}>КГ</div>
      </div>
      <div style={{marginTop: 14, fontFamily: MONT, fontWeight: 300, fontSize: 30, color: WHITE, textShadow: '0 2px 10px rgba(0,5,20,0.9)', opacity: eo(t, S.kg0, 0.4)}}>было 104 кг · сейчас 82 кг</div>
      {s22 > 0.001 && <div style={{position: 'absolute', left: 430, top: 40, padding: '10px 30px 2px', borderRadius: 40, background: PINK, fontFamily: BEBAS, fontSize: 110, color: NAVY, lineHeight: 1,
        transform: `scale(${lerp(0.3, 1, s22)}) rotate(${lerp(-12, -4, s22)}deg)`, opacity: clamp(s22 * 2), whiteSpace: 'nowrap', boxShadow: '0 14px 40px rgba(0,5,20,0.4)'}}>−22 КГ</div>}
    </div>
  );
};

/* ------------------------------------------------------------------ the scan of her figure: a line sweeps down, then the zones are marked */
const ScanLine: React.FC<{t: number; a: number; d: number}> = ({t, a, d}) => {
  const p = io(t, a, d); if (t < a || p >= 1) return null; const y = lerp(200, 1800, p);
  return (
    <AbsoluteFill>
      <div style={{position: 'absolute', left: 0, top: 0, width: 1080, height: y, background: 'rgba(233,197,193,0.07)',
        backgroundImage: 'linear-gradient(rgba(233,197,193,0.25) 1px, transparent 1px), linear-gradient(90deg, rgba(233,197,193,0.25) 1px, transparent 1px)', backgroundSize: '60px 60px'}} />
      <div style={{position: 'absolute', left: 0, top: y - 3, width: 1080, height: 6, background: PINK, boxShadow: `0 0 30px 10px rgba(233,197,193,0.7)`}} />
    </AbsoluteFill>
  );
};
/** a zone marked on the photo: a dot with a ring, a thin line to a label */
const Mark: React.FC<{t: number; a: number; b: number; px: number; py: number; lx: number; ly: number; name: string; verdict: string; hot?: boolean; right?: boolean}> =
  ({t, a, b, px, py, lx, ly, name, verdict, hot, right}) => {
  const o = win(t, a, b, 0.2, 0.25); if (o <= 0) return null;
  const p = eo(t, a, 0.45), q = eo(t, a + 0.3, 0.45), c = hot ? PINK : WHITE, ring = 1 + 0.25 * Math.sin((t - a) * 6);
  const ex = lerp(px, lx, p), ey = lerp(py, ly, p);
  return (
    <AbsoluteFill style={{opacity: o}}>
      <svg width={1080} height={1920} style={{position: 'absolute', left: 0, top: 0}}>
        <circle cx={px} cy={py} r={14} fill={c} />
        <circle cx={px} cy={py} r={34 * ring} fill="none" stroke={c} strokeWidth={3} opacity={0.8} />
        <line x1={px} y1={py} x2={ex} y2={ey} stroke={c} strokeWidth={3} />
      </svg>
      <div style={{position: 'absolute', ...(right ? {right: 1080 - lx} : {left: lx}), top: ly - 50, opacity: clamp(q * 2), transform: `translateY(${(1 - q) * 16}px)`, textAlign: right ? 'right' : 'left'}}>
        <div style={{display: 'inline-block', padding: '4px 22px 0', borderRadius: 24, background: hot ? PINK : 'rgba(0,12,40,0.78)', border: `2px solid ${c}`,
          fontFamily: BEBAS, fontSize: hot ? 76 : 62, color: hot ? NAVY : WHITE, lineHeight: 1.05}}>{name}</div>
        <div style={{marginTop: 8, fontFamily: MONT, fontWeight: hot ? 600 : 400, fontSize: 30, color: hot ? PINK : WHITE, textShadow: '0 2px 10px rgba(0,5,20,0.95)'}}>{hot ? '✕ ' : '✓ '}{verdict}</div>
      </div>
    </AbsoluteFill>
  );
};

/** the buttocks are not seen from the front: a small inset from her back photo, with its label */
const Inset: React.FC<{t: number; a: number; b: number}> = ({t, a, b}) => {
  const o = win(t, a, b, 0.2, 0.25); if (o <= 0) return null; const s = spr(t, a, 12, 0.7, 170), q = eo(t, a + 0.25, 0.4);
  const W_ = 400, H_ = 400, k = W_ / 780;   // the back photo, x 200–980, y 1140–1920: the waist to the thighs
  return (
    <div style={{position: 'absolute', right: 72, top: 395, opacity: o, display: 'flex', flexDirection: 'column', alignItems: 'flex-end'}}>
      <div style={{display: 'inline-block', padding: '4px 22px 0', borderRadius: 24, background: 'rgba(0,12,40,0.78)', border: `2px solid ${WHITE}`, fontFamily: BEBAS, fontSize: 62, color: WHITE, lineHeight: 1.05,
        opacity: clamp(q * 2)}}>ЯГОДИЦЫ</div>
      <div style={{marginTop: 6, fontFamily: MONT, fontWeight: 400, fontSize: 30, color: WHITE, textShadow: '0 2px 10px rgba(0,5,20,0.95)', opacity: clamp(q * 2)}}>✓ устраивают</div>
      <div style={{marginTop: 12, width: W_, height: H_, borderRadius: 22, overflow: 'hidden', border: `4px solid ${WHITE}`, boxShadow: '0 14px 34px rgba(0,5,20,0.5)',
        transform: `scale(${lerp(0.5, 1, s)})`, transformOrigin: '100% 0', opacity: clamp(s * 2), position: 'relative'}}>
        <Img src={staticFile('ph_back.jpg')} style={{position: 'absolute', left: -200 * k, top: -1140 * k, width: 1080 * k, height: 1920 * k}} />
        <div style={{position: 'absolute', right: 10, bottom: 8, fontFamily: MONT, fontWeight: 600, fontSize: 18, color: WHITE, letterSpacing: 2, textShadow: '0 1px 6px rgba(0,0,0,0.9)'}}>ВИД СО СПИНЫ</div>
      </div>
    </div>
  );
};

/* ------------------------------------------------------------------ the cartoon woman in profile, facing right, on the scales.
   v = her volume (1 = 104 kg, 0 = slim): the bust, the belly and the buttocks all go together; the skin of the belly stays and hangs */
const SKIN = '#f3c9a8', SKIN2 = '#e2ad8a', HAIR = '#3b2a26', TOP = '#d76d80', TOP2 = '#b85568', PANTS = '#3d5598', PANTS2 = '#2c4078';
type Pt = [number, number];
const smooth = (P: Pt[]) => {     // a closed Catmull-Rom curve through the points
  const n = P.length; let d = `M ${P[0][0]} ${P[0][1]}`;
  for (let i = 0; i < n; i++) {
    const p0 = P[(i - 1 + n) % n], p1 = P[i], p2 = P[(i + 1) % n], p3 = P[(i + 2) % n];
    d += ` C ${p1[0] + (p2[0] - p0[0]) / 6} ${p1[1] + (p2[1] - p0[1]) / 6}, ${p2[0] - (p3[0] - p1[0]) / 6} ${p2[1] - (p3[1] - p1[1]) / 6}, ${p2[0]} ${p2[1]}`;
  }
  return d + ' Z';
};
const silhouette = (v: number): Pt[] => [
  [512, 600], [498, 660], [492 - 6 * v, 760], [500 - 4 * v, 860], [470 - 60 * v, 960], [462 - 74 * v, 1040], [486 - 40 * v, 1120], [508 - 10 * v, 1200],
  [500, 1270], [502, 1330], [612, 1334], [566, 1262], [574, 1196], [580 + 14 * v, 1110], [592 + 40 * v - 18 * (1 - v), 1046 + 6 * (1 - v)],
  [604 + 92 * v - 10 * (1 - v), 960 + 26 * (1 - v)], [590 + 44 * v, 868], [588 + 40 * v, 800], [606 + 70 * v, 752], [590 + 34 * v, 690], [560, 640], [552, 608],
];
const Toon: React.FC<{v: number; glow: number[]; kg: number}> = ({v, glow, kg}) => {
  const P = silhouette(v), ghost = silhouette(1), body = smooth(P);
  const zone = (cx: number, cy: number, r: number, g: number, id: string) => g > 0.01 && <g key={id}>
    <circle cx={cx} cy={cy} r={r * 1.6} fill="url(#tglow)" opacity={g} />
    <circle cx={cx} cy={cy} r={r} fill="none" stroke={PINK} strokeWidth={6} strokeDasharray="18 12" opacity={g} />
  </g>;
  return (
    <svg width={1080} height={1920} style={{position: 'absolute', left: 0, top: 0}}>
      <defs>
        <radialGradient id="tglow"><stop offset="0%" stopColor="#ff8d9a" stopOpacity={0.7} /><stop offset="100%" stopColor="#ff8d9a" stopOpacity={0} /></radialGradient>
        <clipPath id="tbody"><path d={body} /></clipPath>
      </defs>
      <ellipse cx={555} cy={1400} rx={260} ry={22} fill="rgba(0,0,0,0.35)" />
      {/* the scales */}
      <rect x={390} y={1330} width={330} height={52} rx={22} fill="#e8edf7" />
      <rect x={390} y={1366} width={330} height={16} rx={8} fill="#b9c3d8" />
      <rect x={470} y={1340} width={170} height={30} rx={8} fill="#1b2650" />
      <text x={555} y={1366} textAnchor="middle" fontFamily={BEBAS} fontSize={36} fill={PINK}>{kg} КГ</text>
      {/* the far arm */}
      <path d={`M 548 676 Q ${530 - 20 * v} 800, ${560 - 10 * v} 905`} stroke={SKIN2} strokeWidth={42} strokeLinecap="round" fill="none" />
      {/* where she was: the outline before */}
      <path d={smooth(ghost)} fill="none" stroke="rgba(255,255,255,0.55)" strokeWidth={3} strokeDasharray="10 10" opacity={clamp((1 - v) * 3)} />
      {/* the body: skin, the top over the bust, the leggings from the hips */}
      <path d={body} fill={SKIN} stroke="#b9775f" strokeWidth={8} />
      <g clipPath="url(#tbody)">
        <rect x={300} y={650} width={500} height={160} fill={TOP} />
        <rect x={300} y={650} width={60 + 200 * 0} height={160} fill={TOP2} opacity={0.4} />
        <rect x={300} y={1048 + 14 * (1 - v)} width={500} height={300} fill={PANTS} />
        <rect x={300} y={1048 + 14 * (1 - v)} width={520 - 40 * v} height={300} fill={PANTS2} opacity={0.35} />
        <path d={`M ${600 + 60 * v} ${1000 + 30 * (1 - v)} Q ${560 + 30 * v} ${1030 + 12 * (1 - v)}, ${520} ${1012}`} stroke={SKIN2} strokeWidth={5} fill="none" opacity={0.8} />
      </g>
      {/* the head */}
      <g transform="translate(548 520)">
        <rect x={-18} y={40} width={40} height={60} rx={16} fill={SKIN} />
        <ellipse cx={4} cy={0} rx={64} ry={70} fill={SKIN} />
        <path d="M -62 14 C -74 -62, 18 -100, 66 -30 C 40 -40, 6 -34, -16 -12 C -28 6, -40 26, -54 40 Z" fill={HAIR} />
        <path d="M -60 -18 C -110 0, -118 90, -96 150 C -84 110, -72 60, -50 20 Z" fill={HAIR} />
        <ellipse cx={40} cy={-6} rx={7} ry={9} fill="#2b2b3a" />
        <path d="M 30 -26 Q 42 -32 54 -24" stroke={HAIR} strokeWidth={5} fill="none" strokeLinecap="round" />
        <path d="M 34 30 Q 48 38 60 28" stroke="#b86a5c" strokeWidth={5} fill="none" strokeLinecap="round" />
        <circle cx={26} cy={16} r={12} fill="#f2a59a" opacity={0.6} />
      </g>
      {/* the zones */}
      {zone(612 + 60 * v, 750, 64 + 30 * v, glow[0], 'b')}
      {zone(458 - 60 * v, 1040, 76 + 34 * v, glow[1], 'g')}
      {zone(600 + 70 * v, 960, 82 + 40 * v, glow[2], 'a')}
      {/* the near arm */}
      <path d={`M 556 672 Q ${580 + 40 * v} 790, ${566 + 30 * v} 900`} stroke="#b9775f" strokeWidth={54} strokeLinecap="round" fill="none" />
      <path d={`M 556 672 Q ${580 + 40 * v} 790, ${566 + 30 * v} 900`} stroke={SKIN} strokeWidth={44} strokeLinecap="round" fill="none" />
      <path d={`M 556 672 L ${566 + 18 * v} 740`} stroke={TOP} strokeWidth={56} strokeLinecap="round" />
      <circle cx={566 + 30 * v} cy={918} r={25} fill={SKIN} />
    </svg>
  );
};
const ToonScene: React.FC<{t: number; a: number; b: number}> = ({t, a, b}) => {
  const v = 1 - 0.75 * io(t, a + 0.3, 3.6);
  const pulse = 0.7 + 0.3 * Math.sin((t - a) * 6);
  const g = [eo(t, S.lB - 0.1, 0.3), eo(t, S.lG - 0.1, 0.3), eo(t, a + 0.1, 0.3)].map((x) => x * pulse);
  const lab = (text: string, at: number, x: number, y: number) => <Tag t={t} a={at} text={text} x={x} y={y} size={60} dark />;
  return (
    <AbsoluteFill style={{background: `radial-gradient(70% 50% at 50% 50%, #17307a 0%, ${NAVY} 75%)`}}>
      <AbsoluteFill style={{transform: 'translateY(-20px) scale(1.05)', transformOrigin: '50% 58%'}}><Toon v={v} glow={g} kg={Math.round(lerp(104, 82, (1 - v) / 0.75))} /></AbsoluteFill>
      {lab('ЖИВОТ ↓', a + 0.2, 740, 960)}
      {lab('ГРУДЬ ↓', S.lB, 730, 680)}
      {lab('ЯГОДИЦЫ ↓', S.lG, 72, 1090)}
    </AbsoluteFill>
  );
};

/* ------------------------------------------------------------------ the reel */
const Lose: React.FC<{t: number; clean: boolean; body: BodyData | null}> = ({t, clean, body}) => {
  const L = (n: string) => [SC[n], end(n)] as const;
  const T = !clean;
  const [h0, h1] = L('hook'), [m0, m1] = L('m3d');
  // the 3D in the hook: the breast, then she turns for the buttocks, then back to the belly
  const turn1 = io(t, S.zG - 0.15, 0.7), turn2 = io(t, S.zA - 0.1, 0.7);
  const hookRot = 0.25 * Math.sin((t - m0) * 0.9) * (1 - turn1) + Math.PI * turn1 + Math.PI * turn2;
  const hookFy = lerp(lerp(4.5, 1.6, turn1), 2.4, turn2), hookDist = lerp(lerp(6.4, 6.8, turn1), 7.2, turn2);
  const [r0, r1] = L('rot');
  const shrink = io(t, r0 + 0.3, r1 - r0);
  return (
    <>
      {/* 0 — the hook: the surgeon alone, cut out on the brand backdrop */}
      <Layer t={t} a={h0} b={h1} drift={0}>
        <Push t={t} a={h0} b={h1} s0={1.0} s1={1.07} oy="35%"><Talk file="f25.mp4" a={h0} b={h1 + 0.5} /></Push>
        {T && <Stack t={t} a={h0 + 0.2} b={h1 + 0.4} y={990} align="center" lines={[{text: 'ХУДЕЕТЕ', size: 210}, {text: 'РАДИ *ЖИВОТА?*', size: 150, a: h0 + 0.75}]} />}
      </Layer>
      <Layer t={t} a={m0} b={m1} tr="zoom" drift={0}>
        <Body3D d={body} rotY={hookRot} dist={hookDist} fy={hookFy} zB={eo(t, S.zB - 0.1, 0.3) * (1 - turn2 * 0.6)} zG={eo(t, S.zG, 0.3) * (1 - turn2 * 0.6)}
          zA={eo(t, S.zA + 0.2, 0.4) * (0.75 + 0.25 * Math.sin(t * 7))} breast={lerp(-0.2, -0.95, io(t, S.zB, 0.8))} glutes={lerp(0, -1.0, io(t, S.zG + 0.2, 0.8))} sag={1.25} />
        {T && <>
          <Tag t={t} a={S.zB} b={S.zG} text="ГРУДЬ −" x={620} y={700} size={78} />
          <Tag t={t} a={S.zG + 0.25} b={S.zA} text="ЯГОДИЦЫ −" x={560} y={1000} size={78} />
          <Stack t={t} a={S.zA} b={m1 + 0.1} y={260} lines={[{text: 'А ЖИВОТ', size: 130}, {text: 'ТАК И *ОСТАНЕТСЯ?*', size: 112, a: S.zA + 0.35}]} />
          <Note t={t} a={m0 + 0.3} b={m1} text="условная медицинская визуализация" y={1350} x={520} w={488} size={24} />
        </>}
        <Corner t={t} a={m0} b={m1} side="l" />
      </Layer>

      {/* 9 — the real story: the blogger full screen, the shot changes every 2.5 s, the counter */}
      <Layer t={t} a={S.blog} b={end('blog')} tr="fade" drift={0.05}><Clip file="v7501.mp4" a={S.blog} from={0.0} /></Layer>
      <Layer t={t} a={S.z2} b={end('z2')} drift={0}>
        <Push t={t} a={S.z2} b={end('z2')} s0={1.3} s1={1.38} oy="22%"><Clip file="v7501.mp4" a={S.z2} from={2.7} /></Push>
      </Layer>
      <Layer t={t} a={S.z3} b={end('z3')} tr="slide" drift={0}>
        <Push t={t} a={S.z3} b={end('z3')} s0={1.1} s1={1.2} oy="22%"><Clip file="v7501.mp4" a={S.z3} from={12.7} /></Push>
      </Layer>
      {T && <Counter t={t} a={S.kg0} b={S.scan} />}
            <Corner t={t} a={S.blog} b={S.scan} side="r" />

      {/* 17 — the scan of her figure: the front, then the side with the zones */}
      <Layer t={t} a={S.scan} b={end('scan')} tr="fade" drift={0.05}>
        <Img src={staticFile('ph_front.jpg')} style={{position: 'absolute', width: 1080, height: 1920}} />
        <ScanLine t={t} a={S.scan + 0.15} d={1.9} />
        {T && <>
          <Stack t={t} a={S.scan + 0.2} b={end('scan') + 0.2} y={260} lines={[{text: 'ЧТО ЕЁ *УСТРАИВАЕТ?*', size: 110}]} />
          <Mark t={t} a={S.sB} b={end('scan')} px={655} py={1150} lx={1008} ly={990} name="ГРУДЬ" verdict="устраивает" right />
          <Inset t={t} a={S.sG} b={end('scan')} />
          <Mark t={t} a={S.sA} b={end('scan')} px={545} py={1610} lx={1008} ly={1370} name="ЖИВОТ" verdict="хочет скорректировать" hot right />
        </>}
      </Layer>


      {/* 24 — what the surgeon sees: her profile, then the apron in 3D */}
      <Layer t={t} a={S.prof} b={end('prof')} tr="zoom" drift={0}>
        <Push t={t} a={S.prof} b={end('prof')} s0={1.05} s1={1.32} ox="58%" oy="66%"><Clip file="v7501.mp4" a={S.prof} from={15.6} /></Push>
        {T && <Stack t={t} a={S.prof + 0.2} b={end('prof') + 0.2} y={260} lines={[{text: 'ЧТО ВИДИТ', size: 110}, {text: '*ХИРУРГ*', size: 170, a: S.prof + 0.45}]} />}
      </Layer>
      <Layer t={t} a={S.apron} b={end('apron')} tr="fade" drift={0}>
        <Apron3D t={t} a={S.apron} b={end('apron')} d={body} clean={clean} />
        <Circle t={t} a={S.apron} b={end('apron')} x={648} y={960} d={360} />
      </Layer>

      {/* 30 — the contradiction: «худеем мы не локально» */}
      <Layer t={t} a={S.local} b={end('local')} tr="zoom" drift={0.05}>
        <Talk file="f25.mp4" a={S.local} b={end('local') + 0.5} />
        {T && <>
          <div style={{position: 'absolute', left: 72, width: 936, top: 1010}}>
            <Words t={t} a={S.w1} text="ХУДЕЕМ" size={220} align="center" stagger={0} />
          </div>
          <div style={{position: 'absolute', left: 72, width: 936, top: 1215}}>
            <Words t={t} a={S.w2} text="*НЕ ЛОКАЛЬНО*" size={130} align="center" stagger={0.12} />
          </div>
        </>}
      </Layer>
      <Layer t={t} a={r0} b={r1} tr="out" drift={0}>
        <Body3D d={body} rotY={(t - S.lA) * 1.25} dist={11.2} fy={3.2} zB={0.9} zG={0.9} zA={0.9 * (0.7 + 0.3 * Math.sin(t * 6))}
          breast={lerp(-0.2, -0.9, shrink)} glutes={lerp(0, -0.9, shrink)} sag={lerp(1.0, 0.85, shrink)} nar={lerp(0, 0.7, shrink)} />
        {T && <>
          <Stack t={t} a={r0 + 0.1} b={r1 + 0.1} y={260} glow={false} lines={[{text: 'ХУДЕЕМ *НЕ ЛОКАЛЬНО*', size: 96}]} />
          <Note t={t} a={r0 + 0.5} b={r1} text="объёмы уходят сразу во всех зонах" y={380} size={34} />
          <Tag t={t} a={S.lA} b={r1} text="ЖИВОТ" x={700} y={1010} size={72} />
          <Note t={t} a={r0 + 0.3} b={r1} text="условная медицинская визуализация" y={1350} center x={72} />
        </>}
        <Corner t={t} a={r0} b={r1} side="l" />
      </Layer>
      <Layer t={t} a={S.toon} b={end('toon')} tr="slide" drift={0}>
        <ToonScene t={t} a={S.toon} b={end('toon')} />
        {T && <Stack t={t} a={S.toon + 0.1} b={end('toon') + 0.1} y={260} glow={false} lines={[{text: 'УХОДИТ *ВЕЗДЕ*', size: 120}]} />}
      </Layer>

      {/* 40 — the plan, on her own markup */}
      <Layer t={t} a={S.plan} b={end('plan')} tr="slide" drift={0}>
        <Push t={t} a={S.plan} b={end('plan')} s0={1.0} s1={1.12} oy="22%"><Clip file="rec.mp4" a={S.recA} from={0} /></Push>
        {T && <Plan t={t} a={S.plan} b={end('plan')} />}
      </Layer>

      {/* 50 — the end: the consultation */}
      <Layer t={t} a={S.fin} b={DUR} tr="fade" drift={0}>
        <Push t={t} a={S.fin} b={DUR} s0={1.0} s1={1.06} oy="35%">
          {t < VEND ? <Talk file="f25.mp4" a={S.fin} b={DUR} /> : <Freeze frame={Math.round(VEND * FPS) - 2}><Talk file="f25.mp4" a={S.fin} b={DUR} /></Freeze>}
        </Push>
        {T && <>
          <Stack t={t} a={S.fin + 0.2} b={S.cons - 0.5} y={990} align="center" lines={[{text: 'ЕСЛИ ВЫ ХУДЕЕТЕ', size: 120, a: S.fin + 0.6}, {text: 'РАДИ ПЛОСКОГО', size: 120, a: S.flat - 0.15},
            {text: '*ЖИВОТА*', size: 150, a: S.flat + 0.35}]} />
          <Stack t={t} a={S.cons - 0.45} b={DUR + 1} y={975} align="center" lines={[{text: 'ПРИХОДИТЕ НА', size: 110}]} />
          <Big t={t} a={S.cons - 0.1} />
          <Note t={t} a={S.cons + 0.8} b={DUR + 1} text="посмотрим, какие варианты коррекции возможны именно в вашем случае" y={1265} size={32} center />
        </>}
      </Layer>
    </>
  );
};
const Big: React.FC<{t: number; a: number}> = ({t, a}) => {
  const s = spr(t, a, 10, 0.8, 170); if (s <= 0.001) return null;
  return <div style={{position: 'absolute', left: 540, top: 1090, translate: '-50% 0', padding: '10px 34px 0', borderRadius: 40, background: PINK, fontFamily: BEBAS, fontSize: 150, lineHeight: 1.02, color: NAVY,
    transform: `scale(${lerp(0.4, 1, s)})`, transformOrigin: '50% 50%', opacity: clamp(s * 2), boxShadow: '0 20px 50px rgba(0,5,20,0.45)', whiteSpace: 'nowrap'}}>КОНСУЛЬТАЦИЮ</div>;
};
const PLAN = [['01', 'АБДОМИНОПЛАСТИКА'], ['02', 'ЛИПОСАКЦИЯ 360°'], ['03', 'УШИВАНИЕ ДИАСТАЗА'], ['04', 'ПЕРЕМЕЩЕНИЕ ПУПКА']];
const Plan: React.FC<{t: number; a: number; b: number}> = ({t, a, b}) => {
  const at = [S.p1, S.p2, S.p3, S.p4], k = at.filter((x) => t >= x - 0.1).length - 1;
  return (
    <>
      {at.map((x, i) => {
        if (i !== k) return null;
        const p = eo(t, x - 0.1, 0.45), o = i === 3 ? 1 : 1 - io(t, at[i + 1] - 0.3, 0.2);
        return <div data-txt key={i} style={{position: 'absolute', left: 72, top: 245, display: 'flex', alignItems: 'baseline', gap: 20, opacity: clamp(p * 2) * o, transform: `translateX(${(1 - p) * -60}px)`}}>
          <div style={{fontFamily: BEBAS, fontSize: 110, color: PINK, lineHeight: 1, textShadow: '0 6px 24px rgba(0,5,20,0.6)'}}>{PLAN[i][0]}</div>
          <div style={{fontFamily: BEBAS, fontSize: 110, color: WHITE, lineHeight: 1, textShadow: '0 6px 24px rgba(0,5,20,0.6)', whiteSpace: 'nowrap'}}>{PLAN[i][1]}</div>
        </div>;
      })}
      <div style={{position: 'absolute', left: 72, top: 420}}>
        {PLAN.map((P, i) => {
          if (i >= k) return null; const p = eo(t, at[i + 1] - 0.1, 0.4);
          return <div data-txt key={i} style={{display: 'flex', alignItems: 'center', gap: 10, marginBottom: 8, opacity: p, transform: `translateY(${(1 - p) * -20}px)`}}>
            <div style={{width: 30, height: 30, borderRadius: 15, background: PINK, color: NAVY, fontFamily: MONT, fontWeight: 700, fontSize: 18, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>✓</div>
            <div style={{fontFamily: MONT, fontWeight: 500, fontSize: 26, color: WHITE, textShadow: '0 2px 10px rgba(0,5,20,0.95)'}}>{P[0]} {P[1].charAt(0) + P[1].slice(1).toLowerCase()}</div>
          </div>;
        })}
      </div>
      <Note t={t} a={a + 0.5} b={b} text="предлагаемый план коррекции, не результат операции" y={362} size={26} />
    </>
  );
};

/** the mirror version: the pictures flipped left to right; every piece of text flipped back on its own, so it reads (the captions and the mark stay as they are) */
const MIRROR_CSS = `.mir [data-txt] { scale: -1 1; }
.mir [style*="font-family"]:not([style*="font-family"] *):not([data-txt] *) { scale: -1 1; }
.mir text { transform-box: fill-box; transform-origin: center; scale: -1 1; }`;
export const Reel: React.FC<{clean?: boolean; mirror?: boolean}> = ({clean = false, mirror = false}) => {
  const t = useCurrentFrame() / FPS;
  const body = useBody();
  MIR.on = mirror;
  return (
    <AbsoluteFill style={{background: NAVY}}>
      <Fonts />
      <Audio src={staticFile(AUDIO)} />
      {mirror && <style>{MIRROR_CSS}</style>}
      <AbsoluteFill className={mirror ? 'mir' : undefined} style={mirror ? {transform: 'scaleX(-1)'} : undefined}><Lose t={t} clean={clean} body={body} /></AbsoluteFill>
      {!clean && <Captions t={t} />}
      <Logo />
    </AbsoluteFill>
  );
};
