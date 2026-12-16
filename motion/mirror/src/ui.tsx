import React from 'react';
import {BEBAS, MONT, NAVY, PINK, WHITE, CHAMP, clamp, eo, io, spr, lerp} from './lib';

/** a glass card: frosted, a light rim, a soft shadow, a little thickness at the bottom edge */
export const Glass: React.FC<{x: number; y: number; w: number; h: number; r?: number; op?: number; tint?: string; style?: React.CSSProperties; children?: React.ReactNode}> =
  ({x, y, w, h, r = 34, op = 1, tint = 'rgba(10,27,68,0.58)', style, children}) => (
  <div style={{position: 'absolute', left: x, top: y, width: w, height: h, borderRadius: r, opacity: op, background: tint,
    backdropFilter: 'blur(22px) saturate(1.3)', WebkitBackdropFilter: 'blur(22px) saturate(1.3)',
    border: '1.5px solid rgba(255,255,255,0.28)', boxShadow: '0 30px 60px rgba(0,5,20,0.35), inset 0 1px 0 rgba(255,255,255,0.35), inset 0 -6px 0 rgba(0,5,20,0.25)',
    overflow: 'hidden', ...style}}>
    <div style={{position: 'absolute', inset: 0, background: 'linear-gradient(160deg, rgba(255,255,255,0.18) 0%, rgba(255,255,255,0) 40%)', pointerEvents: 'none'}} />
    {children}
  </div>
);

/** a line revealed through a mask: it rises into place */
export const MaskLine: React.FC<{t: number; a: number; d?: number; style?: React.CSSProperties; children: React.ReactNode}> = ({t, a, d = 0.55, style, children}) => {
  const p = eo(t, a, d);
  return (
    <div style={{overflow: 'hidden', ...style}}>
      <div style={{transform: `translateY(${(1 - p) * 105}%)`, opacity: clamp(p * 3)}}>{children}</div>
    </div>
  );
};

/** words one after another through masks; *word* = pink */
export const Words: React.FC<{t: number; a: number; text: string; size: number; stagger?: number; color?: string; font?: string; weight?: number; gap?: number; align?: 'left' | 'center'}> =
  ({t, a, text, size, stagger = 0.09, color = WHITE, font = BEBAS, weight = 400, gap = 0.25, align = 'left'}) => {
  const ws = text.split(' ');
  return (
    <div style={{display: 'flex', flexWrap: 'wrap', justifyContent: align === 'center' ? 'center' : 'flex-start', columnGap: size * gap, lineHeight: 0.98}}>
      {ws.map((w, i) => {
        const pink = w.startsWith('*'); const p = eo(t, a + i * stagger, 0.5);
        return (
          <div key={i} style={{overflow: 'hidden', paddingTop: size * 0.08}}>
            <div style={{fontFamily: font, fontWeight: weight, fontSize: size, color: pink ? PINK : color, transform: `translateY(${(1 - p) * 100}%)`, opacity: clamp(p * 2.5)}}>{w.replace(/\*/g, '')}</div>
          </div>
        );
      })}
    </div>
  );
};

/** a pill label that springs in */
export const Pill: React.FC<{t: number; a: number; text: string; x: number; y: number; light?: boolean; size?: number; anchor?: 'l' | 'c' | 'r'}> = ({t, a, text, x, y, light, size = 30, anchor = 'c'}) => {
  const s = spr(t, a, 12); if (s <= 0.001) return null;
  const tx = anchor === 'c' ? '-50%' : anchor === 'r' ? '-100%' : '0%';
  return (
    <div style={{position: 'absolute', left: x, top: y, transform: `translate(${tx},-50%) scale(${lerp(0.6, 1, s)})`, opacity: clamp(s * 2),
      padding: `${size * 0.42}px ${size * 0.9}px`, borderRadius: 999, fontFamily: MONT, fontWeight: 650, fontSize: size, letterSpacing: 1, whiteSpace: 'nowrap',
      color: light ? NAVY : WHITE, background: light ? 'rgba(255,255,255,0.88)' : 'rgba(0,12,40,0.78)', border: `1.5px solid ${light ? 'rgba(255,255,255,0.9)' : 'rgba(233,197,193,0.7)'}`,
      boxShadow: '0 12px 30px rgba(0,5,20,0.3)', backdropFilter: 'blur(10px)'}}>{text}</div>
  );
};

/** a checkbox whose tick draws itself */
export const Check: React.FC<{t: number; a: number; s?: number}> = ({t, a, s = 44}) => {
  const p = eo(t, a, 0.35), press = t >= a - 0.08 && t < a + 0.12 ? 0.86 : 1;
  return (
    <div style={{width: s, height: s, borderRadius: s * 0.28, border: `2.5px solid ${p > 0 ? PINK : 'rgba(255,255,255,0.55)'}`, background: p > 0 ? `rgba(233,197,193,${0.95 * p})` : 'transparent',
      transform: `scale(${press})`, display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0}}>
      <svg width={s * 0.7} height={s * 0.7} viewBox="0 0 24 24"><path d="M4 12.5l5 5L20 6.5" fill="none" stroke={NAVY} strokeWidth={3.2} strokeLinecap="round" strokeLinejoin="round"
        strokeDasharray={30} strokeDashoffset={30 * (1 - p)} /></svg>
    </div>
  );
};

/** a cursor gliding between points (eased, a slight arc), pressing on clicks */
export const Cursor: React.FC<{t: number; path: {t: number; x: number; y: number; click?: boolean}[]; op?: number}> = ({t, path, op = 1}) => {
  let x = path[0].x, y = path[0].y, press = 1;
  for (let i = 0; i < path.length - 1; i++) {
    const A = path[i], B = path[i + 1];
    if (t >= A.t && t < B.t) { const p = io(t, A.t, B.t - A.t); x = lerp(A.x, B.x, p); y = lerp(A.y, B.y, p) - Math.sin(p * Math.PI) * 40; }
    if (t >= B.t) { x = B.x; y = B.y; }
  }
  for (const P of path) if (P.click && t >= P.t && t < P.t + 0.16) press = 0.82;
  return (
    <svg style={{position: 'absolute', left: x - 6, top: y - 4, transform: `scale(${press})`, transformOrigin: '6px 4px', opacity: op, filter: 'drop-shadow(0 6px 10px rgba(0,5,20,0.35))'}} width={46} height={56} viewBox="0 0 23 28">
      <path d="M2 2 L2 22 L7.5 17 L11 25.5 L14.5 24 L11 15.8 L18.5 15.8 Z" fill={WHITE} stroke={NAVY} strokeWidth={1.6} strokeLinejoin="round" />
    </svg>
  );
};

/** a navy toggle switch */
export const Toggle: React.FC<{t: number; a: number}> = ({t, a}) => {
  const p = eo(t, a, 0.3);
  return (
    <div style={{width: 92, height: 52, borderRadius: 26, background: p > 0.5 ? PINK : 'rgba(255,255,255,0.22)', border: '1.5px solid rgba(255,255,255,0.4)', position: 'relative', flexShrink: 0}}>
      <div style={{position: 'absolute', top: 5, left: lerp(6, 46, p), width: 40, height: 40, borderRadius: 20, background: p > 0.5 ? NAVY : WHITE, boxShadow: '0 4px 10px rgba(0,0,0,0.25)'}} />
    </div>
  );
};

export const Tag: React.FC<{text: string; color?: string}> = ({text, color = PINK}) => (
  <div style={{fontFamily: MONT, fontWeight: 700, fontSize: 24, letterSpacing: 4, color}}>{text}</div>
);
export {CHAMP};
