import React, {useEffect, useState} from 'react';
import {AbsoluteFill, Audio, Img, OffthreadVideo, Sequence, continueRender, delayRender, staticFile, useCurrentFrame} from 'remotion';
import {AUDIO, BEBAS, DUR, FPS, KIND, LINES, MONT, NAVY, PIECES, PINK, S, SRC, WHITE, clamp, eo, io, lerp, spr, win} from './lib';
import {Words} from './ui';
import {Apron3D, BodyData, Zones3D, buildBody} from './scenes3d';

/* ------------------------------------------------------------------ the brand: fonts, the mark, the 3D body */
/** the surgeon's mark, white: the A in a thin circle, then the name in light Montserrat */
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
const LAYERS = ['hook', 'hook2', 'apron', 'bend', 'm3d', 'iv', 'dyn', 'why', 'moves', 'op', 'lamp', 'mark', 'zones', 'pants', 'loose', 'res', 'fin', 'cta',
  'rew', 'before', 'before2', 'scheme', 'work'];
const ORDER = Object.entries(S).filter(([k]) => LAYERS.includes(k)).sort((a, b) => a[1] - b[1]);
function end(name: string) { const i = ORDER.findIndex(([n]) => n === name); return i + 1 < ORDER.length ? ORDER[i + 1][1] : DUR; }
type Tr = 'cut' | 'zoom' | 'slide' | 'fade' | 'up';
const Layer: React.FC<{t: number; a: number; b: number; tr?: Tr; children: React.ReactNode}> = ({t, a, b, tr = 'cut', children}) => {
  if (t < a || t >= b + 0.5) return null;
  const p = io(t, a, 0.42), q = eo(t, a, 0.42);
  let style: React.CSSProperties = {};
  if (tr === 'fade') style = {opacity: io(t, a, 0.5)};
  if (tr === 'zoom') style = {transform: `scale(${lerp(1.3, 1, q)})`, opacity: clamp(p * 2.2)};
  if (tr === 'slide') style = {transform: `translateX(${lerp(100, 0, q)}%)`};
  if (tr === 'up') style = {transform: `translateY(${lerp(100, 0, q)}%)`};
  return <AbsoluteFill style={style}><AbsoluteFill style={{transform: `scale(${lerp(1.0, 1.04, clamp((t - a) / Math.max(1, b - a)))})`}}>{children}</AbsoluteFill></AbsoluteFill>;
};
const Clip: React.FC<{file: string; a: number; from: number; style?: React.CSSProperties}> = ({file, a, from, style}) => (
  <Sequence from={Math.round(a * FPS)} layout="none">
    <OffthreadVideo src={staticFile(file)} muted startFrom={Math.max(0, Math.round(from * FPS))} style={{position: 'absolute', width: 1080, height: 1920, ...style}} />
  </Sequence>
);
/** the source second of file f heard at reel time r (from the voice piece that holds r, or the next one) */
const srcAt = (f: string, r: number) => {
  const ps = PIECES.filter((p) => p.f.startsWith(f)).sort((x, y) => x.t - y.t);
  const p = ps.find((q) => r <= q.t + (q.b - q.a)) ?? ps[ps.length - 1];
  return p.a + (r - p.t);
};
/** a clip in sync with the voice from reel time a */
const Sync: React.FC<{file: string; src: string; a: number; style?: React.CSSProperties}> = ({file, src, a, style}) => <Clip file={file} a={a} from={srcAt(src, a) - SRC[file]} style={style} />;
/** a clip pushed in on a point */
const Push: React.FC<{t: number; a: number; b: number; s0?: number; s1?: number; ox?: string; oy?: string; children: React.ReactNode}> = ({t, a, b, s0 = 1, s1 = 1.08, ox = '50%', oy = '50%', children}) =>
  <AbsoluteFill style={{transform: `scale(${lerp(s0, s1, io(t, a, Math.max(0.5, b - a)))})`, transformOrigin: `${ox} ${oy}`}}>{children}</AbsoluteFill>;
const Flash: React.FC<{t: number; a: number; d?: number; o?: number}> = ({t, a, d = 0.35, o = 0.85}) => {
  if (t < a - d || t > a + d) return null;
  return <AbsoluteFill style={{background: '#fffaf2', opacity: o * (1 - Math.abs(t - a) / d)}} />;
};

/* ------------------------------------------------------------------ text */
type Ln = {text: string; size: number; thin?: boolean; a?: number};
const Stack: React.FC<{t: number; a: number; b: number; lines: Ln[]; x?: number; y: number; w?: number; align?: 'left' | 'center'}> = ({t, a, b, lines, x = 72, y, w = 860, align = 'left'}) => {
  if (t < a - 0.02 || t >= b) return null;
  const o = 1 - io(t, b - 0.25, 0.25);
  return (
    <div style={{position: 'absolute', left: x, width: w, top: y, opacity: o}}>
      <div style={{position: 'absolute', left: -160, right: -160, top: -90, bottom: -90, opacity: 0.6 * eo(t, a, 0.3),
        background: 'radial-gradient(50% 50% at 50% 50%, rgba(0,12,40,0.6) 0%, rgba(0,12,40,0.25) 55%, rgba(0,12,40,0) 100%)'}} />
      {lines.map((L, i) => (
        <div key={i} style={{position: 'relative', marginTop: i ? -L.size * 0.1 : 0}}>
          <Words t={t} a={L.a ?? a + i * 0.3} text={L.text} size={L.size} align={align} font={L.thin ? MONT : BEBAS} weight={L.thin ? 300 : 400} gap={L.thin ? 0.28 : 0.22} lh={L.thin ? 1.2 : 0.95} />
        </div>
      ))}
    </div>
  );
};
const Note: React.FC<{t: number; a: number; b: number; text: string; x?: number; y: number; w?: number; size?: number; center?: boolean}> = ({t, a, b, text, x = 72, y, w = 860, size = 28, center}) => {
  const o = win(t, a, b, 0.4, 0.25); if (o <= 0) return null;
  return <div style={{position: 'absolute', left: x, top: y, width: w, fontFamily: MONT, fontWeight: 400, fontSize: size, lineHeight: 1.3, color: WHITE, opacity: o, textAlign: center ? 'center' : 'left',
    transform: `translateY(${(1 - eo(t, a, 0.4)) * 16}px)`, textShadow: '0 2px 12px rgba(0,5,20,0.9), 0 0 3px rgba(0,5,20,0.7)'}}>{text}</div>;
};
/** a pink pill label */
const Tag: React.FC<{t: number; a: number; b?: number; text: string; x?: number; y: number; size?: number; right?: number}> = ({t, a, b = 999, text, x = 72, y, size = 56, right}) => {
  const o = win(t, a, b, 0.2, 0.25); if (o <= 0) return null; const s = spr(t, a, 12, 0.7, 180);
  return <div style={{position: 'absolute', ...(right === undefined ? {left: x} : {right}), top: y, padding: '6px 28px 2px', borderRadius: 40, background: PINK, fontFamily: BEBAS, fontSize: size, lineHeight: 1.05,
    color: NAVY, opacity: o * clamp(s * 2), transform: `scale(${lerp(0.7, 1, s)})`, transformOrigin: right === undefined ? '0% 50%' : '100% 50%', whiteSpace: 'nowrap'}}>{text}</div>;
};
/** an incoming chat message: a bubble (optionally with the sender's name above it) that pops in */
const Bubble: React.FC<{t: number; a: number; b: number; text: string; from?: string; x?: number; y: number; size?: number}> = ({t, a, b, text, from, x = 72, y, size = 46}) => {
  const o = win(t, a, b, 0.12, 0.3); if (o <= 0) return null; const s = spr(t, a, 11, 0.6, 220);
  return (
    <div style={{position: 'absolute', left: x, top: y, opacity: o, transform: `scale(${lerp(0.4, 1, s)})`, transformOrigin: '0% 100%'}}>
      {from && <div style={{fontFamily: MONT, fontWeight: 600, fontSize: size * 0.5, color: PINK, marginLeft: 22, marginBottom: 8, letterSpacing: 1, textShadow: '0 2px 10px rgba(0,5,20,0.8)'}}>{from}</div>}
      <div style={{display: 'inline-block', padding: `${size * 0.42}px ${size * 0.62}px`, borderRadius: size * 0.9, borderBottomLeftRadius: size * 0.2, background: 'rgba(255,255,255,0.96)',
        fontFamily: MONT, fontWeight: 500, fontSize: size, color: '#16213e', boxShadow: '0 18px 40px rgba(0,5,20,0.35)', whiteSpace: 'nowrap'}}>{text}</div>
    </div>
  );
};

/* ------------------------------------------------------------------ the captions: low, centred on the frame */
const Captions: React.FC<{t: number}> = ({t}) => {
  const i = LINES.findIndex((c, k) => t >= c.t - 0.06 && t < Math.min(c.e + 0.3, k + 1 < LINES.length ? LINES[k + 1].t - 0.06 : 99));
  if (i < 0) return null; const c = LINES[i];
  const p = spr(t, c.t - 0.06, 14, 0.8, 200);
  const ws = c.text.split(' '), dur = Math.max(0.3, c.e - c.t);
  return (
    <div style={{position: 'absolute', left: 144, width: 792, top: 1462, display: 'flex', flexDirection: 'column', alignItems: 'center', transform: `translateY(-50%) scale(${lerp(0.88, 1, p)})`, opacity: clamp(p * 2)}}>
      {c.who !== '' && <div style={{fontFamily: MONT, fontWeight: 600, fontSize: 20, letterSpacing: 4, color: PINK, textTransform: 'uppercase', marginBottom: 6, textShadow: '0 2px 10px rgba(0,5,20,0.7)'}}>{c.who}</div>}
      <div style={{display: 'flex', flexWrap: 'wrap', justifyContent: 'center', columnGap: 10, padding: '9px 24px', borderRadius: 999, background: 'rgba(0,12,40,0.58)',
        backdropFilter: 'blur(12px)', WebkitBackdropFilter: 'blur(12px)', maxWidth: 792}}>
        {ws.map((w, j) => {
          const wt = c.t + (j / ws.length) * dur, said = t >= wt - 0.03;
          return <span key={j} style={{fontFamily: MONT, fontWeight: 400, fontSize: 33, color: said ? WHITE : 'rgba(255,255,255,0.45)', display: 'inline-block', transform: `translateY(${said ? 0 : 4}px)`}}>{w}</span>;
        })}
      </div>
    </div>
  );
};

/* ------------------------------------------------------------------ the apron's outline on the before clip (she lifts it) */
const ApronLine: React.FC<{t: number; a: number; b: number}> = ({t, a, b}) => {
  const o = win(t, a, b, 0.3, 0.3); if (o <= 0) return null;
  const p = io(t, a, 1.1), L = 2600;
  return (
    <svg width={1080} height={1920} style={{position: 'absolute', left: 0, top: 0, opacity: o}}>
      <path d="M 150 1180 C 230 1060, 850 1060, 930 1180 C 1010 1330, 930 1650, 540 1680 C 150 1650, 70 1330, 150 1180 Z" fill="rgba(233,197,193,0.12)"
        stroke={PINK} strokeWidth={5} strokeDasharray={`18 14`} strokeDashoffset={0} style={{clipPath: `inset(0 ${100 - p * 100}% 0 0)`}} />
      <path d="M 150 1180 C 230 1060, 850 1060, 930 1180" fill="none" stroke={WHITE} strokeWidth={2} strokeDasharray={L} strokeDashoffset={L * (1 - p)} opacity={0.6} />
    </svg>
  );
};

/* ------------------------------------------------------------------ the movements: a neutral figure in profile, the belly lit */
type Pose = {th: number; hipX: number; hipY: number; tL: number; tR: number; sL: number; sR: number; arm: number};
const STAND: Pose = {th: 0, hipX: 540, hipY: 1010, tL: 0, tR: 0, sL: 0, sR: 0, arm: 8};
const mix = (A: Pose, B: Pose, p: number): Pose => Object.fromEntries(Object.keys(A).map((k) => [k, lerp((A as any)[k], (B as any)[k], p)])) as Pose;
const Figure: React.FC<{P: Pose; glow: number; chair?: number}> = ({P, glow, chair = 0}) => {
  const r = (deg: number) => (deg * Math.PI) / 180, T = 300, TH = 260, SH = 250;
  const hx = P.hipX, hy = P.hipY, sx = hx + T * Math.sin(r(P.th)), sy = hy - T * Math.cos(r(P.th));
  const leg = (t: number, s: number) => { const kx = hx + TH * Math.sin(r(t)), ky = hy + TH * Math.cos(r(t)); return [kx, ky, kx + SH * Math.sin(r(t - s)), ky + SH * Math.cos(r(t - s))]; };
  const [k1x, k1y, f1x, f1y] = leg(P.tL, P.sL), [k2x, k2y, f2x, f2y] = leg(P.tR, P.sR);
  const ex = sx + 140 * Math.sin(r(P.th + P.arm)), ey = sy + 140 * Math.cos(r(P.th + P.arm)) * 1, wx = ex + 130 * Math.sin(r(P.th * 0.6 + P.arm + 10)), wy = ey + 130 * Math.cos(r(P.th * 0.6 + P.arm + 10));
  // the belly: on the front of the lower torso, hanging a little
  const bx = hx + 0.36 * T * Math.sin(r(P.th)) + 92 * Math.cos(r(P.th)), by = hy - 0.36 * T * Math.cos(r(P.th)) + 92 * Math.sin(r(P.th)) + 26;
  const col = 'rgba(255,255,255,0.92)';
  return (
    <svg width={1080} height={1920} style={{position: 'absolute', left: 0, top: 0}}>
      <defs><radialGradient id="g"><stop offset="0%" stopColor={PINK} stopOpacity={0.95} /><stop offset="60%" stopColor={PINK} stopOpacity={0.45} /><stop offset="100%" stopColor={PINK} stopOpacity={0} /></radialGradient></defs>
      {chair > 0 && <g opacity={chair} stroke="rgba(233,197,193,0.5)" strokeWidth={14} strokeLinecap="round" fill="none">
        <path d={`M ${hx - 120} ${hy + 40} L ${hx + 200} ${hy + 40} M ${hx - 100} ${hy + 40} L ${hx - 100} ${hy + 300} M ${hx + 180} ${hy + 40} L ${hx + 180} ${hy + 300} M ${hx - 120} ${hy + 40} L ${hx - 140} ${hy - 260}`} /></g>}
      <circle cx={bx} cy={by} r={210} fill="url(#g)" opacity={glow} />
      <g stroke={col} strokeLinecap="round" strokeLinejoin="round" fill="none">
        <path d={`M ${hx} ${hy} L ${k2x} ${k2y} L ${f2x} ${f2y}`} strokeWidth={54} opacity={0.6} />
        <path d={`M ${hx} ${hy} L ${sx} ${sy}`} strokeWidth={120} />
        <path d={`M ${hx} ${hy} L ${k1x} ${k1y} L ${f1x} ${f1y}`} strokeWidth={58} />
        <path d={`M ${sx} ${sy} L ${ex} ${ey} L ${wx} ${wy}`} strokeWidth={42} />
      </g>
      <ellipse cx={bx} cy={by} rx={96} ry={118} transform={`rotate(${P.th} ${bx} ${by})`} fill={col} />
      <circle cx={sx + 95 * Math.sin(r(P.th))} cy={sy - 95 * Math.cos(r(P.th))} r={68} fill={col} />
    </svg>
  );
};
const Moves: React.FC<{t: number; a: number; b: number; clean?: boolean}> = ({t, a, b, clean}) => {
  const d = (b - a) / 3, k = clamp(Math.floor((t - a) / d), 0, 2), u = t - a - k * d;
  const BEND: Pose = {th: 68, hipX: 470, hipY: 1010, tL: -12, tR: -12, sL: 0, sR: 0, arm: -40};
  const SIT: Pose = {th: 6, hipX: 460, hipY: 1150, tL: 88, tR: 82, sL: 88, sR: 82, arm: 30};
  const sw = Math.sin(u * 7.5);
  const WALK: Pose = {th: 6, hipX: 520 + u * 30, hipY: 1010 - Math.abs(sw) * 8, tL: 24 * sw, tR: -24 * sw, sL: Math.max(0, -sw) * 30, sR: Math.max(0, sw) * 30, arm: -22 * sw};
  const goal = [BEND, WALK, SIT][k], p = io(u, 0, 0.6);
  const P = k === 1 ? mix(STAND, WALK, clamp(u / 0.3)) : mix(STAND, goal, p);
  const glow = 0.55 + 0.35 * Math.sin((t - a) * 5);
  const labels = ['НАКЛОНИТЬСЯ', 'ХОДИТЬ', 'СИДЕТЬ'];
  return (
    <AbsoluteFill style={{background: `radial-gradient(70% 55% at 50% 45%, #0f2255 0%, ${NAVY} 70%)`}}>
      <Figure P={P} glow={glow} chair={k === 2 ? eo(u, 0, 0.4) : 0} />
      {!clean && <div style={{position: 'absolute', left: 72, top: 270}}>
        {labels.map((L, i) => {
          const on = i === k, seen = i <= k, p2 = eo(t, a + i * d, 0.4);
          return <div key={i} style={{fontFamily: BEBAS, fontSize: on ? 96 : 62, lineHeight: 1.05, color: on ? PINK : 'rgba(255,255,255,0.55)', opacity: seen ? clamp(p2 * 2) : 0,
            transform: `translateX(${(1 - p2) * -40}px)`}}>{L}</div>;
        })}
        <div style={{marginTop: 14, fontFamily: MONT, fontWeight: 300, fontSize: 30, color: WHITE, opacity: eo(t, a + 0.4, 0.5)}}>— даже простые движения даются с трудом</div>
      </div>}
    </AbsoluteFill>
  );
};

/* ------------------------------------------------------------------ before/after */
const SLIDES = ['front', 'q', 'side'];
/** the slider: ДО on the left of the line, ПОСЛЕ on the right; the photos (1080x1440) on black, the line sweeping across each angle */
const Slider: React.FC<{t: number; a: number; b: number; clean?: boolean}> = ({t, a, b, clean}) => {
  const d = (b - a) / 3, k = clamp(Math.floor((t - a) / d), 0, 2), u = t - a - k * d;
  const x = u < 0.3 ? 1040 : u < 1.5 ? lerp(1040, 70, io(u, 0.3, 1.2)) : lerp(70, 540, io(u, 1.5, Math.max(0.5, d - 1.9)));
  const v = SLIDES[k], o = eo(u, 0, 0.25), Y = 240;
  return (
    <AbsoluteFill style={{background: '#000'}}>
      <div style={{position: 'absolute', left: 0, top: Y, width: 1080, height: 1440, opacity: o}}>
        <Img src={staticFile(`sl_${v}_after.jpg`)} style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 1440}} />
        <Img src={staticFile(`sl_${v}_before.jpg`)} style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 1440, clipPath: `inset(0 ${1080 - x}px 0 0)`}} />
        <div style={{position: 'absolute', left: x - 2, top: 0, width: 4, height: 1440, background: WHITE, boxShadow: '0 0 14px rgba(0,0,0,0.5)'}} />
        <div style={{position: 'absolute', left: x - 34, top: 720 - 34, width: 68, height: 68, borderRadius: 34, background: PINK, display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 6px 20px rgba(0,0,0,0.4)'}}>
          <svg width={40} height={24} viewBox="0 0 40 24"><path d="M14 4 L6 12 L14 20 M26 4 L34 12 L26 20" fill="none" stroke={NAVY} strokeWidth={3.5} strokeLinecap="round" strokeLinejoin="round" /></svg>
        </div>
      </div>
      <Tag t={t} a={a + 0.2} text="ДО" y={272} />
      <Tag t={t} a={a + 0.35} text="ПОСЛЕ" y={272} right={216} />
      {!clean && <Note t={t} a={a + 0.6} b={b} text="3 недели после операции" y={1300} center x={144} w={792} size={26} />}
    </AbsoluteFill>
  );
};
/** side by side: the two photos slide towards each other, then rest on one comparison; the angles change */
const SideBySide: React.FC<{t: number; a: number; b: number}> = ({t, a, b}) => {
  const d = (b - a) / 3, k = clamp(Math.floor((t - a) / d), 0, 2), u = t - a - k * d, v = SLIDES[k];
  const p = eo(u, 0, 0.7), w = 520, h = 693, y = 560;
  const card = (src: string, x0: number, x1: number, tag: string) => (
    <div style={{position: 'absolute', left: lerp(x0, x1, p), top: y, width: w, height: h, borderRadius: 26, overflow: 'hidden', border: `3px solid ${PINK}`, background: '#000',
      boxShadow: '0 24px 60px rgba(0,0,0,0.5)', opacity: clamp(p * 2)}}>
      <Img src={staticFile(src)} style={{width: w, height: h, objectFit: 'cover'}} />
      <div style={{position: 'absolute', left: 14, top: 14, padding: '4px 18px 0', borderRadius: 20, background: PINK, fontFamily: BEBAS, fontSize: 40, color: NAVY}}>{tag}</div>
    </div>
  );
  return (
    <AbsoluteFill style={{background: `radial-gradient(70% 55% at 50% 45%, #0f2255 0%, ${NAVY} 70%)`}}>
      {card(`sl_${v}_before.jpg`, -560, 14, 'ДО')}
      {card(`sl_${v}_after.jpg`, 1100, 546, 'ПОСЛЕ')}
    </AbsoluteFill>
  );
};

/* ------------------------------------------------------------------ the calendar, leafed to «2 недели» */
const Calendar: React.FC<{t: number; a: number; b: number}> = ({t, a, b}) => {
  const o = win(t, a, b, 0.3, 0.3); if (o <= 0) return null;
  const day = Math.round(lerp(1, 14, io(t, a + 0.2, 1.4))), done = day >= 14, s = spr(t, a, 12, 0.7, 160);
  return (
    <div style={{position: 'absolute', left: 72, top: 290, width: 300, borderRadius: 26, overflow: 'hidden', background: WHITE, boxShadow: '0 24px 60px rgba(0,5,20,0.45)', opacity: o,
      transform: `scale(${lerp(0.6, 1, s)}) rotate(-3deg)`, transformOrigin: '0% 0%'}}>
      <div style={{background: PINK, padding: '10px 0 4px', textAlign: 'center', fontFamily: BEBAS, fontSize: 40, color: NAVY}}>ПОСЛЕ ОПЕРАЦИИ</div>
      <div style={{padding: '8px 0 18px', textAlign: 'center'}}>
        <div style={{fontFamily: BEBAS, fontSize: 150, lineHeight: 1, color: NAVY}}>{done ? 2 : day}</div>
        <div style={{fontFamily: MONT, fontWeight: 600, fontSize: 28, color: NAVY, letterSpacing: 2}}>{done ? 'НЕДЕЛИ' : 'ДЕНЬ'}</div>
      </div>
    </div>
  );
};

/* ------------------------------------------------------------------ the reels */
const Main: React.FC<{t: number; clean: boolean; body: BodyData | null}> = ({t, clean, body}) => {
  const L = (name: string, tr: Tr, el: React.ReactNode) => <Layer key={name} t={t} a={S[name]} b={end(name)} tr={tr}>{el}</Layer>;
  return (
    <>
      {L('hook', 'cut', <Push t={t} a={0} b={S.hook2} s0={1.02} s1={1.1}><Clip file="v9039.mp4" a={0} from={0.8} /></Push>)}
      {L('hook2', 'cut', <Push t={t} a={S.hook2} b={S.apron} s0={1.05} s1={1.14} oy="30%"><Clip file="v9040.mp4" a={S.hook2} from={20.2} /></Push>)}
      {L('apron', 'cut', <Clip file="v9029.mp4" a={S.apron} from={1.2} />)}
      {L('bend', 'cut', <Clip file="v9030.mp4" a={S.bend} from={8.0} />)}
      {L('m3d', 'fade', <Apron3D t={t} a={S.m3d} b={S.iv} d={body} clean={clean} />)}
      {L('iv', 'cut', <Sync file="v9178.mp4" src="IMG_9178" a={S.iv} />)}
      {L('dyn', 'cut', <Clip file="v9030.mp4" a={S.dyn} from={13.2} />)}
      {L('why', 'cut', <Sync file="v9040.mp4" src="IMG_9040" a={S.why} />)}
      {L('moves', 'up', <Moves t={t} a={S.moves} b={S.op} clean={clean} />)}
      {L('op', 'cut', <Clip file="v9042.mp4" a={S.op} from={0.3} />)}
      {L('lamp', 'cut', <Push t={t} a={S.lamp} b={S.mark} s0={1.0} s1={1.12}><Clip file="v9048.mp4" a={S.lamp} from={0.2} /></Push>)}
      {L('mark', 'cut', <Clip file="v9041.mp4" a={S.mark} from={3.0} />)}
      {L('zones', 'fade', <Zones3D t={t} a={S.zones} b={S.pants} d={body} clean={clean} />)}
      {L('pants', 'cut', <Sync file="v9435.mp4" src="IMG_9435" a={S.pants} />)}
      {L('loose', 'zoom', <Push t={t} a={S.loose} b={S.res} s0={1.45} s1={1.6} oy="58%"><Clip file="v9435.mp4" a={S.loose} from={75.2 - 22} /></Push>)}
      {L('res', 'fade', <Slider t={t} a={S.res} b={S.fin} clean={clean} />)}
      {L('fin', 'cut', <Sync file="v9435.mp4" src="IMG_9435" a={S.fin} />)}
      {L('cta', 'fade', <AbsoluteFill style={{background: '#000'}}><Push t={t} a={S.cta} b={DUR} s0={1.0} s1={1.06}>
        <Img src={staticFile('sl_front_after.jpg')} style={{position: 'absolute', left: 0, top: 240, width: 1080, height: 1440}} /></Push>
        <AbsoluteFill style={{background: 'rgba(0,12,40,0.45)'}} /></AbsoluteFill>)}
      <Flash t={t} a={S.lamp} d={0.18} o={0.5} />

      {!clean && <>
        <Bubble t={t} a={0.3} b={2.2} text="Вы беременны?" y={1010} />
        <Bubble t={t} a={1.05} b={2.2} text="На каком месяце?" x={220} y={1150} />
        <Stack t={t} a={S.title} b={S.apron} y={1020} lines={[{text: 'А ОНА', size: 112}, {text: '*НЕ БЫЛА БЕРЕМЕННА.*', size: 112, a: S.title + 0.25}]} />
        <ApronLine t={t} a={S.apron + 0.6} b={S.bend} />
        <Tag t={t} a={S.bend + 0.3} b={S.m3d} text="КОЖНО-ЖИРОВОЙ ФАРТУК" y={300} />
        {/* why she decided: three lines in turn, the last one stays */}
        <div style={{position: 'absolute', left: 72, top: 300}}>
          {t >= S.n4 && t < S.ndiet && <div style={{fontFamily: BEBAS, fontSize: 150, lineHeight: 0.9, color: WHITE, transform: `scale(${lerp(0.6, 1, spr(t, S.n4, 10, 0.7, 160))})`, transformOrigin: '0% 50%',
            textShadow: '0 8px 30px rgba(0,5,20,0.6)'}}><span style={{color: PINK, fontSize: 220}}>4</span> РОДОВ</div>}
          {t >= S.ndiet && t < S.nbelly && <Stack t={t} a={S.ndiet} b={S.nbelly} x={0} y={0} lines={[{text: 'ГОДЫ ДИЕТ', size: 120}, {text: 'И ПОХУДЕНИЙ', size: 120}]} />}
          {t >= S.nbelly && <Stack t={t} a={S.nbelly} b={S.why} x={0} y={0} lines={[{text: 'А ЖИВОТ', size: 130}, {text: '*НЕ УХОДИЛ*', size: 130}]} />}
        </div>
        <Stack t={t} a={S.why + 0.3} b={S.moves} y={1010} lines={[{text: 'ЭТО УЖЕ НЕ КРАСОТА,', size: 96}, {text: '*А ФИЗИОЛОГИЯ*', size: 96}]} />
        <Tag t={t} a={S.op + 0.2} b={S.zones} text="ОПЕРАЦИЯ" y={300} />
        <Tag t={t} a={S.pants + 0.3} b={S.then} text="3 НЕДЕЛИ ПОСЛЕ ОПЕРАЦИИ" y={300} size={48} />
        <Stack t={t} a={S.then} b={S.loose} y={300} lines={[{text: 'РАНЬШЕ', size: 70, thin: false}, {text: '«Практически не дышать»', size: 44, thin: true, a: S.then + 0.3}]} />
        {t >= S.now && t < S.res && (() => {
          const p = eo(t, S.now, 1.0), o = 1 - io(t, S.res - 0.25, 0.25);
          return <div style={{position: 'absolute', left: 72, top: 1120, opacity: o}}>
            <div style={{fontFamily: BEBAS, fontSize: 70, color: WHITE, textShadow: '0 6px 24px rgba(0,5,20,0.6)'}}>СЕЙЧАС</div>
            <div style={{fontFamily: BEBAS, fontSize: 130, color: PINK, letterSpacing: lerp(-6, 6, p), opacity: clamp(p * 3), textShadow: '0 8px 30px rgba(0,5,20,0.6)', whiteSpace: 'nowrap'}}>«ВСЁ СВОБОДНО»</div>
          </div>;
        })()}
        <Stack t={t} a={S.cta + 0.2} b={DUR + 1} y={330} lines={[{text: 'СКОЛЬКО ЛЕТ', size: 110}, {text: 'ВАС БЕСПОКОИТ', size: 110}, {text: '*ВАШ ЖИВОТ?*', size: 110}]} />
        <Note t={t} a={S.cta + 1.2} b={DUR + 1} text="Напишите «живот», и мы направим информацию о консультации." y={760} size={32} />
        <Note t={t} a={S.cta + 1.6} b={DUR + 1} text="Ранний результат. Восстановление продолжается." y={1300} center x={144} w={792} size={24} />
      </>}
    </>
  );
};

const Friend: React.FC<{t: number; clean: boolean; body: BodyData | null}> = ({t, clean, body}) => {
  const L = (name: string, tr: Tr, el: React.ReactNode) => <Layer key={name} t={t} a={S[name]} b={end(name)} tr={tr}>{el}</Layer>;
  const z = lerp(1.0, 1.06, io(t, 0, S.zoom)) * lerp(1, 1.14, eo(t, S.zoom, 0.5));
  return (
    <>
      {L('hook', 'cut', <AbsoluteFill style={{transform: `scale(${z})`, transformOrigin: '50% 35%'}}><Sync file="v9436.mp4" src="IMG_9436" a={0} /></AbsoluteFill>)}
      {L('rew', 'cut', <AbsoluteFill><Clip file="v_rew.mp4" a={S.rew} from={0} style={{filter: 'saturate(0.6) contrast(1.1)'}} />
        <AbsoluteFill style={{background: 'repeating-linear-gradient(0deg, rgba(255,255,255,0.06) 0px, rgba(255,255,255,0.06) 2px, transparent 2px, transparent 7px)'}} />
        <div style={{position: 'absolute', left: 72, top: 300, fontFamily: BEBAS, fontSize: 120, color: WHITE, textShadow: '0 6px 24px rgba(0,5,20,0.6)'}}>◀◀</div></AbsoluteFill>)}
      {L('before', 'cut', <Clip file="v9029.mp4" a={S.before} from={1.0} />)}
      {L('before2', 'cut', <Clip file="v9030.mp4" a={S.before2} from={8.2} />)}
      {L('op', 'cut', <Sync file="v9040.mp4" src="IMG_9040" a={S.op} />)}
      {L('lamp', 'cut', <Push t={t} a={S.lamp} b={S.scheme} s0={1.0} s1={1.25}><Clip file="v9048.mp4" a={S.lamp} from={0.2} /></Push>)}
      {L('scheme', 'fade', <Zones3D t={t} a={S.scheme} b={S.work} d={body} clean={clean} one />)}
      {L('work', 'cut', <Sync file="v9435.mp4" src="IMG_9435" a={S.work} />)}
      {L('loose', 'zoom', <Push t={t} a={S.loose} b={S.res} s0={1.45} s1={1.6} oy="58%"><Clip file="v9435.mp4" a={S.loose} from={75.2 - 22} /></Push>)}
      {L('res', 'fade', <SideBySide t={t} a={S.res} b={S.fin} />)}
      {L('fin', 'cut', <Sync file="v9436.mp4" src="IMG_9436" a={S.fin} />)}
      <Flash t={t} a={S.scheme} d={0.35} o={0.95} />

      {!clean && <>
        <Bubble t={t} a={S.msg - 0.15} b={S.p1} from="Подруга" text="Ты мне теперь не подруга!" y={560} size={48} />
        <Note t={t} a={S.msg + 0.5} b={S.p1} text="Через три недели после операции…" y={760} size={30} />
        <Stack t={t} a={S.p1} b={S.p2} y={600} lines={[{text: 'МЫ ВМЕСТЕ', size: 100}, {text: '*С ЖИВОТАМИ ХОДИЛИ*', size: 100}]} />
        <Stack t={t} a={S.p2} b={S.rew} y={600} lines={[{text: 'А ТЕПЕРЬ —', size: 100}, {text: '*ТАКАЯ СТРОЙНАЯ*', size: 100}]} />
        <Tag t={t} a={S.before + 0.05} b={S.op} text="ДО ОПЕРАЦИИ" y={290} size={72} />
        <Tag t={t} a={S.a1} b={S.op} text="4 РОДОВ" y={420} size={52} />
        <Tag t={t} a={S.a2} b={S.op} text="ДИЕТЫ" y={510} size={52} />
        <Tag t={t} a={S.a3} b={S.op} text="ИЗБЫТКИ КОЖИ" y={600} size={52} />
        <Calendar t={t} a={S.work + 0.1} b={S.loose} />
        <Stack t={t} a={S.work + 1.7} b={S.loose} y={720} lines={[{text: 'ВЕРНУЛАСЬ', size: 92}, {text: '*НА РАБОТУ*', size: 92}]} />
        <Stack t={t} a={S.loose + 0.3} b={S.res} y={1120} lines={[{text: 'ПРЕЖНИЕ БРЮКИ', size: 96}, {text: '*СТАЛИ СВОБОДНЫМИ*', size: 96}]} />
        <Note t={t} a={S.work + 0.5} b={S.res} text="Личный опыт пациентки. Сроки восстановления индивидуальны." y={1300} center x={144} w={792} size={24} />
        <Tag t={t} a={S.res + 0.2} b={S.fin} text="3 НЕДЕЛИ ПОСЛЕ ОПЕРАЦИИ" y={290} size={48} />
        <Stack t={t} a={S.q} b={DUR + 1} y={600} lines={[{text: 'А КАК БЫ', size: 110}, {text: 'ОТРЕАГИРОВАЛА', size: 110}, {text: '*ВАША ПОДРУГА?*', size: 110}]} />
      </>}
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
      {KIND === 'main' ? <Main t={t} clean={clean} body={body} /> : <Friend t={t} clean={clean} body={body} />}
      <Captions t={t} />
      <Logo />
    </AbsoluteFill>
  );
};
