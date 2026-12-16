import React, {useEffect, useState} from 'react';
import {AbsoluteFill, Audio, Img, OffthreadVideo, Sequence, continueRender, delayRender, staticFile, useCurrentFrame} from 'remotion';
import {BEBAS, DUR, FPS, LINES, MONT, NAVY, PINK, PRAISE, PR_T, DRESS, S, WHITE, clamp, eo, io, lerp, spr} from './lib';
import {Words} from './ui';

/* ------------------------------------------------------------------ fonts */
export const Fonts: React.FC = () => {
  const [h] = useState(() => delayRender('fonts'));
  useEffect(() => {
    const css = `@font-face{font-family:'${BEBAS}';src:url('${staticFile('fonts/bebas-neue-700-normal.woff')}') format('woff');}
      @font-face{font-family:'${MONT}';src:url('${staticFile('fonts/Montserrat-VariableFont_wght.ttf')}') format('truetype');font-weight:100 900;}`;
    const st = document.createElement('style'); st.innerHTML = css; document.head.appendChild(st);
    Promise.all([document.fonts.load(`80px ${BEBAS}`), document.fonts.load(`300 40px ${MONT}`), document.fonts.load(`500 40px ${MONT}`)]).then(() => continueRender(h));
  }, []);
  return null;
};

/* ------------------------------------------------------------------ the pictures: whole, nothing cropped or darkened */
const SCENES = Object.entries(S).sort((a, b) => a[1] - b[1]);
const end = (name: string) => { const i = SCENES.findIndex(([n]) => n === name); return i + 1 < SCENES.length ? SCENES[i + 1][1] : DUR; };
const Layer: React.FC<{t: number; a: number; b: number; children: React.ReactNode}> = ({t, a, b, children}) => {
  if (t < a || t >= b + 0.25) return null;
  const o = t >= b ? 1 - io(t, b, 0.25) : 1;
  return <AbsoluteFill style={{opacity: clamp(io(t, a, 0.25)) * o, transform: `scale(${lerp(1.02, 1, io(t, a, 1.2))})`}}>{children}</AbsoluteFill>;
};
const Clip: React.FC<{src: string; a: number; from?: number}> = ({src, a, from = 0}) => (
  <Sequence from={Math.round(a * FPS)} layout="none">
    <OffthreadVideo src={staticFile(src)} muted startFrom={Math.round(from * FPS)} style={{position: 'absolute', width: 1080, height: 1920}} />
  </Sequence>
);
/** the after turntable video, in sync with the surgeon's praise */
const Turn: React.FC<{a: number}> = ({a}) => <Clip src="v_IMG_3742.mp4" a={a} from={PRAISE[0] + (a - PR_T)} />;
/** a photo with a very slow push-in; zoom centre (cx, cy) */
const Photo: React.FC<{t: number; a: number; src: string; cx?: number; cy?: number; z?: number}> = ({t, a, src, cx = 540, cy = 900, z = 0.05}) => (
  <AbsoluteFill style={{background: '#000'}}>
    <Img src={staticFile(src)} style={{position: 'absolute', width: 1080, height: 1920, transformOrigin: `${cx}px ${cy}px`, transform: `scale(${1 + z * io(t, a, 2.8)})`}} />
  </AbsoluteFill>
);
/** a collage as always: on black, ПОСЛЕ on top, ДО below, centred, on one level (tools/prep_hips_motion.py); text on the seam */
export const Collage: React.FC<{t: number; a: number; v: string; zoom?: number}> = ({t, a, v, zoom = 0}) => {
  const pa = eo(t, a, 0.6), pb = eo(t, a + 0.25, 0.6), z = 1 + zoom * io(t, a + 0.4, 2.6);
  return (
    <AbsoluteFill style={{background: '#000'}}>
      <div style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 960, overflow: 'hidden'}}>
        <Img src={staticFile(`hb_${v}_after.jpg`)} style={{position: 'absolute', width: 1080, height: 960, opacity: clamp(pa * 1.5),
          transform: `translateY(${(1 - pa) * -40}px) scale(${z})`, transformOrigin: '540px 520px'}} />
      </div>
      <div style={{position: 'absolute', left: 0, top: 960, width: 1080, height: 960, overflow: 'hidden'}}>
        <Img src={staticFile(`hb_${v}_before.jpg`)} style={{position: 'absolute', width: 1080, height: 960, opacity: clamp(pb * 1.5),
          transform: `translateY(${(1 - pb) * 40}px) scale(${z})`, transformOrigin: '540px 520px'}} />
      </div>
      <div style={{position: 'absolute', left: 0, top: 959, width: 1080, height: 2, background: 'rgba(255,255,255,0.18)'}} />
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
const Flash: React.FC<{t: number; at: number[]}> = ({t, at}) => {
  let o = 0; for (const a of at) if (t >= a && t < a + 0.14) o = Math.max(o, 0.22 * (1 - (t - a) / 0.14));
  return o > 0 ? <AbsoluteFill style={{background: WHITE, opacity: o}} /> : null;
};

/* ------------------------------------------------------------------ the zones: a soft ring draws itself, a pill names it */
const Zone: React.FC<{t: number; a: number; x: number; y: number; rx: number; ry: number; label: string; lx: number; ly: number; anchor?: 'l' | 'r'}> =
  ({t, a, x, y, rx, ry, label, lx, ly, anchor = 'l'}) => {
  const p = io(t, a, 0.8), s = spr(t, a + 0.5, 12, 0.7, 170);
  const C = Math.PI * (3 * (rx + ry) - Math.sqrt((3 * rx + ry) * (rx + 3 * ry)));
  const breathe = 1 + 0.025 * Math.sin((t - a) * 3);
  return (
    <>
      <svg style={{position: 'absolute', left: 0, top: 0}} width={1080} height={1920}>
        <ellipse cx={x} cy={y} rx={rx * breathe} ry={ry * breathe} fill="rgba(233,197,193,0.10)" stroke={PINK} strokeWidth={5} strokeDasharray={C} strokeDashoffset={C * (1 - p)}
          strokeLinecap="round" style={{filter: 'drop-shadow(0 0 10px rgba(233,197,193,0.6))'}} opacity={0.95} />
        <line x1={anchor === 'l' ? x - rx * 0.7 : x + rx * 0.7} y1={y - ry * 0.7} x2={lx} y2={ly} stroke={PINK} strokeWidth={3} opacity={clamp(s)} />
      </svg>
      <div style={{position: 'absolute', left: lx, top: ly, transform: `translate(${anchor === 'l' ? '-100%' : '0%'},-50%) scale(${lerp(0.6, 1, s)})`,
        transformOrigin: anchor === 'l' ? '100% 50%' : '0% 50%', opacity: clamp(s * 2),
        padding: '12px 28px', borderRadius: 999, background: 'rgba(0,12,40,0.72)', border: `1.5px solid ${PINK}`, fontFamily: MONT, fontWeight: 500, fontSize: 30, color: WHITE,
        whiteSpace: 'nowrap'}}>{label}</div>
    </>
  );
};

/* ------------------------------------------------------------------ the headlines: the whole phrase, word after word, never two at once */
type Pos = 'low' | 'top' | 'mid';
const Head: React.FC<{t: number; a: number; b: number; text: string; pos?: Pos; size?: number; sub?: string}> = ({t, a, b, text, pos = 'low', size = 76, sub}) => {
  if (t < a - 0.02 || t >= b) return null;
  const o = 1 - io(t, b - 0.25, 0.25), s = spr(t, a, 12, 0.8, 160);
  const box: React.CSSProperties = pos === 'low' ? {left: 90, width: 900, bottom: 1920 - 1500} : pos === 'mid' ? {left: 90, width: 900, top: 960, translate: '0 -50%'} : {left: 90, width: 900, top: 262};
  return (
    <div style={{position: 'absolute', ...box, opacity: o, transform: `scale(${lerp(0.92, 1, s)})`, transformOrigin: '50% 50%'}}>
      <div style={{position: 'absolute', left: -120, right: -120, top: -80, bottom: -80, opacity: 0.5 * eo(t, a, 0.3),
        background: 'radial-gradient(50% 50% at 50% 50%, rgba(0,12,40,0.45) 0%, rgba(0,12,40,0.2) 55%, rgba(0,12,40,0) 100%)'}} />
      <div style={{position: 'relative'}}><Words t={t} a={a} text={text} size={size} stagger={0.11} /></div>
      {sub && <div style={{position: 'relative', marginTop: 10, fontFamily: MONT, fontWeight: 300, fontSize: 32, color: WHITE, textAlign: 'center', opacity: eo(t, a + 0.6, 0.4)}}>{sub}</div>}
    </div>
  );
};
const HEADS = (t: number) => [
  <Head key={0} t={t} a={0.15} b={1.75} pos="mid" text="ВРОДЕ БЫ ТА ЖЕ *ФИГУРА…*" size={84} />,
  <Head key={1} t={t} a={1.8} b={S.bef1} pos="mid" text="А ПОСМОТРИТЕ НА *ЭТУ РАЗНИЦУ!*" size={84} />,
  <Head key={2} t={t} a={S.bef1 + 0.3} b={S.cmp1} text="ЗНАКОМО, КОГДА ВЕС ВАС УСТРАИВАЕТ, А *КОНТУР БЁДЕР* ХОЧЕТСЯ ДРУГОЙ?" size={72} />,
  <Head key={3} t={t} a={S.cmp1 + 0.4} b={S.cmp2} pos="mid" text="МЫ ПОРАБОТАЛИ С *ФОРМОЙ* БЁДЕР И ЯГОДИЦ" size={78} />,
  <Head key={4} t={t} a={S.cmp2 + 0.4} b={S.dress} pos="mid" text="ПОСМОТРИТЕ НА *БОКОВУЮ ЛИНИЮ* И ОКРУГЛОСТЬ" size={78} />,
  <Head key={5} t={t} a={S.dress + 0.2} b={S.res} pos="top" text="ПЕРВАЯ РЕАКЦИЯ *НА ПЕРЕВЯЗКЕ*" size={84} />,
  <Head key={6} t={t} a={S.res + 0.2} b={S.c1} pos="top" text="А ТЕПЕРЬ ПОСМОТРИТЕ НА РЕЗУЛЬТАТ *В ДВИЖЕНИИ*" size={78} />,
];

/* ------------------------------------------------------------------ the spoken lines: who speaks (small, pink) and the phrase, thin Montserrat */
const onCollage = (t: number) => (t >= S.c1 && t < S.r2) || (t >= S.c2 && t < S.r3) || t >= S.fin;
const Captions: React.FC<{t: number}> = ({t}) => {
  const i = LINES.findIndex((c, k) => t >= c.t - 0.05 && t < Math.min(c.e + 0.2, k + 1 < LINES.length ? LINES[k + 1].t - 0.02 : 99));
  if (i < 0) return null; const c = LINES[i];
  const p = spr(t, c.t - 0.05, 14, 0.8, 200), y = onCollage(t) ? 960 : 1420;
  const prev = i > 0 && LINES[i - 1].who === c.who && c.t - LINES[i - 1].e < 0.3;    // the same speaker goes on: no new pop
  return (
    <div style={{position: 'absolute', left: 140, width: 800, top: y, display: 'flex', flexDirection: 'column', alignItems: 'center', transform: `translateY(-50%) scale(${prev ? 1 : lerp(0.85, 1, p)})`,
      opacity: prev ? 1 : clamp(p * 2)}}>
      <div style={{fontFamily: MONT, fontWeight: 600, fontSize: 22, letterSpacing: 4, color: PINK, textTransform: 'uppercase', marginBottom: 6}}>{c.who}</div>
      <div style={{padding: '10px 28px', borderRadius: 999, background: 'rgba(0,12,40,0.45)', backdropFilter: 'blur(10px)', fontFamily: MONT, fontWeight: 400, fontSize: 38, color: WHITE,
        textAlign: 'center'}}>{c.text}</div>
    </div>
  );
};

/* ------------------------------------------------------------------ the reel */
export const Reel: React.FC = () => {
  const t = useCurrentFrame() / FPS;
  const L = (name: string, node: React.ReactNode) => <Layer key={name} t={t} a={S[name]} b={end(name)}>{node}</Layer>;
  return (
    <AbsoluteFill style={{background: NAVY}}>
      <Fonts />
      <Audio src={staticFile('audio.wav')} />

      {L('hook', <Collage t={t} a={0} v="q" zoom={0.07} />)}
      {L('bef1', <>
        <Photo t={t} a={S.bef1} src="ph_b_q.jpg" cx={400} cy={800} />
        <Zone t={t} a={S.bef1 + 0.4} x={262} y={690} rx={95} ry={150} label="зона галифе" lx={330} ly={420} anchor="r" />
        <Zone t={t} a={S.bef1 + 1.2} x={600} y={800} rx={150} ry={70} label="линия ягодиц" lx={780} ly={1010} anchor="r" />
      </>)}
      {L('bef2', <>
        <Photo t={t} a={S.bef2} src="ph_b_side.jpg" cx={660} cy={700} />
        <Zone t={t} a={S.bef2 + 0.4} x={760} y={650} rx={95} ry={160} label="линия ягодиц" lx={760} ly={330} anchor="l" />
        <Zone t={t} a={S.bef2 + 1.2} x={520} y={820} rx={130} ry={120} label="боковой контур" lx={330} ly={1060} anchor="l" />
      </>)}
      {L('cmp1', <Collage t={t} a={S.cmp1} v="back" zoom={0.04} />)}
      {L('cmp2', <Collage t={t} a={S.cmp2} v="side" zoom={0.04} />)}
      {L('dress', <Clip src="v_IMG_2668.mp4" a={S.dress} from={DRESS[0]} />)}
      {L('dress2', <Clip src="v_IMG_3733.mp4" a={S.dress2} from={0.3} />)}
      {L('res', <Turn a={S.res} />)}
      {L('c1', <Collage t={t} a={S.c1} v="back" />)}
      {L('r2', <Turn a={S.r2} />)}
      {L('c2', <Collage t={t} a={S.c2} v="q" />)}
      {L('r3', <Turn a={S.r3} />)}
      {L('fin', <Collage t={t} a={S.fin} v="side" />)}
      <Flash t={t} at={[S.bef1, S.cmp1, S.dress, S.res]} />

      {HEADS(t)}
      <Captions t={t} />
      <Img src={staticFile('logo.png')} style={{position: 'absolute', left: 390, top: 1545, width: 300, opacity: 0.92, filter: 'brightness(0) invert(1)'}} />
    </AbsoluteFill>
  );
};
