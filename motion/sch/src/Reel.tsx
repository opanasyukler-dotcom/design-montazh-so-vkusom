import React, {useEffect, useState} from 'react';
import {AbsoluteFill, Audio, Freeze, Img, OffthreadVideo, Sequence, continueRender, delayRender, staticFile, useCurrentFrame} from 'remotion';
import {AUDIO, BEBAS, DUR, FPS, LINES, MONT, NAVY, NAVY2, PIECES, PINK, ROSE, S, WHITE, clamp, eo, io, lerp, spr, win} from './lib';
import {Check, Words} from './ui';

/* Reel «Грудь после кормления»: the patient's story (two children, the breast gone with the milk), her decision, the surgeon's comment at the
   examination (a lift with round implants 325), three before/after pairs four months on, the honest moment about the scars, her verdict, a call
   to book. The house style (.claude/skills/reel-montage-style): the headline from the first frame, words and numbered badges springing in on the
   very word, white flashes between blocks, before/after in rounded cards, synthesized sound accents under the voices. No music. */

/* ------------------------------------------------------------------ the brand */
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

/* ------------------------------------------------------------------ scenes, clips */
const LAYERS = ['surg', 'reveal', 'ask', 'hook', 'gone', 'want', 'prenatal', 'consult', 'ins', 'plan2', 'scars', 'final', 'verdict'];
const SC: Record<string, number> = {...S, ins: S.cut - 0.45, plan2: S.cut + 0.75};
const ORDER = Object.entries(SC).filter(([k]) => LAYERS.includes(k)).sort((a, b) => a[1] - b[1]);
function end(name: string) { const i = ORDER.findIndex(([n]) => n === name); return i + 1 < ORDER.length ? ORDER[i + 1][1] : DUR; }
type Tr = 'cut' | 'zoom' | 'slide' | 'fade' | 'up';
const Layer: React.FC<{t: number; a: number; b: number; tr?: Tr; children: React.ReactNode}> = ({t, a, b, tr = 'cut', children}) => {
  if (t < a || t >= b + 0.5) return null;
  const p = io(t, a, 0.42), q = eo(t, a, 0.45);
  let style: React.CSSProperties = {};
  if (tr === 'fade') style = {opacity: io(t, a, 0.5)};
  if (tr === 'zoom') style = {transform: `scale(${lerp(1.25, 1, q)})`, opacity: clamp(p * 2.2)};
  if (tr === 'slide') style = {transform: `translateX(${lerp(100, 0, q)}%)`};
  if (tr === 'up') style = {transform: `translateY(${lerp(100, 0, q)}%)`};
  return <AbsoluteFill style={style}>{children}</AbsoluteFill>;
};
const Clip: React.FC<{file: string; a: number; from: number; dur?: number; style?: React.CSSProperties}> = ({file, a, from, dur, style}) => (
  <Sequence from={Math.round(a * FPS)} durationInFrames={dur ? Math.round(dur * FPS) + 1 : undefined} layout="none">
    <OffthreadVideo src={staticFile(file)} muted startFrom={Math.max(0, Math.round(from * FPS))} style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 1920, ...style}} />
  </Sequence>
);
/** the piece playing at t (a neighbour's tail only if none is) */
const pieceOf = (f: string, t: number) => {
  const ps = PIECES.filter((p) => p.f === f) as {f: string; a: number; b: number; t: number; seg: string; s0: number}[];
  return ps.find((q) => t >= q.t - 0.05 && t < q.t + (q.b - q.a)) ?? ps.find((q) => t >= q.t - 0.6 && t <= q.t + (q.b - q.a) + 1.4) ?? ps[0];
};
/** a source clip in step with its own voice */
const Sync: React.FC<{f: string; a: number; dur?: number}> = ({f, a, dur}) => { const p = pieceOf(f, a); return <Clip file={p.seg} a={a} from={p.a + (a - p.t) - p.s0} dur={dur} />; };
/** a picture moved by a camera: scale about (ox, oy) in frame pixels */
const Cam: React.FC<{t: number; a: number; d: number; s0: number; s1: number; ox: number; oy: number; children: React.ReactNode}> = ({t, a, d, s0, s1, ox, oy, children}) => (
  <Flip><AbsoluteFill style={{transform: `scale(${lerp(s0, s1, io(t, a, d))})`, transformOrigin: `${ox}px ${oy}px`}}>{children}</AbsoluteFill></Flip>
);
/** the mirror version: only the pictures of people turn left to right */
const MIR = {on: false};
const Flip: React.FC<{children: React.ReactNode}> = ({children}) => MIR.on ? <AbsoluteFill style={{scale: '-1 1'}}>{children}</AbsoluteFill> : <>{children}</>;
/** a quick punch-in on a word, then back */
const punch = (t: number, a: number, k = 0.1) => 1 + k * (eo(t, a, 0.18) - io(t, a + 0.25, 0.6));
const Photo: React.FC<{f: string}> = ({f}) => <Img src={staticFile(f)} style={{position: 'absolute', width: 1080, height: 1920}} />;
const Flash: React.FC<{t: number; a: number; d?: number; o?: number}> = ({t, a, d = 0.12, o = 0.9}) => {
  if (t < a - d || t > a + d * 2) return null;
  return <AbsoluteFill style={{background: '#ffffff', opacity: o * (t < a ? (t - a + d) / d : 1 - (t - a) / (d * 2))}} />;
};
const Shade: React.FC<{top?: number; bottom?: number}> = ({top = 0, bottom = 0}) => <AbsoluteFill style={{background: [
  top ? `linear-gradient(180deg, rgba(0,12,40,${top}) 0%, rgba(0,12,40,0) 32%)` : '', bottom ? `linear-gradient(0deg, rgba(0,12,40,${bottom}) 0%, rgba(0,12,40,0) 45%)` : ''].filter(Boolean).join(', ') || 'none'}} />;

/* ------------------------------------------------------------------ text, badges */
type Ln = {text: string; size: number; thin?: boolean; a?: number};
const Stack: React.FC<{t: number; a: number; b: number; lines: Ln[]; x?: number; y: number; w?: number; align?: 'left' | 'center'}> = ({t, a, b, lines, x = 72, y, w = 936, align = 'left'}) => {
  if (t < a - 0.02 || t >= b) return null;
  return (
    <div style={{position: 'absolute', left: x, width: w, top: y, opacity: 1 - io(t, b - 0.25, 0.25), filter: 'drop-shadow(0 8px 26px rgba(0,8,24,0.55))'}}>
      {lines.map((L, i) => (
        <div key={i} style={{position: 'relative', marginTop: i ? -L.size * 0.1 : 0}}>
          <Words t={t} a={L.a ?? a + i * 0.25} text={L.text} size={L.size} align={align} font={L.thin ? MONT : BEBAS} weight={L.thin ? 300 : 400} gap={L.thin ? 0.28 : 0.22} lh={L.thin ? 1.2 : 0.92} />
        </div>
      ))}
    </div>
  );
};
/** a word that hits: springs in from big */
const Hit: React.FC<{t: number; a: number; b: number; text: string; x?: number; y: number; size?: number; pink?: boolean; rot?: number; align?: 'left' | 'center' | 'right'}> =
  ({t, a, b, text, x = 72, y, size = 150, pink, rot = 0, align = 'left'}) => {
  const s = spr(t, a, 9, 0.6, 220), o = 1 - io(t, b - 0.2, 0.2); if (s <= 0.001 || t > b) return null;
  return <div style={{position: 'absolute', left: x, width: 936, top: y, textAlign: align, fontFamily: BEBAS, fontSize: size, lineHeight: 0.92, color: pink ? PINK : WHITE, opacity: clamp(s * 2) * o,
    transform: `rotate(${rot}deg) scale(${lerp(1.6, 1, s)})`, transformOrigin: align === 'left' ? '0% 50%' : align === 'right' ? '100% 50%' : '50% 50%',
    textShadow: '0 8px 30px rgba(0,8,24,0.6)', whiteSpace: 'nowrap'}}>{text}</div>;
};
/** a thin line of Montserrat */
const Note: React.FC<{t: number; a: number; b: number; text: string; x?: number; y: number; w?: number; size?: number; center?: boolean}> = ({t, a, b, text, x = 72, y, w = 936, size = 34, center}) => {
  const o = win(t, a, b, 0.4, 0.25); if (o <= 0) return null;
  return <div style={{position: 'absolute', left: x, top: y, width: w, fontFamily: MONT, fontWeight: 300, fontSize: size, lineHeight: 1.3, color: WHITE, opacity: o, textAlign: center ? 'center' : 'left',
    transform: `translateY(${(1 - eo(t, a, 0.5)) * 20}px)`, textShadow: '0 2px 14px rgba(0,8,24,0.95), 0 0 3px rgba(0,8,24,0.7)'}}>{text}</div>;
};
/** a pill that springs in; dark = navy glass with a pink edge */
const Tag: React.FC<{t: number; a: number; b?: number; text: string; x?: number; y: number; size?: number; dark?: boolean}> = ({t, a, b = 999, text, x = 72, y, size = 60, dark}) => {
  const o = win(t, a, b, 0.2, 0.25); if (o <= 0) return null; const s = spr(t, a, 12, 0.7, 180);
  return <div style={{position: 'absolute', left: x, top: y, padding: '7px 30px 2px', borderRadius: 40, background: dark ? 'rgba(0,12,40,0.78)' : PINK, border: dark ? `2px solid ${PINK}` : 'none',
    fontFamily: BEBAS, fontSize: size, lineHeight: 1.05, color: dark ? WHITE : NAVY, opacity: o * clamp(s * 2), transform: `scale(${lerp(0.6, 1, s)}) rotate(${lerp(-4, 0, s)}deg)`,
    transformOrigin: '0% 50%', whiteSpace: 'nowrap', boxShadow: '0 12px 30px rgba(0,8,24,0.35)'}}>{text}</div>;
};
/** a thin line on a navy glass plate (readable over skin) */
const Plate: React.FC<{t: number; a: number; b: number; text: string; x?: number; y: number}> = ({t, a, b, text, x = 72, y}) => {
  const o = win(t, a, b, 0.3, 0.25); if (o <= 0) return null; const p = eo(t, a, 0.45);
  return <div style={{position: 'absolute', left: x, top: y, padding: '12px 26px', borderRadius: 22, background: 'rgba(0,12,40,0.72)', backdropFilter: 'blur(10px)',
    fontFamily: MONT, fontWeight: 300, fontSize: 34, color: WHITE, opacity: o, transform: `translateY(${(1 - p) * 20}px)`, whiteSpace: 'nowrap'}}>{text}</div>;
};
/** a numbered badge (the references' 1 / 2 / 3): a pink disc that springs in with a turn */
const Badge: React.FC<{t: number; a: number; b?: number; n: string; x: number; y: number; d?: number}> = ({t, a, b = 999, n, x, y, d = 110}) => {
  const s = spr(t, a, 8, 0.6, 200), o = 1 - io(t, b - 0.2, 0.2); if (s <= 0.001 || t > b) return null;
  return <div style={{position: 'absolute', left: x - d / 2, top: y - d / 2, width: d, height: d, borderRadius: d / 2, background: PINK, display: 'flex', alignItems: 'center', justifyContent: 'center',
    fontFamily: BEBAS, fontSize: d * 0.72, color: NAVY, paddingTop: d * 0.08, boxSizing: 'border-box', opacity: clamp(s * 2) * o,
    transform: `scale(${s}) rotate(${lerp(-25, -8, s)}deg)`, boxShadow: '0 14px 34px rgba(0,8,24,0.45)'}}>{n}</div>;
};
/** a ticked line that slides in */
const Tick: React.FC<{t: number; a: number; b: number; text: string; x?: number; y: number}> = ({t, a, b, text, x = 72, y}) => {
  const o = win(t, a, b, 0.25, 0.25); if (o <= 0) return null; const p = eo(t, a, 0.45);
  return <div style={{position: 'absolute', left: x, top: y, display: 'flex', alignItems: 'center', gap: 18, padding: '12px 30px 12px 16px', borderRadius: 999, background: 'rgba(0,12,40,0.72)',
    border: '1.5px solid rgba(233,197,193,0.7)', opacity: o, transform: `translateX(${(1 - p) * -60}px)`, boxShadow: '0 12px 30px rgba(0,8,24,0.35)'}}>
    <Check t={t} a={a + 0.15} s={46} />
    <div style={{fontFamily: BEBAS, fontSize: 56, lineHeight: 1, paddingTop: 6, color: WHITE, whiteSpace: 'nowrap'}}>{text}</div>
  </div>;
};

/* ------------------------------------------------------------------ the captions: low, centred, each word lit as it is said */
const Captions: React.FC<{t: number}> = ({t}) => {
  if (t >= S.cta) return null;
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

/* ------------------------------------------------------------------ the card (the references' picture-in-picture): the frame shrinks into a
   rounded card so that the text stands above it on the navy ground and never over the body; p 0 = full screen, 1 = card */
const CT = 540, CB = 1400, CK = 936 / 1080;
const Ground: React.FC<{t: number}> = ({t}) => (
  <AbsoluteFill style={{background: `radial-gradient(70% 45% at 50% 55%, #16285e 0%, ${NAVY2} 50%, ${NAVY} 100%)`}}>
    <AbsoluteFill style={{opacity: 0.1, backgroundImage: 'linear-gradient(rgba(233,197,193,0.6) 1px, transparent 1px), linear-gradient(90deg, rgba(233,197,193,0.6) 1px, transparent 1px)',
      backgroundSize: '90px 90px', backgroundPosition: `0px ${(t * 14) % 90}px`}} />
  </AbsoluteFill>
);
/** full screen with the body: the frame drops below the words; above it the same frame, blurred and dark (the words never on the body) */
const DROP = 460;
const Drop: React.FC<{children: React.ReactNode}> = ({children}) => (
  <AbsoluteFill style={{background: NAVY}}>
    <AbsoluteFill style={{transform: 'scale(1.35)', transformOrigin: '540px 300px', filter: 'blur(38px) brightness(0.45) saturate(0.8)'}}>{children}</AbsoluteFill>
    <AbsoluteFill style={{transform: `translateY(${DROP}px)`, WebkitMaskImage: 'linear-gradient(to bottom, transparent 0px, black 90px)', maskImage: 'linear-gradient(to bottom, transparent 0px, black 90px)'}}>{children}</AbsoluteFill>
  </AbsoluteFill>
);
const CardFrame: React.FC<{t: number; p: number; oy: number; body?: boolean; children: React.ReactNode}> = ({t, p, oy, body, children}) => {
  if (t >= S.gone - 0.02) return body ? <Drop>{children}</Drop> : <AbsoluteFill>{children}</AbsoluteFill>;   // from «грудь ушла» on: full screen
  const k = lerp(1, CK, p), x = lerp(0, 72, p), y = lerp(0, CT - oy * CK, p), r = 40 * p;
  return (
    <AbsoluteFill>
      {p > 0.001 && <Ground t={t} />}
      <AbsoluteFill style={{clipPath: `inset(${CT * p}px ${72 * p}px ${(1920 - CB) * p}px ${72 * p}px round ${r}px)`}}>
        <AbsoluteFill style={{transform: `translate(${x}px, ${y}px) scale(${k})`, transformOrigin: '0 0'}}>{children}</AbsoluteFill>
      </AbsoluteFill>
      {p > 0.001 && <div style={{position: 'absolute', left: 72, top: CT, width: 936, height: CB - CT, borderRadius: 40, border: `3px solid rgba(233,197,193,${0.55 * p})`,
        boxShadow: `0 30px 70px rgba(0,4,16,${0.5 * p})`, boxSizing: 'border-box', opacity: p}} />}
    </AbsoluteFill>
  );
};
/** the card's progress: in at a, out at b (the frame grows back to full screen) */
const cardP = (t: number, a: number, b = 999, d = 0.45) => clamp(eo(t, a, d) - io(t, b - d, d));

/* ------------------------------------------------------------------ before / after: full screen, a slider sweeping across */
const PAIRS: [string, string][] = [['ph_3668.jpg', 'ph_3671.jpg'], ['ph_3669.jpg', 'ph_3672.jpg'], ['ph_3670.jpg', 'ph_3673.jpg']];
const Slider: React.FC<{t: number}> = ({t}) => {
  const ks = [S.reveal, S.r2, S.r3], i = t < S.r2 ? 0 : t < S.r3 ? 1 : 2, a = ks[i], d = (i < 2 ? ks[i + 1] : S.ask) - a;
  // the handle comes in from the right, sweeps to the left edge (all after), then settles in the middle
  const u = (t - a) / d, X = u < 0.45 ? lerp(1000, 170, io(t, a, d * 0.45)) : lerp(170, 540, io(t, a + d * 0.45, d * 0.45));
  return (
    <AbsoluteFill style={{background: '#000'}}>
      <Photo f={PAIRS[i][0]} />
      <AbsoluteFill style={{clipPath: `inset(0 0 0 ${X}px)`}}><Photo f={PAIRS[i][1]} /></AbsoluteFill>
      <div style={{position: 'absolute', left: X - 2, top: 0, width: 4, height: 1920, background: WHITE, boxShadow: '0 0 18px rgba(0,0,0,0.5)'}} />
      <div style={{position: 'absolute', left: X - 44, top: 1060, width: 88, height: 88, borderRadius: 44, background: WHITE, display: 'flex', alignItems: 'center', justifyContent: 'center',
        boxShadow: '0 10px 30px rgba(0,0,0,0.45)'}}>
        <svg width={52} height={52} viewBox="0 0 24 24"><path d="M9 6l-6 6 6 6M15 6l6 6-6 6" fill="none" stroke={NAVY} strokeWidth={2.2} strokeLinecap="round" strokeLinejoin="round" /></svg>
      </div>
      <div style={{position: 'absolute', left: 72, top: 250, padding: '6px 24px 1px', borderRadius: 30, background: 'rgba(0,12,40,0.8)', border: `2px solid ${PINK}`, fontFamily: BEBAS, fontSize: 48, color: WHITE}}>ДО</div>
      <div style={{position: 'absolute', right: 72, top: 250, padding: '6px 24px 1px', borderRadius: 30, background: PINK, fontFamily: BEBAS, fontSize: 48, color: NAVY, whiteSpace: 'nowrap'}}>ПОСЛЕ · 4 МЕСЯЦА</div>
    </AbsoluteFill>
  );
};

/* ------------------------------------------------------------------ the references' UI card: a comment that flies in */
const Comment: React.FC<{t: number; a: number; b: number; text: string; y: number}> = ({t, a, b, text, y}) => {
  const s = spr(t, a, 11, 0.7, 170), o = 1 - io(t, b - 0.25, 0.25); if (s <= 0.001 || t > b) return null;
  return <div style={{position: 'absolute', left: 120, top: y, width: 840, display: 'flex', alignItems: 'center', gap: 22, padding: '20px 28px', borderRadius: 30, background: 'rgba(255,255,255,0.96)',
    boxShadow: '0 20px 50px rgba(0,4,16,0.45)', opacity: clamp(s * 2) * o, transform: `translateY(${(1 - s) * 60}px) rotate(${lerp(-5, -1.5, s)}deg) scale(${lerp(0.8, 1, s)})`}}>
    <div style={{width: 70, height: 70, borderRadius: 35, background: `linear-gradient(135deg, ${PINK}, ${ROSE})`, flexShrink: 0}} />
    <div>
      <div style={{fontFamily: MONT, fontWeight: 600, fontSize: 26, color: '#262626'}}>пациентка</div>
      <div style={{fontFamily: MONT, fontWeight: 400, fontSize: 34, color: '#262626', marginTop: 2}}>{text}</div>
    </div>
    <svg width={40} height={40} viewBox="0 0 24 24" style={{marginLeft: 'auto', flexShrink: 0}}><path d="M12 21s-7.5-4.6-9.6-9.2C.9 8.4 3 4.5 6.6 4.5c2.1 0 3.6 1.2 4.4 2.6.8-1.4 2.3-2.6 4.4-2.6 3.6 0 5.7 3.9 4.2 7.3C19.5 16.4 12 21 12 21z" fill="#ed4956" /></svg>
  </div>;
};
/** the references' line art: the two implant shapes drawn by a stroke — round and anatomical (a teardrop) */
const Shapes: React.FC<{t: number; a: number; b: number; y: number}> = ({t, a, b, y}) => {
  const o = 1 - io(t, b - 0.25, 0.25); if (t < a || t > b) return null;
  const p1 = eo(t, a, 0.8), p2 = eo(t, a + 0.4, 0.8), L = 560;
  const lab = (x: number, s: string, on: number) => <div style={{position: 'absolute', left: x, top: y + 200, width: 300, textAlign: 'center', fontFamily: MONT, fontWeight: 300, fontSize: 30, color: WHITE, opacity: on}}>{s}</div>;
  return <div style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 1920, opacity: o}}>
    <svg width={1080} height={1920} style={{position: 'absolute'}}>
      <circle cx={360} cy={y + 95} r={88} fill="none" stroke={PINK} strokeWidth={5} strokeDasharray={L} strokeDashoffset={L * (1 - p1)} />
      <path d={`M 720 ${y + 5} C 660 ${y + 70}, 625 ${y + 120}, 640 ${y + 160} C 655 ${y + 195}, 785 ${y + 195}, 800 ${y + 160} C 815 ${y + 120}, 780 ${y + 70}, 720 ${y + 5} Z`}
        fill="none" stroke={WHITE} strokeWidth={5} strokeDasharray={L} strokeDashoffset={L * (1 - p2)} />
    </svg>
    {lab(210, 'круглый', eo(t, a + 0.5, 0.4))}{lab(570, 'анатомический', eo(t, a + 0.9, 0.4))}
  </div>;
};
/** the references' viewfinder: corners and a red REC dot over the interview */
const Rec: React.FC<{t: number}> = ({t}) => {
  const c = (x: number, y: number, r: number) => <div style={{position: 'absolute', left: x, top: y, width: 70, height: 70, borderLeft: '4px solid rgba(255,255,255,0.85)', borderTop: '4px solid rgba(255,255,255,0.85)', transform: `rotate(${r}deg)`}} />;
  return <AbsoluteFill>
    {c(72, 250, 0)}{c(938, 250, 90)}{c(72, 1330, -90)}{c(938, 1330, 180)}
    <div style={{position: 'absolute', left: 160, top: 262, display: 'flex', alignItems: 'center', gap: 12, fontFamily: MONT, fontWeight: 600, fontSize: 28, color: WHITE}}>
      <div style={{width: 18, height: 18, borderRadius: 9, background: '#ff3b30', opacity: Math.floor(t * 2) % 2 ? 0.35 : 1}} />REC</div>
  </AbsoluteFill>;
};

/* ------------------------------------------------------------------ the reel */
const Sch: React.FC<{t: number; clean: boolean}> = ({t, clean}) => {
  const T = !clean;
  return (
    <>
      {/* 0 — the surgeon at the examination, in a card from the first frame: the headline above, then 1 ПОДТЯЖКА, 2 КРУГЛЫЕ ИМПЛАНТЫ · 325 */}
      <Layer t={t} a={0} b={end('surg')}>
        <CardFrame t={t} p={1} oy={300}><Cam t={t} a={0} d={5.5} s0={1.0} s1={1.06} ox={540} oy={800}><Sync f="IMG_4737" a={0} /></Cam></CardFrame>
        {T && <>
          <Stack t={t} a={0.05} b={S.lift - 0.05} y={250} align="center" lines={[{text: 'ГРУДЬ', size: 150}, {text: 'ПОСЛЕ *КОРМЛЕНИЯ*', size: 104, a: 0.3}]} />
          <Badge t={t} a={S.lift} b={end('surg')} n="1" x={130} y={300} d={92} />
          <Tag t={t} a={S.lift + 0.08} b={end('surg')} text="ПОДТЯЖКА" x={194} y={264} size={62} />
          <Badge t={t} a={S.impl} b={end('surg')} n="2" x={130} y={420} d={92} />
          <Tag t={t} a={S.impl + 0.08} b={end('surg')} text="КРУГЛЫЕ ИМПЛАНТЫ" x={194} y={384} size={62} />
          <Tag t={t} a={S.n325} b={end('surg')} text="325" x={690} y={384} size={62} dark />
        </>}
      </Layer>
      {/* 5.5 — «Посмотрите, какой мы получили естественный результат»: before / after, full screen, the slider */}
      <Layer t={t} a={S.reveal} b={end('reveal')} tr="zoom"><Slider t={t} /></Layer>
      {/* 8.8 — «Многие пациенты спрашивают…»: back to the examination, a comment flies in; the two shapes drawn; «круглый» */}
      <Layer t={t} a={S.ask} b={end('ask')} tr="zoom">
        <CardFrame t={t} p={1} oy={300}><Cam t={t} a={S.ask} d={6.5} s0={1.04} s1={1.12} ox={540} oy={800}><Sync f="IMG_4737" a={S.ask} /></Cam></CardFrame>
        {T && <>
          <Comment t={t} a={S.ask + 0.1} b={S.looks - 0.1} text="А это анатомический имплант?" y={290} />
          <Shapes t={t} a={S.looks} b={S.round} y={262} />
          <Tick t={t} a={S.round} b={end('ask') + 0.2} text="СТАВИЛИ КРУГЛЫЙ" x={250} y={320} />
        </>}
      </Layer>
      {/* 15.8 — a hard cut to her story: the interview, full screen, the viewfinder; «2 детей» beside her face */}
      <Layer t={t} a={S.hook} b={end('hook')}>
        <Cam t={t} a={S.hook} d={5.3} s0={1.12} s1={1.24} ox={560} oy={560}><AbsoluteFill style={{transform: `scale(${punch(t, S.kids, 0.06)})`, transformOrigin: '560px 560px'}}><Sync f="IMG_4729" a={S.hook} /></AbsoluteFill></Cam>
        {T && <><Rec t={t} /><Badge t={t} a={S.kids} b={S.gone} n="2" x={850} y={470} /><Note t={t} a={S.kids + 0.15} b={S.gone} text="детей" x={750} y={535} w={200} size={40} center /></>}
      </Layer>
      {/* 21 — «грудь ушла вместе с моим молоком»: the before photo in a card, the words above */}
      <Layer t={t} a={S.gone} b={end('gone')} tr="zoom">
        <CardFrame body t={t} p={1} oy={330}><Cam t={t} a={S.gone} d={4} s0={1.0} s1={1.08} ox={540} oy={760}><Photo f="ph_3668.jpg" /></Cam></CardFrame>
        {T && <Stack t={t} a={S.gone + 0.05} b={end('gone') + 0.2} y={262} align="center" lines={[{text: 'ГРУДЬ УШЛА', size: 140}, {text: 'ВМЕСТЕ С *МОЛОКОМ*', size: 104, a: S.gone + 0.5}]} />}
      </Layer>
      {/* 25 — «И я очень хотела себе красивую грудь…»: the before video, turning; then the three-quarter photo */}
      <Layer t={t} a={S.want} b={end('want')} tr="slide">
        <CardFrame body t={t} p={1} oy={300}><Cam t={t} a={S.want} d={3.2} s0={1.0} s1={1.06} ox={540} oy={700}><Clip file="v4617.mp4" a={S.want} from={1.0} /></Cam></CardFrame>
        {T && <Stack t={t} a={S.want + 1.45} b={end('want') + 0.2} y={262} align="center" lines={[{text: 'КРАСИВУЮ ГРУДЬ,', size: 140}]} />}
      </Layer>
      <Layer t={t} a={S.prenatal} b={end('prenatal')} tr="zoom">
        <CardFrame body t={t} p={1} oy={330}><Cam t={t} a={S.prenatal} d={2.4} s0={1.0} s1={1.06} ox={560} oy={760}><Photo f="ph_3669.jpg" /></Cam></CardFrame>
        {T && <>
          <Stack t={t} a={S.prenatal + 0.05} b={end('prenatal') + 0.2} y={250} align="center" lines={[{text: 'КАК *ДО РОДОВ*', size: 140}]} />
          <Note t={t} a={S.prenatal + 0.6} b={end('prenatal') + 0.2} text="Двое детей, после завершения кормления" y={405} size={34} center />
        </>}
      </Layer>
      {/* 30.6 — «Придя на консультацию,» — full screen, the viewfinder */}
      <Layer t={t} a={S.consult} b={end('consult')} tr="zoom">
        <Cam t={t} a={S.consult} d={2} s0={1.04} s1={1.1} ox={560} oy={600}><Sync f="IMG_4729" a={S.consult} /></Cam>
        {T && <Rec t={t} />}
      </Layer>
      {/* the cut covered by the examination */}
      <Layer t={t} a={SC.ins} b={end('ins')} tr="zoom">
        <Cam t={t} a={SC.ins} d={1.3} s0={1.15} s1={1.25} ox={620} oy={760}><Clip file="v4737.mp4" a={SC.ins} from={6.2} /></Cam>
      </Layer>
      {/* «…я поняла, что я нашла своего врача» — the frame shrinks into the card on «нашла», the words above */}
      <Layer t={t} a={SC.plan2} b={end('plan2')} tr="zoom">
        <CardFrame t={t} p={cardP(t, S.mydoc - 0.2)} oy={260}><Cam t={t} a={SC.plan2} d={3} s0={1.15} s1={1.22} ox={570} oy={560}><Sync f="IMG_4729" a={SC.plan2} /></Cam></CardFrame>
        {T && <Stack t={t} a={S.mydoc + 0.1} b={end('plan2') + 0.2} y={262} align="center" lines={[{text: 'НАШЛА', size: 140}, {text: '*СВОЕГО ВРАЧА*', size: 104, a: S.mydoc + 0.35}]} />}
      </Layer>
      {/* 36 — the honest moment: the scars, the care, ticked; «Я довольна результатом… естественная грудь» */}
      <Layer t={t} a={S.scars} b={end('scars')} tr="slide">
        <CardFrame body t={t} p={1} oy={360}><Cam t={t} a={S.scar_w - 0.2} d={1.2} s0={1.0} s1={1.12} ox={500} oy={900}>
          <AbsoluteFill style={{transform: `scale(${lerp(1, 1 / 1.12, io(t, S.work, 1.0))})`, transformOrigin: '500px 900px'}}><Sync f="IMG_4737" a={S.scars} /></AbsoluteFill>
        </Cam></CardFrame>
        {T && <>
          <Tag t={t} a={S.scar_w} b={S.cream - 0.1} text="РУБЦЫ ЕЩЁ СВЕТЛЕЮТ" x={72} y={262} size={58} dark />
          <Tag t={t} a={S.work} b={S.cream - 0.1} text="ВОССТАНОВЛЕНИЕ ПРОДОЛЖАЕТСЯ" x={72} y={370} size={58} />
          <Tick t={t} a={S.cream} b={S.happy} text="КРЕМ" y={262} />
          <Tick t={t} a={S.massage} b={S.happy} text="МАССАЖ" y={372} />
          <Stack t={t} a={S.natural} b={end('scars') + 0.2} y={262} align="center" lines={[{text: 'ЕСТЕСТВЕННАЯ', size: 140}, {text: '*ГРУДЬ*', size: 104, a: S.natural + 0.25}]} />
        </>}
      </Layer>
      {/* 51 — «Грудь мягкая, податливая…»: the result on video, in the card; the words above, then ticked */}
      <Layer t={t} a={S.final} b={end('final')} tr="slide">
        <CardFrame body t={t} p={1} oy={330}><Cam t={t} a={S.final} d={7.5} s0={1.0} s1={1.08} ox={540} oy={760}><Clip file="v4737.mp4" a={S.final} from={30.3} /></Cam></CardFrame>
        {T && <>
          <Hit t={t} a={S.soft} b={S.nopain} text="МЯГКАЯ," y={262} size={130} rot={-3} align="center" x={72} />
          <Hit t={t} a={S.pliant} b={S.nopain} text="ПОДАТЛИВАЯ" y={380} size={130} pink rot={2} align="center" x={72} />
          <Tick t={t} a={S.nopain} b={end('final')} text="НИЧЕГО НЕ БОЛИТ" y={262} />
          <Tick t={t} a={S.nodisc} b={end('final')} text="НИКАКОГО ДИСКОМФОРТА" y={372} />
        </>}
      </Layer>
      {/* 59 — her face: the frame shrinks into the card on «превзошёл»; then the call (the picture runs on, no still frame) */}
      <Layer t={t} a={S.verdict} b={DUR} tr="zoom">
        <CardFrame t={t} p={cardP(t, S.exceed - 0.2, S.cta + 0.3)} oy={260}><Cam t={t} a={S.verdict} d={3.5} s0={1.15} s1={1.22} ox={560} oy={560}><Sync f="IMG_4729" a={S.verdict} /></Cam></CardFrame>
        {T && <Stack t={t} a={S.exceed + 0.1} b={S.cta + 0.2} y={262} align="center" lines={[{text: 'ПРЕВЗОШЁЛ', size: 140}, {text: '*МОИ ОЖИДАНИЯ*', size: 104, a: S.exceed + 0.4}]} />}
        <AbsoluteFill style={{background: `rgba(0,12,40,${0.88 * io(t, S.cta, 0.5)})`}} />
        {T && <>
          <Stack t={t} a={S.cta + 0.2} b={DUR + 1} y={640} align="center" lines={[{text: 'ХОТИТЕ ОБСУДИТЬ', size: 120}, {text: 'ВОССТАНОВЛЕНИЕ', size: 120, a: S.cta + 0.45}, {text: '*ФОРМЫ ГРУДИ?*', size: 120, a: S.cta + 0.7}]} />
          <Direct t={t} a={S.cta + 1.3} />
          <Note t={t} a={S.cta + 1.5} b={DUR + 1} text="Запись на консультацию в директ" y={1200} x={120} w={840} size={40} center />
        </>}
      </Layer>
      <Flash t={t} a={S.reveal} o={0.8} /><Flash t={t} a={S.hook} /><Flash t={t} a={S.gone} o={0.7} /><Flash t={t} a={S.final} o={0.6} />
    </>
  );
};
/** the direct icon: a paper plane in a pink disc, springing in */
const Direct: React.FC<{t: number; a: number}> = ({t, a}) => {
  const s = spr(t, a, 8, 0.6, 200); if (s <= 0.001) return null;
  return <div style={{position: 'absolute', left: 540 - 60, top: 1040, width: 120, height: 120, borderRadius: 60, background: PINK, display: 'flex', alignItems: 'center', justifyContent: 'center',
    transform: `scale(${s}) rotate(${lerp(-30, 0, s)}deg)`, boxShadow: '0 16px 40px rgba(0,4,16,0.5)'}}>
    <svg width={64} height={64} viewBox="0 0 24 24"><path d="M21.5 2.5L10.6 13.4M21.5 2.5l-7 19-3.9-8.1-8.1-3.9 19-7z" fill="none" stroke={NAVY} strokeWidth={1.9} strokeLinecap="round" strokeLinejoin="round" /></svg>
  </div>;
};

export const Reel: React.FC<{clean?: boolean; mirror?: boolean}> = ({clean = false, mirror = false}) => {
  MIR.on = mirror;
  const t = useCurrentFrame() / FPS;
  return (
    <AbsoluteFill style={{background: NAVY}}>
      <Fonts />
      <Audio src={staticFile(AUDIO)} />
      <Sch t={t} clean={clean} />
      {!clean && <Captions t={t} />}
      <Logo />
    </AbsoluteFill>
  );
};
