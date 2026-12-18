import React from 'react';
import {AbsoluteFill, Img, staticFile} from 'remotion';
import {BEBAS, MONT, NAVY, PINK, WHITE} from './lib';
import {Collage, Fonts} from './Reel';

/** the cover: the front collage (ПОСЛЕ on top, ДО below), the brief's chosen headline on the seam */
export const Cover: React.FC = () => (
  <AbsoluteFill style={{background: NAVY}}>
    <Fonts />
    <Collage t={9} a={0} v="front" />
    <div style={{position: 'absolute', left: -100, width: 1280, top: 960, height: 560, translate: '0 -50%', background: 'radial-gradient(50% 50% at 50% 50%, rgba(0,12,40,0.7) 0%, rgba(0,12,40,0.35) 55%, rgba(0,12,40,0) 100%)'}} />
    <div style={{position: 'absolute', left: 60, width: 960, top: 960, translate: '0 -50%', textAlign: 'center'}}>
      <div style={{fontFamily: BEBAS, fontSize: 100, lineHeight: 0.98, color: WHITE}}>ВСЕГДА БЫЛО <span style={{color: PINK}}>ЧТО-ТО ВАЖНЕЕ.</span></div>
      <div style={{fontFamily: BEBAS, fontSize: 100, lineHeight: 0.98, color: WHITE}}>ТАК ПРОШЛО <span style={{color: PINK}}>3 ГОДА</span></div>
      <div style={{marginTop: 12, fontFamily: MONT, fontWeight: 300, fontSize: 32, color: WHITE}}>Подтяжка груди без имплантов, результат через год</div>
    </div>
    <Img src={staticFile('logo.png')} style={{position: 'absolute', left: 390, top: 1560, width: 300, opacity: 0.92, filter: 'brightness(0) invert(1)'}} />
  </AbsoluteFill>
);
