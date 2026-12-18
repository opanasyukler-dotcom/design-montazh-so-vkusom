import React, {useEffect, useState} from 'react';
import {AbsoluteFill, Audio, Img, OffthreadVideo, Sequence, continueRender, delayRender, staticFile, useCurrentFrame} from 'remotion';
import {BEBAS, DUR, EV, FPS, LINES, MONT, NAVY, NAVY2, PINK, S, SRC, WHITE, at, clamp, eo, io, lerp, spr, win} from './lib';
import {Pill, Words} from './ui';

/* Reel «Всегда было что-то важнее. Так прошло 3 года»: a breast lift without implants, the result a year on.
   Her face is blurred on the check-up video, the interview is a voice only; tattoos and voices are left as they are. */

/* ------------------------------------------------------------------ fonts */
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


/* ------------------------------------------------------------------ scenes and transitions (every cut its own) */
const ORDER = Object.entries(S).filter(([k]) => k !== 'prep_' ).sort((a, b) => a[1] - b[1]);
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

const Flash: React.FC<{t: number; at: number[]}> = ({t, at: ats}) => {
  let o = 0; for (const a of ats) if (t >= a && t < a + 0.16) o = Math.max(o, 0.35 * (1 - (t - a) / 0.16));
  return o > 0 ? <AbsoluteFill style={{background: WHITE, opacity: o}} /> : null;
};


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
          <div key={i} style={{position: 'relative', marginTop: L.dy ?? (i ? (lines[i - 1].thin ? 8 : -L.size * 0.12) : 0)}}>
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


const Tag: React.FC<{t: number; a: number; text: string; y: number}> = ({t, a, text, y}) => {
  const s = spr(t, a, 12, 0.7, 180);
  return <div style={{position: 'absolute', left: 72, top: y, padding: '6px 30px 2px', borderRadius: 40, background: PINK, fontFamily: BEBAS, fontSize: 56, lineHeight: 1.05, color: NAVY,
    opacity: clamp(s * 2), transform: `scale(${lerp(0.6, 1, s)})`, transformOrigin: '0% 50%'}}>{text}</div>;
};


/* ------------------------------------------------------------------ captions: the phrase, word by word, light Montserrat, a who-label */
const CAP_Y = 1455, LEAD = 0.22;   // a line and each word light up a touch before they are said (the eye reads ahead of the ear)
const Captions: React.FC<{t: number}> = ({t}) => {
  const i = LINES.findIndex((c, k) => t >= c.t - LEAD && t < Math.min(c.e + 0.3, k + 1 < LINES.length ? LINES[k + 1].t - LEAD : 99));
  if (i < 0) return null; const c = LINES[i];
  const p = spr(t, c.t - LEAD, 16, 0.8, 220);
  const ws = c.text.split(' '), dur = Math.max(0.3, c.e - c.t);
  let who = c.who; for (let k = i; !who && k >= 0; k--) who = LINES[k].who;
  return (
    <div style={{position: 'absolute', left: 90, width: 900, top: CAP_Y, display: 'flex', flexDirection: 'column', alignItems: 'center', transform: `translateY(-50%) scale(${lerp(0.88, 1, p)})`,
      opacity: clamp(p * 2)}}>
      {c.who !== '' && <div style={{fontFamily: MONT, fontWeight: 600, fontSize: 21, letterSpacing: 4, color: PINK, textTransform: 'uppercase', marginBottom: 6,
        textShadow: '0 2px 10px rgba(0,5,20,0.7)'}}>{who}</div>}
      <div style={{display: 'flex', flexWrap: 'wrap', justifyContent: 'center', columnGap: 11, padding: '10px 26px', borderRadius: 999, background: 'rgba(0,12,40,0.55)',
        backdropFilter: 'blur(12px)', WebkitBackdropFilter: 'blur(12px)', maxWidth: 900}}>
        {ws.map((w, j) => {
          const wt = c.w?.[j] ?? c.t + (j / ws.length) * dur, said = t >= wt - LEAD;
          return <span key={j} style={{fontFamily: MONT, fontWeight: 400, fontSize: 36, color: said ? WHITE : 'rgba(255,255,255,0.45)', display: 'inline-block',
            transform: `translateY(${said ? 0 : 4}px)`}}>{w}</span>;
        })}
      </div>
    </div>
  );
};

/* ------------------------------------------------------------------ the scenes' own graphics */
const BG: React.FC = () => <AbsoluteFill style={{background: `radial-gradient(120% 70% at 50% 38%, ${NAVY2} 0%, ${NAVY} 70%)`}} />;
/** «через 3 года»: the years count up 1 → 2 → 3, then the administrator's message drops in like a phone notification */
const Message: React.FC<{t: number}> = ({t}) => {
  const a = S.msg, y0 = at('IMG_5115', 20.74), y3 = at('IMG_5115', 21.58);
  const n = t < y0 ? 1 : t < y0 + (y3 - y0) / 2 ? 2 : 3, flip = (t - y0) % ((y3 - y0) / 2) / 0.18;
  const m = at('IMG_5115', 23.1), ms = spr(t, m, 13, 0.8, 150), lift = io(t, m - 0.1, 0.6);
  return (
    <AbsoluteFill>
      <BG />
      {/* the years */}
      <div style={{position: 'absolute', left: 0, width: 1080, top: lerp(560, 300, lift), textAlign: 'center', opacity: clamp(spr(t, a + 0.1, 12) * 2), transform: `scale(${lerp(1, 0.62, lift)})`}}>
        <div style={{fontFamily: BEBAS, fontSize: 380, lineHeight: 0.85, color: n === 3 ? PINK : WHITE, transform: `translateY(${t >= y0 && t < y3 + 0.2 ? (1 - clamp(flip)) * -40 : 0}px)`}}>{n}</div>
        <div style={{fontFamily: MONT, fontWeight: 300, fontSize: 44, letterSpacing: 8, color: WHITE}}>{n === 1 ? 'ГОД' : 'ГОДА'} СПУСТЯ</div>
      </div>
      {/* the notification */}
      {t >= m - 0.05 && <div style={{position: 'absolute', left: 90, width: 900, top: 760, transform: `translateY(${(1 - ms) * -260}px) scale(${lerp(0.9, 1, ms)})`, opacity: clamp(ms * 2),
        padding: '30px 34px', borderRadius: 44, background: 'rgba(255,255,255,0.14)', border: '1.5px solid rgba(255,255,255,0.28)', backdropFilter: 'blur(20px)',
        boxShadow: '0 30px 70px rgba(0,5,20,0.45)'}}>
        <div style={{display: 'flex', alignItems: 'center', gap: 20}}>
          <div style={{width: 72, height: 72, borderRadius: 18, background: PINK, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
            <Img src={staticFile('logo.png')} style={{width: 56, filter: 'brightness(0)', opacity: 0.8, objectFit: 'cover', height: 56, objectPosition: '0% 50%'}} /></div>
          <div style={{flex: 1}}>
            <div style={{display: 'flex', justifyContent: 'space-between', fontFamily: MONT, fontWeight: 600, fontSize: 30, color: WHITE}}>Администратор клиники
              <span style={{fontWeight: 300, fontSize: 26, opacity: 0.7}}>сейчас</span></div>
            <div style={{fontFamily: MONT, fontWeight: 300, fontSize: 30, lineHeight: 1.35, color: WHITE, marginTop: 6}}>Здравствуйте! Напоминаем вам об Анне Романовне и об операции</div>
          </div>
        </div>
      </div>}
    </AbsoluteFill>
  );
};
/** the clinic's collages as they are (ПОСЛЕ on top, ДО below); the tags sit on them */
export const Collage: React.FC<{t: number; a: number; v: string}> = ({t, a, v}) => (
  <AbsoluteFill style={{background: '#000'}}>
    <Img src={staticFile(`col_${v}.png`)} style={{position: 'absolute', width: 1080, height: 1920, opacity: clamp(eo(t, a, 0.5) * 1.5)}} />
    <Tag t={t} a={a + 0.2} text="ПОСЛЕ" y={262} />
    <Tag t={t} a={a + 0.45} text="ДО" y={1222} />
  </AbsoluteFill>
);

/* ------------------------------------------------------------------ the reel */
export const Reel: React.FC = () => {
  const t = useCurrentFrame() / FPS;
  const L = (name: string, tr: Tr, node: React.ReactNode) => <Layer key={name} t={t} a={S[name]} b={end(name)} tr={tr}>{node}</Layer>;
  const B = 1350;   // the headlines stand on this line (bottom-anchored), the caption under them
  return (
    <AbsoluteFill style={{background: NAVY}}>
      <Fonts />
      <Audio src={staticFile('audio.wav')} />

      {/* the reel opens on the operating table, then cuts to the marking on «и решила» */}
      {L('hook', 'cut', t < EV.hook_cut ? <Clip file="v9659.mp4" a={0} from={0.2} /> : <Clip file="v9642.mp4" a={EV.hook_cut} from={13.2} />)}
      {L('recog', 'zoom', <Clip file="v9641.mp4" a={S.recog} from={2.6} />)}
      {L('msg', 'card', <Message t={t} />)}
      {L('prep', 'slide', <Clip file="v5093.mp4" a={S.prep} from={4.0} />)}
      {L('med', 'up', <Sync file="v9642.mp4" a={at('IMG_9642', 0.2)} s={0.2} />)}
      {L('or', 'wipe', <Sync file="v9659.mp4" a={at('IMG_9659', 13.1)} s={13.1} />)}
      {L('year', 'iris', <Sync file="v5100.mp4" a={at('IMG_5100', 0.1)} s={0.1} />)}
      {L('ask', 'zoom', <Sync file="v5100.mp4" a={at('IMG_5100', 17.7)} s={17.7} />)}
      {L('col1', 'slide', <Collage t={t} a={S.col1} v="front" />)}
      {L('col2', 'slide', <Collage t={t} a={S.col2} v="q" />)}
      {L('col3', 'slide', <Collage t={t} a={S.col3} v="side" />)}
      {L('fin', 'iris', <Clip file="v5100.mp4" a={S.fin} from={49.5} />)}
      {L('last', 'card', <Collage t={t} a={S.last} v="front" />)}
      <Flash t={t} at={[S.recog, S.col1, S.last]} />

      {/* ---------------- the words: a different layout in every scene */}
      {/* hook: the three years, huge, and the reason under them */}
      <Stack t={t} a={0.3} b={S.recog} y={B} anchor="bottom" lines={[
        {text: '3 ГОДА ОНА ОТКЛАДЫВАЛА ОПЕРАЦИЮ.', size: 74}, {text: 'потому что всегда находилось', size: 40, thin: true, italic: true, dy: 4},
        {text: '*ЧТО-ТО ВАЖНЕЕ*', size: 124}]} />
      {/* recognising herself: the author's question, right-aligned */}
      <Stack t={t} a={S.recog + 0.35} b={S.msg} y={B} anchor="bottom" align="right" lines={[
        {text: 'ЗНАКОМО?', size: 110}, {text: 'когда на всё находится время,', size: 40, thin: true, italic: true, dy: 4},
        {text: 'А НА СЕБЯ *ВСЕГДА ПОТОМ*', size: 84}]} />
      {/* the message: under the notification */}
      <Stack t={t} a={EV.msg_head} b={S.prep + 2.2} y={B} anchor="bottom" align="center" lines={[
        {text: 'А ПОТОМ *ОДНО СООБЩЕНИЕ*', size: 84}, {text: 'напомнило ей о том,', size: 40, thin: true, italic: true, dy: 4},
        {text: 'ЧТО ОНА ТАК ДОЛГО ОТКЛАДЫВАЛА', size: 72}]} />
      {/* the surgeon on the chest: two labels pop at her words */}
      {t >= EV.pill1 && t < S.or && <Pill t={t} a={EV.pill1} text="СТРОЕНИЕ ГРУДНОЙ КЛЕТКИ" x={72} y={1190} anchor="l" size={34} op={1 - io(t, S.or - 0.25, 0.25)} />}
      {t >= EV.pill2 && t < S.or && <Pill t={t} a={EV.pill2} text="АСИММЕТРИЯ ГРУДИ" x={72} y={1290} anchor="l" light size={34} op={1 - io(t, S.or - 0.25, 0.25)} />}
      {/* no implants: big over thin over pink */}
      <Stack t={t} a={EV.or_head} b={S.year + 0.7} y={B} anchor="bottom" lines={[
        {text: 'ИМПЛАНТЫ ОНА НЕ ХОТЕЛА', size: 84}, {text: 'нужно было вернуть форму', size: 40, thin: true, italic: true, dy: 4},
        {text: '*С СОБСТВЕННЫМ ОБЪЁМОМ*', size: 92}]} />
      {/* a year on: right-aligned over the trousers */}
      <Stack t={t} a={EV.year_head} b={S.col1} y={B} anchor="bottom" align="right" lines={[
        {text: 'А ВОТ ЧТО ПОЛУЧИЛОСЬ', size: 84}, {text: 'через год', size: 44, thin: true, italic: true, dy: 4}, {text: '*БЕЗ ИМПЛАНТОВ*', size: 120}]} />
      {/* the collages: the line on the seam */}
      <Stack t={t} a={S.col1 + 0.4} b={S.fin} y={960 - 70} align="center" shade lines={[
        {text: 'ПОДТЯЖКА *БЕЗ УВЕЛИЧЕНИЯ*', size: 84}, {text: 'результат через год', size: 38, thin: true, dy: 2}]} />
      {/* the end: the question on the seam of the front collage */}
      <Stack t={t} a={S.last + 0.35} b={DUR + 1} y={960 - 105} align="center" shade lines={[
        {text: 'А ВЫ КАК ДОЛГО ОТКЛАДЫВАЕТЕ', size: 76}, {text: 'то, чего хотите', size: 36, thin: true, italic: true, dy: 4}, {text: '*ДЛЯ СЕБЯ?*', size: 96}]} />

      <Captions t={t} />
      <Img src={staticFile('logo.png')} style={{position: 'absolute', left: 390, top: 1545, width: 300, opacity: 0.92, filter: 'brightness(0) invert(1)'}} />
    </AbsoluteFill>
  );
};
