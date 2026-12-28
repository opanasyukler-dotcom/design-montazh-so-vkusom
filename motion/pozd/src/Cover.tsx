import React from 'react';
import {AbsoluteFill, Img, staticFile} from 'remotion';
import {BEBAS, MONT, NAVY, PINK, WHITE} from './lib';
import {Fonts, Logo} from './Reel';

/** the cover: the patient in the ward, the surgeon in the operating room in a circle; «ОНА ЧУТЬ НЕ УШЛА С ОПЕРАЦИОННОГО СТОЛА» */
export const Cover: React.FC = () => (
  <AbsoluteFill style={{background: NAVY}}>
    <Fonts />
    <Img src={staticFile('cover_room.jpg')} style={{position: 'absolute', width: 1080, height: 1920, transform: 'scale(1.3)', transformOrigin: '480px 640px'}} />
    <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(8,53,74,0) 0%, rgba(8,53,74,0) 42%, rgba(8,53,74,0.8) 62%, rgba(8,53,74,0.95) 100%)'}} />
    <div style={{position: 'absolute', right: 72, top: 250, width: 330, height: 330, borderRadius: '50%', overflow: 'hidden', border: `6px solid ${PINK}`, boxShadow: '0 18px 50px rgba(0,10,20,0.45)'}}>
      <Img src={staticFile('cover_or.jpg')} style={{position: 'absolute', width: 1080 * 0.75, height: 1920 * 0.75, left: -800 * 0.75 + 165, top: -430 * 0.75 + 150}} />
    </div>
    <div style={{position: 'absolute', left: 72, width: 936, top: 1040}}>
      <div style={{fontFamily: BEBAS, fontSize: 146, lineHeight: 0.9, color: WHITE, whiteSpace: "nowrap", textShadow: '0 8px 30px rgba(0,10,20,0.6)'}}>ОНА ЧУТЬ <span style={{color: PINK}}>НЕ УШЛА</span></div>
      <div style={{fontFamily: BEBAS, fontSize: 112, lineHeight: 0.95, color: WHITE, textShadow: '0 8px 30px rgba(0,10,20,0.6)'}}>С ОПЕРАЦИОННОГО СТОЛА</div>
      <div style={{marginTop: 22, fontFamily: MONT, fontWeight: 400, fontSize: 36, color: WHITE}}>41 год. Трое родов. Комплексная операция.</div>
    </div>
    <Logo />
  </AbsoluteFill>
);
