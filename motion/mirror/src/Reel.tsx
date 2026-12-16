import React, {useEffect, useState} from 'react';
import {AbsoluteFill, Audio, Img, OffthreadVideo, Sequence, continueRender, delayRender, staticFile, useCurrentFrame} from 'remotion';
import {BEBAS, CHUNKS, DUR, FPS, INT0, K, MONT, NAVY, NAVY2, PARTS, PINK, S, STRONG, WHITE, bare, clamp, eo, io, lerp, spr} from './lib';
import {Check, Glass} from './ui';
import {BodyData, Deflate3D, Dips3D, Implant3D, buildBody} from './scenes3d';

/* ------------------------------------------------------------------ fonts, the body */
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
export const useBody = () => {
  const [d, set] = useState<BodyData | null>(null);
  const [h] = useState(() => delayRender('body'));
  useEffect(() => { fetch(staticFile('body.json')).then((r) => r.json()).then((j) => { set(buildBody(j)); continueRender(h); }); }, []);
  return d;
};

/* ------------------------------------------------------------------ the pictures: whole bodies, nothing cropped or darkened */
const SCENES = Object.entries(S).sort((a, b) => a[1] - b[1]);
const end = (name: string) => { const i = SCENES.findIndex(([n]) => n === name); return i + 1 < SCENES.length ? SCENES[i + 1][1] : DUR; };
/** a cut: the new picture settles in from a hair larger (1.035 → 1) over a very short fade */
const Layer: React.FC<{t: number; a: number; b: number; children: React.ReactNode}> = ({t, a, b, children}) => {
  if (t < a || t >= b + 0.12) return null;
  const s = spr(t, a, 16, 0.8, 170), o = t >= b ? 1 - io(t, b, 0.12) : 1;
  return <AbsoluteFill style={{opacity: clamp(io(t, a, 0.1)) * o, transform: `scale(${lerp(1.035, 1, s)})`}}>{children}</AbsoluteFill>;
};
const Clip: React.FC<{src: string; a: number; from?: number}> = ({src, a, from = 0}) => (
  <Sequence from={Math.round(a * FPS)} layout="none">
    <OffthreadVideo src={staticFile(src)} muted startFrom={Math.round(from * FPS)} style={{position: 'absolute', width: 1080, height: 1920}} />
  </Sequence>
);
/** the interview (her whole head blurred), in sync with her voice: one sequence per voice piece */
const Interview: React.FC<{t: number; a: number; b: number}> = ({t, a, b}) => {
  const ps = PARTS.filter((p) => p.t + (p.b - p.a) > a && p.t < b);
  return (
    <AbsoluteFill>
      {ps.map((p, i) => {
        const s0 = Math.max(a, p.t), s1 = i + 1 < ps.length ? Math.max(s0 + 0.04, ps[i + 1].t) : b + 0.3;
        if (t < s0 || t >= s1) return null;
        return (
          <Sequence key={i} from={Math.round(s0 * FPS)} layout="none">
            <OffthreadVideo src={staticFile('int.mp4')} muted startFrom={Math.max(0, Math.round((p.a + (s0 - p.t) - INT0) * FPS))} style={{position: 'absolute', width: 1080, height: 1920}} />
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};
const Photo: React.FC<{src: string}> = ({src}) => (
  <AbsoluteFill style={{background: '#000'}}><Img src={staticFile(src)} style={{position: 'absolute', width: 1080, height: 1920}} /></AbsoluteFill>
);
/** a collage: before on the left, after on the right, each body whole */
export const Collage: React.FC<{t: number; a: number; v: string}> = ({t, a, v}) => {
  const half = (k: 'before' | 'after', x: number, at: number) => {
    const p = eo(t, at, 0.45);
    return (
      <div style={{position: 'absolute', left: x, top: 0, width: 540, height: 1920, overflow: 'hidden', opacity: clamp(p * 2), transform: `translateY(${(1 - p) * 40}px)`}}>
        <Img src={staticFile(`ph_${v}_${k}.jpg`)} style={{position: 'absolute', left: -270 + 540 * 0.04, top: 1920 * 0.04, width: 1080 * 0.92, height: 1920 * 0.92}} />
      </div>
    );
  };
  return (
    <AbsoluteFill style={{background: '#000'}}>
      {half('before', 0, a)}
      {half('after', 540, a + 0.25)}
      <div style={{position: 'absolute', left: 539, top: 300, width: 2, height: 1250, background: 'rgba(255,255,255,0.35)'}} />
      <Tag t={t} a={a + 0.1} text="ДО" x={270} />
      <Tag t={t} a={a + 0.35} text="ПОСЛЕ" x={810} pink />
    </AbsoluteFill>
  );
};
const Tag: React.FC<{t: number; a: number; text: string; x: number; pink?: boolean}> = ({t, a, text, x, pink}) => {
  const s = spr(t, a, 12, 0.7, 180);
  return <div style={{position: 'absolute', left: x - 200, width: 400, top: 250, textAlign: 'center', fontFamily: BEBAS, fontSize: 64, color: pink ? PINK : WHITE,
    opacity: clamp(s * 2), transform: `scale(${lerp(0.6, 1, s)})`}}>{text}</div>;
};
/** a short white flash on some hard cuts (CapCut «flash») */
const Flash: React.FC<{t: number; at: number[]}> = ({t, at}) => {
  let o = 0; for (const a of at) if (t >= a && t < a + 0.14) o = Math.max(o, 0.25 * (1 - (t - a) / 0.14));
  return o > 0 ? <AbsoluteFill style={{background: WHITE, opacity: o}} /> : null;
};

/* ------------------------------------------------------------------ kinetic words: one or two at a time, beside the body, never over a face or the chest.
   L = the strip left of the body (right-aligned), R = right of it (left-aligned), C = centred (a barely-there soft shade under it) */
type Item = {w: string; t: number; side: 'L' | 'R' | 'C'; y: number; size?: number; font?: 'b' | 'm'};
type Beat = {a: number; b: number; items: Item[]; lx?: number; rx?: number};
const fit = (w: string, size: number, width: number) => Math.min(size, width / (w.replace(/\*/g, '').length * 0.43 + 0.2));
const KWord: React.FC<{t: number; it: Item; b: number; lx: number; rx: number}> = ({t, it, b, lx, rx}) => {
  if (t < it.t - 0.02 || t >= b + 0.15) return null;
  const s = spr(t, it.t - 0.02, 11, 0.6, 210), o = t >= b ? 1 - io(t, b, 0.15) : 1;
  const pink = it.w.includes('*'), text = it.w.replace(/\*/g, '');
  const mont = it.font === 'm';
  const W0 = it.side === 'C' ? 900 : it.side === 'L' ? lx - 72 : 1018 - rx;
  const size = mont ? it.size ?? 30 : fit(text, it.size ?? 80, W0);
  const left = it.side === 'C' ? 90 : it.side === 'L' ? 72 : rx;
  const style: React.CSSProperties = {position: 'absolute', left, width: W0, top: it.y, textAlign: it.side === 'C' ? 'center' : it.side === 'L' ? 'right' : 'left',
    fontFamily: mont ? MONT : BEBAS, fontWeight: mont ? 400 : 400, fontSize: size, lineHeight: 1, color: pink ? PINK : WHITE, opacity: clamp(s * 2.5) * o,
    transform: `translateY(${(1 - s) * 26}px) scale(${lerp(0.7, 1, s)})`, transformOrigin: it.side === 'L' ? '100% 50%' : it.side === 'R' ? '0% 50%' : '50% 50%'};
  return (
    <>
      {it.side === 'C' && <div style={{position: 'absolute', left: 140, width: 800, top: it.y - size * 0.6, height: size * 2.2, opacity: 0.55 * clamp(s * 2) * o,
        background: 'radial-gradient(50% 50% at 50% 50%, rgba(0,12,40,0.55) 0%, rgba(0,12,40,0.25) 55%, rgba(0,12,40,0) 100%)'}} />}
      <div style={style}>{text}</div>
    </>
  );
};
const T = (w: string, t: number, side: Item['side'], y: number, size?: number, font?: Item['font']): Item => ({w, t, side, y, size, font});
const BEATS: Beat[] = [
  // the hook, beside her (the before video, the front photo)
  {a: 0, b: S.bv1, lx: 285, rx: 805, items: [T('Я *ГОД*', 0.05, 'L', 380, 110), T('ДУМАЛА', 0.25, 'R', 470, 80), T('ОБ', 0.4, 'L', 610, 80), T('ОПЕРАЦИИ', 0.5, 'R', 640, 70),
    T('А ПОТОМ', 0.8, 'L', 860, 70), T('ЗАПИСАЛАСЬ', 0.95, 'R', 900, 70), T('*ЗА НЕДЕЛЮ*', 1.15, 'L', 1060, 80),
    T('история моей пациентки после двух родов', 1.4, 'C', 1290, 30, 'm')]},
  {a: S.bv1 + 0.05, b: S.int1, lx: 270, rx: 810, items: [T('А ВЫ', S.bv1 + 0.1, 'L', 400, 90), T('ТОЖЕ', S.bv1 + 0.3, 'R', 470, 90), T('ИНОГДА', S.bv1 + 0.55, 'L', 600, 80),
    T('*СКУЧАЕТЕ*', S.bv1 + 0.8, 'R', 680, 80), T('ПО СВОЕМУ', S.bv1 + 1.2, 'L', 850, 70), T('ТЕЛУ', S.bv1 + 1.4, 'R', 900, 90), T('ДО', S.bv1 + 1.7, 'L', 1060, 90), T('*РОДОВ?*', S.bv1 + 1.85, 'R', 1060, 90)]},
  // the interview: the left strip (the plant), the right one (the sofa)
  {a: K.rodov - 0.9, b: S.b59, lx: 250, rx: 830, items: [T('ПОСЛЕ', K.rodov - 0.85, 'L', 820, 80), T('*2*', K.rodov - 0.1, 'R', 760, 150), T('РОДОВ', K.rodov + 0.1, 'R', 920, 70)]},
  {a: K.kach - 0.1, b: S.chest, lx: 285, rx: 805, items: [T('КАЧЕСТВО', K.kach, 'L', 520, 70), T('ТЕЛА', K.kach + 0.3, 'L', 610, 70), T('*ДРУГОЕ*', 10.16, 'R', 700, 90)]},
  {a: K.grud - 0.05, b: S.deflate, items: [T('*ГРУДЬ*', K.grud, 'C', 1180, 120)]},
  // the 3D scenes: the top right corner
  {a: S.deflate + 0.05, b: S.backv, lx: 560, rx: 560, items: [T('ПОТЕРЯЛА', K.poter, 'R', 280, 90), T('*ФОРМУ*', 13.99, 'R', 380, 110)]},
  {a: K.vseg - 0.05, b: S.dips, lx: 260, rx: 820, items: [T('ВСЕГДА', K.vseg, 'L', 500, 70), T('БЕСПОКОИЛА', 15.51, 'R', 560, 70), T('*ПОПА*', K.popa, 'L', 720, 110)]},
  {a: S.dips + 0.05, b: S.int2, lx: 560, rx: 560, items: [T('*ЯМКИ*', K.yamki, 'R', 270, 130), T('не уходили даже со спортом', K.yamki + 0.4, 'R', 410, 28, 'm')]},
  {a: 19.8, b: S.fear, lx: 250, rx: 830, items: [T('СМОТРЕЛА', 19.85, 'L', 760, 60), T('*ПОЛГОДА*', K.polg, 'L', 850, 90)]},
  {a: S.fear + 0.05, b: S.chat, items: [T('ХОЧУ СДЕЛАТЬ.', S.fear + 0.1, 'C', 1000, 80), T('НО *СТРАШНО.*', S.fear + 0.7, 'C', 1090, 80),
    T('А ВДРУГ ПОТОМ *ПОЖАЛЕЮ?*', K.mysl + 0.4, 'C', 1180, 68)]},
  // the UI scenes: the top
  {a: K.gotova - 0.2, b: S.week, items: [T('ВСЁ, Я *ГОТОВА*', K.gotova - 0.15, 'C', 270, 100)]},
  {a: S.week + 0.05, b: S.or82, items: [T('ГОД СОМНЕВАЛАСЬ.', S.week + 0.1, 'C', 270, 80), T('А КОГДА РЕШИЛАСЬ,', S.week + 0.6, 'C', 370, 70),
    T('УЖЕ *ЧЕРЕЗ НЕДЕЛЮ*', K.nedeli, 'C', 460, 80), T('БЫЛА НА ОПЕРАЦИИ', K.nedeli + 0.5, 'C', 560, 70)]},
  {a: S.or82 + 0.05, b: S.choice, items: [T('ДЕНЬ *ОПЕРАЦИИ*', S.or82 + 0.1, 'C', 1180, 90)]},
  {a: S.choice + 0.05, b: S.xray, items: [T('*ЛИПОФИЛИНГ*', K.lipo - 0.1, 'C', 300, 100), T('ИЛИ *ИМПЛАНТЫ?*', K.impl - 0.15, 'C', 410, 100)]},
  {a: S.xray + 0.05, b: S.orbr, lx: 560, rx: 560, items: [T('УВЕЛИЧЕНИЕ', S.xray + 0.1, 'R', 280, 80), T('ГРУДИ', S.xray + 0.3, 'R', 360, 80), T('*ИМПЛАНТАМИ*', S.xray + 0.5, 'R', 440, 80)]},
  {a: S.orbr + 0.05, b: S.col0, items: [T('И *НЕ ПРОГАДАЛИ*', 41.0, 'C', 1180, 90)]},
  {a: K.nado2 - 0.3, b: S.yes, lx: 250, rx: 830, items: [T('А НАДО', K.nado2 - 0.25, 'L', 780, 80), T('*БЫЛО?..*', K.nado2 + 0.2, 'R', 860, 80)]},
  {a: K.da - 0.1, b: S.res1, lx: 300, rx: 790, items: [T('*ДА.*', K.da, 'L', 520, 140), T('КОНЕЧНО,', 49.1, 'R', 600, 70), T('НАДО', 49.38, 'L', 760, 90), T('*БЫЛО*', 49.6, 'R', 840, 90)]},
  {a: S.res1 + 0.05, b: S.end, items: [T('*4,5 МЕСЯЦА* ПОСЛЕ ОПЕРАЦИИ', S.res1 + 0.5, 'C', 1290, 54)]},
  {a: S.end + 0.1, b: DUR + 1, lx: 270, rx: 810, items: [T('Я СНОВА', S.end + 0.1, 'L', 420, 80), T('ВИЖУ', S.end + 0.3, 'R', 470, 90), T('В ЗЕРКАЛЕ', S.end + 0.5, 'L', 600, 70),
    T('ТО, ЧТО', S.end + 0.8, 'R', 680, 80), T('*ХОТЕЛА*', S.end + 1.05, 'L', 820, 90), T('*ВИДЕТЬ*', S.end + 1.3, 'R', 880, 90)]},
];
const Kinetic: React.FC<{t: number}> = ({t}) => (
  <>
    {BEATS.filter((B) => t >= B.a - 0.05 && t < B.b + 0.2).map((B, i) => B.items.map((it, j) => <KWord key={`${i}-${j}`} t={t} it={it} b={B.b} lx={B.lx ?? 270} rx={B.rx ?? 810} />))}
  </>
);

/* ------------------------------------------------------------------ the UI moments */
/** «написала»: a chat with the surgeon; her messages are typed and sent */
const Chat: React.FC<{t: number}> = ({t}) => {
  const a = S.chat, sIn = spr(t, a, 14, 0.9, 140);
  const msgs = [{text: 'Добрый день, Анна Романовна!', t0: K.sobr - 0.1, send: K.napis + 0.55}, {text: 'Наверное, надо', t0: K.napis + 0.8, send: K.nado1 - 0.05},
    {text: 'Всё, я готова', t0: K.nado1 + 0.15, send: K.gotova + 0.45}];
  const cur = msgs.find((m) => t >= m.t0 && t < m.send);
  const typed = cur ? cur.text.slice(0, Math.floor(cur.text.length * clamp((t - cur.t0) / (cur.send - cur.t0 - 0.25)))) : '';
  const sent = msgs.filter((m) => t >= m.send);
  return (
    <AbsoluteFill style={{background: `radial-gradient(120% 70% at 50% 40%, ${NAVY2} 0%, ${NAVY} 70%)`}}>
      <div style={{position: 'absolute', left: 110, top: 440, width: 860, height: 900, transform: `translateY(${(1 - sIn) * 160}px)`, opacity: clamp(sIn * 2)}}>
        <Glass x={0} y={0} w={860} h={900} r={56}>
          <div style={{position: 'absolute', left: 0, top: 0, width: 860, height: 120, borderBottom: '1.5px solid rgba(255,255,255,0.18)', display: 'flex', alignItems: 'center', gap: 22, paddingLeft: 36}}>
            <div style={{width: 64, height: 64, borderRadius: 32, background: `linear-gradient(140deg, ${PINK}, #c98f8a)`, display: 'flex', alignItems: 'center', justifyContent: 'center',
              fontFamily: BEBAS, fontSize: 34, color: NAVY}}>АР</div>
            <div style={{fontFamily: MONT, fontWeight: 500, fontSize: 32, color: WHITE}}>Анна Романовна<div style={{fontWeight: 300, fontSize: 22, opacity: 0.7}}>пластический хирург</div></div>
          </div>
          {sent.map((m, i) => {
            const s = spr(t, m.send, 12, 0.7, 180); const y = 640 - (sent.length - 1 - i) * 120;
            return (
              <div key={i} style={{position: 'absolute', right: 36, top: y - 120 * (1 - s) * 0, transform: `scale(${lerp(0.5, 1, s)})`, transformOrigin: '100% 100%', opacity: clamp(s * 2),
                padding: '20px 28px', borderRadius: '32px 32px 8px 32px', background: PINK, color: NAVY, fontFamily: MONT, fontWeight: 500, fontSize: 36, whiteSpace: 'nowrap'}}>
                {m.text}<span style={{marginLeft: 12, fontSize: 24, fontWeight: 600, color: i < sent.length - 1 || t > m.send + 0.8 ? '#3f6ad8' : 'rgba(0,12,40,0.5)'}}>✓✓</span>
              </div>
            );
          })}
          <div style={{position: 'absolute', left: 30, right: 30, bottom: 30, height: 96, borderRadius: 48, background: 'rgba(255,255,255,0.12)', border: '1.5px solid rgba(255,255,255,0.22)',
            display: 'flex', alignItems: 'center', paddingLeft: 34, fontFamily: MONT, fontWeight: 300, fontSize: 34, color: typed ? WHITE : 'rgba(255,255,255,0.45)'}}>
            {typed || 'Сообщение'}{typed && <span style={{opacity: Math.floor(t * 3) % 2 ? 1 : 0, color: PINK}}>|</span>}
          </div>
        </Glass>
      </div>
    </AbsoluteFill>
  );
};
/** «в течение недели»: seven days tick by slowly, the seventh is the operation; the strip stays until the operating room */
const Week: React.FC<{t: number}> = ({t}) => {
  const a = S.week;
  return (
    <AbsoluteFill style={{background: `radial-gradient(120% 70% at 50% 40%, ${NAVY2} 0%, ${NAVY} 70%)`}}>
      <div style={{position: 'absolute', left: 90, top: 860, width: 900, display: 'flex', justifyContent: 'space-between'}}>
        {Array.from({length: 7}, (_, i) => {
          const at = a + 0.25 + i * 0.2, s = spr(t, at, 11, 0.6, 220), last = i === 6;
          return (
            <div key={i} style={{width: 112, height: 150, borderRadius: 28, transform: `scale(${lerp(0.4, last ? 1.14 : 1, s)})`, opacity: clamp(s * 2),
              background: last ? PINK : 'rgba(255,255,255,0.1)', border: `1.5px solid ${last ? PINK : 'rgba(255,255,255,0.3)'}`, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center'}}>
              <div style={{fontFamily: MONT, fontWeight: 500, fontSize: 18, letterSpacing: 2, color: last ? NAVY : 'rgba(255,255,255,0.7)'}}>ДЕНЬ</div>
              <div style={{fontFamily: BEBAS, fontSize: 76, lineHeight: 1, color: last ? NAVY : WHITE}}>{i + 1}</div>
            </div>
          );
        })}
      </div>
      <div style={{position: 'absolute', left: 0, width: 1080, top: 1060, textAlign: 'center', fontFamily: MONT, fontWeight: 500, fontSize: 34, letterSpacing: 4, color: PINK,
        opacity: eo(t, a + 1.55, 0.3)}}>ДЕНЬ ОПЕРАЦИИ</div>
    </AbsoluteFill>
  );
};
/** «липофилинг или импланты»: two cards, the one she says lights up, the implants get the tick */
const Choice: React.FC<{t: number}> = ({t}) => {
  const a = S.choice, pick = K.impl + 0.15;
  const card = (k: 0 | 1, label: string, sub: string, x: number) => {
    const s = spr(t, a + 0.25 + k * 0.25, 12, 0.7, 170);
    const hov = k === 0 ? (t >= K.lipo - 0.1 && t < K.impl - 0.1 ? 1 : 0) : t >= K.impl - 0.1 ? 1 : 0;
    const lost = k === 0 ? io(t, pick + 0.2, 0.35) : 0;
    return (
      <div style={{position: 'absolute', left: x, top: 700, width: 410, height: 470, transform: `scale(${lerp(0.5, 1, s) * (1 + 0.06 * hov) * (1 - 0.08 * lost)})`, opacity: clamp(s * 2) * (1 - 0.6 * lost)}}>
        <Glass x={0} y={0} w={410} h={470} r={44} tint={hov ? 'rgba(233,197,193,0.22)' : 'rgba(10,27,68,0.6)'} style={{border: `2px solid ${hov ? PINK : 'rgba(255,255,255,0.28)'}`}}>
          <div style={{position: 'absolute', left: 0, width: 410, top: 150, textAlign: 'center', fontFamily: BEBAS, fontSize: 72, color: hov ? PINK : WHITE}}>{label}</div>
          <div style={{position: 'absolute', left: 30, width: 350, top: 250, textAlign: 'center', fontFamily: MONT, fontWeight: 300, fontSize: 28, lineHeight: 1.3, color: WHITE}}>{sub}</div>
          {k === 1 && <div style={{position: 'absolute', left: 183, top: 370}}><Check t={t} a={pick} /></div>}
        </Glass>
      </div>
    );
  };
  return (
    <AbsoluteFill style={{background: `radial-gradient(120% 70% at 50% 40%, ${NAVY2} 0%, ${NAVY} 70%)`}}>
      {card(0, 'ЛИПОФИЛИНГ', 'собственный жир', 100)}
      {card(1, 'ИМПЛАНТЫ', 'силиконовые эндопротезы', 570)}
    </AbsoluteFill>
  );
};

/* ------------------------------------------------------------------ captions: phrases word by word, thin Montserrat; strong words pink; a light pill */
const CAP_Y = 1442;
const Captions: React.FC<{t: number}> = ({t}) => {
  const i = CHUNKS.findIndex((c, k) => t >= c.t - 0.05 && t < Math.min(c.e + 0.25, k + 1 < CHUNKS.length ? CHUNKS[k + 1].t - 0.05 : 99));
  if (i < 0) return null; const c = CHUNKS[i];
  const p = spr(t, c.t - 0.05, 14, 0.8, 200);
  return (
    <div style={{position: 'absolute', left: 200, width: 680, top: CAP_Y, display: 'flex', justifyContent: 'center', transform: `translateY(-50%) scale(${lerp(0.8, 1, p)})`, opacity: clamp(p * 2)}}>
      <div style={{display: 'flex', flexWrap: 'wrap', justifyContent: 'center', maxWidth: 680, columnGap: 13, rowGap: 4, padding: '10px 24px', borderRadius: 999, background: 'rgba(0,12,40,0.42)',
        backdropFilter: 'blur(10px)'}}>
        {c.words.map((w, j) => {
          const strong = STRONG.has(bare(w.w)); const on = t >= w.t - 0.03 && t < w.e + 0.05; const said = t >= w.t - 0.03;
          const pop = said ? 1 + (strong ? 0.08 : 0.04) * (1 - clamp((t - w.t) / 0.2)) : 1;
          return <span key={j} style={{fontFamily: MONT, fontWeight: strong ? 500 : 300, fontSize: 32, color: strong || on ? PINK : WHITE, opacity: said ? 1 : 0.5,
            transform: `scale(${pop})`, display: 'inline-block'}}>{w.w.replace(/[,.]$/, '')}</span>;
        })}
      </div>
    </div>
  );
};

/* ------------------------------------------------------------------ the reel */
export const Reel: React.FC = () => {
  const f = useCurrentFrame(); const t = f / FPS;
  const body = useBody();
  const L = (name: string, node: React.ReactNode) => <Layer key={name} t={t} a={S[name]} b={end(name)}>{node}</Layer>;
  const vis = (name: string) => t >= S[name] - 0.05 && t < end(name) + 0.15;
  return (
    <AbsoluteFill style={{background: NAVY}}>
      <Fonts />
      <Audio src={staticFile('audio.wav')} />

      {/* the pictures */}
      {L('hook', <><AbsoluteFill style={{background: '#000'}} /><Clip src="b59n.mp4" a={0} from={4.0} /></>)}
      {L('back', <Photo src="ph_front_before.jpg" />)}
      {L('bv1', <Photo src="ph_q_before.jpg" />)}
      {L('bv2', <><AbsoluteFill style={{background: '#000'}} /><Clip src="b59n.mp4" a={S.bv2} from={5.5} /></>)}
      {L('int1', <Interview t={t} a={S.int1} b={end('int1')} />)}
      {L('b59', <><AbsoluteFill style={{background: '#000'}} /><Clip src="b59n.mp4" a={S.b59} from={8.3} /></>)}
      {L('chest', <Clip src="b58n.mp4" a={S.chest} from={8.6} />)}
      {vis('deflate') && L('deflate', <Deflate3D t={t} d={body} />)}
      {L('backv', <Photo src="ph_back_before.jpg" />)}
      {vis('dips') && L('dips', <Dips3D t={t} a={S.dips} d={body} />)}
      {L('int2', <Interview t={t} a={S.int2} b={end('int2')} />)}
      {L('fear', <Clip src="b58n.mp4" a={S.fear} from={2.0} />)}
      {L('chat', <Chat t={t} />)}
      {L('week', <Week t={t} />)}
      {L('or82', <Clip src="or82s.mp4" a={S.or82} from={0} />)}
      {L('choice', <Choice t={t} />)}
      {vis('xray') && L('xray', <Implant3D t={t} d={body} />)}
      {L('orbr', <Clip src="or18.mp4" a={S.orbr} from={4} />)}
      {L('col0', <Collage t={t} a={S.col0} v="front" />)}
      {L('int3', <Interview t={t} a={S.int3} b={end('int3')} />)}
      {L('yes', <Photo src="ph_side_after.jpg" />)}
      {L('res1', <Collage t={t} a={S.res1} v="front" />)}
      {L('res2', <Collage t={t} a={S.res2} v="q" />)}
      {L('res3', <Collage t={t} a={S.res3} v="back" />)}
      {L('end', <Photo src="ph_front_after.jpg" />)}
      <Flash t={t} at={[S.int1, S.chest, S.fear, S.or82, S.col0, S.res1]} />

      <Kinetic t={t} />
      <Captions t={t} />
      <Img src={staticFile('logo.png')} style={{position: 'absolute', left: 390, top: 1545, width: 300, opacity: 0.92, filter: 'brightness(0) invert(1)'}} />
    </AbsoluteFill>
  );
};
