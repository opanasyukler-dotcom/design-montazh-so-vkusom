import React from 'react';
import {AbsoluteFill, Img, staticFile} from 'remotion';
import {BEBAS, MONT, NAVY, PINK, WHITE} from './lib';
import {Fonts} from './Reel';

/** the cover: the profile collage (ПОСЛЕ on top, ДО below), the brief's headline on the seam */
export const Cover: React.FC = () => (
  <AbsoluteFill style={{background: '#000'}}>
    <Fonts />
    <Img src={staticFile('hb_side_after.jpg')} style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 960}} />
    <Img src={staticFile('hb_side_before.jpg')} style={{position: 'absolute', left: 0, top: 960, width: 1080, height: 960}} />
    <div style={{position: 'absolute', left: 72, top: 262, padding: '6px 30px 2px', borderRadius: 40, background: PINK, fontFamily: BEBAS, fontSize: 56, color: NAVY}}>ПОСЛЕ</div>
    <div style={{position: 'absolute', left: 72, top: 1222, padding: '6px 30px 2px', borderRadius: 40, background: PINK, fontFamily: BEBAS, fontSize: 56, color: NAVY}}>ДО</div>
    <div style={{position: 'absolute', left: -100, width: 1280, top: 960, height: 420, translate: '0 -50%', background: 'radial-gradient(50% 50% at 50% 50%, rgba(0,0,0,0.75) 0%, rgba(0,0,0,0.4) 55%, rgba(0,0,0,0) 100%)'}} />
    <div style={{position: 'absolute', left: 60, width: 960, top: 960, translate: '0 -50%', textAlign: 'center'}}>
      <div style={{fontFamily: BEBAS, fontSize: 120, lineHeight: 0.95, color: PINK}}>ЭТО НЕ ЖИР.</div>
      <div style={{fontFamily: BEBAS, fontSize: 84, lineHeight: 0.98, color: WHITE}}>ПОЧЕМУ ТОГДА ВЫПИРАЕТ ЖИВОТ?</div>
      <div style={{marginTop: 12, fontFamily: MONT, fontWeight: 300, fontSize: 30, color: WHITE}}>Диастаз, пупочная грыжа и результат через год</div>
    </div>
    <Img src={staticFile('logo.png')} style={{position: 'absolute', left: 390, top: 1545, width: 300, opacity: 0.92, filter: 'brightness(0) invert(1)'}} />
  </AbsoluteFill>
);
