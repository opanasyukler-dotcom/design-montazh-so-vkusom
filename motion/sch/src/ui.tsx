import React from 'react';
import {BEBAS, MONT, NAVY, PINK, WHITE, clamp, eo, spr, lerp} from './lib';

/** words one after another through masks; *word* = pink (spans allowed: *two words*) */
export const Words: React.FC<{t: number; a: number; text: string; size: number; stagger?: number; color?: string; gap?: number; align?: 'left' | 'center' | 'right';
  font?: string; weight?: number; italic?: boolean; lh?: number}> =
  ({t, a, text, size, stagger = 0.08, color = WHITE, gap = 0.25, align = 'left', font = BEBAS, weight = 400, italic = false, lh = 0.98}) => {
  const ws = text.split(' '); let pink = false;
  return (
    <div style={{display: 'flex', flexWrap: 'wrap', justifyContent: align === 'center' ? 'center' : align === 'right' ? 'flex-end' : 'flex-start', columnGap: size * gap, lineHeight: lh}}>
      {ws.map((w, i) => {
        if (w.startsWith('*')) pink = true;
        const on = pink; if (w.replace(/[,.!?…:—]+$/, '').endsWith('*')) pink = false;
        const p = eo(t, a + i * stagger, 0.5);
        return (
          <div key={i} style={{overflow: 'hidden', paddingTop: size * 0.08, paddingBottom: size * 0.04}}>
            <div style={{fontFamily: font, fontWeight: weight, fontStyle: italic ? 'italic' : 'normal', fontSize: size, color: on ? PINK : color, whiteSpace: 'nowrap',
              transform: `translateY(${(1 - p) * 100}%)`, opacity: clamp(p * 2.5)}}>{w.replace(/\*/g, '')}</div>
          </div>
        );
      })}
    </div>
  );
};

/** a checkbox whose tick draws itself */
export const Check: React.FC<{t: number; a: number; s?: number}> = ({t, a, s = 44}) => {
  const p = eo(t, a, 0.35);
  return (
    <div style={{width: s, height: s, borderRadius: s * 0.28, border: `2.5px solid ${p > 0 ? PINK : 'rgba(255,255,255,0.55)'}`, background: p > 0 ? `rgba(233,197,193,${0.95 * p})` : 'transparent',
      display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0}}>
      <svg width={s * 0.7} height={s * 0.7} viewBox="0 0 24 24"><path d="M4 12.5l5 5L20 6.5" fill="none" stroke={NAVY} strokeWidth={3.2} strokeLinecap="round" strokeLinejoin="round"
        strokeDasharray={30} strokeDashoffset={30 * (1 - p)} /></svg>
    </div>
  );
};

/** a pill label that springs in */
export const Pill: React.FC<{t: number; a: number; text: string; x: number; y: number; light?: boolean; size?: number; anchor?: 'l' | 'c' | 'r'; op?: number}> =
  ({t, a, text, x, y, light, size = 30, anchor = 'c', op = 1}) => {
  const s = spr(t, a, 12); if (s <= 0.001) return null;
  const tx = anchor === 'c' ? '-50%' : anchor === 'r' ? '-100%' : '0%';
  return (
    <div style={{position: 'absolute', left: x, top: y, transform: `translate(${tx},-50%) scale(${lerp(0.6, 1, s)})`, opacity: clamp(s * 2) * op,
      padding: `${size * 0.42}px ${size * 0.9}px`, borderRadius: 999, fontFamily: MONT, fontWeight: 600, fontSize: size, letterSpacing: 1, whiteSpace: 'nowrap',
      color: light ? NAVY : WHITE, background: light ? PINK : 'rgba(0,12,40,0.78)', border: `1.5px solid ${light ? PINK : 'rgba(233,197,193,0.7)'}`,
      boxShadow: '0 12px 30px rgba(0,5,20,0.3)'}}>{text}</div>
  );
};

/** a small pink heart (the reference's sticker beside the small captions) */
export const Heart: React.FC<{s?: number; style?: React.CSSProperties}> = ({s = 34, style}) => (
  <svg width={s} height={s} viewBox="0 0 24 24" style={style}><path d="M12 21s-7.5-4.6-9.6-9.2C.9 8.4 3 4.5 6.6 4.5c2.1 0 3.6 1.2 4.4 2.6.8-1.4 2.3-2.6 4.4-2.6 3.6 0 5.7 3.9 4.2 7.3C19.5 16.4 12 21 12 21z" fill={PINK} /></svg>
);
export {BEBAS};
