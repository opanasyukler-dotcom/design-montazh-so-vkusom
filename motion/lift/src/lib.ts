import {Easing, spring} from 'remotion';
import TL from './gen/timeline.json';

export const FPS = 30;
export const W = 1080, H = 1920;
export const DUR: number = TL.dur;
export const S = TL.scenes as Record<string, number>;
export const LINES = TL.lines as {t: number; e: number; who: string; text: string; w?: number[]}[];
export const EV = TL.ev as Record<string, number>;   // the moments the graphics come in on (the sounds are placed on them too)
/** each clip file starts at this source second */
export const SRC = TL.src as Record<string, number>;
/** voice pieces: source file, [a, b] played at reel time t */
export const PIECES = TL.pieces as {f: string; a: number; b: number; t: number}[];
/** clip-file seconds where the clip's own audio has speech (its burnt-in captions show there) */

// the surgeon's brand
export const NAVY = '#000c28', NAVY2 = '#0a1b44', PINK = '#e9c5c1', ROSE = '#c98f8a', WHITE = '#ffffff';
export const BEBAS = 'Bebas', MONT = 'Montserrat';

export const clamp = (x: number, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const EIO = Easing.bezier(0.65, 0, 0.35, 1), EO = Easing.bezier(0.16, 1, 0.3, 1);
export const io = (t: number, a: number, d: number) => EIO(clamp((t - a) / d));
export const eo = (t: number, a: number, d: number) => EO(clamp((t - a) / d));
export const spr = (t: number, a: number, damping = 13, mass = 0.9, stiffness = 120) =>
  t < a ? 0 : spring({frame: (t - a) * FPS, fps: FPS, config: {damping, mass, stiffness}});
export const lerp = (a: number, b: number, p: number) => a + (b - a) * p;
/** visible inside [a, b), with fades */
export const win = (t: number, a: number, b: number, fi = 0.3, fo = 0.3) => (t < a || t >= b ? 0 : Math.min(eo(t, a, fi), 1 - io(t, b - fo, fo)));
/** the reel time at which source second s of file f is heard */
export const at = (f: string, s: number) => { const p = PIECES.find((q) => q.f.startsWith(f) && s >= q.a - 0.01 && s <= q.b + 0.01); return p ? p.t + s - p.a : NaN; };
