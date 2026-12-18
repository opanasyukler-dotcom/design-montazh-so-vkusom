import React, {useEffect, useState} from 'react';
import {AbsoluteFill, Audio, Img, OffthreadVideo, Sequence, continueRender, delayRender, staticFile, useCurrentFrame} from 'remotion';
import {BEBAS, DUR, EV, FPS, LINES, MONT, NAVY, NAVY2, PINK, S, SRC, WHITE, at, clamp, eo, io, lerp, spr} from './lib';

/* The lift reel cut again after the reels the client likes (Drive «примеры», four reels), in the surgeon's brand:
   - a thin header of pills at the top (the liked reels' «ritochek · блогинг · контент»), a viewfinder with REC on the first seconds;
   - captions as short groups of 2–3 words, no plate, the key word on a pink marker (their blue box);
   - big Bebas headlines built word by word, with a thin italic Montserrat line laid across them (their script word);
   - a light full-screen card for the message: «через 3 года» underlined, a notification typing itself, a selection box on the words;
   - glass pills stacking in perspective for the surgeon's points, a node line «импланты → подтяжка», a wave path with numbered points;
   - ДО / ПОСЛЕ as two rounded video cards with thin lines and a star (the before/after showcase reel);
   - hard cuts and short b-roll runs; the end goes dark and the logo pops in the middle.
   Colours: navy #000c28, pink #e9c5c1, white. Fonts: Bebas (headlines), Montserrat (everything small). No music; dry clicks. */

const MONT_I = 'MontserratItalic';
const Fonts: React.FC = () => {
  const [h] = useState(() => delayRender('fonts'));
  useEffect(() => {
    const css = `@font-face{font-family:'${BEBAS}';src:url('${staticFile('fonts/bebas-neue-700-normal.woff')}') format('woff');}
      @font-face{font-family:'${MONT}';src:url('${staticFile('fonts/Montserrat-VariableFont_wght.ttf')}') format('truetype');font-weight:100 900;font-style:normal;}
      @font-face{font-family:'${MONT_I}';src:url('${staticFile('fonts/Montserrat-Italic-VariableFont_wght.ttf')}') format('truetype');font-weight:100 900;font-style:italic;}`;
    const st = document.createElement('style'); st.innerHTML = css; document.head.appendChild(st);
    Promise.all([document.fonts.load(`80px ${BEBAS}`), document.fonts.load(`300 40px ${MONT}`), document.fonts.load(`600 40px ${MONT}`),
      document.fonts.load(`italic 300 40px ${MONT_I}`)]).then(() => continueRender(h));
  }, []);
  return null;
};

const LIGHT = '#f6f1f0';
/** the reel time a caption word is said (first time after `after`) */
const kw = (word: string, after = 0) => {
  for (const l of LINES) { const ws = l.text.split(' '); for (let j = 0; j < ws.length; j++) {
    const w = l.w?.[j] ?? l.t; if (w >= after - 0.01 && ws[j].toLowerCase().replace(/[,.?!«»]/g, '').startsWith(word)) return w; } }
  return NaN;
};

/* ------------------------------------------------------------------ clips */
const Clip: React.FC<{file: string; a: number; from: number; style?: React.CSSProperties}> = ({file, a, from, style}) => (
  <Sequence from={Math.round(a * FPS)} layout="none">
    <OffthreadVideo src={staticFile(file)} muted startFrom={Math.max(0, Math.round(from * FPS))} style={{position: 'absolute', width: 1080, height: 1920, ...style}} />
  </Sequence>
);
const Sync: React.FC<{file: string; a: number; s: number; style?: React.CSSProperties}> = ({file, a, s, style}) => <Clip file={file} a={a} from={s - SRC[file]} style={style} />;

const ORDER = Object.entries(S).sort((a, b) => a[1] - b[1]);
const end = (name: string) => { const i = ORDER.findIndex(([n]) => n === name); return i + 1 < ORDER.length ? ORDER[i + 1][1] : DUR; };
/** hard cuts (as in the liked reels); 'pop' = a quick defocus-in for the light card and the cards */
const Scene: React.FC<{t: number; a: number; b: number; pop?: boolean; children: React.ReactNode}> = ({t, a, b, pop, children}) => {
  if (t < a || t >= b) return null;
  const q = eo(t, a, 0.3);
  const st: React.CSSProperties = pop ? {transform: `scale(${lerp(1.08, 1, q)})`, filter: q < 1 ? `blur(${(1 - q) * 14}px)` : undefined} : {};
  return <AbsoluteFill style={st}><AbsoluteFill style={{transform: `scale(${lerp(1, 1.035, clamp((t - a) / Math.max(1, b - a)))})`}}>{children}</AbsoluteFill></AbsoluteFill>;
};

/* ------------------------------------------------------------------ the frame: header pills, viewfinder, logo */
const GlassPill: React.FC<{text: string; pink?: boolean; size?: number}> = ({text, pink, size = 22}) => (
  <div style={{padding: `${size * 0.42}px ${size * 0.95}px`, borderRadius: 999, fontFamily: MONT, fontWeight: 500, fontSize: size, color: pink ? NAVY : WHITE,
    background: pink ? PINK : 'rgba(255,255,255,0.14)', border: `1px solid ${pink ? PINK : 'rgba(255,255,255,0.32)'}`, backdropFilter: 'blur(10px)',
    WebkitBackdropFilter: 'blur(10px)', whiteSpace: 'nowrap', boxShadow: '0 6px 18px rgba(0,5,20,0.18)'}}>{text}</div>
);
const Header: React.FC<{t: number; o: number}> = ({t, o}) => o <= 0 ? null : (
  <div style={{position: 'absolute', left: 72, right: 72, top: 252, display: 'flex', justifyContent: 'space-between', opacity: o * clamp(eo(t, 0.05, 0.4))}}>
    <GlassPill text="анна тваури" pink />
    <div style={{display: 'flex', gap: 10}}><GlassPill text="пластика груди" /><GlassPill text="тело" /><GlassPill text="до / после" /></div>
  </div>
);
const Viewfinder: React.FC<{t: number}> = ({t}) => {
  const o = 1 - io(t, 2.4, 0.3); if (o <= 0) return null;
  const c = (x: number, y: number, sx: number, sy: number) => (
    <div style={{position: 'absolute', left: x, top: y, width: 46, height: 46, borderLeft: sx > 0 ? '3px solid white' : undefined, borderRight: sx < 0 ? '3px solid white' : undefined,
      borderTop: sy > 0 ? '3px solid white' : undefined, borderBottom: sy < 0 ? '3px solid white' : undefined, transform: `translate(${sx < 0 ? -46 : 0}px, ${sy < 0 ? -46 : 0}px)`}} />
  );
  const blink = Math.floor(t * 2) % 2 === 0;
  return (
    <AbsoluteFill style={{opacity: o * 0.9}}>
      {c(90, 330, 1, 1)}{c(990, 330, -1, 1)}{c(90, 1330, 1, -1)}{c(990, 1330, -1, -1)}
      <div style={{position: 'absolute', left: 150, top: 346, display: 'flex', alignItems: 'center', gap: 10, fontFamily: MONT, fontWeight: 600, fontSize: 24, color: WHITE, letterSpacing: 2}}>
        <div style={{width: 14, height: 14, borderRadius: 7, background: PINK, opacity: blink ? 1 : 0.25}} />REC</div>
    </AbsoluteFill>
  );
};

/* ------------------------------------------------------------------ captions: 2–3 words at a time, no plate; key words on a pink marker */
const KEY = new Set(['денег', 'грудь', 'операцию', 'сообщение', 'асимметрия', 'подтяжка', 'результат', 'устраивает', 'любимой', 'бойтесь', 'замечательно', 'спасибо', '3']);
type Chunk = {t: number; e: number; words: string[]; ws: number[]};
const CHUNKS: Chunk[] = (() => {
  const out: Chunk[] = [];
  LINES.forEach((l, li) => {
    const words = l.text.split(' '); const ws = words.map((_, j) => l.w?.[j] ?? l.t + (j / words.length) * (l.e - l.t));
    let cur: Chunk | null = null;
    words.forEach((w, j) => {
      const len = cur ? cur.words.join(' ').length + 1 + w.length : 0;
      if (!cur || cur.words.length >= 3 || len > 22) { if (cur) out.push(cur); cur = {t: ws[j], e: 0, words: [], ws: []}; }
      cur.words.push(w); cur.ws.push(ws[j]);
    });
    if (cur) out.push(cur);
  });
  out.forEach((c, i) => { c.e = i + 1 < out.length ? Math.min(out[i + 1].t, c.ws[c.ws.length - 1] + 1.6) : c.t + 2; });
  return out;
})();
const LEAD = 0.2;
const Captions: React.FC<{t: number; dark: boolean; y?: number}> = ({t, dark, y = 1440}) => {
  const c = CHUNKS.find((k) => t >= k.t - LEAD && t < k.e - LEAD); if (!c) return null;
  const p = eo(t, c.t - LEAD, 0.18);
  return (
    <div style={{position: 'absolute', left: 90, width: 900, top: y, transform: `translateY(${-50 + (1 - p) * 14}%)`, opacity: p, display: 'flex', justifyContent: 'center',
      flexWrap: 'wrap', columnGap: 12}}>
      {c.words.map((w, j) => {
        const clean = w.toLowerCase().replace(/[,.?!«»]/g, ''); const key = KEY.has(clean); const m = key ? eo(t, c.ws[j] - LEAD, 0.25) : 0;
        return (
          <span key={j} style={{position: 'relative', fontFamily: MONT, fontWeight: 500, fontSize: 42, color: key && m > 0.5 ? NAVY : dark ? NAVY : WHITE, padding: '0 6px',
            textShadow: dark || (key && m > 0.5) ? 'none' : '0 2px 14px rgba(0,5,20,0.75)'}}>
            {key && <span style={{position: 'absolute', left: 0, top: 4, bottom: 0, width: `${m * 100}%`, background: PINK, borderRadius: 6, zIndex: -1}} />}
            <span style={{position: 'relative'}}>{w}</span>
          </span>
        );
      })}
    </div>
  );
};

/* ------------------------------------------------------------------ headlines: Bebas built word by word, a thin italic line across */
const Build: React.FC<{t: number; a: number; text: string; size: number; color?: string; stagger?: number; track?: boolean}> = ({t, a, text, size, color = WHITE, stagger = 0.12, track}) => (
  <div style={{display: 'flex', flexWrap: 'wrap', justifyContent: 'inherit', columnGap: size * 0.2, lineHeight: 0.9}}>
    {text.split(' ').map((w, i) => {
      const p = eo(t, a + i * stagger, 0.45);
      return <div key={i} style={{fontFamily: BEBAS, fontSize: size, color: w.startsWith('*') ? PINK : color, opacity: clamp(p * 2), whiteSpace: 'nowrap',
        letterSpacing: track ? lerp(size * 0.35, 0, p) : 0, filter: p < 1 ? `blur(${(1 - p) * 6}px)` : undefined, transform: `translateY(${(1 - p) * 18}px)`,
        textShadow: color === WHITE ? '0 8px 30px rgba(0,5,20,0.45)' : 'none'}}>{w.replace(/\*/g, '')}</div>;
    })}
  </div>
);
const Script: React.FC<{t: number; a: number; text: string; size?: number; color?: string; rot?: number; style?: React.CSSProperties}> = ({t, a, text, size = 54, color = PINK, rot = -6, style}) => {
  const p = eo(t, a, 0.6);
  return <div style={{fontFamily: MONT_I, fontStyle: 'italic', fontWeight: 400, fontSize: size, color, whiteSpace: 'nowrap', transform: `rotate(${rot}deg)`,
    clipPath: `inset(-20% ${(1 - p) * 100}% -20% 0)`, textShadow: color === NAVY ? 'none' : '0 2px 6px rgba(0,5,20,0.6), 0 4px 22px rgba(0,5,20,0.6)', ...style}}>{text}</div>;
};
const Head: React.FC<{t: number; a: number; b: number; align?: 'left' | 'right' | 'center'; y?: number; children: React.ReactNode}> = ({t, a, b, align = 'left', y = 1340, children}) => {
  if (t < a - 0.05 || t >= b) return null;
  return <div style={{position: 'absolute', left: 72, width: 936, bottom: 1920 - y, display: 'flex', flexDirection: 'column', alignItems: align === 'left' ? 'flex-start' : align === 'right' ? 'flex-end' : 'center',
    justifyContent: align === 'left' ? 'flex-start' : align === 'right' ? 'flex-end' : 'center', textAlign: align, opacity: 1 - io(t, b - 0.2, 0.2)}}>{children}</div>;
};

/* ------------------------------------------------------------------ the message, on a light card */
const Notification: React.FC<{t: number; a: number}> = ({t, a}) => {
  if (t < a - 0.05) return null;
  const s = spr(t, a, 13, 0.8, 160); const msg = 'Здравствуйте! Напоминаем вам об Анне Романовне и об операции';
  const n = Math.floor(clamp((t - a - 0.25) / 1.2) * msg.length); const cur = n < msg.length && Math.floor(t * 3) % 2 === 0;
  return (
    <div style={{position: 'absolute', left: 100, width: 880, top: 930, transform: `translateY(${(1 - s) * -120}px) scale(${lerp(0.92, 1, s)})`, opacity: clamp(s * 2),
      padding: '28px 32px', borderRadius: 34, background: WHITE, boxShadow: '0 24px 60px rgba(0,12,40,0.16), 0 2px 6px rgba(0,12,40,0.08)'}}>
      <div style={{display: 'flex', alignItems: 'center', gap: 18}}>
        <div style={{width: 64, height: 64, borderRadius: 16, background: NAVY, display: 'flex', alignItems: 'center', justifyContent: 'center', overflow: 'hidden'}}>
          <Img src={staticFile('logo.png')} style={{width: 50, height: 50, objectFit: 'cover', objectPosition: '0% 50%', filter: 'brightness(0) invert(1)'}} /></div>
        <div style={{flex: 1, display: 'flex', justifyContent: 'space-between', fontFamily: MONT, fontWeight: 600, fontSize: 30, color: NAVY}}>Администратор клиники
          <span style={{fontWeight: 400, fontSize: 24, color: 'rgba(0,12,40,0.45)'}}>сейчас</span></div>
      </div>
      <div style={{fontFamily: MONT, fontWeight: 400, fontSize: 32, lineHeight: 1.35, color: NAVY, marginTop: 14, minHeight: 86}}>{msg.slice(0, n)}{cur ? '|' : ''}</div>
    </div>
  );
};
const Selection: React.FC<{t: number; a: number; text: string; y: number}> = ({t, a, text, y}) => {
  if (t < a - 0.05) return null;
  const p = eo(t, a, 0.35), box = eo(t, a + 0.35, 0.35), cx = lerp(900, 0, eo(t, a, 0.6));
  return (
    <div style={{position: 'absolute', left: 0, width: 1080, top: y, display: 'flex', justifyContent: 'center', opacity: clamp(p * 2)}}>
      <div style={{position: 'relative', fontFamily: BEBAS, fontSize: 120, color: NAVY, lineHeight: 1, padding: '6px 18px 0'}}>
        {text}
        <div style={{position: 'absolute', inset: 0, border: `3px solid ${PINK}`, background: `rgba(233,197,193,${0.35 * box})`, clipPath: `inset(0 ${(1 - box) * 100}% 0 0)`}} />
        {[[0, 0], [1, 0], [0, 1], [1, 1]].map(([x, yy], i) => <div key={i} style={{position: 'absolute', left: `calc(${x * 100}% - 7px)`, top: `calc(${yy * 100}% - 7px)`, width: 14, height: 14,
          background: WHITE, border: `3px solid ${PINK}`, opacity: box}} />)}
        <svg width={44} height={52} viewBox="0 0 22 26" style={{position: 'absolute', right: -40 + cx * 0, bottom: -44, transform: `translate(${cx}px, ${cx * 0.4}px)`}}>
          <path d="M2 2 L2 21 L7 16 L11 24 L14 23 L10 15 L17 15 Z" fill={NAVY} stroke={WHITE} strokeWidth={1.5} /></svg>
      </div>
    </div>
  );
};
const MessageCard: React.FC<{t: number}> = ({t}) => {
  const a = S.msg, y3 = kw('года', a), u = eo(t, y3 - 0.1 + 0.35, 0.5);
  return (
    <AbsoluteFill style={{background: LIGHT}}>
      <div style={{position: 'absolute', left: 0, width: 1080, top: 430, textAlign: 'center', fontFamily: MONT, fontWeight: 400, fontSize: 46, color: NAVY, opacity: eo(t, a + 0.25, 0.4)}}>но через</div>
      <div style={{position: 'absolute', left: 0, width: 1080, top: 500, display: 'flex', justifyContent: 'center'}}>
        <div style={{position: 'relative'}}>
          <Build t={t} a={y3 - 0.2} text="3 ГОДА" size={250} color={NAVY} stagger={0.1} />
          <div style={{position: 'absolute', left: 0, right: 0, bottom: 14, height: 10, borderRadius: 5, background: PINK, transform: `scaleX(${u})`, transformOrigin: '0% 50%'}} />
        </div>
      </div>
      <Notification t={t} a={EV.note} />
      <Selection t={t} a={EV.msg_head} text="ОДНО СООБЩЕНИЕ" y={1250} />
    </AbsoluteFill>
  );
};

/* ------------------------------------------------------------------ the surgeon's points: glass pills stacking in perspective */
const GlassStack: React.FC<{t: number; items: {a: number; text: string}[]; b: number}> = ({t, items, b}) => {
  const vis = items.filter((it) => t >= it.a - 0.05); if (!vis.length || t >= b) return null;
  const o = 1 - io(t, b - 0.25, 0.25);
  return (
    // on the surgeon's side (right), never over the patient
    <div style={{position: 'absolute', right: 72, top: 800, width: 560, perspective: 900, opacity: o}}>
      <div style={{display: 'flex', flexDirection: 'column', gap: 12, transform: 'rotateX(16deg) rotateZ(4deg)', transformOrigin: '50% 0%'}}>
        {vis.map((it, i) => {
          const s = spr(t, it.a, 12, 0.8, 170);
          return <div key={i} style={{padding: '16px 34px', borderRadius: 999, fontFamily: MONT, fontWeight: 500, fontStyle: 'normal', fontSize: 34, color: NAVY, textAlign: 'center',
            background: 'linear-gradient(180deg, rgba(255,255,255,0.92), rgba(233,197,193,0.86))', border: '1.5px solid rgba(255,255,255,0.9)',
            boxShadow: '0 14px 30px rgba(0,5,20,0.35), inset 0 2px 0 rgba(255,255,255,0.9)', transform: `translateY(${(1 - s) * 60}px) scale(${lerp(0.8, 1, s)})`,
            opacity: clamp(s * 2)}}>{it.text}</div>;
        })}
      </div>
    </div>
  );
};

/** «импланты» struck out, a line to «только подтяжка» (the liked reel's node line) */
const Nodes: React.FC<{t: number; a: number; strike: number; b: number}> = ({t, a, strike, b}) => {
  if (t < a - 0.05 || t >= b) return null;
  const o = 1 - io(t, b - 0.25, 0.25), l = eo(t, a + 0.25, 0.45), k = eo(t, strike, 0.35);
  const pill = (x: number, text: string, pink: boolean, s: number, dim = 0) => (
    <div style={{position: 'absolute', left: x, top: 0, transform: `scale(${lerp(0.6, 1, s)})`, opacity: clamp(s * 2) * (1 - 0.3 * dim)}}>
      <div style={{position: 'relative'}}><GlassPill text={text} pink={pink} size={32} />
        {!pink && <div style={{position: 'absolute', left: -6, right: -6, top: '50%', height: 4, background: PINK, transform: `scaleX(${k})`, transformOrigin: '0% 50%', borderRadius: 2}} />}</div>
    </div>
  );
  return (
    <div style={{position: 'absolute', left: 0, top: 360, width: 1080, height: 80, opacity: o}}>
      <div style={{position: 'absolute', left: 345, top: 38, width: 300, height: 3, background: PINK, transform: `scaleX(${l})`, transformOrigin: '0% 50%'}} />
      {pill(110, 'импланты', false, spr(t, a, 12), k)}
      {pill(640, 'только подтяжка', true, spr(t, a + 0.5, 12))}
    </div>
  );
};

/** her way as a wave with numbered points */
const Wave: React.FC<{t: number; a: number; b: number}> = ({t, a, b}) => {
  if (t < a - 0.05 || t >= b) return null;
  const o = 1 - io(t, b - 0.3, 0.3), p = eo(t, a, 1.6);
  const pts = [[100, 120], [300, 40], [520, 130], [740, 40], [960, 110]], labels = ['консультация', '3 года', 'сообщение', 'операция', 'год спустя'];
  const d = 'M100 120 C 180 120, 220 40, 300 40 S 440 130, 520 130 S 660 40, 740 40 S 900 110, 960 110';
  return (
    <svg width={1080} height={240} style={{position: 'absolute', left: 0, top: 330, opacity: o, overflow: 'visible'}}>
      <path d={d} fill="none" stroke={PINK} strokeWidth={3} strokeDasharray={1200} strokeDashoffset={1200 * (1 - p)} />
      {pts.map(([x, y], i) => {
        const s = spr(t, a + 0.32 * i, 12, 0.7, 200);
        return <g key={i} opacity={clamp(s * 2)} transform={`translate(${x},${y}) scale(${lerp(0.4, 1, s)})`}>
          <circle r={11} fill={i === 4 ? PINK : NAVY} stroke={PINK} strokeWidth={3} />
          <text y={-24} textAnchor="middle" fontFamily={MONT} fontWeight={600} fontSize={22} fill={WHITE} style={{textShadow: '0 2px 8px rgba(0,5,20,0.8)'}}>{`0${i + 1}`}</text>
          <text y={44} textAnchor="middle" fontFamily={MONT} fontWeight={500} fontSize={22} fill={WHITE} style={{textShadow: '0 2px 8px rgba(0,5,20,0.8)'}}>{labels[i]}</text>
        </g>;
      })}
    </svg>
  );
};

/* ------------------------------------------------------------------ ДО / ПОСЛЕ as two rounded video cards (the showcase reel) */
const Star: React.FC<{x: number; y: number; s: number; o: number}> = ({x, y, s, o}) => (
  <svg width={s} height={s} viewBox="-10 -10 20 20" style={{position: 'absolute', left: x - s / 2, top: y - s / 2, opacity: o}}>
    <path d="M0 -10 C 1 -2, 2 -1, 10 0 C 2 1, 1 2, 0 10 C -1 2, -2 1, -10 0 C -2 -1, -1 -2, 0 -10 Z" fill={PINK} /></svg>
);
const Cards: React.FC<{t: number}> = ({t}) => {
  const a = S.ask, s1 = spr(t, a, 13, 0.8, 140), s2 = spr(t, EV.ask2, 13, 0.8, 140), ln = eo(t, a, 0.9);
  const card = (x: number, y: number, w: number, s: number, file: string, from: number, sync: boolean, z: number) => (
    <div style={{position: 'absolute', left: x, top: y, width: w, height: w * 16 / 9, borderRadius: 34, overflow: 'hidden', zIndex: z,
      boxShadow: '0 30px 70px rgba(0,0,0,0.55)', border: `2px solid rgba(233,197,193,0.6)`, transform: `translateY(${(1 - s) * 80}px) scale(${lerp(0.85, 1, s)})`, opacity: clamp(s * 2)}}>
      <div style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 1920, transform: `scale(${w / 1080})`, transformOrigin: '0 0'}}>
        {sync ? <Sync file={file} a={at('IMG_5100', 17.7)} s={17.7} /> : <Clip file={file} a={a} from={from} />}
      </div>
    </div>
  );
  return (
    <AbsoluteFill style={{background: `radial-gradient(110% 70% at 50% 40%, ${NAVY2} 0%, ${NAVY} 70%)`}}>
      <svg width={1080} height={1920} style={{position: 'absolute', inset: 0, opacity: 0.55}}>
        <path d="M-60 520 C 300 300, 760 300, 1140 140" fill="none" stroke={PINK} strokeWidth={1.6} strokeDasharray={1400} strokeDashoffset={1400 * (1 - ln)} />
        <path d="M-40 1700 C 260 1420, 420 1500, 520 1900" fill="none" stroke={PINK} strokeWidth={1.6} strokeDasharray={1000} strokeDashoffset={1000 * (1 - ln)} />
        <path d="M1120 900 C 900 1000, 980 1400, 1120 1500" fill="none" stroke={PINK} strokeWidth={1.6} strokeDasharray={900} strokeDashoffset={900 * (1 - ln)} />
      </svg>
      <Star x={680} y={300} s={56 * s1} o={s1} />
      <div style={{position: 'absolute', left: 500, top: 330, fontFamily: BEBAS, fontSize: 96, color: PINK, opacity: clamp(s1 * 2), letterSpacing: 4}}>ПОСЛЕ</div>
      {card(480, 440, 500, s1, 'v5100.mp4', 0, true, 1)}
      <div style={{position: 'absolute', left: 110, top: 610, fontFamily: BEBAS, fontSize: 96, color: WHITE, opacity: clamp(s2 * 2), letterSpacing: 4}}>ДО</div>
      {card(100, 720, 400, s2, 'v9641.mp4', 3.0, false, 2)}
    </AbsoluteFill>
  );
};

/* ------------------------------------------------------------------ collages (the clinic's, as they are) */
const Tag: React.FC<{t: number; a: number; text: string; y: number}> = ({t, a, text, y}) => {
  const s = spr(t, a, 12, 0.7, 180);
  return <div style={{position: 'absolute', left: 72, top: y, padding: '6px 30px 2px', borderRadius: 40, background: PINK, fontFamily: BEBAS, fontSize: 56, lineHeight: 1.05, color: NAVY,
    opacity: clamp(s * 2), transform: `scale(${lerp(0.6, 1, s)})`, transformOrigin: '0% 50%'}}>{text}</div>;
};
const Collage: React.FC<{t: number; a: number; v: string}> = ({t, a, v}) => (
  <AbsoluteFill style={{background: '#000'}}>
    <Img src={staticFile(`col_${v}.png`)} style={{position: 'absolute', width: 1080, height: 1920}} />
    <Tag t={t} a={a + 0.2} text="ПОСЛЕ" y={262} />
    <Tag t={t} a={a + 0.45} text="ДО" y={1222} />
  </AbsoluteFill>
);

/* ------------------------------------------------------------------ the end: dark, the logo pops in the middle */
const EndCard: React.FC<{t: number}> = ({t}) => {
  const a = S.last, dark = eo(t, a + 0.1, 0.4), s = spr(t, EV.logo, 10, 0.7, 170), ring = clamp((t - EV.logo) / 0.8);
  return (
    <AbsoluteFill>
      <Collage t={t} a={a} v="front" />
      <AbsoluteFill style={{background: NAVY, opacity: 0.86 * dark}} />
      <div style={{position: 'absolute', left: 540, top: 700, width: 0, height: 0}}>
        <div style={{position: 'absolute', left: -230 * (1 + ring * 0.5), top: -230 * (1 + ring * 0.5), width: 460 * (1 + ring * 0.5), height: 460 * (1 + ring * 0.5),
          borderRadius: '50%', border: `2px solid ${PINK}`, opacity: (1 - ring) * 0.7 * clamp(s * 3)}} />
        <Img src={staticFile('logo.png')} style={{position: 'absolute', left: -210, top: -60, width: 420, filter: 'brightness(0) invert(1)', transform: `scale(${lerp(0.4, 1, s)})`, opacity: clamp(s * 2)}} />
      </div>
      <div style={{position: 'absolute', left: 72, width: 936, top: 900, display: 'flex', flexDirection: 'column', alignItems: 'center', textAlign: 'center', justifyContent: 'center'}}>
        <Build t={t} a={a + 1.0} text="А ВЫ КАК ДОЛГО ОТКЛАДЫВАЕТЕ" size={78} stagger={0.08} />
        <Script t={t} a={a + 1.5} text="то, чего хотите" size={44} rot={-4} />
        <Build t={t} a={a + 1.9} text="*ДЛЯ СЕБЯ?*" size={120} />
      </div>
    </AbsoluteFill>
  );
};

/* ------------------------------------------------------------------ the reel */
export const Style: React.FC = () => {
  const t = useCurrentFrame() / FPS;
  const light = t >= S.msg && t < S.prep, endc = t >= S.last;
  return (
    <AbsoluteFill style={{background: NAVY}}>
      <Fonts />
      <Audio src={staticFile('audio_style.wav')} />

      {/* hook: her voice over the marking, a viewfinder, the headline built word by word */}
      <Scene t={t} a={0} b={S.recog}><Clip file="v9642.mp4" a={0} from={13.2} /></Scene>
      {/* recognising herself: the before video in an arch, then the marking again */}
      <Scene t={t} a={S.recog} b={EV.recog2} pop>
        <AbsoluteFill style={{background: `radial-gradient(110% 70% at 50% 40%, ${NAVY2} 0%, ${NAVY} 70%)`}} />
        {/* the whole frame inside the arch, nothing of her body cut away */}
        <div style={{position: 'absolute', left: 240, top: 330, width: 600, height: 1067, borderRadius: '300px 300px 40px 40px', overflow: 'hidden', border: `2px solid ${PINK}`,
          boxShadow: '0 30px 80px rgba(0,0,0,0.5)'}}>
          <div style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 1920, transform: `scale(${600 / 1080})`, transformOrigin: '0 0'}}><Clip file="v9641.mp4" a={S.recog} from={2.6} /></div>
        </div>
      </Scene>
      <Scene t={t} a={EV.recog2} b={S.msg}><Clip file="v9642.mp4" a={EV.recog2} from={21.0} /></Scene>
      {/* the message on a light card */}
      <Scene t={t} a={S.msg} b={S.prep} pop><MessageCard t={t} /></Scene>
      {/* she decides: three short b-roll cuts */}
      <Scene t={t} a={S.prep} b={EV.prep2}><Clip file="v5093.mp4" a={S.prep} from={4.0} /></Scene>
      <Scene t={t} a={EV.prep2} b={EV.prep3}><Clip file="v5093.mp4" a={EV.prep2} from={10.0} /></Scene>
      <Scene t={t} a={EV.prep3} b={S.med}><Clip file="v5093.mp4" a={EV.prep3} from={16.0} /></Scene>
      {/* the surgeon on the chest, the operating room, the check-up */}
      <Scene t={t} a={S.med} b={S.or}><Sync file="v9642.mp4" a={at('IMG_9642', 0.2)} s={0.2} /></Scene>
      <Scene t={t} a={S.or} b={Math.max(S.year, at('IMG_5100', 0.1))}><Sync file="v9659.mp4" a={at('IMG_9659', 13.1)} s={13.1} /></Scene>
      <Scene t={t} a={Math.max(S.year, at('IMG_5100', 0.1))} b={S.ask}><Sync file="v5100.mp4" a={at('IMG_5100', 0.1)} s={0.1} /></Scene>
      <Scene t={t} a={S.ask} b={S.col1} pop><Cards t={t} /></Scene>
      <Scene t={t} a={S.col1} b={S.col2}><Collage t={t} a={S.col1} v="front" /></Scene>
      <Scene t={t} a={S.col2} b={S.col3}><Collage t={t} a={S.col2} v="q" /></Scene>
      <Scene t={t} a={S.col3} b={S.fin}><Collage t={t} a={S.col3} v="side" /></Scene>
      <Scene t={t} a={S.fin} b={S.last}><Clip file="v5100.mp4" a={S.fin} from={49.5} /></Scene>
      <Scene t={t} a={S.last} b={DUR + 1}><EndCard t={t} /></Scene>

      <Header t={t} o={light || endc || (t >= S.ask && t < S.fin) ? 0 : 1} />
      <Viewfinder t={t} />

      {/* ---------------- headlines */}
      <Head t={t} a={0.3} b={S.recog} align="center">
        <Build t={t} a={0.3} text="3 ГОДА" size={190} track />
        <Build t={t} a={EV.h_word2} text="ОТКЛАДЫВАЛА ОПЕРАЦИЮ" size={92} stagger={0.1} />
        <Script t={t} a={EV.h_script} text="потому что жалко денег на себя" size={46} rot={-3} style={{marginTop: 18}} />
      </Head>
      <Head t={t} a={S.recog + 0.35} b={S.msg} align="center" y={300 + 1060 + 40 > 1340 ? 1340 : 1340}>
        <Script t={t} a={S.recog + 0.35} text="// знакомо?" size={64} color={WHITE} rot={0} />
        <Build t={t} a={S.recog + 0.8} text="НА ВСЁ ЕСТЬ ДЕНЬГИ," size={80} stagger={0.08} />
        <Build t={t} a={S.recog + 1.3} text="КРОМЕ *СЕБЯ*" size={110} stagger={0.1} />
      </Head>
      <Head t={t} a={kw('всё-таки', S.prep) - 0.2} b={S.med} align="left">
        <Script t={t} a={kw('всё-таки', S.prep) - 0.2} text="и всё-таки" size={58} />
        <Build t={t} a={kw('всё-таки', S.prep)} text="РЕШИЛАСЬ" size={170} track />
      </Head>
      <GlassStack t={t} b={S.or} items={[{a: EV.slozh, text: 'сложная грудь'}, {a: EV.pill1, text: 'строение грудной клетки'}, {a: EV.pill2, text: 'асимметрия'}]} />
      <Nodes t={t} a={EV.nodes} strike={EV.strike} b={S.year} />
      <Head t={t} a={EV.or_head + 1.4} b={S.year} align="left">
        <Script t={t} a={EV.or_head + 1.4} text="свой объём," size={52} />
        <Build t={t} a={EV.or_head + 1.7} text="ТОЛЬКО ПОДТЯЖКА" size={110} stagger={0.1} />
      </Head>
      <Wave t={t} a={EV.wave} b={EV.year_head - 0.2} />
      <Head t={t} a={EV.year_head} b={S.ask} align="right">
        <Build t={t} a={EV.year_head} text="А ВОТ ЧТО ПОЛУЧИЛОСЬ" size={92} stagger={0.08} />
        <Script t={t} a={EV.year_head + 0.6} text="через год, без имплантов" size={48} />
      </Head>
      <Head t={t} a={S.col1 + 0.4} b={S.fin} align="center" y={960 + 70}>
        <Script t={t} a={S.col1 + 0.4} text="подтяжка" size={54} color={WHITE} rot={-3} />
        <Build t={t} a={S.col1 + 0.7} text="*БЕЗ УВЕЛИЧЕНИЯ*" size={100} stagger={0.1} />
      </Head>
      <Head t={t} a={S.fin + 0.3} b={EV.boites - 0.2} align="left">
        <Script t={t} a={S.fin + 0.3} text="её совет:" size={52} />
        <Build t={t} a={S.fin + 0.6} text="НЕ ЭКОНОМЬТЕ НА *СЕБЕ*" size={100} stagger={0.1} />
      </Head>
      <Head t={t} a={EV.boites - 0.2} b={S.last} align="left">
        <Build t={t} a={EV.boites - 0.2} text="НИЧЕГО НЕ *БОЙТЕСЬ*" size={120} stagger={0.1} />
      </Head>

      {!endc && <Captions t={t} dark={light} />}
      {!endc && <Img src={staticFile('logo.png')} style={{position: 'absolute', left: 390, top: 1545, width: 300, opacity: 0.92, filter: light ? 'brightness(0)' : 'brightness(0) invert(1)'}} />}
    </AbsoluteFill>
  );
};
