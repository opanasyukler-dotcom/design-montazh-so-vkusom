import React, {useEffect, useState} from 'react';
import {AbsoluteFill, Audio, Freeze, Img, OffthreadVideo, Sequence, continueRender, delayRender, staticFile, useCurrentFrame} from 'remotion';
import {AUDIO, BEBAS, DUR, FPS, LINES, MONT, NAVY, NAVY2, PIECES, PINK, S, WHITE, clamp, eo, io, lerp, spr, win} from './lib';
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
const LAYERS = ['hook', 'gone', 'want', 'prenatal', 'consult', 'ins', 'plan2', 'surg', 'reveal', 'scars', 'final', 'verdict'];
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

/* ------------------------------------------------------------------ the headline: from the first frame over her, then up to the top over the photos */
const Headline: React.FC<{t: number}> = ({t}) => {
  const b = S.want + 0.1; if (t >= b) return null;
  const m = io(t, S.gone - 0.05, 0.45), o = 1 - io(t, b - 0.3, 0.3);
  return (
    <div style={{position: 'absolute', left: 0, top: 0, width: 1080, transform: `translateY(${lerp(1000, 250, m)}px) scale(${lerp(1, 0.78, m)})`, transformOrigin: '540px 0px', opacity: o}}>
      <Stack t={t} a={0.05} b={99} y={0} align="center" lines={[{text: 'ГРУДЬ', size: 210}, {text: 'ПОСЛЕ *КОРМЛЕНИЯ*', size: 132, a: 0.35}]} />
    </div>
  );
};

/* ------------------------------------------------------------------ before / after: two rounded cards on the brand ground */
const PAIRS: [string, string][] = [['ph_3668.jpg', 'ph_3671.jpg'], ['ph_3669.jpg', 'ph_3672.jpg'], ['ph_3670.jpg', 'ph_3673.jpg']];
const Card: React.FC<{f: string; x: number; y: number; w: number; h: number; label: string; p: number; light?: boolean; rot?: number}> = ({f, x, y, w, h, label, p, light, rot = 0}) => {
  const k = w / 700;   // the photo's region x 190–890, y 250–1490 fills the card
  return (
    <div style={{position: 'absolute', left: x, top: y, width: w, height: h, transform: `translateY(${(1 - p) * 140}px) rotate(${rot * (1 - p)}deg) scale(${lerp(0.9, 1, p)})`, opacity: clamp(p * 2)}}>
      <div style={{position: 'absolute', inset: 0, borderRadius: 34, overflow: 'hidden', background: NAVY2, boxShadow: '0 26px 60px rgba(0,4,16,0.55)', border: `3px solid ${light ? PINK : 'rgba(255,255,255,0.25)'}`}}>
        <Img src={staticFile(f)} style={{position: 'absolute', width: 1080 * k, height: 1920 * k, left: -190 * k, top: -250 * k}} />
      </div>
      <div style={{position: 'absolute', left: '50%', top: -30, transform: 'translateX(-50%)', padding: '6px 26px 1px', borderRadius: 30, background: light ? PINK : NAVY, border: `2px solid ${PINK}`,
        fontFamily: BEBAS, fontSize: 50, color: light ? NAVY : WHITE, whiteSpace: 'nowrap'}}>{label}</div>
    </div>
  );
};
const Compare: React.FC<{t: number}> = ({t}) => {
  const ks = [S.reveal, S.r2, S.r3], i = t < S.r2 ? 0 : t < S.r3 ? 1 : 2, a = ks[i];
  return (
    <AbsoluteFill style={{background: `radial-gradient(70% 45% at 50% 55%, #16285e 0%, ${NAVY2} 50%, ${NAVY} 100%)`}}>
      <AbsoluteFill style={{opacity: 0.1, backgroundImage: 'linear-gradient(rgba(233,197,193,0.6) 1px, transparent 1px), linear-gradient(90deg, rgba(233,197,193,0.6) 1px, transparent 1px)',
        backgroundSize: '90px 90px', backgroundPosition: `0px ${(t * 14) % 90}px`}} />
      <Card f={PAIRS[i][0]} x={72} y={560} w={450} h={800} label="ДО" p={eo(t, a, 0.45)} rot={-6} />
      <Card f={PAIRS[i][1]} x={558} y={560} w={450} h={800} label="ПОСЛЕ" p={eo(t, a + 0.12, 0.45)} light rot={6} />
    </AbsoluteFill>
  );
};

/* ------------------------------------------------------------------ the reel */
const Sch: React.FC<{t: number; clean: boolean}> = ({t, clean}) => {
  const T = !clean;
  return (
    <>
      {/* 0 — her face (blurred in the footage), pushed in; the headline from the first frame; «2 детей» on her words */}
      <Layer t={t} a={0} b={end('hook')}>
        <Cam t={t} a={0} d={6} s0={1.18} s1={1.3} ox={560} oy={560}><AbsoluteFill style={{transform: `scale(${punch(t, S.kids, 0.06)})`, transformOrigin: '560px 560px'}}><Sync f="IMG_4729" a={0} /></AbsoluteFill></Cam>
        <Shade bottom={0.85} />
        {T && <>
          <Badge t={t} a={S.kids} b={S.gone} n="2" x={830} y={560} />
          <Note t={t} a={S.kids + 0.15} b={S.gone} text="детей" x={760} y={630} w={200} size={40} center />
        </>}
      </Layer>
      {/* 6 — «грудь ушла…»: a flash, the before photo */}
      <Layer t={t} a={S.gone} b={end('gone')} tr="zoom">
        <Cam t={t} a={S.gone} d={3.8} s0={1.0} s1={1.12} ox={540} oy={760}><Photo f="ph_3668.jpg" /></Cam>
        <Shade top={0.8} bottom={0.6} />
        {T && <Tag t={t} a={S.gone + 0.35} b={end('gone')} text="ДО ОПЕРАЦИИ" y={560} dark size={52} />}
      </Layer>
      {/* 10 — «И я очень хотела себе красивую грудь…»: the before video, turning */}
      <Layer t={t} a={S.want} b={end('want')} tr="slide">
        <Cam t={t} a={S.want} d={3.2} s0={1.05} s1={1.15} ox={540} oy={700}><Clip file="v4617.mp4" a={S.want} from={1.0} /></Cam>
        <Shade top={0.6} />
        {T && <Hit t={t} a={S.want + 0.25 + 1.3} b={end('want') + 0.2} text="КРАСИВУЮ ГРУДЬ" y={280} size={120} />}
      </Layer>
      {/* 13 — «…которая была до родов»: the three-quarter photo; two children, after feeding */}
      <Layer t={t} a={S.prenatal} b={end('prenatal')} tr="zoom">
        <Cam t={t} a={S.prenatal} d={2.4} s0={1.0} s1={1.1} ox={560} oy={760}><Photo f="ph_3669.jpg" /></Cam>
        <Shade top={0.8} />
        {T && <>
          <Stack t={t} a={S.prenatal + 0.1} b={end('prenatal') + 0.2} y={250} lines={[{text: 'КАК *ДО РОДОВ*', size: 140}]} />
          <Plate t={t} a={S.prenatal + 0.6} b={end('prenatal') + 0.2} text="Двое детей, после завершения кормления" y={410} />
        </>}
      </Layer>
      {/* 15 — «Придя на консультацию,» — the first plan */}
      <Layer t={t} a={S.consult} b={end('consult')} tr="fade">
        <Cam t={t} a={S.consult} d={2} s0={1.04} s1={1.1} ox={560} oy={600}><Sync f="IMG_4729" a={S.consult} /></Cam>
        <Shade bottom={0.6} />
        {T && <Tag t={t} a={S.consult + 0.3} b={end('consult')} text="КОНСУЛЬТАЦИЯ" y={300} />}
      </Layer>
      {/* the cut covered by the examination */}
      <Layer t={t} a={SC.ins} b={end('ins')} tr="zoom">
        <Cam t={t} a={SC.ins} d={1.3} s0={1.15} s1={1.25} ox={620} oy={760}><Clip file="v4737.mp4" a={SC.ins} from={6.2} /></Cam>
      </Layer>
      {/* 17.7 — «…я поняла, что я нашла своего врача» — the second plan, closer */}
      <Layer t={t} a={SC.plan2} b={end('plan2')} tr="zoom">
        <Cam t={t} a={SC.plan2} d={3} s0={1.3} s1={1.4} ox={570} oy={560}><AbsoluteFill style={{transform: `scale(${punch(t, S.mydoc, 0.07)})`, transformOrigin: '570px 560px'}}><Sync f="IMG_4729" a={SC.plan2} /></AbsoluteFill></Cam>
        <Shade bottom={0.85} />
        {T && <Stack t={t} a={S.mydoc} b={end('plan2') + 0.2} y={960} align="center" lines={[{text: 'НАШЛА', size: 150}, {text: '*СВОЕГО ВРАЧА*', size: 150, a: S.mydoc + 0.25}]} />}
      </Layer>
      {/* 21 — the surgeon at the examination: 1 ПОДТЯЖКА, 2 КРУГЛЫЕ ИМПЛАНТЫ · 325 */}
      <Layer t={t} a={S.surg} b={end('surg')} tr="slide">
        <Cam t={t} a={S.surg} d={5} s0={1.0} s1={1.08} ox={540} oy={800}><Sync f="IMG_4737" a={S.surg} /></Cam>
        <Shade top={0.75} />
        {T && <>
          <Badge t={t} a={S.lift} b={end('surg')} n="1" x={130} y={320} d={96} />
          <Tag t={t} a={S.lift + 0.08} b={end('surg')} text="ПОДТЯЖКА" x={196} y={284} size={64} />
          <Badge t={t} a={S.impl} b={end('surg')} n="2" x={130} y={450} d={96} />
          <Tag t={t} a={S.impl + 0.08} b={end('surg')} text="КРУГЛЫЕ ИМПЛАНТЫ" x={196} y={414} size={64} />
          <Tag t={t} a={S.n325} b={end('surg')} text="325" x={700} y={414} size={64} dark />
        </>}
      </Layer>
      {/* 26 — the result, first seen: three before/after pairs */}
      <Layer t={t} a={S.reveal} b={end('reveal')} tr="fade">
        <Compare t={t} />
        {T && <Stack t={t} a={S.reveal + 0.15} b={end('reveal') + 0.2} y={250} align="center" lines={[{text: '4 МЕСЯЦА', size: 150}, {text: '*ПОСЛЕ ОПЕРАЦИИ*', size: 104, a: S.reveal + 0.4}]} />}
      </Layer>
      {/* 30 — the honest moment: the scars, pushed in; then the care, ticked */}
      <Layer t={t} a={S.scars} b={end('scars')} tr="zoom">
        <Cam t={t} a={S.scar_w - 0.2} d={1.2} s0={1.0} s1={1.22} ox={500} oy={900}>
          <AbsoluteFill style={{transform: `scale(${lerp(1, 1 / 1.22, io(t, S.work, 1.0))})`, transformOrigin: '500px 900px'}}><Sync f="IMG_4737" a={S.scars} /></AbsoluteFill>
        </Cam>
        <Shade top={0.8} />
        {T && <>
          <Tag t={t} a={S.scar_w} b={S.happy} text="РУБЦЫ ЕЩЁ СВЕТЛЕЮТ" y={260} size={58} dark />
          <Tag t={t} a={S.work} b={S.happy} text="ВОССТАНОВЛЕНИЕ ПРОДОЛЖАЕТСЯ" y={360} size={58} />
          <Tick t={t} a={S.cream} b={S.happy} text="КРЕМ" y={470} />
          <Tick t={t} a={S.massage} b={S.happy} text="МАССАЖ" y={570} />
          <Stack t={t} a={S.natural} b={end('scars') + 0.2} y={260} lines={[{text: 'ЕСТЕСТВЕННАЯ', size: 140}, {text: '*ГРУДЬ*', size: 140, a: S.natural + 0.25}]} />
        </>}
      </Layer>
      {/* 40 — «Грудь мягкая, податливая…»: the result on video */}
      <Layer t={t} a={S.final} b={end('final')} tr="slide">
        <Cam t={t} a={S.final} d={7.5} s0={1.04} s1={1.14} ox={540} oy={760}><Clip file="v4737.mp4" a={S.final} from={30.3} /></Cam>
        <Shade top={0.75} />
        {T && <>
          <Hit t={t} a={S.soft} b={S.nopain + 0.1} text="МЯГКАЯ," y={260} size={130} rot={-3} />
          <Hit t={t} a={S.pliant} b={S.nopain + 0.1} text="ПОДАТЛИВАЯ" y={380} size={130} pink rot={2} />
          <Tick t={t} a={S.nopain} b={end('final')} text="НИЧЕГО НЕ БОЛИТ" y={280} />
          <Tick t={t} a={S.nopain + 1.6} b={end('final')} text="НИКАКОГО ДИСКОМФОРТА" y={380} />
        </>}
      </Layer>
      {/* 48 — her face again for «Результат превзошёл мои ожидания», held after her last word */}
      <Layer t={t} a={S.verdict} b={DUR} tr="zoom">
        <Cam t={t} a={S.verdict} d={3.5} s0={1.22} s1={1.32} ox={560} oy={560}>
          <AbsoluteFill style={{transform: `scale(${punch(t, S.exceed, 0.07)})`, transformOrigin: '560px 560px'}}>
            {t < S.vend ? <Sync f="IMG_4729" a={S.verdict} /> : <Freeze frame={Math.round(S.vend * FPS) - 2}><Sync f="IMG_4729" a={S.verdict} /></Freeze>}
          </AbsoluteFill>
        </Cam>
        <Shade bottom={0.85} />
        {T && <Stack t={t} a={S.exceed} b={S.cta + 0.2} y={960} align="center" lines={[{text: 'ПРЕВЗОШЁЛ', size: 150}, {text: '*МОИ ОЖИДАНИЯ*', size: 150, a: S.exceed + 0.3}]} />}
        {/* the call: the frame darkens to navy, the line, the direct icon */}
        <AbsoluteFill style={{background: `rgba(0,12,40,${0.88 * io(t, S.cta, 0.5)})`}} />
        {T && <>
          <Stack t={t} a={S.cta + 0.2} b={DUR + 1} y={640} align="center" lines={[{text: 'ХОТИТЕ ОБСУДИТЬ', size: 120}, {text: 'ВОССТАНОВЛЕНИЕ', size: 120, a: S.cta + 0.45}, {text: '*ФОРМЫ ГРУДИ?*', size: 120, a: S.cta + 0.7}]} />
          <Direct t={t} a={S.cta + 1.3} />
          <Note t={t} a={S.cta + 1.5} b={DUR + 1} text="Запись на консультацию в директ" y={1200} x={120} w={840} size={40} center />
        </>}
      </Layer>
      <Headline t={t} />
      <Flash t={t} a={S.gone} /><Flash t={t} a={S.reveal} o={0.8} /><Flash t={t} a={S.final} o={0.6} />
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
