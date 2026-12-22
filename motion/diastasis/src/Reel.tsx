import React, {useEffect, useState} from 'react';
import {AbsoluteFill, Audio, Img, OffthreadVideo, Sequence, continueRender, delayRender, staticFile, useCurrentFrame} from 'remotion';
import {BEBAS, DUR, FPS, LINES, MONT, NAVY, PIECES, PINK, S, SRC, WHITE, at, clamp, eo, io, lerp, spr, win} from './lib';
import {Check, Words} from './ui';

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
const Note: React.FC<{t: number; a: number; b: number; text: string; x?: number; y: number; w?: number; size?: number; plate?: boolean}> = ({t, a, b, text, x = 72, y, w = 790, size = 30, plate}) => {
  const o = win(t, a, b, 0.4, 0.25); if (o <= 0) return null;
  return <div style={{position: 'absolute', left: x, top: y, width: w, fontFamily: MONT, fontWeight: 400, fontSize: size, lineHeight: 1.3, color: WHITE, opacity: o,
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

/* ------------------------------------------------------------------ the captions: the phrase, word by word, light Montserrat, low (above the logo),
   left of the zone Instagram keeps for its buttons */
const Captions: React.FC<{t: number; y?: (t0: number) => number}> = ({t, y = () => 1462}) => {
  const i = LINES.findIndex((c, k) => t >= c.t - 0.06 && t < Math.min(c.e + 0.3, k + 1 < LINES.length ? LINES[k + 1].t - 0.06 : 99));
  if (i < 0) return null; const c = LINES[i];
  const p = spr(t, c.t - 0.06, 14, 0.8, 200);
  const ws = c.text.split(' '), dur = Math.max(0.3, c.e - c.t);
  return (
    <div style={{position: 'absolute', left: 72, width: 792, top: y(c.t + 0.01), display: 'flex', flexDirection: 'column', alignItems: 'center', transform: `translateY(-50%) scale(${lerp(0.88, 1, p)})`,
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

/** a collage as always: on black, ПОСЛЕ on top, ДО below, centred, by the shoulders, neck to knees (tools/collage_halves.py) */
const Collage: React.FC<{t: number; a: number; v: string}> = ({t, a, v}) => {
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

/** the three procedures, one under another, each with a tick (the operating-room interlude, no voice) */
const Procedures: React.FC<{t: number; a: number; b: number}> = ({t, a, b}) => {
  const o = win(t, a, b, 0.2, 0.3); if (o <= 0) return null;
  const items = ['АБДОМИНОПЛАСТИКА', 'УШИВАНИЕ ДИАСТАЗА И ПУПОЧНОЙ ГРЫЖИ', 'ЛИПОСАКЦИЯ'];
  return (
    <div style={{position: 'absolute', left: 72, bottom: 1920 - 1390, opacity: o}}>
      {items.map((it, i) => {
        const ia = a + 0.35 + i * 1.0, p = eo(t, ia, 0.45); if (p <= 0) return null;
        return (
          <div key={i} style={{display: 'flex', alignItems: 'center', gap: 14, marginBottom: 12, opacity: clamp(p * 2), transform: `translateX(${(1 - p) * -60}px)`}}>
            <div style={{padding: '8px 20px 3px', borderRadius: 18, background: 'rgba(0,12,40,0.78)', fontFamily: BEBAS, fontSize: i === 1 ? 50 : 64, lineHeight: 1.02, color: i === 1 ? PINK : WHITE,
              whiteSpace: 'nowrap'}}>{it}</div>
            <Check t={t} a={ia + 0.3} s={44} />
          </div>
        );
      })}
    </div>
  );
};

/* ------------------------------------------------------------------ the reel */
export const Reel: React.FC = () => {
  const t = useCurrentFrame() / FPS;
  const L = (name: string, tr: Tr, node: React.ReactNode) => <Layer key={name} t={t} a={S[name]} b={end(name)} tr={tr}>{node}</Layer>;
  const A91 = (s: number) => at('IMG_0191', s), A83 = (s: number) => at('IMG_4383', s);
  const prof = A91(7.3);                                   // «…и это не жир…»: the before profile
  const capY = (t0: number) => (t0 >= S.col1 - 0.05 && t0 < S.fin ? 790 : 1462);
  return (
    <AbsoluteFill style={{background: NAVY}}>
      <Fonts />
      <Audio src={staticFile('audio.wav')} />

      {/* the exam: the surgeon's hands on the tummy, a slow push-in */}
      {L('hook', 'cut', <AbsoluteFill style={{transform: `scale(${lerp(1.03, 1.14, io(t, 0, S.notfat))})`, transformOrigin: '45% 50%', opacity: eo(t, 0, 0.5)}}>
        <Sync file="v0191b.mp4" src="IMG_0191" a={0} /></AbsoluteFill>)}
      {L('notfat', 'cut', <>
        <Sync file="v0191b.mp4" src="IMG_0191" a={S.notfat} />
        {/* the before profile dissolves in: there is almost no fat, the tummy sticks out */}
        {t >= prof && <AbsoluteFill style={{opacity: io(t, prof, 0.5), transform: `scale(${lerp(1.0, 1.06, io(t, prof, S.plan - prof))})`}}><Clip file="v_before.mp4" a={prof} from={4.6} /></AbsoluteFill>}
      </>)}
      {L('plan', 'fade', <AbsoluteFill style={{transform: `scale(${lerp(1.02, 1.12, io(t, S.plan, S.or - S.plan))})`, transformOrigin: '40% 55%'}}>
        <Sync file="v0191b.mp4" src="IMG_0191" a={S.plan} /></AbsoluteFill>)}
      {L('or', 'fade', <AbsoluteFill style={{transform: `scale(${lerp(1.0, 1.08, io(t, S.or, S.after - S.or))})`}}><Clip file="v_or.mp4" a={S.or} from={0.5} /></AbsoluteFill>)}
      {L('after', 'iris', <Clip file="v_after.mp4" a={S.after} from={12.3} />)}
      {L('col1', 'fade', <Collage t={t} a={S.col1} v="front" />)}
      {L('col2', 'slide', <Collage t={t} a={S.col2} v="q" />)}
      {L('col3', 'slide', <Collage t={t} a={S.col3} v="side" />)}
      {L('fin', 'fade', <AbsoluteFill style={{transform: `scale(${lerp(1.0, 1.06, io(t, S.fin, DUR - S.fin))})`}}><Img src={staticFile('ph_surgeon.jpg')} style={{width: 1080, height: 1920}} /></AbsoluteFill>)}
      <Flash t={t} at={[S.after]} />

      {/* ---------------- the words */}
      <Stack t={t} a={0.6} b={S.notfat + 0.2} y={1380} w={800} plate anchor="bottom" lines={[
        {text: 'ЖИВОТ ВЫПИРАЕТ,', size: 108}, {text: 'хотя лишнего жира', size: 46, thin: true, italic: true, dy: 8}, {text: '*ПОЧТИ НЕТ?*', size: 120}]} />
      <Stack t={t} a={S.notfat + 0.3} b={S.plan} y={1380} w={800} plate anchor="bottom" lines={[
        {text: 'и дело здесь', size: 46, thin: true, italic: true}, {text: 'СОВСЕМ НЕ', size: 112}, {text: '*В ЛИШНЕМ ВЕСЕ*', size: 112}]} />
      <Stack t={t} a={S.plan + 0.3} b={S.or} y={1380} w={800} plate anchor="bottom" lines={[
        {text: 'у пациентки были', size: 46, thin: true, italic: true}, {text: '*ДИАСТАЗ*', size: 124}, {text: 'И ПУПОЧНАЯ ГРЫЖА', size: 100}]} />
      <Procedures t={t} a={S.or} b={S.after} />
      <Stack t={t} a={S.after + 0.4} b={S.col1} y={1380} w={800} plate anchor="bottom" lines={[
        {text: 'больше года', size: 46, thin: true, italic: true}, {text: '*ПОСЛЕ ОПЕРАЦИИ*', size: 112}]} />
      {/* her answer, on the collages' seam */}
      {t >= S.col1 && t < S.fin && <div style={{position: 'absolute', left: 0, top: 860, width: 1080, height: 230, opacity: 0.8 * eo(t, A83(97.9), 0.4),
        background: 'radial-gradient(50% 50% at 50% 50%, rgba(0,0,0,0.65) 0%, rgba(0,0,0,0.3) 60%, rgba(0,0,0,0) 100%)'}} />}
      <Stack t={t} a={A83(97.9)} b={S.fin} y={880} align="center" x={72} w={936} shade={false} lines={[
        {text: 'ХОРОШО, ЧТО ТА ВЕРСИЯ МЕНЯ', size: 84}, {text: '*ОСТАЛАСЬ В ПРОШЛОМ*', size: 100}]} />
      {/* the end: the question, low over the surgeon's gown */}
      {t >= S.fin && <div style={{position: 'absolute', left: 0, top: 900, width: 1080, height: 1020, opacity: eo(t, S.fin, 0.6),
        background: 'linear-gradient(180deg, rgba(0,12,40,0) 0%, rgba(0,12,40,0.55) 40%, rgba(0,12,40,0.75) 100%)'}} />}
      <Stack t={t} a={S.fin + 0.25} b={DUR + 1} y={1360} anchor="bottom" shade={false} lines={[
        {text: 'а вы тоже думаете, что', size: 44, thin: true, italic: true}, {text: '*ВЫПИРАЮЩИЙ ЖИВОТ*', size: 104}, {text: 'МОЖНО УБРАТЬ', size: 96}, {text: 'ТОЛЬКО СПОРТОМ?', size: 96}]} />
      <Note t={t} a={S.fin + 1.6} b={DUR + 1} y={1380} w={780} size={25} text="Причины изменения формы живота бывают разными. Разобраться в них можно на консультации." />

      <Captions t={t} y={capY} />
      <Img src={staticFile('logo.png')} style={{position: 'absolute', left: 390, top: 1545, width: 300, opacity: 0.92, filter: 'brightness(0) invert(1)'}} />
    </AbsoluteFill>
  );
};
