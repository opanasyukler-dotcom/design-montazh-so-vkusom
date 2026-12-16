import {Easing, spring} from 'remotion';
import TL from './gen/timeline.json';

export const FPS = 30;
export const DUR: number = TL.dur;
export const S = TL.scenes as Record<string, number>;
/** the praise (IMG_3742 source seconds) starts at reel time PR_T; the turntable video runs in sync with it */
export const PR_T: number = TL.prT;
export const PRAISE = TL.praise as number[];
export const DRESS = TL.dress as number[];
export const LINES = TL.lines as {t: number; e: number; who: string; text: string}[];

// the surgeon's brand
export const NAVY = '#000c28', NAVY2 = '#0a1b44', PINK = '#e9c5c1', WHITE = '#ffffff';
export const BEBAS = 'Bebas', MONT = 'Montserrat';

export const clamp = (x: number, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const EIO = Easing.bezier(0.65, 0, 0.35, 1), EO = Easing.bezier(0.16, 1, 0.3, 1);
export const io = (t: number, a: number, d: number) => EIO(clamp((t - a) / d));
export const eo = (t: number, a: number, d: number) => EO(clamp((t - a) / d));
export const spr = (t: number, a: number, damping = 13, mass = 0.9, stiffness = 120) =>
  t < a ? 0 : spring({frame: (t - a) * FPS, fps: FPS, config: {damping, mass, stiffness}});
export const lerp = (a: number, b: number, p: number) => a + (b - a) * p;
