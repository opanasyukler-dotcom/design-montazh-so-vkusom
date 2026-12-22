import React from 'react';
import {AbsoluteFill, Img, staticFile} from 'remotion';
import {BEBAS, MONT, NAVY, PINK, WHITE} from './lib';
import {Fonts} from './Reel';

/** the cover: before, front on (her head blurred), the brief's headline low over the legs, the body above stays clear */
export const Cover: React.FC = () => (
  <AbsoluteFill style={{background: NAVY}}>
    <Fonts />
    <Img src={staticFile('cover_bg.jpg')} style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 1920}} />
    <div style={{position: 'absolute', left: 0, top: 1000, width: 1080, height: 920, background: 'linear-gradient(180deg, rgba(0,12,40,0) 0%, rgba(0,12,40,0.72) 35%, rgba(0,12,40,0.85) 100%)'}} />
    <div style={{position: 'absolute', left: 72, width: 936, top: 1110, textAlign: 'center'}}>
      <div style={{fontFamily: BEBAS, fontSize: 120, lineHeight: 0.95, color: PINK}}>МИНУС 48 КГ.</div>
      <div style={{fontFamily: BEBAS, fontSize: 96, lineHeight: 0.98, color: WHITE}}>А КОЖА ОСТАЛАСЬ.</div>
      <div style={{fontFamily: BEBAS, fontSize: 96, lineHeight: 0.98, color: WHITE}}>ЧТО ДЕЛАТЬ?</div>
      <div style={{marginTop: 14, fontFamily: MONT, fontWeight: 300, fontSize: 30, color: WHITE}}>Показываю первый этап коррекции после большого похудения</div>
    </div>
    <Img src={staticFile('logo.png')} style={{position: 'absolute', left: 390, top: 1545, width: 300, opacity: 0.92, filter: 'brightness(0) invert(1)'}} />
  </AbsoluteFill>
);
