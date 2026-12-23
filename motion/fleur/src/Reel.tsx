import React, {createContext, useContext, useEffect, useState} from 'react';
import {AbsoluteFill, Audio, Img, OffthreadVideo, Sequence, continueRender, delayRender, staticFile, useCurrentFrame} from 'remotion';
import {BEBAS, DUR, FPS, LINES, MONT, NAVY, PIECES, PINK, S, SRC, WHITE, at, clamp, eo, io, lerp, spr, win} from './lib';
import {Check, Words} from './ui';
import {BodyData, FleurDeLis3D, buildBody} from './scenes3d';

/* ------------------------------------------------------------------ fonts, the 3D body */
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
/** the mirrored version flips the footage only (the words and the 3D scheme stay as they are) */
const Mirror = createContext(false);
const Clip: React.FC<{file: string; a: number; from: number; style?: React.CSSProperties}> = ({file, a, from, style}) => {
  const m = useContext(Mirror);
  return (
    <Sequence from={Math.round(a * FPS)} layout="none">
      <OffthreadVideo src={staticFile(file)} muted startFrom={Math.max(0, Math.round(from * FPS))} style={{position: 'absolute', width: 1080, height: 1920, ...(m ? {transform: 'scaleX(-1)'} : {}), ...style}} />
    </Sequence>
  );
};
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
const Stack: React.FC<{t: number; a: number; b: number; lines: Ln[]; x?: number; y: number; w?: number; align?: 'left' | 'center' | 'right'; anchor?: 'top' | 'bottom'; shade?: boolean}> =
  ({t, a, b, lines, x = 72, y, w = 790, align = 'left', anchor = 'top', shade = true}) => {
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
const Captions: React.FC<{t: number}> = ({t}) => {
  const i = LINES.findIndex((c, k) => t >= c.t - 0.06 && t < Math.min(c.e + 0.3, k + 1 < LINES.length ? LINES[k + 1].t - 0.06 : 99));
  if (i < 0) return null; const c = LINES[i];
  const p = spr(t, c.t - 0.06, 14, 0.8, 200);
  const ws = c.text.split(' '), dur = Math.max(0.3, c.e - c.t);
  return (
    <div style={{position: 'absolute', left: 144, width: 792, top: 1462, display: 'flex', flexDirection: 'column', alignItems: 'center', transform: `translateY(-50%) scale(${lerp(0.88, 1, p)})`,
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

/** the weight, counted up on the hook */
const Kg: React.FC<{t: number; a: number; b: number}> = ({t, a, b}) => {
  const o = win(t, a, b, 0.15, 0.3); if (o <= 0) return null;
  const n = Math.round(48 * io(t, a, 0.9)), s = spr(t, a, 11, 0.8, 150);
  return (
    <div style={{position: 'absolute', right: 1080 - 1008, top: 300, textAlign: 'right', opacity: o, transform: `scale(${lerp(0.7, 1, s)})`, transformOrigin: '100% 0%'}}>
      <div style={{fontFamily: BEBAS, fontSize: 230, lineHeight: 0.82, color: PINK, whiteSpace: 'nowrap', textShadow: '0 10px 40px rgba(0,5,20,0.55)'}}>−{n}</div>
      <div style={{fontFamily: MONT, fontWeight: 600, fontSize: 34, letterSpacing: 6, color: WHITE, marginTop: 6, textShadow: '0 4px 16px rgba(0,5,20,0.7)'}}>КГ</div>
    </div>
  );
};

/** the exam clip in a small card beside the scheme: the surgeon's hands show the same directions */
const Pip: React.FC<{t: number; a: number; b: number}> = ({t, a, b}) => {
  const s = spr(t, a, 13, 0.8, 150), o = 1 - io(t, b - 0.3, 0.3); if (t < a || t >= b) return null;
  return (
    <div style={{position: 'absolute', left: 768, top: 262, width: 250, height: 444, borderRadius: 26, overflow: 'hidden', border: `3px solid ${PINK}`, boxShadow: '0 30px 60px rgba(0,5,20,0.5)',
      transform: `scale(${lerp(0.5, 1, s)}) rotate(${lerp(6, 2, s)}deg)`, transformOrigin: '100% 0%', opacity: clamp(s * 2) * o}}>
      <Sync file="v4498.mp4" src="IMG_4498" a={a} style={{width: 250, height: 444}} />
      <div style={{position: 'absolute', left: 12, top: 12, padding: '4px 14px 0', borderRadius: 18, background: PINK, fontFamily: BEBAS, fontSize: 28, color: NAVY}}>НА ОСМОТРЕ</div>
    </div>
  );
};

/** a small scene label, pink, top left */
const Pill: React.FC<{t: number; a: number; b: number; text: string; y: number}> = ({t, a, b, text, y}) => {
  const o = win(t, a, b, 0.25, 0.25); if (o <= 0) return null; const s = spr(t, a, 12, 0.7, 180);
  return <div style={{position: 'absolute', left: 72, top: y, padding: '6px 26px 2px', borderRadius: 40, background: PINK, fontFamily: BEBAS, fontSize: 46, lineHeight: 1.05, color: NAVY,
    opacity: o * clamp(s * 2), transform: `scale(${lerp(0.6, 1, s)})`, transformOrigin: '0% 50%'}}>{text}</div>;
};

/* ------------------------------------------------------------------ the reel */
export const Reel: React.FC<{clean?: boolean; mirror?: boolean; noOr?: boolean}> = ({clean = false, mirror = false, noOr = false}) => {
  const t = useCurrentFrame() / FPS;
  const body = useBody();
  const L = (name: string, tr: Tr, node: React.ReactNode) => <Layer key={name} t={t} a={S[name]} b={end(name)} tr={tr}>{node}</Layer>;
  const vis = (name: string) => t >= S[name] - 0.05 && t < end(name) + 0.55;
  const A98 = (s: number) => at('IMG_4498', s), A31 = (s: number) => at('IMG_4531', s);
  const kb = S.kg + 1.4, kb2 = S.kg + 2.7;                // the before clip: two soft angle changes
  const keys = {a: S.d3, draw: S.d3 + 0.3, hor: S.d3 + 1.6, ver: S.d3 + 2.6, res: S.d3 + 3.8, b: S.or};
  const fin2 = S.fin + 1.7;                                  // the final shot: the surgeon beside her
  const promise = S.fin + 2.5;
  return (
    <Mirror.Provider value={mirror}>
    <AbsoluteFill style={{background: NAVY}}>
      <Fonts />
      <Audio src={staticFile('audio.wav')} />

      {/* the hook: her first look in the mirror after the operation, the surgeon beside her */}
      {L('hook', 'cut', <AbsoluteFill style={{opacity: eo(t, 0, 0.35)}}><Sync file="v4558.mp4" src="IMG_4558" a={0} /></AbsoluteFill>)}
      {L('hook2', 'fade', <Sync file="v4558.mp4" src="IMG_4558" a={S.hook2} />)}
      {/* the first 3 s seen on the operating table (the fleur-de-lis marking), her «Ой, мама, это я?!» heard over it; then the mirror */}
      {!noOr && t < 3.3 && <AbsoluteFill style={{opacity: 1 - io(t, 2.8, 0.5), transform: `scale(${lerp(1.04, 1.12, io(t, 0, 3.3))})`, transformOrigin: '45% 60%'}}>
        <Clip file="v4531.mp4" a={0} from={8.0} /></AbsoluteFill>}
      {/* back to before: the skin on the exam, then the before clip */}
      {L('kg', 'wipe', <>
        <Clip file="v4498.mp4" a={S.kg} from={0.9} />
        {t >= kb && t < kb2 + 0.5 && <AbsoluteFill style={{opacity: io(t, kb, 0.45)}}><Clip file="v_before.mp4" a={kb} from={0.2} /></AbsoluteFill>}
        {t >= kb2 && <AbsoluteFill style={{opacity: io(t, kb2, 0.45)}}><Clip file="v_before.mp4" a={kb2} from={20.2} /></AbsoluteFill>}
      </>)}
      {L('fdl', 'fade', <Sync file="v4498.mp4" src="IMG_4498" a={S.fdl} />)}
      {vis('d3') && L('d3', 'iris', <FleurDeLis3D t={t} k={keys} d={body} clean={clean} />)}
      {L('or', 'zoom', <Sync file="v4531.mp4" src="IMG_4531" a={S.or} />)}
      {L('why', 'cut', <Sync file="v4531.mp4" src="IMG_4531" a={S.why} />)}
      {L('dress', 'slide', <Sync file="v4559.mp4" src="IMG_4559" a={S.dress} />)}
      {L('mir', 'fade', <Sync file="v4558.mp4" src="IMG_4558" a={S.mir} />)}
      {L('back', 'cut', <Sync file="v4558.mp4" src="IMG_4558" a={S.back} />)}
      {L('fin', 'fade', <>
        <AbsoluteFill style={{transform: `scale(${lerp(1.08, 1.16, io(t, S.fin, 2))})`}}><Clip file="v4559.mp4" a={S.fin} from={13.0} /></AbsoluteFill>
        {t >= fin2 && <AbsoluteFill style={{opacity: io(t, fin2, 0.5)}}><Clip file="v4558.mp4" a={fin2} from={47.6} /></AbsoluteFill>}
      </>)}

      {/* ---------------- the words (left out of the clean archive version) */}
      {!clean && <>
      <Stack t={t} a={0.5} b={S.hook2 + 0.2} y={1390} anchor="bottom" lines={[
        {text: 'ОЙ, МАМА,', size: 128}, {text: '*ЭТО Я?!*', size: 150}]} />
      <Pill t={t} a={S.hook2 + 0.3} b={S.kg} text="ПЕРВЫЙ ВЗГЛЯД В ЗЕРКАЛО" y={262} />
      <Kg t={t} a={S.kg + 0.3} b={S.fdl + 0.2} />
      <Stack t={t} a={S.kg + 0.5} b={S.fdl} y={1390} anchor="bottom" lines={[
        {text: 'МИНУС 48 КГ.', size: 110}, {text: '*А КОЖА ОСТАЛАСЬ.*', size: 104}]} />
      <Stack t={t} a={S.fdl + 0.3} b={S.d3} y={1390} anchor="bottom" lines={[
        {text: 'абдоминопластика', size: 46, thin: true, italic: true, a: A98(5.9)}, {text: '*FLEUR-DE-LIS*', size: 132, a: A98(7.2), dy: 0},
        {text: '«флёр-де-лис» — как цветок лилии', size: 30, thin: true, a: A98(7.6), dy: 6}]} />
      <Stack t={t} a={S.d3 + 0.4} b={S.or} y={262} w={520} shade={false} lines={[
        {text: 'одного горизонтального', size: 36, thin: true, italic: true}, {text: '*НЕ ХВАТИТ*', size: 84}, {text: 'НУЖНО ДВА НАПРАВЛЕНИЯ', size: 56}]} />
      <Note t={t} a={keys.res} b={S.or} text="Горизонтальный и вертикальный рубцы" y={480} w={460} size={26} plate />
      <Pip t={t} a={S.d3 + 0.6} b={S.or} />
      <StageList t={t} a={S.or + 0.1} b={S.dress} y={560} head="ПЕРВЫЙ ЭТАП" size={54}
        items={[{text: 'АБДОМИНОПЛАСТИКА FLEUR-DE-LIS', a: S.or + 0.3, tick: S.or + 0.6}, {text: 'НИЖНИЙ БОДИЛИФТ', a: S.or + 1.0, tick: S.or + 1.3},
          {text: 'Т-ПОДТЯЖКА ГРУДИ', a: S.or + 1.7, tick: A31(37.6)}]} />
      <Note t={t} a={S.why + 0.3} b={S.dress} text="Импланты — следующим этапом" y={900} w={560} size={30} plate />
      <Pill t={t} a={S.dress + 0.3} b={S.mir} text="ПЕРВАЯ ПЕРЕВЯЗКА" y={262} />
      {/* the end: the first days; then the promise */}
      {t >= S.fin && <div style={{position: 'absolute', left: 0, top: 0, width: W_, height: 1920, opacity: 0.6 * eo(t, S.fin + 0.2, 0.6),
        background: 'linear-gradient(180deg, rgba(0,12,40,0) 10%, rgba(0,12,40,0.7) 26%, rgba(0,12,40,0.7) 58%, rgba(0,12,40,0) 76%)'}} />}
      <Stack t={t} a={S.fin + 0.2} b={promise} y={560} align="center" x={72} w={936} shade={false} lines={[
        {text: 'ЭТО ТОЛЬКО *ПЕРВЫЕ ДНИ*', size: 96}, {text: 'ПОСЛЕ ОПЕРАЦИИ', size: 96}, {text: 'впереди восстановление', size: 44, thin: true, italic: true, dy: 10}]} />
      <Stack t={t} a={promise} b={DUR + 1} y={520} align="center" x={72} w={936} shade={false} lines={[
        {text: 'совсем скоро покажем, как будет меняться', size: 40, thin: true, italic: true}, {text: '*РЕЗУЛЬТАТ*', size: 150},
        {text: 'В ПРОЦЕССЕ ВОССТАНОВЛЕНИЯ', size: 78}]} />
      {t >= promise + 0.8 && <div style={{position: 'absolute', left: 540, top: 1000, transform: `translate(-50%, -50%) scale(${lerp(0.6, 1, spr(t, promise + 0.8, 12))})`,
        opacity: clamp(spr(t, promise + 0.8, 12) * 2), padding: '16px 34px', borderRadius: 999, background: PINK, fontFamily: MONT, fontWeight: 600, fontSize: 32, color: NAVY,
        whiteSpace: 'nowrap', boxShadow: '0 12px 30px rgba(0,5,20,0.35)'}}>Подписывайтесь, чтобы не пропустить!</div>}

      </>}

      <Captions t={t} />
      <Logo />
    </AbsoluteFill>
    </Mirror.Provider>
  );
};
const W_ = 1080;
