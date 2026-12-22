import React from 'react';
import {AbsoluteFill, Img, staticFile} from 'remotion';
import {BEBAS, MONT, NAVY, PINK, WHITE} from './lib';
import {Fonts} from './Reel';

/** the cover: at the mirror after the operation, the surgeon beside her (her face blurred); her words as the headline */
export const Cover: React.FC = () => (
  <AbsoluteFill style={{background: NAVY}}>
    <Fonts />
    <Img src={staticFile('cover_mirror.jpg')} style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 1920}} />
    <div style={{position: 'absolute', left: 0, top: 960, width: 1080, height: 960, background: 'linear-gradient(180deg, rgba(0,12,40,0) 0%, rgba(0,12,40,0.7) 30%, rgba(0,12,40,0.85) 100%)'}} />
    <div style={{position: 'absolute', left: 72, width: 936, top: 1080, textAlign: 'center'}}>
      <div style={{fontFamily: BEBAS, fontSize: 150, lineHeight: 0.92, color: WHITE}}>ОЙ, МАМА,</div>
      <div style={{fontFamily: BEBAS, fontSize: 170, lineHeight: 0.92, color: PINK}}>ЭТО Я?!</div>
      <div style={{marginTop: 16, fontFamily: MONT, fontWeight: 300, fontSize: 30, lineHeight: 1.35, color: WHITE}}>Первая реакция после коррекции тела.<br />Минус 48 кг до операции.</div>
    </div>
    <Img src={staticFile('logo.png')} style={{position: 'absolute', left: 390, top: 1545, width: 300, opacity: 0.92, filter: 'brightness(0) invert(1)'}} />
  </AbsoluteFill>
);
