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
const LAYERS = ['hook', 'hook2', 'apron', 'bend', 'm3d', 'iv', 'dyn', 'why', 'why2', 'moves', 'op', 'lamp', 'mark', 'zones', 'pants', 'loose', 'res', 'fin', 'cta',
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
type Pose = {th: number; hipX: number; hipY: number; tL: number; tR: number; sL: number; sR: number; aL: number; aR: number; eL: number; eR: number};
const STAND: Pose = {th: 3, hipX: 520, hipY: 1000, tL: 2, tR: -2, sL: 0, sR: 0, aL: 6, aR: -4, eL: 10, eR: 8};
const mix = (A: Pose, B: Pose, p: number): Pose => Object.fromEntries(Object.keys(A).map((k) => [k, lerp((A as any)[k], (B as any)[k], p)])) as Pose;
const SKIN = '#f3c9a8', SKIN2 = '#e2ad8a', HAIR = '#7a5236', TOP = '#e9c5c1', TOP2 = '#cf9f9a', PANTS = '#3d5598', PANTS2 = '#2c4078', SHOE = '#1d2440';
const rad = (d: number) => (d * Math.PI) / 180;
/** a cartoon woman in profile, facing right, with a big belly that hangs; angles in degrees from straight down (legs, arms), torso lean from upright */
const Woman: React.FC<{P: Pose; glow: number; strain: number; chair?: number}> = ({P, glow, strain, chair = 0}) => {
  const TH = 200, SH = 190, TOR = 250, UA = 135, FA = 125;
  const hx = P.hipX, hy = P.hipY, up = [Math.sin(rad(P.th)), -Math.cos(rad(P.th))];
  const sx = hx + TOR * up[0], sy = hy + TOR * up[1];
  const leg = (t: number, s: number) => { const kx = hx + TH * Math.sin(rad(t)), ky = hy + TH * Math.cos(rad(t)); return [kx, ky, kx + SH * Math.sin(rad(t - s)), ky + SH * Math.cos(rad(t - s)), t - s]; };
  const arm = (a: number, e: number) => { const ax = sx - 14 * up[0], ay = sy + 40, ex = ax + UA * Math.sin(rad(a)), ey = ay + UA * Math.cos(rad(a)); return [ax, ay, ex, ey, ex + FA * Math.sin(rad(a + e)), ey + FA * Math.cos(rad(a + e))]; };
  const L1 = leg(P.tL, P.sL), L2 = leg(P.tR, P.sR), A1 = arm(P.aL, P.eL), A2 = arm(P.aR, P.eR);
  // the belly: from the front of the lower torso, it hangs down with gravity
  const fx = hx + 0.38 * TOR * up[0] + 60 * Math.cos(rad(P.th)), fy = hy + 0.38 * TOR * up[1] + 60 * Math.sin(rad(P.th));
  const bx = fx + 40, by = fy + 40 + 30 * Math.sin(rad(P.th));
  const hd = [sx + 78 * up[0] + 10 * Math.cos(rad(P.th)), sy + 78 * up[1] + 10 * Math.sin(rad(P.th))];
  const limb = (pts: number[], w: number, c: string) => <path d={`M ${pts[0]} ${pts[1]} L ${pts[2]} ${pts[3]} L ${pts[4]} ${pts[5]}`} stroke={c} strokeWidth={w} strokeLinecap="round" strokeLinejoin="round" fill="none" />;
  const shoe = (L: number[], c: string) => <ellipse cx={L[2] + 22 * Math.cos(rad(L[4]))} cy={L[3] + 12} rx={46} ry={20} fill={c} transform={`rotate(${-L[4] * 0.3} ${L[2]} ${L[3]})`} />;
  return (
    <svg width={1080} height={1920} style={{position: 'absolute', left: 0, top: 0}}>
      <defs>
        <radialGradient id="glow"><stop offset="0%" stopColor="#ff8d8d" stopOpacity={0.9} /><stop offset="55%" stopColor="#ff8d8d" stopOpacity={0.35} /><stop offset="100%" stopColor="#ff8d8d" stopOpacity={0} /></radialGradient>
        <radialGradient id="bel" cx="35%" cy="35%"><stop offset="0%" stopColor="#f6dcd8" /><stop offset="100%" stopColor={TOP} /></radialGradient>
      </defs>
      <ellipse cx={540} cy={1405} rx={330} ry={26} fill="rgba(0,0,0,0.35)" />
      {chair > 0 && <g opacity={chair}>
        <rect x={hx - 150} y={hy + 22} width={290} height={34} rx={14} fill="#8a6a55" />
        <rect x={hx - 165} y={hy - 300} width={34} height={340} rx={14} fill="#8a6a55" />
        <rect x={hx - 140} y={hy + 50} width={24} height={350} rx={10} fill="#6e5242" />
        <rect x={hx + 106} y={hy + 50} width={24} height={350} rx={10} fill="#6e5242" /></g>}
      {/* the far side: arm and leg, a shade darker */}
      {limb(A2, 46, SKIN2)}
      {limb(L2, 74, PANTS2)}{shoe(L2 as number[], SHOE)}
      <ellipse cx={hx} cy={hy} rx={92} ry={78} fill={PANTS} transform={`rotate(${P.th} ${hx} ${hy})`} />
      {limb(L1, 80, PANTS)}{shoe(L1 as number[], SHOE)}
      {/* the torso in a pink top */}
      <g transform={`translate(${hx} ${hy}) rotate(${P.th})`}>
        <rect x={-92} y={-TOR - 20} width={170} height={TOR + 40} rx={70} fill={TOP} />
        <rect x={-92} y={-TOR - 20} width={44} height={TOR + 40} rx={22} fill={TOP2} opacity={0.6} />
      </g>
      <circle cx={bx} cy={by} r={230} fill="url(#glow)" opacity={glow} />
      <ellipse cx={bx} cy={by} rx={118} ry={128} fill="url(#bel)" transform={`rotate(${P.th * 0.35} ${bx} ${by})`} />
      <ellipse cx={bx} cy={by} rx={126} ry={136} fill="none" stroke="#ff9b9b" strokeWidth={6} strokeDasharray="20 14" opacity={glow} transform={`rotate(${P.th * 0.35} ${bx} ${by})`} />
      {/* the head: hair with a bun, a simple face looking ahead */}
      <g transform={`translate(${hd[0]} ${hd[1]}) rotate(${P.th * 0.6})`}>
        <rect x={-22} y={20} width={44} height={50} rx={18} fill={SKIN} />
        <circle cx={0} cy={0} r={66} fill={SKIN} />
        <path d="M -66 6 C -70 -60, 10 -92, 58 -40 C 40 -46, 0 -40, -20 -16 C -30 0, -40 20, -56 34 Z" fill={HAIR} />
        <circle cx={-62} cy={-44} r={30} fill={HAIR} />
        <circle cx={34} cy={-6} r={7} fill="#2b2b3a" />
        <path d="M 30 26 Q 42 34 54 24" stroke="#b86a5c" strokeWidth={5} fill="none" strokeLinecap="round" />
        <circle cx={22} cy={14} r={11} fill="#f2a59a" opacity={0.6} />
        {strain > 0 && <path d="M 70 -50 q 10 18 0 26 q -10 -8 0 -26 Z" fill="#9fd3ff" opacity={strain} />}
      </g>
      {/* the near arm: sleeve, then the forearm and hand */}
      {limb(A1, 50, SKIN)}
      <path d={`M ${A1[0]} ${A1[1]} L ${A1[0] + (A1[2] - A1[0]) * 0.45} ${A1[1] + (A1[3] - A1[1]) * 0.45}`} stroke={TOP} strokeWidth={62} strokeLinecap="round" />
      <circle cx={A1[4]} cy={A1[5]} r={27} fill={SKIN} />
    </svg>
  );
};
const Moves: React.FC<{t: number; a: number; b: number; clean?: boolean}> = ({t, a, b, clean}) => {
  const d = (b - a) / 3, k = clamp(Math.floor((t - a) / d), 0, 2), u = t - a - k * d;
  // bend: she tries to reach down and the belly stops her halfway, straining
  const BEND: Pose = {th: 52 + 4 * Math.sin(u * 5), hipX: 470, hipY: 1000, tL: -10, tR: -14, sL: -6, sR: -6, aL: 8, aR: 2, eL: 4, eR: 6};
  // walk: a heavy, rocking step
  const sw = Math.sin(u * 5.2);
  const WALK: Pose = {th: 6 + 3 * Math.abs(sw), hipX: 470 + u * 22, hipY: 1000 - Math.abs(sw) * 10, tL: 24 * sw, tR: -24 * sw, sL: Math.max(0, -sw) * 36, sR: Math.max(0, sw) * 36,
    aL: -20 * sw, aR: 20 * sw, eL: 18, eR: 18};
  // sit: lowering onto the chair with an effort; the belly rests on her lap
  const SIT: Pose = {th: 8, hipX: 470, hipY: 1150, tL: 86, tR: 82, sL: 86, sR: 82, aL: 30, aR: 22, eL: 60, eR: 55};
  const goal = [BEND, WALK, SIT][k], p = io(u, 0, 0.9);
  const P = k === 1 ? mix(STAND, WALK, clamp(u / 0.5)) : mix(STAND, goal, p);
  const glow = 0.55 + 0.35 * Math.sin((t - a) * 4);
  const strain = k === 1 ? 0 : clamp((u - 0.8) * 2) * (0.6 + 0.4 * Math.sin(u * 6));
  const labels = ['НАКЛОНИТЬСЯ', 'ХОДИТЬ', 'СИДЕТЬ'];
  return (
    <AbsoluteFill style={{background: `radial-gradient(70% 55% at 50% 45%, #13296a 0%, ${NAVY} 72%)`}}>
      <AbsoluteFill style={{transform: 'scale(1.22)', transformOrigin: '50% 62%'}}><Woman P={P} glow={glow} strain={strain} chair={k === 2 ? eo(u, 0, 0.4) : 0} /></AbsoluteFill>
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
      {!clean && <Note t={t} a={a + 0.6} b={b} text="3 недели после операции · ранний результат" y={1300} center x={144} w={792} size={26} />}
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
      {L('m3d', 'fade', <Apron3D t={t} a={S.m3d} b={S.why2} d={body} clean={clean} />)}
      {L('iv', 'cut', <Sync file="v9178.mp4" src="IMG_9178" a={S.iv} />)}
      {L('dyn', 'cut', <Clip file="v9030.mp4" a={S.dyn} from={13.2} />)}
      {L('why', 'cut', <Sync file="v9040.mp4" src="IMG_9040" a={S.why} />)}
      {L('why2', 'cut', <Sync file="v9040.mp4" src="IMG_9040" a={S.why2} />)}
      {L('moves', 'up', <Moves t={t} a={S.moves} b={S.op} clean={clean} />)}
      {L('op', 'cut', <Clip file="v9042.mp4" a={S.op} from={0.3} />)}
      {L('lamp', 'cut', <Push t={t} a={S.lamp} b={S.mark} s0={1.0} s1={1.12}><Clip file="v9048.mp4" a={S.lamp} from={0.2} /></Push>)}
      {L('mark', 'cut', <Clip file="v9041.mp4" a={S.mark} from={3.0} />)}
      {L('zones', 'fade', <Zones3D t={t} a={S.zones} b={S.pants} d={body} clean={clean} />)}
      {L('pants', 'cut', <Sync file="v9435.mp4" src="IMG_9435" a={S.pants} />)}
      {L('loose', 'zoom', <Push t={t} a={S.loose} b={S.res} s0={1.45} s1={1.6} oy="58%"><Clip file="v9435.mp4" a={S.loose} from={75.2 - 22} /></Push>)}
      {L('res', 'fade', <Slider t={t} a={S.res} b={S.fin} clean={clean} />)}
      {L('fin', 'cut', <Sync file="v9435.mp4" src="IMG_9435" a={S.fin} />)}
      <Flash t={t} a={S.lamp} d={0.18} o={0.5} />

      {!clean && <>
        <Bubble t={t} a={0.3} b={S.title} text="Вы беременны?" y={1010} />
        <Bubble t={t} a={0.95} b={S.title} text="На каком месяце?" x={220} y={1150} />
        <Stack t={t} a={S.title} b={S.apron + 0.4} y={1000} lines={[{text: '«ТЯЖЕЛО ДАЖЕ НАГНУТЬСЯ,', size: 92}, {text: 'КОГДА *ТАКОЙ ЖИВОТ»*', size: 92, a: S.title + 0.45},
          {text: 'убираю его за одну операцию:', size: 42, thin: true, a: S.title + 1.0}]} />
        <ApronLine t={t} a={S.apron + 0.6} b={S.iv} />
        <Tag t={t} a={S.bend + 0.3} b={S.m3d} text="КОЖНО-ЖИРОВОЙ ФАРТУК" y={300} />
        {/* why she decided: three lines in turn, the last one stays */}
        <div style={{position: 'absolute', left: 72, top: 300}}>
          {t >= S.n4 && t < S.ndiet && <div style={{fontFamily: BEBAS, fontSize: 150, lineHeight: 0.9, color: WHITE, transform: `scale(${lerp(0.6, 1, spr(t, S.n4, 10, 0.7, 160))})`, transformOrigin: '0% 50%',
            textShadow: '0 8px 30px rgba(0,5,20,0.6)'}}><span style={{color: PINK, fontSize: 220}}>4</span> РОДОВ</div>}
          {t >= S.ndiet && t < S.nbelly && <Stack t={t} a={S.ndiet} b={S.nbelly} x={0} y={0} lines={[{text: 'ГОДЫ ДИЕТ', size: 120}, {text: 'И ПОХУДЕНИЙ', size: 120}]} />}
          {t >= S.nbelly && <Stack t={t} a={S.nbelly} b={S.why} x={0} y={0} lines={[{text: 'А ЖИВОТ', size: 130}, {text: '*НЕ УХОДИЛ*', size: 130}]} />}
        </div>
        <Stack t={t} a={S.why2 + 0.3} b={S.moves} y={1010} lines={[{text: 'ЭТО УЖЕ НЕ КРАСОТА,', size: 96}, {text: '*А ФИЗИОЛОГИЯ*', size: 96}]} />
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
