import React from 'react';
import {AbsoluteFill, Img, staticFile} from 'remotion';
import {BEBAS, MONT, NAVY, PINK, WHITE} from './lib';
import {Collage, Fonts} from './Reel';

/** the cover: the front collage (ПОСЛЕ on top, ДО below), the brief's main headline on the seam */
export const Cover: React.FC = () => (
  <AbsoluteFill style={{background: NAVY}}>
    <Fonts />
    <Collage t={9} a={0} v="front" />
    <div style={{position: 'absolute', left: -100, width: 1280, top: 960, height: 560, translate: '0 -50%', background: 'radial-gradient(50% 50% at 50% 50%, rgba(0,12,40,0.7) 0%, rgba(0,12,40,0.35) 55%, rgba(0,12,40,0) 100%)'}} />
    <div style={{position: 'absolute', left: 60, width: 960, top: 960, translate: '0 -50%', textAlign: 'center'}}>
      <div style={{fontFamily: BEBAS, fontSize: 96, lineHeight: 0.98, color: WHITE}}>ИМПЛАНТ СТОИТ НА МЕСТЕ.</div>
      <div style={{fontFamily: BEBAS, fontSize: 96, lineHeight: 0.98, color: PINK}}>А ГРУДЬ ОПУСТИЛАСЬ</div>
      <div style={{marginTop: 12, fontFamily: MONT, fontWeight: 300, fontSize: 32, color: WHITE}}>Почему пациентке потребовалась повторная операция</div>
    </div>
    <Img src={staticFile('logo.png')} style={{position: 'absolute', left: 390, top: 1560, width: 300, opacity: 0.92, filter: 'brightness(0) invert(1)'}} />
  </AbsoluteFill>
);
