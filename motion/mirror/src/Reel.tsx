import React, {useEffect, useState} from 'react';
import {AbsoluteFill, Audio, Img, OffthreadVideo, Sequence, continueRender, delayRender, staticFile, useCurrentFrame} from 'remotion';
import {BEBAS, CHUNKS, DUR, FPS, INT0, K, MONT, NAVY, NAVY2, PARTS, PINK, S, STRONG, WHITE, bare, clamp, eo, io, lerp, spr, win} from './lib';
import {Check, Glass, Pill, Words} from './ui';
import {BodyData, Deflate3D, Dips3D, Mirror3D, XRay3D, buildBody} from './scenes3d';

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

/* ------------------------------------------------------------------ the layers: fast cuts, each picture punches in */
const SCENES = Object.entries(S).sort((a, b) => a[1] - b[1]);
const end = (name: string) => { const i = SCENES.findIndex(([n]) => n === name); return i + 1 < SCENES.length ? SCENES[i + 1][1] : DUR; };
/** a cut: the new picture punches in (1.12 → 1 with a spring) over a very short fade */
const Layer: React.FC<{t: number; a: number; b: number; children: React.ReactNode; z?: number}> = ({t, a, b, children, z = 0.12}) => {
  if (t < a || t >= b + 0.12) return null;
  const s = spr(t, a, 16, 0.8, 170), o = t >= b ? 1 - io(t, b, 0.12) : 1;
  return <AbsoluteFill style={{opacity: clamp(io(t, a, 0.1)) * o, transform: `scale(${lerp(1 + z, 1, s)})`}}>{children}</AbsoluteFill>;
};
/** a clip from `from` seconds, starting at reel time a; zoom / origin frame the part that matters */
const Clip: React.FC<{src: string; a: number; from?: number; zoom?: number; ox?: number; oy?: number; dim?: number; drift?: number; t: number}> =
  ({src, a, from = 0, zoom = 1, ox = 540, oy = 960, dim = 0, drift = 0.02, t}) => (
  <AbsoluteFill style={{transform: `scale(${zoom * (1 + drift * (t - a))})`, transformOrigin: `${ox}px ${oy}px`}}>
    <Sequence from={Math.round(a * FPS)} layout="none">
      <OffthreadVideo src={staticFile(src)} muted startFrom={Math.round(from * FPS)} style={{position: 'absolute', width: 1080, height: 1920, filter: dim ? `brightness(${1 - dim})` : undefined}} />
    </Sequence>
  </AbsoluteFill>
);
/** the interview (face blurred), in sync with her voice: one sequence per voice piece */
const Interview: React.FC<{t: number; a: number; b: number; zoom?: number}> = ({t, a, b, zoom = 1.08}) => {
  const ps = PARTS.filter((p) => p.t + (p.b - p.a) > a && p.t < b);
  return (
    <AbsoluteFill style={{transform: `scale(${zoom * (1 + 0.015 * (t - a))})`, transformOrigin: '540px 900px'}}>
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
const Photo: React.FC<{src: string; t: number; a: number; zoom?: number; oy?: number}> = ({src, t, a, zoom = 1, oy = 830}) => (
  <AbsoluteFill style={{background: '#000'}}>
    <Img src={staticFile(src)} style={{position: 'absolute', width: 1080, height: 1920, transform: `scale(${zoom * (1 + 0.025 * (t - a))})`, transformOrigin: `540px ${oy}px`}} />
  </AbsoluteFill>
);
/** a short white flash on a hard cut (CapCut «flash») */
const Flash: React.FC<{t: number; at: number[]}> = ({t, at}) => {
  let o = 0; for (const a of at) if (t >= a && t < a + 0.16) o = Math.max(o, 0.32 * (1 - (t - a) / 0.16));
  return o > 0 ? <AbsoluteFill style={{background: WHITE, opacity: o}} /> : null;
};
/** a little shake for a hit word */
const shake = (t: number, a: number, amp = 10) => { const k = t - a; if (k < 0 || k > 0.35) return 'none'; const e = 1 - k / 0.35;
  return `translate(${Math.sin(k * 90) * amp * e}px, ${Math.cos(k * 70) * amp * 0.6 * e}px)`; };

/* ------------------------------------------------------------------ text */
const Glow: React.FC<{y: number; h?: number; op?: number}> = ({y, h = 420, op = 1}) => (
  <div style={{position: 'absolute', left: -200, width: 1480, top: y - h / 2, height: h, opacity: op,
    background: 'radial-gradient(50% 50% at 50% 50%, rgba(0,12,40,0.8) 0%, rgba(0,12,40,0.5) 45%, rgba(0,12,40,0) 100%)'}} />
);
/** a headline: words pop up one after another; *word* = pink */
const Head: React.FC<{t: number; a: number; b: number; text: string; y?: number; size?: number; sub?: string; subA?: number; glow?: boolean; hit?: number}> =
  ({t, a, b, text, y = 262, size = 92, sub, subA, glow = true, hit}) => {
  const o = a <= 0 ? 1 - io(t, b - 0.15, 0.15) : win(t, a, b, 0.01, 0.15); if (o <= 0 || t >= b) return null;
  return (
    <div style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 1920, opacity: o, transform: hit ? shake(t, hit) : undefined}}>
      {glow && <Glow y={y + size * 1.3} h={size * 5.6} op={eo(t, a, 0.3)} />}
      <div style={{position: 'absolute', left: 90, width: 900, top: y, transform: `scale(${lerp(0.9, 1, spr(t, a, 12, 0.7, 200))})`}}>
        <Words t={t} a={a} text={text} size={size} align="center" stagger={0.05} />
        {sub && <div style={{marginTop: 16, fontFamily: MONT, fontWeight: 300, fontSize: 36, lineHeight: 1.3, color: WHITE, textAlign: 'center',
          opacity: eo(t, subA ?? a + 0.3, 0.4), transform: `translateY(${(1 - eo(t, subA ?? a + 0.3, 0.4)) * 20}px)`}}>{sub}</div>}
      </div>
    </div>
  );
};
/** a big word stamped in the middle: it lands with a little overshoot */
const Stamp: React.FC<{t: number; a: number; b: number; text: string; y: number; size?: number; color?: string; sub?: string}> = ({t, a, b, text, y, size = 150, color = PINK, sub}) => {
  const o = win(t, a, b, 0.01, 0.15); if (o <= 0) return null;
  const s = spr(t, a, 9, 0.6, 220);
  return (
    <div style={{position: 'absolute', left: 0, width: 1080, top: y, textAlign: 'center', opacity: o * clamp(s * 3), transform: `scale(${lerp(1.6, 1, s)})`}}>
      <Glow y={size * 0.55} h={size * 3} />
      <div style={{position: 'relative', fontFamily: BEBAS, fontSize: size, lineHeight: 1, color}}>{text}</div>
      {sub && <div style={{position: 'relative', marginTop: 6, fontFamily: MONT, fontWeight: 500, fontSize: 30, letterSpacing: 3, color: WHITE}}>{sub}</div>}
    </div>
  );
};

/* ------------------------------------------------------------------ the UI moments */
/** «написала»: a chat; her two messages are typed and sent */
const Chat: React.FC<{t: number}> = ({t}) => {
  const a = S.chat, sIn = spr(t, a, 14, 0.9, 140);
  const m1 = 'Наверное, надо', m2 = 'Всё, я готова';
  const t1 = [K.sobr, K.nado1 - 0.15], t2 = [K.nado1 + 0.15, K.gotova + 0.35];
  const typed = t < t1[1] ? m1.slice(0, Math.floor(m1.length * clamp((t - t1[0]) / (t1[1] - t1[0] - 0.2)))) :
    t < t2[1] ? m2.slice(0, Math.floor(m2.length * clamp((t - t2[0]) / (t2[1] - t2[0] - 0.2)))) : '';
  const Bubble: React.FC<{at: number; text: string; y: number; read?: number}> = ({at, text, y, read}) => {
    const s = spr(t, at, 12, 0.7, 180); if (s <= 0.001) return null;
    return (
      <div style={{position: 'absolute', right: 40, top: y, transform: `scale(${lerp(0.5, 1, s)})`, transformOrigin: '100% 100%', opacity: clamp(s * 2),
        padding: '20px 30px', borderRadius: '34px 34px 8px 34px', background: PINK, color: NAVY, fontFamily: MONT, fontWeight: 500, fontSize: 40, whiteSpace: 'nowrap'}}>
        {text}<span style={{marginLeft: 14, fontSize: 26, fontWeight: 600, color: read && t >= read ? '#3f6ad8' : 'rgba(0,12,40,0.5)'}}>✓✓</span>
      </div>
    );
  };
  return (
    <AbsoluteFill>
      <Img src={staticFile('ph_front_before.jpg')} style={{position: 'absolute', width: 1080, height: 1920, filter: 'blur(28px) brightness(0.45)', transform: 'scale(1.15)'}} />
      <div style={{position: 'absolute', left: 140, top: 430, width: 800, height: 900, transform: `translateY(${(1 - sIn) * 160}px) rotate(${(1 - sIn) * -4}deg)`, opacity: clamp(sIn * 2)}}>
        <Glass x={0} y={0} w={800} h={900} r={56}>
          <div style={{position: 'absolute', left: 0, top: 0, width: 800, height: 120, borderBottom: '1.5px solid rgba(255,255,255,0.18)', display: 'flex', alignItems: 'center', gap: 22, paddingLeft: 36}}>
            <div style={{width: 64, height: 64, borderRadius: 32, background: `linear-gradient(140deg, ${PINK}, #c98f8a)`, display: 'flex', alignItems: 'center', justifyContent: 'center',
              fontFamily: BEBAS, fontSize: 36, color: NAVY}}>Х</div>
            <div style={{fontFamily: MONT, fontWeight: 500, fontSize: 32, color: WHITE}}>Хирург<div style={{fontWeight: 300, fontSize: 22, opacity: 0.7}}>в сети</div></div>
          </div>
          <Bubble at={K.nado1 - 0.05} text={m1} y={460} read={K.gotova - 0.3} />
          <Bubble at={K.gotova + 0.4} text={m2} y={580} />
          <div style={{position: 'absolute', left: 30, right: 30, bottom: 30, height: 96, borderRadius: 48, background: 'rgba(255,255,255,0.12)', border: '1.5px solid rgba(255,255,255,0.22)',
            display: 'flex', alignItems: 'center', paddingLeft: 34, fontFamily: MONT, fontWeight: 300, fontSize: 34, color: typed ? WHITE : 'rgba(255,255,255,0.45)'}}>
            {typed || 'Сообщение'}{typed && <span style={{opacity: Math.floor(t * 3) % 2 ? 1 : 0, color: PINK}}>|</span>}
          </div>
        </Glass>
      </div>
    </AbsoluteFill>
  );
};
/** «в течение недели»: seven days tick by, the seventh is the operation */
const Week: React.FC<{t: number}> = ({t}) => {
  const a = S.week;
  return (
    <AbsoluteFill style={{background: `radial-gradient(120% 70% at 50% 40%, ${NAVY2} 0%, ${NAVY} 70%)`}}>
      <div style={{position: 'absolute', left: 90, top: 800, width: 900, display: 'flex', justifyContent: 'space-between'}}>
        {Array.from({length: 7}, (_, i) => {
          const at = a + 0.2 + i * 0.09, s = spr(t, at, 11, 0.6, 220), last = i === 6;
          return (
            <div key={i} style={{width: 112, height: 150, borderRadius: 28, transform: `scale(${lerp(0.4, last ? 1.12 : 1, s)})`, opacity: clamp(s * 2),
              background: last ? PINK : 'rgba(255,255,255,0.1)', border: `1.5px solid ${last ? PINK : 'rgba(255,255,255,0.3)'}`, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center'}}>
              <div style={{fontFamily: MONT, fontWeight: 500, fontSize: 18, letterSpacing: 2, color: last ? NAVY : 'rgba(255,255,255,0.7)'}}>ДЕНЬ</div>
              <div style={{fontFamily: BEBAS, fontSize: 76, lineHeight: 1, color: last ? NAVY : WHITE}}>{i + 1}</div>
            </div>
          );
        })}
      </div>
      <div style={{position: 'absolute', left: 0, width: 1080, top: 1000, textAlign: 'center', fontFamily: MONT, fontWeight: 500, fontSize: 34, letterSpacing: 4, color: PINK,
        opacity: eo(t, a + 0.85, 0.2)}}>ДЕНЬ ОПЕРАЦИИ</div>
    </AbsoluteFill>
  );
};
/** «липофилинг или импланты»: two cards, a cursor hovers each in turn and picks the implants */
const Choice: React.FC<{t: number}> = ({t}) => {
  const a = S.choice, pick = K.impl + 0.15;
  const card = (k: 0 | 1, label: string, sub: string, x: number) => {
    const s = spr(t, a + 0.25 + k * 0.25, 12, 0.7, 170);
    const hov = k === 0 ? win(t, K.lipo - 0.1, K.impl - 0.1, 0.15, 0.15) : t >= K.impl - 0.1 ? 1 : 0;
    const lost = k === 0 ? io(t, pick + 0.2, 0.35) : 0;
    return (
      <div style={{position: 'absolute', left: x, top: 760, width: 410, height: 470, transform: `scale(${lerp(0.5, 1, s) * (1 + 0.06 * hov) * (1 - 0.08 * lost)})`, opacity: clamp(s * 2) * (1 - 0.6 * lost)}}>
        <Glass x={0} y={0} w={410} h={470} r={44} tint={hov ? 'rgba(233,197,193,0.22)' : 'rgba(10,27,68,0.6)'} style={{border: `2px solid ${hov ? PINK : 'rgba(255,255,255,0.28)'}`}}>
          <div style={{position: 'absolute', left: 0, width: 410, top: 150, textAlign: 'center', fontFamily: BEBAS, fontSize: 72, color: hov ? PINK : WHITE}}>{label}</div>
          <div style={{position: 'absolute', left: 30, width: 350, top: 250, textAlign: 'center', fontFamily: MONT, fontWeight: 300, fontSize: 28, lineHeight: 1.3, color: WHITE}}>{sub}</div>
          {k === 1 && <div style={{position: 'absolute', left: 183, top: 370}}><Check t={t} a={pick} /></div>}
        </Glass>
      </div>
    );
  };
  return (
    <AbsoluteFill>
      <Img src={staticFile('ph_front_before.jpg')} style={{position: 'absolute', width: 1080, height: 1920, filter: 'blur(30px) brightness(0.4)', transform: 'scale(1.15)'}} />
      {card(0, 'ЛИПОФИЛИНГ', 'собственный жир', 100)}
      {card(1, 'ИМПЛАНТЫ', 'силиконовые эндопротезы', 570)}
    </AbsoluteFill>
  );
};
/** before → after: the after photo wipes in behind a thin pink line */
const Wipe: React.FC<{t: number; a: number; v: string}> = ({t, a, v}) => {
  const p = io(t, a + 0.25, 0.7), x = lerp(1080, 0, p);
  const z = 1 + 0.02 * (t - a);
  return (
    <AbsoluteFill style={{background: '#000'}}>
      <Img src={staticFile(`ph_${v}_before.jpg`)} style={{position: 'absolute', width: 1080, height: 1920, transform: `scale(${z})`, transformOrigin: '540px 830px'}} />
      <div style={{position: 'absolute', left: x, top: 0, width: 1080 - x, height: 1920, overflow: 'hidden'}}>
        <Img src={staticFile(`ph_${v}_after.jpg`)} style={{position: 'absolute', left: -x, width: 1080, height: 1920, transform: `scale(${z})`, transformOrigin: `${540}px 830px`}} />
      </div>
      {p > 0 && p < 1 && <div style={{position: 'absolute', left: x - 3, top: 0, width: 6, height: 1920, background: PINK, boxShadow: '0 0 24px rgba(233,197,193,0.8)'}} />}
      {x > 320 && <Pill t={t} a={a + 0.05} text="ДО" x={200} y={1290} size={30} />}
      {p > 0.5 && <Pill t={t} a={a + 0.6} text="ПОСЛЕ" x={880} y={1290} size={30} light anchor="r" />}
    </AbsoluteFill>
  );
};

/* ------------------------------------------------------------------ captions: phrases word by word, thin Montserrat; strong words pink */
const CAP_Y = 1442;
const Captions: React.FC<{t: number}> = ({t}) => {
  const i = CHUNKS.findIndex((c, k) => t >= c.t - 0.05 && t < Math.min(c.e + 0.25, k + 1 < CHUNKS.length ? CHUNKS[k + 1].t - 0.05 : 99));
  if (i < 0) return null; const c = CHUNKS[i];
  const p = spr(t, c.t - 0.05, 14, 0.8, 200);
  return (
    <div style={{position: 'absolute', left: 200, width: 680, top: CAP_Y, display: 'flex', justifyContent: 'center', transform: `translateY(-50%) scale(${lerp(0.8, 1, p)})`, opacity: clamp(p * 2)}}>
      <div style={{display: 'flex', flexWrap: 'wrap', justifyContent: 'center', maxWidth: 680, columnGap: 13, rowGap: 4, padding: '12px 26px', borderRadius: 999, background: 'rgba(0,12,40,0.72)', border: '1.5px solid rgba(233,197,193,0.35)',
        backdropFilter: 'blur(14px)'}}>
        {c.words.map((w, j) => {
          const strong = STRONG.has(bare(w.w)); const on = t >= w.t - 0.03 && t < w.e + 0.05; const said = t >= w.t - 0.03;
          const pop = said ? 1 + (strong ? 0.08 : 0.04) * (1 - clamp((t - w.t) / 0.2)) : 1;
          return <span key={j} style={{fontFamily: MONT, fontWeight: strong ? 500 : 300, fontSize: 34, color: strong || on ? PINK : WHITE, opacity: said ? 1 : 0.45,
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
  const L = (name: string, node: React.ReactNode, z?: number) => <Layer key={name} t={t} a={S[name]} b={end(name)} z={z}>{node}</Layer>;
  const vis = (name: string) => t >= S[name] - 0.05 && t < end(name) + 0.15;
  return (
    <AbsoluteFill style={{background: NAVY}}>
      <Fonts />
      <Audio src={staticFile('audio.wav')} />
      <AbsoluteFill style={{background: `radial-gradient(120% 70% at 50% 35%, ${NAVY2} 0%, ${NAVY} 70%)`}} />

      {/* the pictures */}
      {L('hook', <Clip t={t} src="b58.mp4" a={0} from={1.9} zoom={1.12} oy={700} />, 0.2)}
      {L('back', <Photo t={t} a={S.back} src="ph_back_before.jpg" zoom={1.05} />)}
      {vis('mirror') && L('mirror', <Mirror3D t={t} a={S.mirror} d={body} />, 0.06)}
      {L('int1', <Interview t={t} a={S.int1} b={end('int1')} />)}
      {L('b59', <Clip t={t} src="b59.mp4" a={S.b59} from={16} zoom={1.04} />)}
      {L('chest', <Clip t={t} src="b58.mp4" a={S.chest} from={8.6} zoom={1.45} oy={560} drift={0.04} />)}
      {vis('deflate') && L('deflate', <Deflate3D t={t} d={body} />, 0.06)}
      {L('backv', <Clip t={t} src="b59.mp4" a={S.backv} from={0.4} zoom={1.25} oy={1150} drift={0.03} />)}
      {vis('dips') && L('dips', <Dips3D t={t} a={S.dips} d={body} />, 0.06)}
      {L('int2', <Interview t={t} a={S.int2} b={end('int2')} zoom={1.15} />)}
      {L('fear', <Clip t={t} src="b58.mp4" a={S.fear} from={11} zoom={1.1} oy={700} dim={0.45} drift={0.03} />)}
      {L('chat', <Chat t={t} />, 0.05)}
      {L('week', <Week t={t} />, 0.05)}
      {L('or82', <Clip t={t} src="or82s.mp4" a={S.or82} from={0} zoom={1.05} />)}
      {L('or18', <Clip t={t} src="or18.mp4" a={S.or18} from={0.2} zoom={1.05} />)}
      {L('choice', <Choice t={t} />, 0.05)}
      {vis('xray') && L('xray', <XRay3D t={t} d={body} />, 0.06)}
      {L('orbr', <Clip t={t} src="or18.mp4" a={S.orbr} from={4} zoom={1.1} />)}
      {vis('fat') && L('fat', <Dips3D t={t} a={S.fat} d={body} fill />, 0.06)}
      {L('or95', <Clip t={t} src="or95.mp4" a={S.or95} from={2.5} zoom={1.1} />)}
      {L('int3', <Interview t={t} a={S.int3} b={end('int3')} />)}
      {L('yes', <Photo t={t} a={S.yes} src="ph_side_after.jpg" zoom={1.04} />)}
      {L('res1', <Wipe t={t} a={S.res1} v="front" />, 0.06)}
      {L('res2', <Wipe t={t} a={S.res2} v="q" />, 0.06)}
      {L('res3', <Wipe t={t} a={S.res3} v="back" />, 0.06)}
      {vis('end') && L('end', <Mirror3D t={t} a={S.end} d={body} final />, 0.06)}
      <Flash t={t} at={[S.back, S.int1, S.chest, S.backv, S.fear, S.or82, S.xray, S.yes, S.res1]} />

      {/* a soft navy floor under the captions and the logo */}
      <div style={{position: 'absolute', left: 0, top: 1300, width: 1080, height: 620, background: 'linear-gradient(180deg, rgba(0,12,40,0) 0%, rgba(0,12,40,0.55) 55%, rgba(0,12,40,0.85) 100%)'}} />

      {/* the headlines (per the brief) */}
      <Head t={t} a={0} b={S.mirror} text="Я *ГОД* ДУМАЛА ОБ ОПЕРАЦИИ. А ПОТОМ ЗАПИСАЛАСЬ *ЗА НЕДЕЛЮ*" size={88} sub="История моей пациентки после двух родов" subA={0.2} />
      <Head t={t} a={S.mirror + 0.1} b={S.int1} text="А ВЫ ТОЖЕ ИНОГДА *СКУЧАЕТЕ* ПО СВОЕМУ ТЕЛУ ДО РОДОВ?" size={84} />
      {t >= S.int1 && t < S.chest && <Stamp t={t} a={K.rodov - 0.2} b={S.chest} text="ПОСЛЕ 2 РОДОВ" y={300} size={120} />}
      <Head t={t} a={S.chest + 0.05} b={S.backv} text="ГРУДЬ ПОТЕРЯЛА *ФОРМУ*" size={104} hit={K.poter} />
      <Head t={t} a={S.backv + 0.05} b={S.int2} text="А *ЯМКИ* НА ЯГОДИЦАХ НЕ УХОДИЛИ ДАЖЕ СО СПОРТОМ" size={84} hit={K.yamki} />
      {t >= S.int2 && t < S.fear && <Stamp t={t} a={K.polg - 0.1} b={S.fear} text="ПОЛГОДА" y={300} size={140} sub="СМОТРЕЛА" />}
      <Head t={t} a={S.fear + 0.05} b={K.god - 0.3} text="ХОЧУ СДЕЛАТЬ. НО *СТРАШНО.*" size={100} />
      <Head t={t} a={K.mysl + 0.6} b={K.god - 0.3} y={560} glow={false} text="А ВДРУГ ПОТОМ *ПОЖАЛЕЮ?*" size={84} />
      {t >= S.fear && t < S.chat && <Stamp t={t} a={K.god - 0.3} b={S.chat} text="ГОД" y={330} size={220} sub="СОМНЕНИЙ" />}
      <Head t={t} a={K.gotova - 0.15} b={S.week} text="ВСЁ, Я *ГОТОВА*" size={110} hit={K.gotova} />
      <Head t={t} a={S.week + 0.02} b={S.choice} text="ГОД СОМНЕВАЛАСЬ. А КОГДА РЕШИЛАСЬ, УЖЕ *ЧЕРЕЗ НЕДЕЛЮ* БЫЛА НА ОПЕРАЦИИ" size={80} />
      <Head t={t} a={S.choice + 0.05} b={S.xray} text="*ЛИПОФИЛИНГ* ИЛИ *ИМПЛАНТЫ?*" size={100} />
      <Head t={t} a={S.xray + 0.05} b={S.fat} text="УВЕЛИЧЕНИЕ ГРУДИ *ИМПЛАНТАМИ*" size={96} sub="и не прогадали" subA={K.progad} />
      <Head t={t} a={S.fat + 0.05} b={S.int3} text="ЛИПОФИЛИНГ ЯГОДИЦ *СОБСТВЕННЫМ ЖИРОМ*" size={92} />
      <Head t={t} a={K.nado2 - 0.6} b={S.yes} text="А НАДО БЫЛО?.." size={120} hit={K.nado2} />
      <Head t={t} a={K.da - 0.15} b={S.res1} text="ДА. КОНЕЧНО, *НАДО БЫЛО*" size={110} hit={K.da} />
      <Head t={t} a={S.res1 + 0.05} b={S.end} text="*4,5 МЕСЯЦА* ПОСЛЕ ОПЕРАЦИИ" size={100} />
      <Head t={t} a={S.end + 0.1} b={DUR + 1} text="Я СНОВА ВИЖУ В ЗЕРКАЛЕ ТО, ЧТО *ХОТЕЛА ВИДЕТЬ*" size={88} />

      <Captions t={t} />
      <Img src={staticFile('logo.png')} style={{position: 'absolute', left: 390, top: 1545, width: 300, opacity: 0.92, filter: 'brightness(0) invert(1)'}} />
    </AbsoluteFill>
  );
};
