import {Easing, interpolate, spring} from 'remotion';
import TL from './gen/timeline.json';

export const FPS = 30;
export const W = 1080, H = 1920;
export const DUR: number = TL.dur;
export const S = TL.scenes as Record<string, number>;
export const K = TL.keys as Record<string, number>;
export const WORDS = TL.words as {t: number; e: number; w: string}[];

// the surgeon's brand
export const NAVY = '#000c28', NAVY2 = '#0a1b44', PINK = '#e9c5c1', ROSE = '#c98f8a', CHAMP = '#e3c9a3', WHITE = '#ffffff';
export const BEBAS = 'Bebas', MONT = 'Montserrat';

export const clamp = (x: number, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const EIO = Easing.bezier(0.65, 0, 0.35, 1), EO = Easing.bezier(0.16, 1, 0.3, 1);
/** 0..1 eased progress of t over [a, a + d] */
export const io = (t: number, a: number, d: number) => EIO(clamp((t - a) / d));
export const eo = (t: number, a: number, d: number) => EO(clamp((t - a) / d));
/** a spring with a controlled overshoot, started at a (seconds) */
export const spr = (t: number, a: number, damping = 13, mass = 0.9, stiffness = 120) =>
  t < a ? 0 : spring({frame: (t - a) * FPS, fps: FPS, config: {damping, mass, stiffness}});
export const lerp = (a: number, b: number, p: number) => a + (b - a) * p;
export const map = (t: number, inp: number[], out: number[]) => interpolate(t, inp, out, {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: EIO});
/** visible inside [a, b), with fades */
export const win = (t: number, a: number, b: number, fi = 0.3, fo = 0.3) => (t < a || t >= b ? 0 : Math.min(eo(t, a, fi), 1 - io(t, b - fo, fo)));

export const STRONG = new Set(['37', 'оперировать', 'живот', 'абдоминопластику', 'диастаза', 'талию', 'грудь', 'т-образная', 'подтяжка',
  'уменьшением', 'двойку', 'худой', 'пышные', 'формы', 'два', 'этапа', 'первый', 'вторым', 'липосакцию']);
export const bare = (w: string) => w.toLowerCase().replace(/[,.?!]/g, '');

export type Chunk = {t: number; e: number; words: {t: number; e: number; w: string}[]};
export const CHUNKS: Chunk[] = (() => {
  const out: Chunk[] = []; let cur: typeof WORDS = [];
  const push = () => { if (cur.length) out.push({t: cur[0].t, e: cur[cur.length - 1].e, words: cur}); cur = []; };
  for (const w of WORDS) {
    if (cur.length && w.t - cur[cur.length - 1].e > 0.6) push();
    cur.push(w);
    if (/[,.?!]$/.test(w.w) || cur.length >= 3) push();
  }
  push(); return out;
})();

/** a crop-px point of the patient's photo (442 x 478 on the tablet) in the 1080 x 1168 photo panel */
export const PK = 1080 / 442;
export const P = (x: number, y: number) => [x * PK, y * PK] as const;
