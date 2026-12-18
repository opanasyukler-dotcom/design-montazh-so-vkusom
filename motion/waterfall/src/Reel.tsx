import React, {useEffect, useState} from 'react';
import {AbsoluteFill, Audio, Img, OffthreadVideo, Sequence, continueRender, delayRender, staticFile, useCurrentFrame} from 'remotion';
import {BEBAS, DUR, FPS, LINES, MONT, NAVY, NAVY2, PINK, S, SPEECH, SRC, WHITE, at, clamp, eo, io, lerp, spr, win} from './lib';
import {Check, Heart, Pill, Words} from './ui';
import {BodyData, Lift3D, Waterfall3D, buildBody} from './scenes3d';

/* ------------------------------------------------------------------ fonts, the 3D body */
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

/* ------------------------------------------------------------------ scenes and transitions (every cut its own: zoom, iris, card, slide, wipe) */
const ORDER = Object.entries(S).filter(([k]) => k !== 'meas2' && k !== 'react2').sort((a, b) => a[1] - b[1]);
const end = (name: string) => { const i = ORDER.findIndex(([n]) => n === name); return i + 1 < ORDER.length ? ORDER[i + 1][1] : DUR; };
type Tr = 'cut' | 'zoom' | 'iris' | 'card' | 'slide' | 'wipe' | 'up';
const Layer: React.FC<{t: number; a: number; b: number; tr?: Tr; children: React.ReactNode}> = ({t, a, b, tr = 'cut', children}) => {
  if (t < a || t >= b + 0.5) return null;
  const d = tr === 'card' ? 0.55 : 0.42, p = io(t, a, d), q = eo(t, a, d);
  let style: React.CSSProperties = {};
  if (tr === 'zoom') style = {transform: `scale(${lerp(1.35, 1, q)})`, opacity: clamp(p * 2.2)};
  if (tr === 'iris') style = {clipPath: `circle(${lerp(0, 78, p)}% at 50% 48%)`};
  if (tr === 'card') style = {transform: `scale(${lerp(0.72, 1, spr(t, a, 14, 0.8, 150))}) rotate(${lerp(-4, 0, q)}deg)`, borderRadius: lerp(60, 0, q), overflow: 'hidden', opacity: clamp(p * 3)};
  if (tr === 'slide') style = {transform: `translateX(${lerp(100, 0, q)}%)`};
  if (tr === 'up') style = {transform: `translateY(${lerp(100, 0, q)}%)`};
  if (tr === 'wipe') style = {clipPath: `polygon(0 0, ${lerp(0, 220, p)}% 0, ${lerp(-120, 100, p)}% 100%, 0 100%)`};
  // the settle: a hair of push-in through the whole scene
  return <AbsoluteFill style={style}><AbsoluteFill style={{transform: `scale(${lerp(1.0, 1.04, clamp((t - a) / Math.max(1, b - a)))})`}}>{children}</AbsoluteFill></AbsoluteFill>;
};
const Clip: React.FC<{file: string; a: number; from: number; style?: React.CSSProperties}> = ({file, a, from, style}) => (
  <Sequence from={Math.round(a * FPS)} layout="none">
    <OffthreadVideo src={staticFile(file)} muted startFrom={Math.max(0, Math.round(from * FPS))} style={{position: 'absolute', width: 1080, height: 1920, ...style}} />
  </Sequence>
);
/** a clip in sync with the voice: at reel time `a` it shows source second `s` (file starts at SRC[file]) */
const Sync: React.FC<{file: string; a: number; s: number; style?: React.CSSProperties}> = ({file, a, s, style}) => <Clip file={file} a={a} from={s - SRC[file]} style={style} />;
/** the clips carry burnt-in word captions (y ≈ 1140 in IMG_1596, ≈ 1335 in the dressing room); where the clip's own audio has
    speech, a soft frosted patch sits on them (our caption, when there is one, sits on the same spot) */
const Burn: React.FC<{t: number; file: string; a: number; from: number; y: number; w?: number}> = ({t, file, a, from, y, w = 640}) => {
  const ft = from + (t - a); const on = (SPEECH[file] ?? []).some(([s0, s1]) => ft >= s0 - 0.1 && ft <= s1 + 0.1);
  if (!on) return null;
  return <div style={{position: 'absolute', left: 540 - w / 2, top: y - 38, width: w, height: 76, borderRadius: 38, backdropFilter: 'blur(14px)', WebkitBackdropFilter: 'blur(14px)',
    background: 'rgba(0,12,40,0.28)'}} />;
};
const Flash: React.FC<{t: number; at: number[]}> = ({t, at: ats}) => {
  let o = 0; for (const a of ats) if (t >= a && t < a + 0.16) o = Math.max(o, 0.35 * (1 - (t - a) / 0.16));
  return o > 0 ? <AbsoluteFill style={{background: WHITE, opacity: o}} /> : null;
};

/* ------------------------------------------------------------------ text blocks: stacked lines of mixed size and weight (as in the reference) */
type Ln = {text: string; size: number; thin?: boolean; italic?: boolean; dy?: number; a?: number};
const Stack: React.FC<{t: number; a: number; b: number; lines: Ln[]; x?: number; y: number; w?: number; align?: 'left' | 'center' | 'right'; anchor?: 'top' | 'bottom'; shade?: boolean}> =
  ({t, a, b, lines, x = 72, y, w = 936, align = 'left', anchor = 'top', shade = true}) => {
  if (t < a - 0.02 || t >= b) return null;
  const o = 1 - io(t, b - 0.25, 0.25);
  let k = 0;
  return (
    <div style={{position: 'absolute', left: x, width: w, ...(anchor === 'top' ? {top: y} : {bottom: 1920 - y}), opacity: o}}>
      {shade && <div style={{position: 'absolute', left: -160, right: -160, top: -90, bottom: -90, opacity: 0.55 * eo(t, a, 0.3),
        background: 'radial-gradient(50% 50% at 50% 50%, rgba(0,12,40,0.55) 0%, rgba(0,12,40,0.25) 55%, rgba(0,12,40,0) 100%)'}} />}
      {lines.map((L, i) => {
        const la = L.a ?? a + k * 0.28; k += L.text.split(' ').length * 0.6 + 0.4;
        return (
          <div key={i} style={{position: 'relative', marginTop: L.dy ?? (i ? -L.size * 0.12 : 0)}}>
            <Words t={t} a={la} text={L.text} size={L.size} align={align} font={L.thin ? MONT : BEBAS} weight={L.thin ? 300 : 400} italic={L.italic}
              gap={L.thin ? 0.28 : 0.22} lh={L.thin ? 1.2 : 0.95} />
          </div>
        );
      })}
    </div>
  );
};
/** a huge number on the side (the reference's «1», «2», «3») with a small line under it */
const BigNum: React.FC<{t: number; a: number; b: number; num: string; sub: string; x: number; y: number; color?: string; align?: 'left' | 'right'}> =
  ({t, a, b, num, sub, x, y, color = WHITE, align = 'left'}) => {
  if (t < a || t >= b) return null;
  const s = spr(t, a, 11, 0.8, 150), o = 1 - io(t, b - 0.2, 0.2);
  return (
    <div style={{position: 'absolute', left: x, top: y, opacity: o * clamp(s * 2), transform: `scale(${lerp(0.7, 1, s)})`, transformOrigin: align === 'left' ? '0% 50%' : '100% 50%',
      textAlign: align, width: 520, marginLeft: align === 'right' ? -520 : 0}}>
      <div style={{fontFamily: BEBAS, fontSize: 250, lineHeight: 0.82, whiteSpace: 'nowrap', color, textShadow: '0 10px 40px rgba(0,5,20,0.45)'}}>{num}</div>
      <div style={{fontFamily: MONT, fontWeight: 500, fontSize: 32, letterSpacing: 3, color: WHITE, marginTop: 14, textShadow: '0 4px 16px rgba(0,5,20,0.6)'}}>{sub}</div>
    </div>
  );
};

/* ------------------------------------------------------------------ the captions: the phrase, word by word, light Montserrat; a who-label;
   on IMG_1596 and the dressing room they sit exactly over the clip's own burnt-in words */
type CapPos = {y: number; heart?: boolean};
const capPos = (t: number): CapPos => {
  if (t < S.story) return {y: 1140};   // the hook pushes in around the caption row, so the burnt-in words stay under ours
  if (t < S.why) return {y: 300, heart: true};
  if (t < S.fix3d) return {y: 1140};
  if (t < S.col1) return {y: 1335};
  if (t < S.fin) return {y: 840};   // the author's collages carry «8 дней после операции» on the seam: the caption sits just above it
  return {y: 1140};
};
const Captions: React.FC<{t: number}> = ({t}) => {
  const i = LINES.findIndex((c, k) => t >= c.t - 0.06 && t < Math.min(c.e + 0.3, k + 1 < LINES.length ? LINES[k + 1].t - 0.06 : 99));
  if (i < 0) return null; const c = LINES[i]; const P = capPos(c.t + 0.01);
  const p = spr(t, c.t - 0.06, 14, 0.8, 200);
  const ws = c.text.split(' '), dur = Math.max(0.3, c.e - c.t);
  let who = c.who; for (let k = i; !who && k >= 0; k--) who = LINES[k].who;
  const showWho = c.who !== '' || i === 0;
  return (
    <div style={{position: 'absolute', left: 90, width: 900, top: P.y, display: 'flex', flexDirection: 'column', alignItems: 'center', transform: `translateY(-50%) scale(${lerp(0.88, 1, p)})`,
      opacity: clamp(p * 2)}}>
      {showWho && <div style={{display: 'flex', alignItems: 'center', gap: 8, marginBottom: 6}}>
        {P.heart && <Heart s={26} />}
        <div style={{fontFamily: MONT, fontWeight: 600, fontSize: 21, letterSpacing: 4, color: PINK, textTransform: 'uppercase', textShadow: '0 2px 10px rgba(0,5,20,0.7)'}}>{who}</div>
      </div>}
      <div style={{display: 'flex', flexWrap: 'wrap', justifyContent: 'center', columnGap: 11, padding: '10px 26px', borderRadius: 999, background: 'rgba(0,12,40,0.55)',
        backdropFilter: 'blur(12px)', WebkitBackdropFilter: 'blur(12px)', maxWidth: 900}}>
        {ws.map((w, j) => {
          const wt = c.t + (j / ws.length) * dur, said = t >= wt - 0.03;
          return <span key={j} style={{fontFamily: MONT, fontWeight: 400, fontSize: 36, color: said ? WHITE : 'rgba(255,255,255,0.45)', display: 'inline-block',
            transform: `translateY(${said ? 0 : 4}px)`}}>{w}</span>;
        })}
      </div>
    </div>
  );
};

/* ------------------------------------------------------------------ the scenes' own graphics */
/** the hook: a pink ring finds the breast while the picture pushes in */
const Ring: React.FC<{t: number; a: number; x: number; y: number; r: number}> = ({t, a, x, y, r}) => {
  const p = io(t, a, 0.9), o = win(t, a, a + 4.6, 0.2, 0.5);
  const C = 2 * Math.PI * r;
  return (
    <svg width={1080} height={1920} style={{position: 'absolute', left: 0, top: 0, opacity: o}}>
      <circle cx={x} cy={y} r={r * (1 + 0.03 * Math.sin((t - a) * 3))} fill="rgba(233,197,193,0.08)" stroke={PINK} strokeWidth={5} strokeDasharray={C} strokeDashoffset={C * (1 - p)}
        strokeLinecap="round" transform={`rotate(-90 ${x} ${y})`} style={{filter: 'drop-shadow(0 0 10px rgba(233,197,193,0.7))'}} />
    </svg>
  );
};
/** labels with a leader line pointing at a spot */
const Callout: React.FC<{t: number; a: number; b: number; text: string; x: number; y: number; lx: number; ly: number}> = ({t, a, b, text, x, y, lx, ly}) => {
  const o = win(t, a, b, 0.3, 0.3); if (o <= 0) return null; const p = io(t, a, 0.5);
  return (
    <>
      <svg width={1080} height={1920} style={{position: 'absolute', left: 0, top: 0, opacity: o}}>
        <circle cx={x} cy={y} r={9} fill={WHITE} stroke={NAVY} strokeWidth={2.5} />
        <line x1={x} y1={y} x2={lerp(x, lx, p)} y2={lerp(y, ly, p)} stroke={WHITE} strokeWidth={3} />
      </svg>
      <Pill t={t} a={a + 0.35} text={text} x={lx} y={ly} size={28} anchor={lx > x ? 'l' : 'r'} op={o} />
    </>
  );
};
/** «почему нельзя просто поставить новый имплант?» on a navy card, word by word, mixed sizes (the reference's plain card) */
const WhyCard: React.FC<{t: number}> = ({t}) => {
  const a = S.why;
  return (
    <AbsoluteFill style={{background: `radial-gradient(120% 70% at 50% 40%, ${NAVY2} 0%, ${NAVY} 72%)`}}>
      <Stack t={t} a={a + 0.1} b={DUR} y={640} align="center" x={72} shade={false} lines={[
        {text: 'почему', size: 56, thin: true, italic: true, a: a + 0.1},
        {text: 'НЕЛЬЗЯ ПРОСТО', size: 150, a: a + 0.3},
        {text: 'поставить', size: 56, thin: true, italic: true, a: a + 0.6, dy: 4},
        {text: '*НОВЫЙ ИМПЛАНТ?*', size: 170, a: a + 0.75}]} />
    </AbsoluteFill>
  );
};
/** a small card: the breast in profile, the areola-to-fold distance measured; the norm (5,5–6 см, dashed) and hers (3–4 см, pink) */
const MeasureCard: React.FC<{t: number}> = ({t}) => {
  const a = S.meas + 0.6, s = spr(t, a, 13, 0.8, 140); if (s <= 0.001) return null;
  const her = io(t, S.meas2 + 0.4, 0.9), o = 1 - io(t, S.big - 0.3, 0.3);
  const y0 = 180, yN = 300, yH = lerp(300, 245, her);           // the areola, the fold for the norm and for her
  return (
    <div style={{position: 'absolute', left: 72, top: 1180, width: 380, height: 400, borderRadius: 34, background: 'rgba(0,12,40,0.82)', border: '1.5px solid rgba(233,197,193,0.55)',
      boxShadow: '0 30px 60px rgba(0,5,20,0.45)', transform: `scale(${lerp(0.6, 1, s)})`, transformOrigin: '0% 100%', opacity: clamp(s * 2) * o, overflow: 'hidden'}}>
      <svg width={380} height={400}>
        {/* the chest and the breast in profile */}
        <path d={`M 120 40 C 125 90 130 120 150 ${y0 - 30} C 230 ${y0 - 10} 250 ${y0 + 40} 225 ${yN - 10} C 205 ${yN + 20} 160 ${yN + 10} 140 ${yN} C 135 ${yN + 40} 130 360 128 390`}
          fill="none" stroke={WHITE} strokeWidth={4} strokeLinecap="round" />
        <circle cx={240} cy={y0 + 18} r={9} fill={PINK} />
        {/* the norm: dashed */}
        <line x1={290} y1={y0 + 18} x2={290} y2={yN + 6} stroke="rgba(255,255,255,0.55)" strokeWidth={3} strokeDasharray="8 8" />
        <text x={300} y={(y0 + yN) / 2 + 26} fill="rgba(255,255,255,0.8)" fontFamily={MONT} fontSize={22}>норма</text>
        <text x={300} y={(y0 + yN) / 2 + 52} fill="rgba(255,255,255,0.8)" fontFamily={MONT} fontSize={22} fontWeight={600}>5,5–6</text>
        {/* hers */}
        <g opacity={her}>
          <line x1={200} y1={y0 + 18} x2={200} y2={yH} stroke={PINK} strokeWidth={6} strokeLinecap="round" />
          <line x1={186} y1={yH} x2={214} y2={yH} stroke={PINK} strokeWidth={6} strokeLinecap="round" />
          <text x={40} y={yH + 4} fill={PINK} fontFamily={MONT} fontSize={26} fontWeight={700}>3–4 см</text>
        </g>
      </svg>
      <div style={{position: 'absolute', left: 24, top: 18, fontFamily: MONT, fontWeight: 600, fontSize: 19, letterSpacing: 3, color: PINK}}>АРЕОЛА — СКЛАДКА</div>
    </div>
  );
};
/** the list of what was done, ticked one by one (the reference's numbered list) */
const Done: React.FC<{t: number}> = ({t}) => {
  const a = S.fix3d + 0.6, o = win(t, a - 0.1, S.done + 3.6, 0.2, 0.4); if (o <= 0) return null;
  const items = ['ПОВТОРНАЯ ПОДТЯЖКА ГРУДИ', 'ЗАМЕНА ИМПЛАНТОВ', 'АБДОМИНОПЛАСТИКА'];
  return (
    <div style={{position: 'absolute', left: 72, top: 262, opacity: o}}>
      {items.map((it, i) => {
        const ia = a + i * 1.25, p = eo(t, ia, 0.45); if (p <= 0) return null;
        return (
          <div key={i} style={{display: 'flex', alignItems: 'center', gap: 18, marginBottom: 14, opacity: clamp(p * 2), transform: `translateX(${(1 - p) * -60}px)`}}>
            <div style={{fontFamily: BEBAS, fontSize: 76, color: PINK, width: 48, lineHeight: 1}}>{i + 1}</div>
            <div style={{padding: '8px 22px 4px', borderRadius: 18, background: 'rgba(0,12,40,0.74)', fontFamily: BEBAS, fontSize: 62, lineHeight: 1.02, color: WHITE}}>{it}</div>
            <Check t={t} a={ia + 0.35} s={46} />
          </div>
        );
      })}
    </div>
  );
};
/** a collage as always: on black, ПОСЛЕ on top, ДО below, centred, by the shoulders, neck to knees (tools/collage_halves.py); text on the seam */
/** the author's own collages (before on top, after 8 days below, the caption on the seam is part of the picture) */
const UserCollage: React.FC<{t: number; a: number; v: string}> = ({t, a, v}) => {
  const p = eo(t, a, 0.5);
  return (
    <AbsoluteFill style={{background: '#000'}}>
      <Img src={staticFile(`uc_${v}.jpg`)} style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 1920, opacity: clamp(p * 1.4), transform: `scale(${lerp(1.03, 1, p)})`}} />
    </AbsoluteFill>
  );
};
export const Collage: React.FC<{t: number; a: number; v: string}> = ({t, a, v}) => {
  const pa = eo(t, a, 0.6), pb = eo(t, a + 0.25, 0.6);
  return (
    <AbsoluteFill style={{background: '#000'}}>
      <Img src={staticFile(`hb_${v}_after.jpg`)} style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 960, opacity: clamp(pa * 1.5), transform: `translateY(${(1 - pa) * -40}px)`}} />
      <Img src={staticFile(`hb_${v}_before.jpg`)} style={{position: 'absolute', left: 0, top: 960, width: 1080, height: 960, opacity: clamp(pb * 1.5), transform: `translateY(${(1 - pb) * 40}px)`}} />
      <div style={{position: 'absolute', left: 0, top: 959, width: 1080, height: 2, background: 'rgba(255,255,255,0.16)'}} />
      <Tag t={t} a={a + 0.2} text="ПОСЛЕ" y={262} />
      <Tag t={t} a={a + 0.45} text="ДО" y={1222} />
    </AbsoluteFill>
  );
};
const Tag: React.FC<{t: number; a: number; text: string; y: number}> = ({t, a, text, y}) => {
  const s = spr(t, a, 12, 0.7, 180);
  return <div style={{position: 'absolute', left: 72, top: y, padding: '6px 30px 2px', borderRadius: 40, background: PINK, fontFamily: BEBAS, fontSize: 56, lineHeight: 1.05, color: NAVY,
    opacity: clamp(s * 2), transform: `scale(${lerp(0.6, 1, s)})`, transformOrigin: '0% 50%'}}>{text}</div>;
};
/** a before card that pops up in the corner (the reference's picture-in-picture) */
const PipPhoto: React.FC<{t: number; a: number; b: number; src: string; label: string}> = ({t, a, b, src, label}) => {
  const s = spr(t, a, 13, 0.8, 150), o = 1 - io(t, b - 0.3, 0.3); if (t < a || t >= b) return null;
  return (
    <div style={{position: 'absolute', right: 72, top: 420, width: 300, height: 533, borderRadius: 30, overflow: 'hidden', border: `3px solid ${PINK}`, boxShadow: '0 30px 60px rgba(0,5,20,0.5)',
      transform: `scale(${lerp(0.5, 1, s)}) rotate(${lerp(6, 2, s)}deg)`, transformOrigin: '100% 0%', opacity: clamp(s * 2) * o}}>
      <Img src={staticFile(src)} style={{width: 300, height: 533, objectFit: 'cover'}} />
      <div style={{position: 'absolute', left: 14, top: 14, padding: '4px 16px 0', borderRadius: 20, background: PINK, fontFamily: BEBAS, fontSize: 34, color: NAVY}}>{label}</div>
    </div>
  );
};

/* ------------------------------------------------------------------ the reel */
export const Reel: React.FC = () => {
  const t = useCurrentFrame() / FPS;
  const body = useBody();
  const L = (name: string, tr: Tr, node: React.ReactNode) => <Layer key={name} t={t} a={S[name]} b={end(name)} tr={tr}>{node}</Layer>;
  const vis = (name: string) => t >= S[name] - 0.05 && t < end(name) + 0.55;
  const hookZ = 1 + 0.22 * io(t, 1.2, 2.4);
  return (
    <AbsoluteFill style={{background: NAVY}}>
      <Fonts />
      <Audio src={staticFile('audio.wav')} />

      {L('hook', 'cut', <AbsoluteFill style={{transformOrigin: '700px 1140px', transform: `scale(${hookZ})`}}>
        {/* the surgeon's whole opening: the operation, then the breast; her plain words on the tummy tuck are cut, the picture jumps with the voice */}
        {t < at('IMG_1596', 14.0) && <><Sync file="v_hook.mp4" a={0} s={0} />
          <Burn t={t} file="v_hook.mp4" a={0} from={0 - SRC['v_hook.mp4']} y={1140} /></>}
        {t >= at('IMG_1596', 14.0) && <><Sync file="v_hook.mp4" a={at('IMG_1596', 14.0)} s={14.0} />
          <Burn t={t} file="v_hook.mp4" a={at('IMG_1596', 14.0)} from={14.0 - SRC['v_hook.mp4']} y={1140} /></>}
      </AbsoluteFill>)}
      {L('story', 'zoom', <>
        <Clip file="v_before.mp4" a={S.story} from={0.4} />
      </>)}
      {vis('w3d') && L('w3d', 'iris', <Waterfall3D t={t} a={S.w3d} d={body} />)}
      {L('why', 'card', <WhyCard t={t} />)}
      {L('meas', 'up', <>
        <Sync file="v_meas.mp4" a={S.meas} s={92.54 - 0.1} />
        <Burn t={t} file="v_meas.mp4" a={S.meas} from={92.54 - 0.1 - SRC['v_meas.mp4']} y={1140} />
        {/* the voice jumps «У вас примерно,» → «три сантиметра…»: the picture jumps with it */}
        {t >= at('IMG_1596', 101.66) - 0.08 && <Sync file="v_meas.mp4" a={at('IMG_1596', 101.66) - 0.08} s={101.66 - 0.08} />}
      </>)}
      {L('big', 'wipe', <>
        <Sync file="v_big.mp4" a={S.big} s={123.02 - 0.1} />
        <Burn t={t} file="v_big.mp4" a={S.big} from={123.02 - 0.1 - SRC['v_big.mp4']} y={1140} />
      </>)}
      {vis('fix3d') && L('fix3d', 'zoom', <Lift3D t={t} a={S.fix3d} d={body} />)}
      {L('done', 'slide', <>
        <Sync file="v_dress1.mp4" a={S.done} s={20.52 - 0.1} />
        {/* the voice skips one word («…у вас | не будут смотреть вниз»): the picture jumps with it */}
        {t < at('copy_', 25.08) && <Burn t={t} file="v_dress1.mp4" a={S.done} from={20.52 - 0.1 - SRC['v_dress1.mp4']} y={1335} w={720} />}
        {t >= at('copy_', 25.08) && <><Sync file="v_dress1.mp4" a={at('copy_', 25.08)} s={25.08} />
          <Burn t={t} file="v_dress1.mp4" a={at('copy_', 25.08)} from={25.08 - SRC['v_dress1.mp4']} y={1335} w={720} /></>}
      </>)}
      {L('react', 'iris', <>
        <Sync file="v_dress2.mp4" a={S.react} s={8.04 - 0.1} />
        <Burn t={t} file="v_dress2.mp4" a={S.react} from={8.04 - 0.1 - SRC['v_dress2.mp4']} y={1335} w={720} />
        {t >= S.react2 && <><Sync file="v_dress3.mp4" a={S.react2} s={38.10} />
          <Burn t={t} file="v_dress3.mp4" a={S.react2} from={38.10 - SRC['v_dress3.mp4']} y={1335} w={720} /></>}
      </>)}
      {L('col1', 'cut', <UserCollage t={t} a={S.col1} v="front" />)}
      {L('col2', 'slide', <UserCollage t={t} a={S.col2} v="q" />)}
      {L('col3', 'slide', <UserCollage t={t} a={S.col3} v="side" />)}
      {L('fin', 'iris', <>
        <Clip file="v_roll.mp4" a={S.fin} from={0.6} />
        <Burn t={t} file="v_roll.mp4" a={S.fin} from={0.6} y={1140} />
      </>)}
      <Flash t={t} at={[S.story, S.meas, S.col1, S.react2]} />

      {/* ---------------- the words: a different layout in every scene */}
      {/* hook: the question, stacked big and small, low over the legs (the breast stays clear) */}
      <Stack t={t} a={0.25} b={S.story} y={1530} anchor="bottom" lines={[
        {text: 'А ЕСЛИ', size: 76}, {text: 'через несколько лет', size: 38, thin: true, italic: true, dy: 2}, {text: ' ', size: 10},
        {text: '*ГРУДЬ ПРИДЁТСЯ*', size: 84}, {text: '*ПЕРЕДЕЛЫВАТЬ?*', size: 84}]} />
      {/* her story: the first operation — left, big over small */}
      <Stack t={t} a={S.story + 0.3} b={S.w3d} y={1545} anchor="bottom" w={640} lines={[
        {text: 'ПЕРВУЮ ОПЕРАЦИЮ', size: 104}, {text: 'она сделала', size: 44, thin: true, italic: true, dy: 2}, {text: '*В ДРУГОЙ КЛИНИКЕ*', size: 104}]} />
      {/* the years */}
      {t >= at('IMG_1595', 36.5) && t < S.why && <Pill t={t} a={at('IMG_1595', 36.5)} text="СПУСТЯ НЕСКОЛЬКО ЛЕТ" x={72} y={1500} light size={34} anchor="l" op={1 - io(t, S.why - 0.25, 0.25)} />}
      {/* the measurement: the huge number at the side, the card in the corner */}
      <BigNum t={t} a={at('IMG_1596', 95.1)} b={S.meas2 + 0.05} num="5,5–6" sub="СМ — НОРМА" x={1008} y={1230} align="right" />
      <BigNum t={t} a={at('IMG_1596', 101.66)} b={at('IMG_1596', 102.8)} num="3" sub="СМ У НЕЁ" x={1008} y={1230} color={PINK} align="right" />
      <BigNum t={t} a={at('IMG_1596', 102.8)} b={S.big} num="4" sub="СМ — С ДРУГОЙ СТОРОНЫ" x={1008} y={1230} color={PINK} align="right" />
      <MeasureCard t={t} />
      {/* the bigger implant: two lines, an arrow up */}
      <Stack t={t} a={S.big + 0.3} b={S.fix3d} y={1545} anchor="bottom" align="right" x={72} lines={[
        {text: 'ЧЕМ БОЛЬШЕ ИМПЛАНТ,', size: 92}, {text: 'тем выше', size: 46, thin: true, italic: true, dy: 2}, {text: '*ЗАДЕРЁТСЯ РУБЕЦ*', size: 112, a: at('IMG_1596', 125.0)}]} />
      {t >= at('IMG_1596', 125.0) && t < S.fix3d && <svg width={1080} height={1920} style={{position: 'absolute', left: 0, top: 0, opacity: 1 - io(t, S.fix3d - 0.25, 0.25)}}>
        <path d={`M 860 ${lerp(1000, 760, io(t, at('IMG_1596', 125.0), 0.8))} L 860 1000`} stroke={PINK} strokeWidth={10} strokeLinecap="round" />
        <path d={`M 825 ${lerp(1040, 800, io(t, at('IMG_1596', 125.0), 0.8))} l 35 -40 l 35 40`} fill="none" stroke={PINK} strokeWidth={10} strokeLinecap="round" strokeLinejoin="round" />
      </svg>}
      <Done t={t} />
      {/* the first look: top left, over her blurred face */}
      <Stack t={t} a={S.react + 0.2} b={S.col1} y={262} lines={[
        {text: 'ПЕРВЫЙ РАЗ', size: 96}, {text: 'увидела', size: 44, thin: true, italic: true, dy: 2}, {text: '*РЕЗУЛЬТАТ*', size: 120}]} w={600} />
      {/* the collages: on the seam */}
      {/* the end: the question, big and small, low */}
      <Stack t={t} a={S.fin + 0.35} b={DUR + 1} y={1490} anchor="bottom" align="center" lines={[
        {text: 'А ВЫ БОИТЕСЬ,', size: 100}, {text: 'что результат пластики', size: 44, thin: true, italic: true, dy: 4},
        {text: 'СО ВРЕМЕНЕМ', size: 112}, {text: '*ИЗМЕНИТСЯ?*', size: 130}]} />
      {t >= S.fin + 1.8 && <div style={{position: 'absolute', left: 120, width: 840, top: 1505, textAlign: 'center', fontFamily: MONT, fontWeight: 300, fontSize: 27, lineHeight: 1.3, color: WHITE,
        opacity: eo(t, S.fin + 1.8, 0.5), textShadow: '0 2px 12px rgba(0,5,20,0.8)'}}>Сохраните, если планируете увеличение груди или повторную коррекцию</div>}

      <Captions t={t} />
      {!(t >= S.fin + 1.6) && <Img src={staticFile('logo.png')} style={{position: 'absolute', left: 390, top: 1560, width: 300, opacity: 0.92, filter: 'brightness(0) invert(1)'}} />}
      {t >= S.fin + 1.6 && <Img src={staticFile('logo.png')} style={{position: 'absolute', left: 415, top: 1610, width: 250, opacity: 0.92, filter: 'brightness(0) invert(1)'}} />}
    </AbsoluteFill>
  );
};
