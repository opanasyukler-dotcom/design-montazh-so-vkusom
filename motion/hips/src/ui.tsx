import React from 'react';
import {BEBAS, PINK, WHITE, clamp, eo} from './lib';

/** words one after another through masks; *word* = pink */
export const Words: React.FC<{t: number; a: number; text: string; size: number; stagger?: number; color?: string; gap?: number}> =
  ({t, a, text, size, stagger = 0.09, color = WHITE, gap = 0.25}) => {
  const ws = text.split(' '); let pink = false;
  return (
    <div style={{display: 'flex', flexWrap: 'wrap', justifyContent: 'center', columnGap: size * gap, lineHeight: 0.98}}>
      {ws.map((w, i) => {
        if (w.startsWith('*')) pink = true;
        const on = pink; if (w.replace(/[,.!?…]+$/, '').endsWith('*')) pink = false;
        const p = eo(t, a + i * stagger, 0.5);
        return (
          <div key={i} style={{overflow: 'hidden', paddingTop: size * 0.08}}>
            <div style={{fontFamily: BEBAS, fontSize: size, color: on ? PINK : color, transform: `translateY(${(1 - p) * 100}%)`, opacity: clamp(p * 2.5)}}>{w.replace(/\*/g, '')}</div>
          </div>
        );
      })}
    </div>
  );
};
