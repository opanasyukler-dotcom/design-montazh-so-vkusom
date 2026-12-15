import React from 'react';
import {AbsoluteFill, Img, OffthreadVideo, staticFile} from 'remotion';
import {MONT, NAVY, PINK, WHITE} from './lib';
import {Words} from './ui';
import {Fonts} from './Reel';

/** the cover: the surgeon with the two implants, the question above */
export const Cover: React.FC = () => (
  <AbsoluteFill style={{background: NAVY}}>
    <Fonts />
    <AbsoluteFill style={{transform: 'scale(1.12)', transformOrigin: '540px 1120px'}}>
      <OffthreadVideo src={staticFile('surgeon_tl.mp4')} muted startFrom={36} style={{width: 1080, height: 1920}} />
    </AbsoluteFill>
    <div style={{position: 'absolute', left: -200, width: 1480, top: 120, height: 760,
      background: 'radial-gradient(50% 50% at 50% 50%, rgba(0,12,40,0.85) 0%, rgba(0,12,40,0.55) 45%, rgba(0,12,40,0) 100%)'}} />
    <div style={{position: 'absolute', left: 80, width: 920, top: 270}}>
      <Words t={9} a={0} text="ПОЧЕМУ ИМПЛАНТЫ ВЫБИРАЕТ *ХИРУРГ,* А НЕ ПАЦИЕНТКА?" size={104} align="center" />
      <div style={{marginTop: 22, fontFamily: MONT, fontWeight: 300, fontSize: 44, color: WHITE, textAlign: 'center'}}>
        Анатомические <span style={{color: PINK, fontWeight: 500}}>или</span> круглые?</div>
    </div>
    <div style={{position: 'absolute', left: 0, top: 1300, width: 1080, height: 620, background: 'linear-gradient(180deg, rgba(0,12,40,0) 0%, rgba(0,12,40,0.6) 60%, rgba(0,12,40,0.85) 100%)'}} />
    <Img src={staticFile('logo.png')} style={{position: 'absolute', left: 390, top: 1545, width: 300, opacity: 0.92, filter: 'brightness(0) invert(1)'}} />
  </AbsoluteFill>
);
