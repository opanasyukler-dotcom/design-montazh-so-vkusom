import React, {useEffect, useState} from 'react';
import {AbsoluteFill, Audio, Img, OffthreadVideo, Sequence, continueRender, delayRender, staticFile, useCurrentFrame} from 'remotion';
import {BEBAS, CHUNKS, DUR, FPS, INT0, K, MONT, NAVY, NAVY2, PARTS, PINK, S, STRONG, WHITE, bare, clamp, eo, io, lerp, spr} from './lib';
import {Check, Glass, Words} from './ui';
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
  if (t < a || t >= b + 0.25) return null;
  const o = t >= b ? 1 - io(t, b, 0.25) : 1;
  return <AbsoluteFill style={{opacity: clamp(io(t, a, 0.25)) * o, transform: `scale(${lerp(1.02, 1, io(t, a, 1.2))})`}}>{children}</AbsoluteFill>;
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
/** the opening before/after slider: the before photo, a thin white line with a round handle sweeps across and leaves the after
    photo (registered onto the before one by the shoulders and hips, tools/slider_register.py) */
const Slider: React.FC<{t: number; a: number}> = ({t, a}) => {
  const p = io(t, a + 1.0, 1.8), x = 1080 * p, sh = spr(t, a + 0.6, 12, 0.7, 180);
  const tag = (text: string, side: 'l' | 'r', o: number) => (
    <div style={{position: 'absolute', [side === 'l' ? 'left' : 'right']: 72, top: 262, padding: '6px 30px 2px', borderRadius: 40, background: PINK, fontFamily: BEBAS, fontSize: 60,
      lineHeight: 1.05, color: NAVY, opacity: o}}>{text}</div>);
  return (
    <AbsoluteFill style={{background: '#000'}}>
      <Img src={staticFile('ph_front_before.jpg')} style={{position: 'absolute', width: 1080, height: 1920}} />
      <Img src={staticFile('ph_front_after_reg.jpg')} style={{position: 'absolute', width: 1080, height: 1920, clipPath: `inset(0 ${1080 - x}px 0 0)`}} />
      {p > 0 && p < 1 && <>
        <div style={{position: 'absolute', left: x - 2, top: 0, width: 4, height: 1920, background: WHITE, boxShadow: '0 0 12px rgba(0,0,0,0.35)'}} />
        <div style={{position: 'absolute', left: x - 42, top: 918, width: 84, height: 84, borderRadius: 42, background: WHITE, display: 'flex', alignItems: 'center', justifyContent: 'center',
          fontFamily: MONT, fontWeight: 600, fontSize: 34, color: NAVY, boxShadow: '0 4px 18px rgba(0,0,0,0.3)'}}>‹ ›</div></>}
      {tag('ДО', 'r', clamp(sh * 2) * (1 - io(t, a + 2.3, 0.4)))}
      {tag('ПОСЛЕ', 'l', eo(t, a + 1.3, 0.4))}
    </AbsoluteFill>
  );
};
/** a collage: before on the left, after on the right, each body whole */
export const Collage: React.FC<{t: number; a: number; v: string}> = ({t, a, v}) => {
  // as always: on black, neck to knees, ПОСЛЕ on top, ДО below, centred and aligned by the shoulders (tools/collage_halves.py); text on the seam
  const pa = eo(t, a, 0.6), pb = eo(t, a + 0.3, 0.6);
  return (
    <AbsoluteFill style={{background: '#000'}}>
      <Img src={staticFile(`hb_${v}_after.jpg`)} style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 960, opacity: clamp(pa * 1.5), transform: `translateY(${(1 - pa) * -40}px)`}} />
      <Img src={staticFile(`hb_${v}_before.jpg`)} style={{position: 'absolute', left: 0, top: 960, width: 1080, height: 960, opacity: clamp(pb * 1.5), transform: `translateY(${(1 - pb) * 40}px)`}} />
      <div style={{position: 'absolute', left: 0, top: 959, width: 1080, height: 2, background: 'rgba(255,255,255,0.18)'}} />
      <Tag t={t} a={a + 0.2} text="ПОСЛЕ" y={250} />
      <Tag t={t} a={a + 0.5} text="ДО" y={1060} />
    </AbsoluteFill>
  );
};
const Tag: React.FC<{t: number; a: number; text: string; y: number}> = ({t, a, text, y}) => {
  const s = spr(t, a, 12, 0.7, 180);
  return <div style={{position: 'absolute', left: 72, top: y, padding: '6px 30px 2px', borderRadius: 40, background: PINK, fontFamily: BEBAS, fontSize: 60, lineHeight: 1.05, color: NAVY,
    opacity: clamp(s * 2), transform: `scale(${lerp(0.6, 1, s)})`, transformOrigin: '0% 50%'}}>{text}</div>;
};
/** a short white flash on some hard cuts (CapCut «flash») */
const Flash: React.FC<{t: number; at: number[]}> = ({t, at}) => {
  let o = 0; for (const a of at) if (t >= a && t < a + 0.14) o = Math.max(o, 0.25 * (1 - (t - a) / 0.14));
  return o > 0 ? <AbsoluteFill style={{background: WHITE, opacity: o}} /> : null;
};

/* ------------------------------------------------------------------ the headlines: the whole phrase, word after word (*word* = pink).
   On the body they sit low, a little below the middle (the thighs), never over the face or the chest; on the UI scenes at the top;
   in the 3D scenes in the top right corner, beside the figure. Only a barely-there soft shade under the low ones. */
type Pos = 'low' | 'top' | 'r3d' | 'mid';
const Head: React.FC<{t: number; a: number; b: number; text: string; pos?: Pos; size?: number; sub?: string; subA?: number}> =
  ({t, a, b, text, pos = 'low', size = 76, sub, subA}) => {
  if (t < a - 0.02 || t >= b) return null;                          // gone before the next one comes: never two on top of each other
  const o = 1 - io(t, b - 0.2, 0.2), s = spr(t, a, 12, 0.8, 160);
  const box: React.CSSProperties = pos === 'low' ? {left: 90, width: 900, bottom: 1920 - 1330} : pos === 'mid' ? {left: 90, width: 900, top: 960, translate: '0 -50%'} : {left: 90, width: 900, top: 262};
  return (
    <div style={{position: 'absolute', ...box, opacity: o, transform: `scale(${lerp(0.92, 1, s)})`, transformOrigin: '50% 100%'}}>
      {(pos === 'low' || pos === 'mid') && <div style={{position: 'absolute', left: -120, right: -120, top: -90, bottom: -90, opacity: 0.5 * eo(t, a, 0.3),
        background: 'radial-gradient(50% 50% at 50% 50%, rgba(0,12,40,0.45) 0%, rgba(0,12,40,0.2) 55%, rgba(0,12,40,0) 100%)'}} />}
      {pos === 'r3d' && <div style={{position: 'absolute', left: -30, right: -30, top: -18, bottom: -18, borderRadius: 28, background: 'rgba(0,12,40,0.6)', opacity: eo(t, a, 0.3)}} />}
      <div style={{position: 'relative'}}><Words t={t} a={a} text={text} size={size} align="center" stagger={0.11} /></div>
      {sub && <div style={{position: 'relative', marginTop: 12, fontFamily: MONT, fontWeight: 300, fontSize: 34, lineHeight: 1.3, color: WHITE, textAlign: 'center',
        opacity: eo(t, subA ?? a + 0.3, 0.4), transform: `translateY(${(1 - eo(t, subA ?? a + 0.3, 0.4)) * 20}px)`}}>{sub}</div>}
    </div>
  );
};
const Heads: React.FC<{t: number}> = ({t}) => {
  const list = HEADS(t); const st = list.map((h) => h.props.a);
  return <>{list.map((h, i) => React.cloneElement(h, {key: i, b: Math.min(h.props.b, ...st.filter((x) => x > h.props.a - 0.001 && x !== h.props.a).map((x) => x - 0.05), 1e9)}))}</>;
};
const HEADS = (t: number): React.ReactElement<any>[] => [
    <Head t={t} a={0} b={S.bv1} text="Я *ГОД* ДУМАЛА ОБ ОПЕРАЦИИ. А ПОТОМ ЗАПИСАЛАСЬ *ЗА НЕДЕЛЮ*" size={72} sub="История моей пациентки после двух родов" subA={0.6} />,
    <Head t={t} a={S.bv1 + 0.05} b={S.int1} text="А ВЫ ТОЖЕ ИНОГДА *СКУЧАЕТЕ* ПО СВОЕМУ ТЕЛУ ДО РОДОВ?" size={72} />,
    <Head t={t} a={K.rodov - 0.9} b={S.b59} text="ПОСЛЕ *ВТОРЫХ* РОДОВ" size={80} />,
    <Head t={t} a={K.kach - 0.1} b={S.deflate} text="КАЧЕСТВО ТЕЛА *ДРУГОЕ*" size={80} />,
    <Head t={t} a={K.grud - 0.05} b={S.deflate} text="*ГРУДЬ*" size={110} />,
    <Head t={t} a={S.deflate + 0.05} b={S.backv} pos="r3d" text="ПОТЕРЯЛА *ФОРМУ*" size={84} />,
    <Head t={t} a={K.vseg - 0.05} b={S.dips} text="ВСЕГДА БЕСПОКОИЛА *ПОПА*" size={80} />,
    <Head t={t} a={S.dips + 0.05} b={S.int2} pos="r3d" text="*ЯМКИ*" size={110} sub="не уходили даже со спортом" subA={K.yamki + 0.4} />,
    <Head t={t} a={S.int2 + 0.1} b={S.fear} text="СМОТРЕЛА *ПОЛГОДА*" size={80} />,
    <Head t={t} a={S.fear + 0.05} b={K.mysl + 0.3} text="ХОЧУ СДЕЛАТЬ. НО *СТРАШНО.*" size={84} />,
    <Head t={t} a={K.mysl + 0.3} b={S.chat} text="А ВДРУГ ПОТОМ *ПОЖАЛЕЮ?*" size={84} />,
    <Head t={t} a={K.gotova - 0.15} b={S.week} pos="top" text="ВСЁ, Я *ГОТОВА*" size={100} />,
    <Head t={t} a={S.week + 0.05} b={S.or82} pos="top" text="ГОД СОМНЕВАЛАСЬ. А КОГДА РЕШИЛАСЬ, УЖЕ *ЧЕРЕЗ НЕДЕЛЮ* БЫЛА НА ОПЕРАЦИИ" size={76} />,
    <Head t={t} a={S.or82 + 0.1} b={S.choice} text="ДЕНЬ *ОПЕРАЦИИ*" size={90} />,
    <Head t={t} a={S.choice + 0.05} b={S.xray} pos="top" text="*ЛИПОФИЛИНГ* ИЛИ *ИМПЛАНТЫ?*" size={96} />,
    <Head t={t} a={S.xray + 0.05} b={S.col0} pos="r3d" text="УВЕЛИЧЕНИЕ ГРУДИ *ИМПЛАНТАМИ*" size={72} />,
    <Head t={t} a={K.progad - 0.1} b={S.col0} pos="r3d" text="И *НЕ ПРОГАДАЛИ*" size={90} />,
    <Head t={t} a={S.col0 + 0.4} b={S.int3} pos="mid" text="*4,5 МЕСЯЦА* ПОСЛЕ ОПЕРАЦИИ" size={76} />,
    <Head t={t} a={K.nado2 - 0.3} b={S.yes} text="А НАДО БЫЛО?.." size={100} />,
    <Head t={t} a={K.da - 0.1} b={S.res1} text="*ДА.* КОНЕЧНО, *НАДО БЫЛО*" size={90} />,
    <Head t={t} a={S.res1 + 0.4} b={DUR + 1} pos="mid" text="*4,5 МЕСЯЦА* ПОСЛЕ ОПЕРАЦИИ" size={76} />
];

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
          const at = a + 0.25 + i * 0.22, s = spr(t, at, 11, 0.6, 220), last = i === 6;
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
        opacity: eo(t, a + 1.75, 0.4)}}>ДЕНЬ ОПЕРАЦИИ</div>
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
      {L('bv1', <Slider t={t} a={S.bv1} />)}
      {L('int1', <Interview t={t} a={S.int1} b={end('int1')} />)}
      {L('b59', <><AbsoluteFill style={{background: '#000'}} /><Clip src="b59n.mp4" a={S.b59} from={6.5} /></>)}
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
      {L('col0', <Collage t={t} a={S.col0} v="front" />)}
      {L('int3', <Interview t={t} a={S.int3} b={end('int3')} />)}
      {L('yes', <Photo src="ph_side_after.jpg" />)}
      {L('res1', <Collage t={t} a={S.res1} v="front" />)}
      {L('res2', <Collage t={t} a={S.res2} v="q" />)}
      {L('res3', <Collage t={t} a={S.res3} v="back" />)}
      <Flash t={t} at={[S.or82, S.col0, S.res1]} />

      <Heads t={t} />
      <Captions t={t} />
      <Img src={staticFile('logo.png')} style={{position: 'absolute', left: 390, top: 1545, width: 300, opacity: 0.92, filter: 'brightness(0) invert(1)'}} />
    </AbsoluteFill>
  );
};
