import React, {useEffect, useState} from 'react';
import * as THREE from 'three';
import {AbsoluteFill, Audio, Img, OffthreadVideo, Sequence, continueRender, delayRender, staticFile, useCurrentFrame} from 'remotion';
import {BEBAS, CHUNKS, DUR, FPS, K, MONT, NAVY, NAVY2, PINK, S, STRONG, WHITE, bare, clamp, eo, io, lerp, spr, win} from './lib';
import {Pill, Words} from './ui';
import {Anat3D, Carousel3D, Cut3D, Split3D, Task3D, TorsoData, buildTorso} from './scenes3d';

/* ------------------------------------------------------------------ fonts */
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

/** the collages as textures, loaded before the frame is captured (outside the 3D canvas) */
const useTexs = (srcs: string[]) => {
  const [tex, set] = useState<(THREE.Texture | null)[]>(srcs.map(() => null));
  const [h] = useState(() => delayRender('collages'));
  useEffect(() => {
    Promise.all(srcs.map((s) => new Promise<THREE.Texture | null>((res) => new THREE.TextureLoader().load(staticFile(s), (t) => {
      t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; res(t); }, undefined, () => res(null))))).then((ts) => { set(ts); continueRender(h); });
  }, []);
  return tex;
};

const useTorso = () => {
  const [d, set] = useState<TorsoData | null>(null);
  const [h] = useState(() => delayRender('torso'));
  useEffect(() => { fetch(staticFile('torso.json')).then((r) => r.json()).then((j) => { set(buildTorso(j)); continueRender(h); }); }, []);
  return d;
};

/* ------------------------------------------------------------------ the layers */
const SCENES = Object.entries(S).sort((a, b) => a[1] - b[1]);
const end = (name: string) => { const i = SCENES.findIndex(([n]) => n === name); return i + 1 < SCENES.length ? SCENES[i + 1][1] : DUR; };
/** a scene coming in: a quick fade with a small zoom settling (the picture changes) */
const Layer: React.FC<{t: number; a: number; b: number; children: React.ReactNode; fi?: number}> = ({t, a, b, children, fi = 0.28}) => {
  if (t < a || t >= b + 0.3) return null;
  const p = eo(t, a, fi + 0.25), o = t >= b ? 1 - io(t, b, 0.3) : 1;
  return <AbsoluteFill style={{opacity: clamp(io(t, a, fi)) * o, transform: `scale(${lerp(1.06, 1, p)})`}}>{children}</AbsoluteFill>;
};
const Surgeon: React.FC<{t: number}> = ({t}) => {
  const punch = t < S.task ? 1 + 0.14 * eo(t, 0, 0.55) + 0.012 * t : 1.04 + 0.006 * Math.sin(t * 0.4);
  return (
    <AbsoluteFill style={{transform: `scale(${punch})`, transformOrigin: '540px 1120px'}}>
      <OffthreadVideo src={staticFile('surgeon_tl.mp4')} muted style={{width: 1080, height: 1920}} />
    </AbsoluteFill>
  );
};
const Clip: React.FC<{src: string; a: number; rate?: number}> = ({src, a, rate = 1}) => (
  <Sequence from={Math.round(a * FPS)} layout="none">
    <OffthreadVideo src={staticFile(src)} muted playbackRate={rate} style={{position: 'absolute', width: 1080, height: 1920}} />
  </Sequence>
);

/* ------------------------------------------------------------------ text */
/** a soft navy pool of light behind a headline (no band, no outline: the picture shows through) */
const Glow: React.FC<{y: number; h?: number; op?: number}> = ({y, h = 420, op = 1}) => (
  <div style={{position: 'absolute', left: -200, width: 1480, top: y - h / 2, height: h, opacity: op,
    background: 'radial-gradient(50% 50% at 50% 50%, rgba(0,12,40,0.78) 0%, rgba(0,12,40,0.5) 45%, rgba(0,12,40,0) 100%)'}} />
);
const Head: React.FC<{t: number; a: number; b: number; text: string; y: number; size?: number; sub?: string; subA?: number; glow?: boolean}> = ({t, a, b, text, y, size = 92, sub, subA, glow}) => {
  const o = a < 0 ? 1 - io(t, b - 0.3, 0.3) : win(t, a, b, 0.01, 0.3); if (o <= 0 || t >= b) return null;
  return (
    <div style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 1920, opacity: o}}>
      {glow && <Glow y={y + size * 1.35} h={size * 5.6} op={eo(t, a, 0.4)} />}
      <div style={{position: 'absolute', left: 90, width: 900, top: y}}>
        <Words t={t} a={a} text={text} size={size} align="center" stagger={0.06} />
        {sub && <div style={{marginTop: 18, fontFamily: MONT, fontWeight: 300, fontSize: 36, lineHeight: 1.3, color: WHITE, textAlign: 'center',
          opacity: eo(t, subA ?? a + 0.4, 0.5), transform: `translateY(${(1 - eo(t, subA ?? a + 0.4, 0.5)) * 20}px)`}}>{sub}</div>}
      </div>
    </div>
  );
};
/** a pill crossed out by a line drawn through it */
const Struck: React.FC<{t: number; a: number; cut: number; text: string; x: number; y: number}> = ({t, a, cut, text, x, y}) => {
  const p = eo(t, cut, 0.4);
  return (
    <>
      <Pill t={t} a={a} text={text} x={x} y={y} size={30} />
      {p > 0 && <div style={{position: 'absolute', left: x - 175, top: y - 2, width: 350 * p, height: 4, borderRadius: 2, background: PINK, transform: 'rotate(-6deg)', transformOrigin: '0 50%'}} />}
    </>
  );
};

/* ------------------------------------------------------------------ captions: phrases word by word, thin Montserrat; strong words pink */
const CAP_Y = 1442;
const Captions: React.FC<{t: number}> = ({t}) => {
  const i = CHUNKS.findIndex((c, k) => t >= c.t - 0.05 && t < Math.min(c.e + 0.25, k + 1 < CHUNKS.length ? CHUNKS[k + 1].t - 0.05 : 99));
  if (i < 0) return null; const c = CHUNKS[i];
  const p = spr(t, c.t - 0.05, 14);
  return (
    <div style={{position: 'absolute', left: 220, width: 640, top: CAP_Y, display: 'flex', justifyContent: 'center', transform: `translateY(-50%) scale(${lerp(0.85, 1, p)})`, opacity: clamp(p * 2)}}>
      <div style={{display: 'flex', flexWrap: 'wrap', justifyContent: 'center', maxWidth: 640, gap: 10, padding: '12px 26px', borderRadius: 999, background: 'rgba(0,12,40,0.72)', border: '1.5px solid rgba(233,197,193,0.35)',
        backdropFilter: 'blur(14px)', boxShadow: '0 14px 30px rgba(0,5,20,0.3)'}}>
        {c.words.map((w, j) => {
          const strong = STRONG.has(bare(w.w)); const on = t >= w.t - 0.03 && t < w.e + 0.05; const said = t >= w.t - 0.03;
          const pop = strong && said ? 1 + 0.1 * (1 - clamp((t - w.t) / 0.25)) : 1;
          return <span key={j} style={{fontFamily: MONT, fontWeight: strong ? 500 : 300, fontSize: 34, color: strong ? PINK : on ? PINK : WHITE, opacity: said ? 1 : 0.5,
            transform: `scale(${pop})`, display: 'inline-block'}}>{w.w.replace(/[,.]$/, '').replace(/ –$/, '')}</span>;
        })}
      </div>
    </div>
  );
};

/* ------------------------------------------------------------------ the reel */
export const Reel: React.FC = () => {
  const f = useCurrentFrame(); const t = f / FPS;
  const tex = useTexs(['col_1.jpg', 'col_2.jpg', 'col_3.jpg']); const torso = useTorso();
  const L = (name: string, node: React.ReactNode, fi?: number) => <Layer t={t} a={S[name]} b={end(name)} fi={fi}>{node}</Layer>;
  const vis = (name: string) => t >= S[name] - 0.05 && t < end(name) + 0.35;
  return (
    <AbsoluteFill style={{background: NAVY}}>
      <Fonts />
      <Audio src={staticFile('audio.wav')} />
      <AbsoluteFill style={{background: `radial-gradient(120% 70% at 50% 35%, ${NAVY2} 0%, ${NAVY} 70%)`}} />

      {/* the surgeon: the hook, «естественный вид», the closing */}
      {(vis('hook') || vis('surg2') || vis('surg3') || vis('final') || vis('end')) && <>
        <Layer t={t} a={-1} b={S.task}><Surgeon t={t} /></Layer>
        {L('surg2', <Surgeon t={t} />)}
        {L('surg3', <Surgeon t={t} />)}
        <Layer t={t} a={S.final} b={DUR}><Surgeon t={t} /></Layer>
      </>}
      {/* the implants in hand */}
      {L('anatv', <Clip src="anat.mp4" a={S.anatv} rate={1} />)}
      {L('round', <Clip src="round.mp4" a={S.round} rate={1} />)}
      {/* 3D */}
      {vis('task') && L('task', <Task3D t={t} d={torso} />)}
      {vis('anat3d') && L('anat3d', <Anat3D t={t} />)}
      {vis('anatx') && L('anatx', <Cut3D t={t} a={S.anatx} kind="anat" d={torso} />)}
      {vis('roundx') && L('roundx', <Cut3D t={t} a={S.roundx} kind="round" d={torso} />)}
      {vis('result') && L('result', <Carousel3D t={t} tex={tex} />)}
      {(vis('you') || vis('doc')) && <Layer t={t} a={S.you} b={S.final}><Split3D t={t} /></Layer>}

      {/* a soft navy floor under the captions and the logo */}
      <div style={{position: 'absolute', left: 0, top: 1300, width: 1080, height: 620, background: 'linear-gradient(180deg, rgba(0,12,40,0) 0%, rgba(0,12,40,0.55) 55%, rgba(0,12,40,0.85) 100%)',
        opacity: t < S.task || (t >= S.surg2 && t < S.anatx + 0.2) || (t >= S.surg3 && t < S.you + 0.2) || t >= S.final ? 1 : 0.6}} />

      {/* headlines */}
      <Head t={t} a={-0.7} b={S.task} y={262} glow text="ПОЧЕМУ Я НЕ ДАЮ ПАЦИЕНТКАМ *САМИМ* ВЫБИРАТЬ *ИМПЛАНТЫ?*" size={94} />
      <Head t={t} a={S.task + 0.1} b={K.vyr - 0.25} y={262} text="ПАЦИЕНТ СТАВИТ *ЗАДАЧУ*" />
      <Head t={t} a={K.vyr - 0.25} b={K.nat - 0.3} y={262} text="«ХОЧУ ВЫРАЖЕННЫЙ *ВЕРХНИЙ ПОЛЮС*»" size={84} />
      <Head t={t} a={K.nat - 0.3} b={S.anatv} y={262} text="«ХОЧУ БОЛЕЕ *ПЛАВНЫЙ* КОНТУР»" size={84} />
      <Head t={t} a={S.anatv + 0.05} b={S.surg2} y={262} glow text="*АНАТОМИЧЕСКИЕ*" size={124} sub="Каплевидная форма, плавное наполнение верхнего полюса" subA={S.anatv + 0.6} />
      <Head t={t} a={S.anatx + 0.1} b={S.round} y={262} text="*ЕСТЕСТВЕННЫЙ* КОНТУР" sub="Анатомический имплант: плавный скат верхнего полюса" />
      {t >= S.anatx && t < S.round && <>
        <Struck t={t} a={K.push1 - 0.15} cut={K.push1 + 0.45} text="ПУШ-АП ЭФФЕКТ" x={540} y={1335} />
      </>}
      <Head t={t} a={S.round + 0.05} b={S.result} y={262} glow text="*КРУГЛЫЕ*" size={124} sub="Могут дать более выраженную наполненность верхнего полюса" subA={S.round + 0.6} />
      {t >= S.roundx && t < S.result + 0.3 && <Pill t={t} a={S.roundx + 0.9} text="ПУШ-АП ЭФФЕКТ ЧУТЬ БОЛЬШЕ" x={540} y={1335} size={30} />}
      <Head t={t} a={S.result + 0.1} b={S.surg3} y={250} text="А ВОТ РЕЗУЛЬТАТ С *КРУГЛЫМИ* ИМПЛАНТАМИ" size={76}
        sub="Т-образная подтяжка + увеличение круглыми имплантами 250 мл" subA={S.result + 0.5} />
      <Head t={t} a={S.surg3 + 0.05} b={S.you} y={262} glow text="ВАМ *НЕ НУЖНО* ЗНАТЬ, КАКОЙ ИМПЛАНТ ВАМ НУЖЕН" size={88} />
      {t >= S.you && t < S.final + 0.3 && <div style={{opacity: 1 - io(t, S.final, 0.3)}}>
        <div style={{position: 'absolute', left: 90, width: 900, top: 700, textAlign: 'center', fontFamily: MONT, fontWeight: 300, fontSize: 38, lineHeight: 1.3, color: WHITE,
          opacity: eo(t, S.you + 0.5, 0.5)}}>расскажите, <span style={{color: PINK, fontWeight: 500}}>какую грудь хотите</span>,<br />покажите на картинках</div>
        <Pill t={t} a={K.vybr + 0.8} text="ИМПЛАНТ" x={370} y={1232} size={32} light />
        <Pill t={t} a={K.met - 0.05} text="МЕТОДИКА" x={710} y={1232} size={32} light />
        <div style={{position: 'absolute', left: 120, width: 840, top: 1290, textAlign: 'center', fontFamily: MONT, fontWeight: 300, fontSize: 26, lineHeight: 1.35, color: 'rgba(255,255,255,0.82)',
          opacity: eo(t, K.met + 0.5, 0.6)}}>Итоговая форма зависит от анатомии, тканей, размера, профиля и расположения импланта</div>
      </div>}
      <Head t={t} a={S.final + 0.05} b={DUR + 1} y={262} glow text="РАССКАЖИТЕ, КАКОЙ *РЕЗУЛЬТАТ* ВЫ ХОТИТЕ ПОЛУЧИТЬ" size={88} />

      <Captions t={t} />
      <Img src={staticFile('logo.png')} style={{position: 'absolute', left: 390, top: 1545, width: 300, opacity: 0.92, filter: 'brightness(0) invert(1)'}} />
    </AbsoluteFill>
  );
};
