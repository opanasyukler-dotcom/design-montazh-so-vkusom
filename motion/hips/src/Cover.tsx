import React from 'react';
import {AbsoluteFill, Img, staticFile} from 'remotion';
import {BEBAS, MONT, NAVY, PINK, WHITE} from './lib';
import {Collage, Fonts} from './Reel';

const P: React.FC<{children: React.ReactNode}> = ({children}) => <span style={{color: PINK}}>{children}</span>;
/** the cover: the three-quarter collage (ПОСЛЕ on top, ДО below), the headline on the seam.
    v=1: the brief's cover text; v=2: the alternative headline the brief calls its own choice */
export const Cover: React.FC<{v: number}> = ({v}) => (
  <AbsoluteFill style={{background: NAVY}}>
    <Fonts />
    <Collage t={9} a={0} v="q" />
    <div style={{position: 'absolute', left: -100, width: 1280, top: 960, height: 520, translate: '0 -50%', background: 'radial-gradient(50% 50% at 50% 50%, rgba(0,12,40,0.6) 0%, rgba(0,12,40,0.3) 55%, rgba(0,12,40,0) 100%)'}} />
    <div style={{position: 'absolute', left: 60, width: 960, top: 960, translate: '0 -50%', textAlign: 'center', fontFamily: BEBAS, fontSize: 80, lineHeight: 1, color: WHITE}}>
      {v === 1 ? <>
        <div>ПОЧЕМУ У ОДНИХ БЁДРА <P>ОКРУГЛЫЕ,</P></div>
        <div>А У ДРУГИХ НЕТ?</div>
      </> : <>
        <div>КОГДА ХОЧЕТСЯ НЕ МЕНЬШЕ ВЕСИТЬ,</div>
        <div>А <P>ДРУГУЮ ФОРМУ</P> БЁДЕР</div>
      </>}
      <div style={{marginTop: 12, fontFamily: MONT, fontWeight: 300, fontSize: 30}}>Показываю результат коррекции бёдер и ягодиц</div>
    </div>
    <Img src={staticFile('logo.png')} style={{position: 'absolute', left: 390, top: 1545, width: 300, opacity: 0.92, filter: 'brightness(0) invert(1)'}} />
  </AbsoluteFill>
);
