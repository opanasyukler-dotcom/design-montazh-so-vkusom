import React, {useEffect, useState} from 'react';
import {AbsoluteFill, Audio, Img, OffthreadVideo, Sequence, continueRender, delayRender, getInputProps, staticFile, useCurrentFrame} from 'remotion';
import {BEBAS, CHUNKS, DUR, FPS, K, MONT, NAVY, NAVY2, P, PINK, S, STRONG, WHITE, bare, clamp, eo, io, lerp, spr, win} from './lib';
import {Check, Cursor, Glass, MaskLine, Pill, Tag, Toggle, Words} from './ui';
import {Breast3D, Split3D, Tile3D} from './scenes3d';

/* ------------------------------------------------------------------ variants (input props): {"mirror": true} flips the footage left to right
 * (the photos, the tablet recording, the surgeon, the schemes drawn on her) — the words, captions and logo stay readable;
 * {"noTitle": true} leaves out the hook headline «ИМТ: 37 / Буду ли я оперировать пациентку?» */
const IP = getInputProps() as {mirror?: boolean; noTitle?: boolean};
const MIR = !!IP.mirror, NO_TITLE = !!IP.noTitle;
const mx = (x: number) => (MIR ? 1080 - x : x);
const Mir: React.FC<{children: React.ReactNode}> = ({children}) => (MIR ? <div style={{position: 'absolute', inset: 0, transform: 'scaleX(-1)'}}>{children}</div> : <>{children}</>);

/* ------------------------------------------------------------------ fonts */
const Fonts: React.FC = () => {
  const [h] = useState(() => delayRender('fonts'));
  useEffect(() => {
    const css = `@font-face{font-family:'${BEBAS}';src:url('${staticFile('fonts/bebas-neue-700-normal.woff')}') format('woff');}
      @font-face{font-family:'${MONT}';src:url('${staticFile('fonts/Montserrat-VariableFont_wght.ttf')}') format('truetype');font-weight:100 900;}`;
    const st = document.createElement('style'); st.innerHTML = css; document.head.appendChild(st);
    Promise.all([document.fonts.load(`80px ${BEBAS}`), document.fonts.load(`600 40px ${MONT}`), document.fonts.load(`800 40px ${MONT}`)]).then(() => continueRender(h));
  }, []);
  return null;
};

/* ------------------------------------------------------------------ backdrop: the brand navy, deep, with slow soft light */
const Backdrop: React.FC<{t: number}> = ({t}) => (
  <AbsoluteFill style={{background: `radial-gradient(120% 70% at 50% 35%, ${NAVY2} 0%, ${NAVY} 70%)`}}>
    <div style={{position: 'absolute', left: 540 + 260 * Math.sin(t * 0.21) - 500, top: 700 + 200 * Math.cos(t * 0.17) - 500, width: 1000, height: 1000, borderRadius: 500,
      background: 'radial-gradient(circle, rgba(233,197,193,0.16) 0%, rgba(233,197,193,0) 65%)'}} />
    <div style={{position: 'absolute', left: 540 - 300 * Math.sin(t * 0.15) - 450, top: 1400 + 160 * Math.sin(t * 0.23) - 450, width: 900, height: 900, borderRadius: 450,
      background: 'radial-gradient(circle, rgba(227,201,163,0.10) 0%, rgba(227,201,163,0) 65%)'}} />
  </AbsoluteFill>
);

/* ------------------------------------------------------------------ the surgeon: one layer that changes shape (full, half, circle) */
type Box = {x: number; y: number; w: number; h: number; r: number; vx: number; vy: number; s: number; op: number; iris?: [number, number]};
const box = (x: number, y: number, w: number, h: number, r: number, s: number, fx: number, fy: number, op = 1): Box =>
  ({x, y, w, h, r, s, op, vx: x + w / 2 - fx * s, vy: y + h / 2 - fy * s});
const FULL = box(0, 0, 1080, 1920, 0, 1, 540, 960);
const CLOSE = box(0, 0, 1080, 1920, 0, 1.42, 650, 900);
const BOTTOM = box(0, 1168, 1080, 752, 0, 0.92, 650, 980);
const TOP = box(0, 0, 1080, 752, 0, 0.92, 650, 940);
const CIRCLE = box(76, 1236, 330, 330, 165, 0.5, 690, 880);
const CIRCLE_R = box(740, 560, 260, 260, 130, 0.4, 690, 880);
const GONE: Box = {...CIRCLE, x: 241, y: 1401, w: 0, h: 0, r: 0, op: 0};
const IRIS0: Box = {...FULL, iris: [540, 1200]};                        // hidden: an iris closed on the 37
const IRIS1: Box = {...FULL, iris: [540, 960]};
const KEYS: [number, Box][] = [[-1, IRIS0], [S.surg1, FULL], [S.mark_abd, CIRCLE_R], [S.abd, CIRCLE_R], [S.surg2, FULL], [S.mark_br, CIRCLE_R], [S.breast, CIRCLE],
  [S.wide, GONE], [S.close, CLOSE], [S.decide, FULL], [S.split, IRIS1], [99, IRIS1]];
/** the layout at t, and the radius of an iris clip (null: none; 0: closed) */
const surgeonBox = (t: number): [Box, number | null, [number, number]] => {
  const D = 0.62;
  for (let i = 1; i < KEYS.length; i++) {
    const [tk, b] = KEYS[i], a = KEYS[i - 1][1];
    if (t < tk - D / 2) return a.iris ? [a, 0, a.iris] : [a, null, [0, 0]];
    if (t < tk + D / 2) {
      const p = io(t, tk - D / 2, D);
      if (a.iris) return [b, p * 1250, a.iris];
      if (b.iris) return [a, (1 - p) * 1250, b.iris];
      const L = (k: keyof Box) => lerp(a[k] as number, b[k] as number, p);
      const w = L('w'), h = L('h');
      return [{x: L('x'), y: L('y'), w, h, r: Math.min(L('r'), w / 2, h / 2), vx: L('vx'), vy: L('vy'), s: L('s'), op: L('op')}, null, [0, 0]];
    }
  }
  return [IRIS1, 0, [540, 960]];
};
const Surgeon: React.FC<{t: number}> = ({t}) => {
  const [b, ir, c] = surgeonBox(t);
  if (ir === 0 || b.w < 2 || b.h < 2 || b.op <= 0.01) return null;
  const push = 1 + 0.012 * Math.sin(t * 0.4);
  return (
    <div style={{position: 'absolute', left: b.x, top: b.y, width: b.w, height: b.h, overflow: 'hidden', opacity: b.op, borderRadius: b.r, transform: MIR ? 'scaleX(-1)' : undefined,
      clipPath: ir !== null ? `circle(${ir}px at ${c[0] - b.x}px ${c[1] - b.y}px)` : undefined,
      boxShadow: b.r > 0 ? `0 0 0 6px ${PINK}, 0 24px 50px rgba(0,5,20,0.45)` : 'none'}}>
      <div style={{position: 'absolute', left: b.vx - b.x, top: b.vy - b.y, width: 1080 * b.s * push, height: 1920 * b.s * push}}>
        <OffthreadVideo src={staticFile('surgeon_tl.mp4')} muted style={{width: '100%', height: '100%'}} />
      </div>
    </div>
  );
};

/* ------------------------------------------------------------------ the patient's photo / the tablet recording (face cut off) */
const Panel: React.FC<{t: number; a: number; b: number; y: number; h?: number; from?: 'top' | 'bottom'; children: React.ReactNode}> = ({t, a, b, y, h = 1168, from = 'top', children}) => {
  if (t < a - 0.35 || t >= b + 0.35) return null;
  const pi = io(t, a - 0.3, 0.6), po = io(t, b - 0.3, 0.6);
  const clip = from === 'top' ? `inset(0 0 ${(1 - pi) * 100}% 0 round 0 0 ${40 * pi}px ${40 * pi}px)` : `inset(${(1 - pi) * 100}% 0 0 0 round ${40 * pi}px ${40 * pi}px 0 0)`;
  return (
    <div style={{position: 'absolute', left: 0, top: y, width: 1080, height: h, clipPath: clip, opacity: 1 - po, overflow: 'hidden'}}>
      {children}
    </div>
  );
};
// eslint-disable-next-line @typescript-eslint/no-unused-vars
const Shot: React.FC<{start: number; src: number; rate: number}> = ({start, src, rate}) => (
  <Sequence from={Math.round(start * FPS)} layout="none">
    <OffthreadVideo src={staticFile('screen_crop.mp4')} muted startFrom={Math.round(src * FPS)} playbackRate={rate} style={{width: 1080, height: 1168}} />
  </Sequence>
);

/** the rectus muscles drawn on the belly: apart (the diastasis, the linea alba widened), then sewn together along the midline */
const Rectus: React.FC<{t: number}> = ({t}) => {
  const show = eo(t, K.dia - 0.35, 0.5); if (show <= 0) return null;
  const join = io(t, K.dia + 0.5, 0.9); const gap = lerp(86, 6, join);
  const cx = 572, y0 = 412, y1 = 742, w0 = 118, w1 = 64;
  const muscle = (sg: number) => {
    const xi = cx + sg * gap / 2, xo = xi + sg * w0, xb = xi + sg * w1;              // inner edge, outer edge at the top, at the bottom
    const d = `M${xi},${y0 + 18} Q${xi},${y0} ${xi + sg * 30},${y0} L${xo - sg * 24},${y0 + 6} Q${xo},${y0 + 10} ${xo + sg * 4},${y0 + 40}
      Q${xo + sg * 10},${(y0 + y1) / 2} ${xb},${y1 - 20} Q${xb - sg * 8},${y1} ${xi + sg * 14},${y1} Q${xi},${y1} ${xi},${y1 - 22} Z`;
    const lines = [0.24, 0.46, 0.68].map((k) => { const y = y0 + (y1 - y0) * k; const xe = lerp(xo, xb, k) - sg * 6;
      return <path key={k} d={`M${xi + sg * 4},${y + 6} Q${(xi + xe) / 2},${y - 10} ${xe},${y + 4}`} stroke="rgba(255,255,255,0.85)" strokeWidth={4} fill="none" strokeLinecap="round" />; });
    const fib = Array.from({length: 5}, (_, i) => { const u = (i + 1) / 6; const xt = lerp(xi, xo, u), xbb = lerp(xi, xb, u);
      return <path key={i} d={`M${xt},${y0 + 14} L${xbb},${y1 - 14}`} stroke="rgba(255,255,255,0.22)" strokeWidth={2.5} />; });
    return <g key={sg}><path d={d} fill="url(#mus)" stroke={WHITE} strokeWidth={4} />{fib}{lines}</g>;
  };
  return (
    <g opacity={show}>
      <defs><linearGradient id="mus" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#d4646a" stopOpacity={0.78} /><stop offset="100%" stopColor="#b8474f" stopOpacity={0.7} /></linearGradient></defs>
      {muscle(-1)}{muscle(1)}
      {join < 0.15 && <g opacity={1 - join / 0.15}>
        <line x1={cx - gap / 2 + 8} y1={560} x2={cx + gap / 2 - 8} y2={560} stroke={WHITE} strokeWidth={4} />
        <polyline points={`${cx - gap / 2 + 22},${548} ${cx - gap / 2 + 8},${560} ${cx - gap / 2 + 22},${572}`} fill="none" stroke={WHITE} strokeWidth={4} />
        <polyline points={`${cx + gap / 2 - 22},${548} ${cx + gap / 2 - 8},${560} ${cx + gap / 2 - 22},${572}`} fill="none" stroke={WHITE} strokeWidth={4} />
      </g>}
      {Array.from({length: 7}, (_, i) => { const p = eo(t, K.dia + 0.7 + i * 0.12, 0.25); const y = y0 + 30 + i * (y1 - y0 - 60) / 6;
        return <g key={i} opacity={p} stroke={'#f0d9b5'} strokeWidth={5} strokeLinecap="round">
          <line x1={cx - 16 * p} y1={y - 12 * p} x2={cx + 16 * p} y2={y + 12 * p} /><line x1={cx - 16 * p} y1={y + 12 * p} x2={cx + 16 * p} y2={y - 12 * p} /></g>; })}
    </g>
  );
};

/** the abdominoplasty plan drawn over the photo: the low incision, the diastasis seam, the waist */
const AbdScheme: React.FC<{t: number}> = ({t}) => {
  const inc = io(t, K.abd - 0.05, 0.8), wa = eo(t, K.tal, 0.6);
  const [x0, y0] = P(118, 268), [x1, y1] = P(244, 334), [x2, y2] = P(372, 268);
  return (
    <svg width={1080} height={1168} style={{position: 'absolute', left: 0, top: 0}}>
      <path d={`M${x0},${y0} Q${x1},${y1} ${x2},${y2}`} fill="none" stroke="rgba(255,255,255,0.55)" strokeWidth={22} strokeLinecap="round" pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - inc} />
      <path d={`M${x0},${y0} Q${x1},${y1} ${x2},${y2}`} fill="none" stroke={PINK} strokeWidth={9} strokeLinecap="round" pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - inc} />
      <Rectus t={t} />
      {[-1, 1].map((sg) => {
        const [, yy] = P(0, 205), xo = 535 + sg * 320, xi = 535 + sg * 225;
        const xe = lerp(xo, xi, wa);
        return <g key={sg} opacity={clamp(wa * 2)}>
          <line x1={xo} y1={yy} x2={xe} y2={yy} stroke={PINK} strokeWidth={9} strokeLinecap="round" />
          <polyline points={`${xe - sg * 26},${yy - 20} ${xe},${yy} ${xe - sg * 26},${yy + 20}`} fill="none" stroke={PINK} strokeWidth={9} strokeLinecap="round" strokeLinejoin="round" />
        </g>;
      })}
    </svg>
  );
};

const ABD_CX = 560;

/** the plan on the photo: the zones of the first stage, then the second */
const Zones: React.FC<{t: number}> = ({t}) => {
  const z = (cx: number, cy: number, rx: number, ry: number, a: number, col: string) => {
    const p = eo(t, a, 0.6); if (p <= 0) return null; const [X, Y] = P(cx, cy);
    return <g opacity={p}>
      <ellipse cx={X} cy={Y} rx={rx * 2.443} ry={ry * 2.443} fill={`url(#g${col === PINK ? 'p' : 'c'})`} />
      <ellipse cx={X} cy={Y} rx={rx * 2.443} ry={ry * 2.443} fill="none" stroke={WHITE} strokeWidth={4} pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - p} />
    </g>;
  };
  return (
    <svg width={1080} height={1168} style={{position: 'absolute', left: 0, top: 0}}>
      <defs>
        <radialGradient id="gp"><stop offset="0%" stopColor={PINK} stopOpacity={0.5} /><stop offset="100%" stopColor={PINK} stopOpacity={0.05} /></radialGradient>
        <radialGradient id="gc"><stop offset="0%" stopColor="#e3c9a3" stopOpacity={0.5} /><stop offset="100%" stopColor="#e3c9a3" stopOpacity={0.05} /></radialGradient>
      </defs>
      {z(226, 118, 125, 58, K.gr1 - 0.1, PINK)}
      {z(244, 230, 128, 70, K.zh1 - 0.1, PINK)}
      {z(165, 405, 72, 62, K.lipo - 0.15, '#c')}
      {z(322, 405, 72, 62, K.lipo - 0.15, '#c')}
    </svg>
  );
};

/** the patient's whole photo (head to knees, her room behind her) covering the whole screen. Children are drawn in the old crop's px
 * (the 1080x1168 panel: P(), the schemes); the whole photo starts 513 px above it. FK: the scale that covers 1920 px of height. */
const FK = 1920 / 1681, FCY = 1253;
const Full: React.FC<{k?: number; cx?: number; children?: React.ReactNode}> = ({k = FK, cx = 530, children}) => (
  <div style={{position: 'absolute', inset: 0, overflow: 'hidden'}}>
    <div style={{position: 'absolute', left: 540 - cx * k, top: FCY - 584 * k, width: 1080, height: 1168, transform: `scale(${k})`, transformOrigin: '0 0'}}>{children}</div>
  </div>
);
const FullImg: React.FC<{src: string}> = ({src}) => <Img src={staticFile(src.replace('.png', '_full.png'))} style={{position: 'absolute', left: 0, top: -513, width: 1080, height: 1681}} />;
const FullVid: React.FC<{start: number; src: number; rate: number}> = ({start, src, rate}) => (
  <Sequence from={Math.round(start * FPS)} layout="none">
    <OffthreadVideo src={staticFile('screen_full.mp4')} muted startFrom={Math.round(src * FPS)} playbackRate={rate} style={{position: 'absolute', left: 0, top: -513, width: 1080, height: 1681}} />
  </Sequence>
);
const FullPhoto: React.FC<{src: string; z?: number}> = ({src, z = 1}) => <Full k={FK * z}><FullImg src={src} /></Full>;

/* ------------------------------------------------------------------ captions: phrases, word by word; strong words pink and heavier */
const capY = (t: number): number | null => {
  if (t < S.surg1) return 1445; if (t < S.mark_abd) return 1440; if (t < S.abd) return 1440; if (t < S.surg2) return 430;
  if (t < S.mark_br) return 1440; if (t < S.breast) return 690; if (t < S.wide) return 575; if (t < S.close) return null;
  if (t < S.decide) return 1440; if (t < S.split) return 1440; if (t < S.plan) return 1440; return null;
};
const Captions: React.FC<{t: number}> = ({t}) => {
  const i = CHUNKS.findIndex((c, k) => t >= c.t - 0.05 && t < Math.min(c.e + 0.25, k + 1 < CHUNKS.length ? CHUNKS[k + 1].t - 0.05 : 99));
  if (i < 0) return null; const c = CHUNKS[i]; const y = capY(c.t + 0.05); if (y === null) return null;
  const p = spr(t, c.t - 0.05, 14);
  return (
    <div style={{position: 'absolute', left: 0, width: 1080, top: y, display: 'flex', justifyContent: 'center', transform: `translateY(-50%) scale(${lerp(0.85, 1, p)})`, opacity: clamp(p * 2)}}>
      <div style={{display: 'flex', flexWrap: 'wrap', justifyContent: 'center', maxWidth: 640, gap: 10, padding: '12px 26px', borderRadius: 999, background: 'rgba(0,12,40,0.72)', border: '1.5px solid rgba(233,197,193,0.35)',
        backdropFilter: 'blur(14px)', boxShadow: '0 14px 30px rgba(0,5,20,0.3)'}}>
        {c.words.map((w, j) => {
          const strong = STRONG.has(bare(w.w)); const on = t >= w.t - 0.03 && t < w.e + 0.05; const said = t >= w.t - 0.03;
          const pop = strong && said ? 1 + 0.1 * (1 - clamp((t - w.t) / 0.25)) : 1;
          return <span key={j} style={{fontFamily: MONT, fontWeight: strong ? 500 : 300, fontSize: 34, color: strong ? PINK : on ? PINK : WHITE, opacity: said ? 1 : 0.5,
            transform: `scale(${pop})`, display: 'inline-block', textTransform: strong ? 'uppercase' : 'none'}}>{w.w.replace(/[,.]$/, '')}</span>;
        })}
      </div>
    </div>
  );
};

/* ------------------------------------------------------------------ the reel */
export const Reel: React.FC = () => {
  const f = useCurrentFrame(); const t = f / FPS;
  const vis = (a: number, b: number, pad = 0.4) => t >= a - pad && t < b + pad;
  return (
    <AbsoluteFill style={{background: NAVY}}>
      <Fonts />
      <Audio src={staticFile('audio.wav')} />
      <Backdrop t={t} />

      {/* --- hook: her photo on the whole screen, plain text: «ИМТ: 37 / Буду ли я оперировать пациентку?» */}
      {t < S.surg1 + 0.4 && <AbsoluteFill style={{opacity: 1 - io(t, S.surg1 - 0.1, 0.45)}}><Mir><FullPhoto src="photo_clean.png" z={1.05 - 0.05 * eo(t, 0, 2.6)} /></Mir></AbsoluteFill>}
      {!NO_TITLE && t < S.surg1 + 0.1 && (
        <div style={{position: 'absolute', left: 80, width: 920, top: 1000, opacity: 1 - io(t, S.surg1 - 0.35, 0.35)}}>
          <div style={{position: 'absolute', left: -200, right: -200, top: -150, bottom: -150, opacity: eo(t, 0.05, 0.5),
            background: 'radial-gradient(closest-side, rgba(0,12,40,0.72) 0%, rgba(0,12,40,0.5) 55%, rgba(0,12,40,0) 100%)'}} />
          <Words t={t} a={0.2} text="ИМТ: *37*" size={160} align="center" />
          <div style={{height: 14}} />
          <Words t={t} a={0.75} text="БУДУ ЛИ Я ОПЕРИРОВАТЬ *ПАЦИЕНТКУ?*" size={76} stagger={0.08} align="center" />
        </div>
      )}

      {/* --- photo panels */}
      <Panel t={t} a={S.mark_abd} b={S.abd} y={0} h={1920}><Mir><Full><FullVid start={S.mark_abd - 0.35} src={100.6 - 0.35 * 3.9} rate={3.9} /></Full></Mir></Panel>
      {t >= S.abd - 0.35 && t < S.surg2 + 0.35 && (() => {
        const k = FK * lerp(1.05, 1.0, io(t, S.abd - 0.3, 2.2)); const m = (x: number, y: number) => [540 + (x - ABD_CX) * k, FCY + (y - 584) * k];
        return <Panel t={t} a={S.abd} b={S.surg2} y={0} h={1920}>
          <Mir><Full k={k} cx={ABD_CX}><FullImg src="photo_clean.png" /><AbdScheme t={t} /></Full></Mir>
          <Pill t={t} a={K.dia - 0.6} text="АБДОМИНОПЛАСТИКА" x={mx(610)} y={m(0, 800)[1]} size={26} />
          <Pill t={t} a={K.dia - 0.2} text="ДИАСТАЗ" x={mx(m(572, 0)[0])} y={m(0, 380)[1]} light size={24} />
          <Pill t={t} a={K.dia + 0.9} text="УШИВАНИЕ ДИАСТАЗА" x={mx(m(572, 0)[0])} y={m(0, 300)[1]} size={26} />
          <Pill t={t} a={K.dia + 0.9} text="(если имеется диастаз)" x={mx(m(572, 0)[0])} y={m(0, 300)[1] - 64} light size={26} />
          <Pill t={t} a={K.tal + 0.3} text="ТАЛИЯ" x={mx(m(840, 0)[0])} y={m(0, 501)[1] - 60} light size={24} />
        </Panel>;
      })()}
      <Panel t={t} a={S.mark_br} b={S.breast} y={0} h={1920}><Mir><Full><FullVid start={S.mark_br - 0.35} src={110.2 - 0.35 * 2.5} rate={2.5} /></Full></Mir></Panel>
      <Panel t={t} a={S.wide} b={S.close} y={0} h={1920}>
        <Mir><FullPhoto src="photo_clean.png" z={1.05 - 0.05 * eo(t, S.wide - 0.3, 2.2)} /></Mir>
      </Panel>
      <Panel t={t} a={S.plan} b={S.final} y={0} h={1920}>
        <Mir><Full>
          <FullImg src="photo_marked.png" />
          {t >= K.lipo - 0.8 && <div style={{position: 'absolute', inset: 0, opacity: eo(t, K.lipo - 0.8, 0.25)}}><FullVid start={K.lipo - 0.8} src={150} rate={4.2} /></div>}
          {!MIR && <Pill t={t} a={K.gr1} text="1 ЭТАП" x={900} y={P(0, 170)[1]} anchor="r" size={24} />}
        </Full></Mir>
        {MIR && <Full><Pill t={t} a={K.gr1} text="1 ЭТАП" x={1060 - 900} y={P(0, 170)[1]} anchor="l" size={24} /></Full>}
      </Panel>
      <Panel t={t} a={S.final} b={DUR + 1} y={0} h={1920}>
        <Mir><FullPhoto src="photo_final.png" z={1.04 - 0.04 * eo(t, S.final, 3.5)} /></Mir>
      </Panel>

      {/* --- 3D scenes */}
      {vis(S.breast, S.wide, 0.3) && <AbsoluteFill style={{opacity: win(t, S.breast - 0.3, S.wide + 0.3, 0.5, 0.5), clipPath: `circle(${lerp(0, 1500, io(t, S.breast - 0.3, 0.7))}px at 540px 960px)`}}><Breast3D t={t} /></AbsoluteFill>}
      {vis(S.split, S.plan, 0.3) && <AbsoluteFill style={{opacity: win(t, S.split - 0.3, S.plan + 0.3, 0.45, 0.45)}}><Split3D t={t} /></AbsoluteFill>}

      {/* --- the surgeon */}
      <Surgeon t={t} />

      {/* --- section numbers and titles over her */}
      <Tile3D t={t} a={K.first - 0.15} b={S.mark_abd + 0.2} text="01" />
      <Tile3D t={t} a={K.second - 0.15} b={S.mark_br + 0.2} text="02" />
      {vis(K.first, S.mark_abd, 0) && (
        <Glass x={470} y={300} w={530} h={215} op={win(t, K.first, S.mark_abd + 0.1, 0.4, 0.35)}>
          <div style={{padding: '26px 36px'}}>
            <Tag text="ЗАПРОС 01" />
            <Words t={t} a={K.first + 0.2} text="ЖИВОТ И *ТАЛИЯ*" size={72} />
          </div>
        </Glass>
      )}
      {vis(K.second, S.mark_br, 0) && (
        <Glass x={470} y={300} w={530} h={270} op={win(t, K.second, S.mark_br + 0.1, 0.4, 0.35)}>
          <div style={{padding: '26px 36px'}}>
            <Tag text="ЗАПРОС 02" />
            <Words t={t} a={K.second + 0.2} text="УМЕНЬШЕНИЕ И ПОДТЯЖКА *ГРУДИ*" size={62} stagger={0.07} />
          </div>
        </Glass>
      )}

      {/* --- abd: the labels of the 3D */}

      {/* --- breast: the plan as a checklist, a cursor ticking it */}
      {vis(S.breast, S.wide, 0) && (() => {
        const op = win(t, S.breast + 0.15, S.wide + 0.1, 0.45, 0.35); const rows = [['Т-образная подтяжка', K.tobr + 0.45], ['Уменьшение груди', K.umn + 0.25], ['Размер ≈ 2', K.dvo + 0.15]] as const;
        return <>
          <Glass x={130} y={250} w={820} h={262} op={op} style={{transform: `translateY(${(1 - eo(t, S.breast + 0.15, 0.6)) * 40}px)`}}>
            <div style={{padding: '22px 34px'}}>
              <Tag text="ПЛАН КОРРЕКЦИИ · ГРУДЬ" />
              {rows.map(([txt, a], i) => (
                <div key={i} style={{display: 'flex', alignItems: 'center', gap: 20, marginTop: 14, opacity: eo(t, S.breast + 0.35 + i * 0.12, 0.4), transform: `translateX(${(1 - eo(t, S.breast + 0.35 + i * 0.12, 0.5)) * 30}px)`}}>
                  <Check t={t} a={a} s={42} />
                  <div style={{fontFamily: MONT, fontWeight: 500, fontSize: 30, color: WHITE}}>{txt}</div>
                </div>
              ))}
            </div>
          </Glass>
          <Cursor t={t} op={op} path={[{t: S.breast + 0.3, x: 900, y: 700}, {t: K.tobr + 0.45, x: 186, y: 352, click: true}, {t: K.umn + 0.25, x: 186, y: 410, click: true}, {t: K.dvo + 0.15, x: 186, y: 468, click: true}, {t: S.wide, x: 600, y: 620}]} />
        </>;
      })()}

      {/* --- wide: «НО ХУДЕТЬ ОНА НЕ ХОЧЕТ!» */}
      {vis(S.wide, S.close, 0) && (
        <Glass x={90} y={1100} w={900} h={240} op={win(t, K.hud - 0.75, S.close + 0.15, 0.35, 0.35)}>
          <div style={{padding: '30px 44px'}}>
            <Words t={t} a={K.hud - 0.55} text="НО ХУДЕТЬ ОНА" size={88} stagger={0.1} />
            <Words t={t} a={K.hud - 0.2} text="*НЕ* *ХОЧЕТ!*" size={88} stagger={0.12} />
            <div style={{height: 6, borderRadius: 3, background: PINK, width: 320 * io(t, K.hud + 0.15, 0.45), marginTop: 6}} />
          </div>
        </Glass>
      )}

      {/* --- close: her wish, as a setting switched on */}
      {vis(S.close, S.decide, 0) && (() => {
        const op = win(t, S.close + 0.2, S.decide + 0.1, 0.4, 0.3); const a = S.close + 1.15; const ex = eo(t, a + 0.3, 0.5);
        return <>
          <Glass x={110} y={1060} w={860} h={lerp(160, 230, ex)} op={op} style={{transform: `translateY(${(1 - eo(t, S.close + 0.2, 0.6)) * 50}px)`}}>
            <div style={{padding: '24px 34px'}}>
              <Tag text="ЗАПРОС ПАЦИЕНТКИ" />
              <div style={{display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginTop: 16}}>
                <div style={{fontFamily: MONT, fontWeight: 500, fontSize: 32, color: WHITE}}>Сохранить пышные формы</div>
                <Toggle t={t} a={a} />
              </div>
              <div style={{fontFamily: MONT, fontWeight: 400, fontSize: 26, color: PINK, marginTop: 16, opacity: ex}}>Учитываем при планировании</div>
            </div>
          </Glass>
          <Cursor t={t} op={op} path={[{t: S.close + 0.3, x: 620, y: 1440}, {t: a, x: 880, y: 1150, click: true}, {t: S.decide, x: 760, y: 1400}]} />
        </>;
      })()}

      {/* --- decide: «ВСЁ ЗА ОДИН РАЗ ДЕЛАТЬ НЕ БУДЕМ» */}
      {vis(S.decide, S.split, 0) && (
        <Glass x={90} y={290} w={900} h={250} op={win(t, S.decide + 0.15, S.split + 0.1, 0.4, 0.35)}>
          <div style={{padding: '30px 44px'}}>
            <Tag text="РЕШЕНИЕ ХИРУРГА" />
            <Words t={t} a={S.decide + 0.35} text="ВСЁ ЗА ОДИН РАЗ" size={82} stagger={0.08} />
            <Words t={t} a={S.decide + 0.75} text="*ДЕЛАТЬ* *НЕ* *БУДЕМ*" size={82} stagger={0.09} />
          </div>
        </Glass>
      )}
      {vis(S.split, S.plan, 0) && (
        <div style={{position: 'absolute', left: 0, width: 1080, top: 330, opacity: win(t, S.split + 0.1, S.plan + 0.1, 0.3, 0.3)}}>
          <Words t={t} a={K.dva - 0.1} text="ДВА *ЭТАПА*" size={100} align="center" />
        </div>
      )}

      {/* --- plan: a document with the two stages filling in */}
      {vis(S.plan, S.final, 0) && (() => {
        const op = win(t, S.plan, S.final + 0.1, 0.45, 0.35); const g = eo(t, S.plan, 0.7);
        const chip = (txt: string, a: number) => { const s = spr(t, a, 12); return s > 0.01 ? <div style={{transform: `scale(${lerp(0.5, 1, s)})`, opacity: clamp(s * 2), padding: '8px 22px', borderRadius: 999,
          background: 'rgba(233,197,193,0.95)', color: NAVY, fontFamily: MONT, fontWeight: 600, fontSize: 25}}>{txt}</div> : null; };
        const tile = (n: string, a: number, light = false) => { const s = spr(t, a, 11); return <div style={{width: 64, height: 64, borderRadius: 17, flexShrink: 0, display: 'flex', alignItems: 'center', justifyContent: 'center',
          background: light ? 'rgba(255,255,255,0.92)' : 'linear-gradient(145deg,#f1dcbc,#c9a777)', color: NAVY, fontFamily: BEBAS, fontSize: 50, transform: `scale(${lerp(0.3, 1, s)}) rotate(${(1 - s) * -25}deg)`,
          boxShadow: '0 10px 20px rgba(0,5,20,0.35), inset 0 2px 0 rgba(255,255,255,0.6), inset 0 -4px 0 rgba(0,0,0,0.15)'}}>{n}</div>; };
        return <>
          <Glass x={80} y={1180} w={780} h={232} op={op} style={{transform: `perspective(1400px) rotateX(${(1 - g) * 18}deg) translateY(${(1 - g) * 60}px)`}}>
            <div style={{padding: '18px 28px'}}>
              <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center'}}><Tag text="ПЛАН ОПЕРАЦИИ" /><Tag text="ПРЕДВАРИТЕЛЬНО" color="rgba(255,255,255,0.55)" /></div>
              <div style={{display: 'flex', alignItems: 'center', gap: 20, marginTop: 18}}>{tile('1', S.plan + 0.2)}<div style={{fontFamily: MONT, fontWeight: 500, fontSize: 28, color: WHITE, width: 100}}>этап</div>{chip('грудь', K.gr1 - 0.1)}{chip('живот', K.zh1 - 0.1)}</div>
              <div style={{display: 'flex', alignItems: 'center', gap: 20, marginTop: 16}}>{tile('2', S.plan + 0.35, true)}<div style={{fontFamily: MONT, fontWeight: 500, fontSize: 28, color: WHITE, width: 100}}>этап</div>{chip('липосакция бёдер', K.lipo - 0.05)}</div>
            </div>
          </Glass>
          <Cursor t={t} op={op} path={[{t: S.plan + 0.4, x: 760, y: 1380}, {t: K.gr1 - 0.1, x: 360, y: 1268, click: true}, {t: K.zh1 - 0.1, x: 500, y: 1268, click: true}, {t: K.lipo - 0.05, x: 420, y: 1348, click: true}, {t: S.final, x: 760, y: 1390}]} />
          <div style={{position: 'absolute', left: 80, width: 780, top: 1428, padding: '12px 22px', borderRadius: 18, background: 'rgba(0,12,40,0.7)', textAlign: 'left', fontFamily: MONT, fontWeight: 400, fontSize: 20, lineHeight: 1.35, color: 'rgba(255,255,255,0.85)', opacity: win(t, S.plan + 0.8, S.final, 0.5, 0.3)}}>
            Это предварительно озвученный план. Возможность и объём операции определяются после очного обследования.</div>
        </>;
      })()}

      {/* --- final question */}
      {t >= S.final - 0.1 && (
        <Glass x={80} y={1020} w={920} h={320} op={eo(t, S.final, 0.45)}>
        <div style={{padding: '28px 36px'}}>
          <Words t={t} a={S.final + 0.15} text="А ВЫ ДУМАЛИ, ЧТО ПЕРЕД ПЛАСТИКОЙ" size={62} stagger={0.07} />
          <Words t={t} a={S.final + 0.6} text="*ОБЯЗАТЕЛЬНО* НУЖНО *СНИЗИТЬ* *ВЕС?*" size={62} stagger={0.08} />
          <div style={{height: 6, borderRadius: 3, background: PINK, width: 420 * io(t, S.final + 1.3, 0.5), marginTop: 6}} />
          <div style={{fontFamily: MONT, fontWeight: 400, fontSize: 22, lineHeight: 1.35, color: 'rgba(255,255,255,0.8)', marginTop: 14, opacity: eo(t, S.final + 1.6, 0.5)}}>
            Решение зависит от состояния здоровья, рисков и возможностей безопасной коррекции.</div>
        </div>
        </Glass>
      )}

      <Captions t={t} />
      <Img src={staticFile('logo.png')} style={{position: 'absolute', left: 364, top: 1540, width: 420, opacity: 0.92, filter: 'brightness(0) invert(1)'}} />
    </AbsoluteFill>
  );
};
