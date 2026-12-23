import React, {useEffect, useState} from 'react';
import {AbsoluteFill, Audio, Img, OffthreadVideo, Sequence, continueRender, delayRender, staticFile, useCurrentFrame} from 'remotion';
import {BEBAS, DUR, FPS, LINES, MONT, NAVY, PIECES, PINK, S, SRC, WHITE, at, clamp, eo, io, lerp, spr, win} from './lib';
import {Check, Pill, Words} from './ui';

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
/* ------------------------------------------------------------------ scenes and transitions */
const ORDER = Object.entries(S).sort((a, b) => a[1] - b[1]);
const end = (name: string) => { const i = ORDER.findIndex(([n]) => n === name); return i + 1 < ORDER.length ? ORDER[i + 1][1] : DUR; };
type Tr = 'cut' | 'zoom' | 'iris' | 'card' | 'slide' | 'wipe' | 'up' | 'fade';
const Layer: React.FC<{t: number; a: number; b: number; tr?: Tr; children: React.ReactNode}> = ({t, a, b, tr = 'cut', children}) => {
  if (t < a || t >= b + 0.5) return null;
  const d = tr === 'card' ? 0.55 : 0.42, p = io(t, a, d), q = eo(t, a, d);
  let style: React.CSSProperties = {};
  if (tr === 'fade') style = {opacity: io(t, a, 0.6)};
  if (tr === 'zoom') style = {transform: `scale(${lerp(1.35, 1, q)})`, opacity: clamp(p * 2.2)};
  if (tr === 'iris') style = {clipPath: `circle(${lerp(0, 78, p)}% at 50% 48%)`};
  if (tr === 'card') style = {transform: `scale(${lerp(0.72, 1, spr(t, a, 14, 0.8, 150))}) rotate(${lerp(-4, 0, q)}deg)`, borderRadius: lerp(60, 0, q), overflow: 'hidden', opacity: clamp(p * 3)};
  if (tr === 'slide') style = {transform: `translateX(${lerp(100, 0, q)}%)`};
  if (tr === 'up') style = {transform: `translateY(${lerp(100, 0, q)}%)`};
  if (tr === 'wipe') style = {clipPath: `polygon(0 0, ${lerp(0, 220, p)}% 0, ${lerp(-120, 100, p)}% 100%, 0 100%)`};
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
const Flash: React.FC<{t: number; at: number[]}> = ({t, at: ats}) => {
  let o = 0; for (const a of ats) if (t >= a && t < a + 0.16) o = Math.max(o, 0.35 * (1 - (t - a) / 0.16));
  return o > 0 ? <AbsoluteFill style={{background: WHITE, opacity: o}} /> : null;
};

/* ------------------------------------------------------------------ text blocks: stacked lines of mixed size and weight */
type Ln = {text: string; size: number; thin?: boolean; italic?: boolean; dy?: number; a?: number};
const Stack: React.FC<{t: number; a: number; b: number; lines: Ln[]; x?: number; y: number; w?: number; align?: 'left' | 'center' | 'right'; anchor?: 'top' | 'bottom'; shade?: boolean; plate?: boolean}> =
  ({t, a, b, lines, x = 72, y, w = 790, align = 'left', anchor = 'top', shade = true, plate = false}) => {
  if (t < a - 0.02 || t >= b) return null;
  const o = 1 - io(t, b - 0.25, 0.25);
  let k = 0;
  return (
    <div style={{position: 'absolute', left: x, width: w, ...(anchor === 'top' ? {top: y} : {bottom: 1920 - y}), opacity: o}}>
      {plate && <div style={{position: 'absolute', left: -26, right: -26, top: -18, bottom: -14, borderRadius: 26, background: 'rgba(0,12,40,0.5)', opacity: eo(t, a, 0.3)}} />}
      {shade && !plate && <div style={{position: 'absolute', left: -160, right: -160, top: -90, bottom: -90, opacity: 0.55 * eo(t, a, 0.3),
        background: 'radial-gradient(50% 50% at 50% 50%, rgba(0,12,40,0.55) 0%, rgba(0,12,40,0.25) 55%, rgba(0,12,40,0) 100%)'}} />}
      {lines.map((L, i) => {
        const la = L.a ?? a + k * 0.28; k += L.text.split(' ').length * 0.6 + 0.4;
        return (
          <div key={i} style={{position: 'relative', marginTop: L.dy ?? (i ? (lines[i - 1].thin ? 6 : -L.size * 0.12) : 0)}}>
            <Words t={t} a={la} text={L.text} size={L.size} align={align} font={L.thin ? MONT : BEBAS} weight={L.thin ? 300 : 400} italic={L.italic}
              gap={L.thin ? 0.28 : 0.22} lh={L.thin ? 1.2 : 0.95} />
          </div>
        );
      })}
    </div>
  );
};
/** a small thin note line */
const Note: React.FC<{t: number; a: number; b: number; text: string; x?: number; y: number; w?: number; size?: number; plate?: boolean; center?: boolean}> = ({t, a, b, text, x = 72, y, w = 790, size = 30, plate, center}) => {
  const o = win(t, a, b, 0.4, 0.25); if (o <= 0) return null;
  return <div style={{position: 'absolute', left: x, top: y, width: w, fontFamily: MONT, fontWeight: 400, fontSize: size, lineHeight: 1.3, color: WHITE, opacity: o, textAlign: center ? 'center' : 'left',
    transform: `translateY(${(1 - eo(t, a, 0.4)) * 16}px)`, textShadow: '0 2px 12px rgba(0,5,20,0.85), 0 0 3px rgba(0,5,20,0.6)',
    ...(plate ? {width: 'auto', maxWidth: 'none', display: 'inline-block', whiteSpace: 'nowrap', padding: '8px 16px', borderRadius: 14, background: 'rgba(0,12,40,0.8)', textShadow: 'none'} : {})}}>{text}</div>;
};

/** the stage list: a header, numbered items that appear (and tick) at given times */
type Item = {text: string; a: number; tick?: number};
const StageList: React.FC<{t: number; a: number; b: number; head: string; items: Item[]; x?: number; y: number; anchor?: 'top' | 'bottom'; size?: number; note?: string}> =
  ({t, a, b, head, items, x = 72, y, anchor = 'top', size = 60, note}) => {
  const o = win(t, a, b, 0.2, 0.3); if (o <= 0) return null;
  const hp = eo(t, a, 0.45);
  return (
    <div style={{position: 'absolute', left: x, ...(anchor === 'top' ? {top: y} : {bottom: 1920 - y}), opacity: o, width: 800}}>
      <div style={{display: 'inline-block', padding: '6px 24px 2px', borderRadius: 40, background: PINK, fontFamily: BEBAS, fontSize: size * 0.8, lineHeight: 1.05, color: NAVY,
        marginBottom: 14, opacity: clamp(hp * 2), transform: `scale(${lerp(0.7, 1, spr(t, a, 12, 0.7, 180))})`, transformOrigin: '0% 50%'}}>{head}</div>
      {items.map((it, i) => {
        const p = eo(t, it.a, 0.45); if (p <= 0) return null;
        return (
          <div key={i} style={{display: 'flex', alignItems: 'center', gap: 16, marginBottom: 10, opacity: clamp(p * 2), transform: `translateX(${(1 - p) * -60}px)`}}>
            <div style={{fontFamily: BEBAS, fontSize: size * 1.15, color: PINK, width: size * 0.7, lineHeight: 1, textShadow: '0 2px 12px rgba(0,5,20,0.7)'}}>{i + 1}</div>
            <div style={{padding: '8px 20px 3px', borderRadius: 18, background: 'rgba(0,12,40,0.76)', fontFamily: BEBAS, fontSize: size, lineHeight: 1.02, color: WHITE, whiteSpace: 'nowrap'}}>{it.text}</div>
            {it.tick !== undefined && <Check t={t} a={it.tick} s={size * 0.72} />}
          </div>
        );
      })}
      {note && <div style={{marginTop: 8, fontFamily: MONT, fontWeight: 400, fontSize: 28, lineHeight: 1.3, color: WHITE, maxWidth: 780, opacity: eo(t, a + 1.0, 0.5),
        textShadow: '0 2px 12px rgba(0,5,20,0.9), 0 0 3px rgba(0,5,20,0.7)'}}>{note}</div>}
    </div>
  );
};

/* ------------------------------------------------------------------ the captions: the phrase, word by word, light Montserrat, low, centred on the frame
   (right above the logo) */
const Captions: React.FC<{t: number; y?: (t0: number) => number}> = ({t, y = () => 1462}) => {
  const i = LINES.findIndex((c, k) => t >= c.t - 0.06 && t < Math.min(c.e + 0.3, k + 1 < LINES.length ? LINES[k + 1].t - 0.06 : 99));
  if (i < 0) return null; const c = LINES[i];
  const p = spr(t, c.t - 0.06, 14, 0.8, 200);
  const ws = c.text.split(' '), dur = Math.max(0.3, c.e - c.t);
  return (
    <div style={{position: 'absolute', left: 144, width: 792, top: y(c.t + 0.01), display: 'flex', flexDirection: 'column', alignItems: 'center', transform: `translateY(-50%) scale(${lerp(0.88, 1, p)})`,
      opacity: clamp(p * 2)}}>
      {c.who !== '' && <div style={{fontFamily: MONT, fontWeight: 600, fontSize: 20, letterSpacing: 4, color: PINK, textTransform: 'uppercase', marginBottom: 6, textShadow: '0 2px 10px rgba(0,5,20,0.7)'}}>{c.who}</div>}
      <div style={{display: 'flex', flexWrap: 'wrap', justifyContent: 'center', columnGap: 10, padding: '9px 24px', borderRadius: 999, background: 'rgba(0,12,40,0.58)',
        backdropFilter: 'blur(12px)', WebkitBackdropFilter: 'blur(12px)', maxWidth: 792}}>
        {ws.map((w, j) => {
          const wt = c.t + (j / ws.length) * dur, said = t >= wt - 0.03;
          return <span key={j} style={{fontFamily: MONT, fontWeight: 400, fontSize: 33, color: said ? WHITE : 'rgba(255,255,255,0.45)', display: 'inline-block',
            transform: `translateY(${said ? 0 : 4}px)`}}>{w}</span>;
        })}
      </div>
    </div>
  );
};

/** a ready-made collage from the client (ПОСЛЕ on top, ДО below, on black), with the tags */
export const Collage: React.FC<{t: number; a: number; v: string}> = ({t, a, v}) => {
  const pa = eo(t, a, 0.6);
  return (
    <AbsoluteFill style={{background: '#000'}}>
      <Img src={staticFile(`col_${v}.jpg`)} style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 1920, opacity: clamp(pa * 1.6), transform: `scale(${lerp(1.04, 1, pa)})`}} />
      <Tag t={t} a={a + 0.2} text="ПОСЛЕ" y={262} />
      <Tag t={t} a={a + 0.4} text="ДО" y={1222} />
    </AbsoluteFill>
  );
};
export const Tag: React.FC<{t: number; a: number; text: string; y: number; right?: number}> = ({t, a, text, y, right}) => {
  const s = spr(t, a, 12, 0.7, 180);
  return <div style={{position: 'absolute', ...(right === undefined ? {left: 72} : {right}), top: y, padding: '6px 30px 2px', borderRadius: 40, background: PINK, fontFamily: BEBAS, fontSize: 56, lineHeight: 1.05, color: NAVY,
    opacity: clamp(s * 2), transform: `scale(${lerp(0.6, 1, s)})`, transformOrigin: '0% 50%'}}>{text}</div>;
};

/** the profile, before and after, as a slider: ДО on the left of the line, ПОСЛЕ on the right; the line sweeps across and settles mid-frame */
const Slider: React.FC<{t: number; a: number; b: number}> = ({t, a, b}) => {
  const d = b - a, u = t - a;
  const x = u < 0.5 ? 1000 : u < 1.7 ? lerp(1000, 90, io(t, a + 0.5, 1.2)) : u < 2.9 ? lerp(90, 980, io(t, a + 1.7, 1.2)) : lerp(980, 540, io(t, a + 2.9, Math.max(0.4, d - 3.2)));
  return (
    <AbsoluteFill style={{background: '#000'}}>
      <Img src={staticFile('sl_after.jpg')} style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 1920}} />
      <Img src={staticFile('sl_before.jpg')} style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 1920, clipPath: `inset(0 ${1080 - x}px 0 0)`}} />
      <div style={{position: 'absolute', left: x - 2, top: 0, width: 4, height: 1920, background: WHITE, boxShadow: '0 0 14px rgba(0,0,0,0.5)'}} />
      <div style={{position: 'absolute', left: x - 34, top: 960 - 34, width: 68, height: 68, borderRadius: 34, background: PINK, display: 'flex', alignItems: 'center', justifyContent: 'center',
        boxShadow: '0 6px 20px rgba(0,0,0,0.4)'}}>
        <svg width={40} height={24} viewBox="0 0 40 24"><path d="M14 4 L6 12 L14 20 M26 4 L34 12 L26 20" fill="none" stroke={NAVY} strokeWidth={3.5} strokeLinecap="round" strokeLinejoin="round" /></svg>
      </div>
      <Tag t={t} a={a + 0.2} text="ДО" y={262} />
      <Tag t={t} a={a + 0.35} text="ПОСЛЕ" y={262} right={216} />
    </AbsoluteFill>
  );
};

/** the surgeon's mark, white: the A in a thin circle, then the name in light Montserrat */
export const Logo: React.FC = () => (
  <div style={{position: 'absolute', left: 390, top: 1545, width: 300, height: 60, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 12, opacity: 0.92}}>
    <div style={{width: 40, height: 40, borderRadius: 20, border: `2px solid ${WHITE}`, display: 'flex', alignItems: 'center', justifyContent: 'center', boxSizing: 'border-box',
      fontFamily: MONT, fontWeight: 300, fontSize: 22, color: WHITE, lineHeight: 1}}>A</div>
    <div style={{fontFamily: MONT, fontWeight: 300, fontSize: 30, letterSpacing: 0.5, color: WHITE, whiteSpace: 'nowrap', lineHeight: 1}}>ANNA TVAURI</div>
  </div>
);

/** the hook's map on her back: the waist and the flanks (where the fat is taken) and the buttocks (where it goes), a drawn arrow between */
const FatMap: React.FC<{t: number; a: number; b: number}> = ({t, a, b}) => {
  const o = win(t, a, b, 0.3, 0.3); if (o <= 0) return null;
  const p1 = io(t, a, 0.5), p2 = io(t, a + 0.5, 0.5), p3 = io(t, a + 0.9, 0.5);
  const L1 = 2 * Math.PI * 200, L2 = 2 * Math.PI * 170;
  return (
    <AbsoluteFill style={{opacity: o}}>
      <svg width={1080} height={1920} style={{position: 'absolute', left: 0, top: 0}}>
        <defs><marker id="ah" markerWidth="8" markerHeight="8" refX="4" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill={PINK} /></marker></defs>
        <ellipse cx={870} cy={720} rx={235} ry={110} fill="rgba(233,197,193,0.12)" stroke={PINK} strokeWidth={5} strokeDasharray="18 12"
          style={{strokeDashoffset: L1 * (1 - p1)}} opacity={clamp(p1 * 3)} />
        <path d="M 870 830 C 870 900, 880 960, 875 1010" fill="none" stroke={PINK} strokeWidth={7} strokeLinecap="round" markerEnd={p2 > 0.95 ? 'url(#ah)' : undefined}
          strokeDasharray={200} strokeDashoffset={200 * (1 - p2)} />
        <ellipse cx={870} cy={1110} rx={215} ry={115} fill="rgba(233,197,193,0.12)" stroke={PINK} strokeWidth={5}
          strokeDasharray={L2} strokeDashoffset={L2 * (1 - p3)} />
      </svg>
      <Pill t={t} a={a + 0.15} text="ЗАБИРАЕМ ЖИР" x={600} y={720} anchor="r" light size={30} />
      <Pill t={t} a={a + 0.95} text="ПЕРЕНОСИМ В ЯГОДИЦЫ" x={630} y={1110} anchor="r" size={30} />
    </AbsoluteFill>
  );
};

/* ------------------------------------------------------------------ the reel */
export const Reel: React.FC<{clean?: boolean}> = ({clean = false}) => {
  const t = useCurrentFrame() / FPS;
  const L = (name: string, tr: Tr, node: React.ReactNode) => <Layer key={name} t={t} a={S[name]} b={end(name)} tr={tr}>{node}</Layer>;
  const A = (s: number) => at('IMG_0612', s);
  return (
    <AbsoluteFill style={{background: NAVY}}>
      <Fonts />
      <Audio src={staticFile('audio.wav')} />

      {/* the hook: her back and buttocks, the surgeon's hands, a slow push-in; then the front at «и в область груди» */}
      {/* the operating room first: the fat taken out, in the syringes, under «мы весь забранный жир пересадим» */}
      {L('or', 'cut', <AbsoluteFill style={{transform: `scale(${lerp(1.04, 1.14, io(t, 0, S.hook))})`, transformOrigin: '50% 45%', opacity: eo(t, 0, 0.3)}}>
        <Clip file="v_or.mp4" a={0} from={0.4} /></AbsoluteFill>)}
      {L('hook', 'zoom', <AbsoluteFill style={{transform: `scale(${lerp(1.02, 1.08, io(t, S.hook, S.breastcut - S.hook))})`, transformOrigin: '80% 55%'}}>
        <Clip file="v12b.mp4" a={S.hook} from={84.2} /></AbsoluteFill>)}
      {L('breastcut', 'zoom', <AbsoluteFill style={{transform: `scale(${lerp(1.05, 1.12, io(t, S.breastcut, 1.5))})`, transformOrigin: '75% 30%'}}>
        <Sync file="v12b.mp4" src="IMG_0612" a={S.breastcut} /></AbsoluteFill>)}
      {/* the tummy before (her own video), then the before profile */}
      {L('before', 'fade', <AbsoluteFill style={{transform: `scale(${lerp(1.02, 1.1, io(t, S.before, S.prof - S.before))})`, transformOrigin: '50% 50%'}}>
        <Clip file="v11.mp4" a={S.before} from={0.3} /></AbsoluteFill>)}
      {L('prof', 'wipe', <AbsoluteFill style={{background: '#000', transform: `scale(${lerp(1.0, 1.07, io(t, S.prof, S.plan1 - S.prof))})`, transformOrigin: '60% 55%'}}>
        <Img src={staticFile('ph_prof.jpg')} style={{width: 1080, height: 1920}} /></AbsoluteFill>)}
      {/* the plan: in sync with the surgeon */}
      {L('plan1', 'card', <Sync file="v12b.mp4" src="IMG_0612" a={S.plan1} />)}
      {L('plan2', 'slide', <Sync file="v12b.mp4" src="IMG_0612" a={S.plan2} />)}
      {L('hips', 'cut', <AbsoluteFill style={{transform: `scale(${lerp(1.0, 1.1, io(t, S.hips, 1.6))})`, transformOrigin: '80% 60%'}}><Sync file="v12b.mp4" src="IMG_0612" a={S.hips} /></AbsoluteFill>)}
      {L('breast', 'fade', <Sync file="v12b.mp4" src="IMG_0612" a={S.breast} />)}
      {/* the result: the turntable, then the collages one by one: the tummy, the breasts, the buttocks, the silhouette */}
      {L('res', 'iris', <Clip file="v93.mp4" a={S.res} from={15.5} />)}
      {L('col1', 'fade', <Collage t={t} a={S.col1} v="front" />)}
      {L('col2', 'slide', <Collage t={t} a={S.col2} v="q" />)}
      {L('col3', 'slide', <Slider t={t} a={S.col3} b={S.col4} />)}
      {L('col4', 'slide', <Collage t={t} a={S.col4} v="back" />)}
      {L('fin', 'fade', <AbsoluteFill style={{transform: `scale(${lerp(1.0, 1.06, io(t, S.fin, S.split - S.fin))})`}}><Clip file="v93.mp4" a={S.fin} from={3.0} /></AbsoluteFill>)}
      {L('split', 'up', <Collage t={t} a={S.split} v="back" />)}
      <Flash t={t} at={[S.res]} />

      {/* ---------------- the words */}
      {!clean && <>
        <Stack t={t} a={0.5} b={S.before} y={250} w={540} plate lines={[
          {text: 'А ЧТО, ЕСЛИ ЖИР', size: 84}, {text: '*С ЖИВОТА И СПИНЫ*', size: 84}, {text: 'ПЕРЕНЕСТИ', size: 84}, {text: '*В ГРУДЬ И ЯГОДИЦЫ?*', size: 84}]} />
        <FatMap t={t} a={S.hook + 0.15} b={S.breastcut} />
        <Stack t={t} a={S.before + 0.4} b={S.plan1} y={1380} w={800} plate anchor="bottom" lines={[
          {text: 'ЖИВОТ, КОТОРЫЙ', size: 96}, {text: '*НЕ ИСПРАВИТЬ*', size: 112}, {text: 'одними тренировками', size: 46, thin: true, italic: true, dy: 6}]} />
        <Stack t={t} a={S.plan1 + 0.4} b={S.plan2} y={1380} w={540} plate anchor="bottom" lines={[
          {text: 'УБИРАЕМ ОБЪЁМ', size: 88}, {text: '*В ОБЛАСТИ ТАЛИИ*', size: 88}, {text: 'липосакция 360', size: 40, thin: true, italic: true, dy: 6}]} />
        <Stack t={t} a={S.plan2 + 0.4} b={S.breast} y={1380} w={540} plate anchor="bottom" lines={[
          {text: 'ДОБАВЛЯЕМ', size: 92}, {text: '*ОБЪЁМ ЯГОДИЦАМ*', size: 92}, {text: 'шире бёдра, больше проекции', size: 36, thin: true, italic: true, dy: 6}]} />
        <Stack t={t} a={S.breast + 0.4} b={S.res} y={1380} w={560} plate anchor="bottom" lines={[
          {text: 'ГРУДЬ УВЕЛИЧИВАЕМ', size: 84}, {text: '*БЕЗ ИМПЛАНТОВ*', size: 96}, {text: 'липофилинг собственной жировой тканью', size: 32, thin: true, italic: true, dy: 6}]} />
        <Stack t={t} a={S.res + 0.4} b={S.col1} y={250} x={72} w={936} align="center" plate lines={[
          {text: 'А ВОТ', size: 80}, {text: '*НАШ РЕЗУЛЬТАТ*', size: 120}]} />
        {/* the procedures, on the first collage's seam */}
        <Note t={t} a={S.col1 + 0.6} b={S.col3} y={942} x={40} w={1000} size={25} center text="Абдоминопластика + липосакция 360 + липофилинг груди и ягодиц" />
        {/* the end: the closing line on the back collage's seam */}
        {t >= S.split && <div style={{position: 'absolute', left: -100, width: 1280, top: 960, height: 460, translate: '0 -50%', opacity: eo(t, S.split + 0.2, 0.6),
          background: 'radial-gradient(50% 50% at 50% 50%, rgba(0,0,0,0.78) 0%, rgba(0,0,0,0.4) 55%, rgba(0,0,0,0) 100%)'}} />}
        <Stack t={t} a={S.split + 0.3} b={DUR + 1} y={960} x={72} w={936} align="center" shade={false} anchor="bottom" lines={[
          {text: 'ИНОГДА ДЕЛО НЕ В ЦИФРЕ НА ВЕСАХ.', size: 70}, {text: '*А В ТОМ, КАК РАСПРЕДЕЛЁН ОБЪЁМ*', size: 76}]} />
        <Note t={t} a={S.split + 1.6} b={DUR + 1} y={975} x={120} w={840} size={25} center text="Объём липофилинга и возможность сочетания операций определяются индивидуально." />
      </>}

      <Captions t={t} />
      <Logo />
    </AbsoluteFill>
  );
};
