import React from 'react';
import {AbsoluteFill, Img, staticFile} from 'remotion';
import {BEBAS, MONT, NAVY, NAVY2, PINK, WHITE} from './lib';
import {Fonts, Logo} from './Reel';

/** the cover: before and after in two rounded cards; «ГРУДЬ ПОСЛЕ КОРМЛЕНИЯ», «История пациентки. 4 месяца спустя» */
const Card: React.FC<{f: string; x: number; label: string; light?: boolean; rot: number}> = ({f, x, label, light, rot}) => {
  const w = 450, h = 800, k = w / 700;
  return (
    <div style={{position: 'absolute', left: x, top: 330, width: w, height: h, transform: `rotate(${rot}deg)`}}>
      <div style={{position: 'absolute', inset: 0, borderRadius: 34, overflow: 'hidden', background: NAVY2, boxShadow: '0 26px 60px rgba(0,4,16,0.55)', border: `3px solid ${light ? PINK : 'rgba(255,255,255,0.25)'}`}}>
        <Img src={staticFile(f)} style={{position: 'absolute', width: 1080 * k, height: 1920 * k, left: -190 * k, top: -250 * k}} />
      </div>
      <div style={{position: 'absolute', left: '50%', top: -30, transform: 'translateX(-50%)', padding: '6px 26px 1px', borderRadius: 30, background: light ? PINK : NAVY, border: `2px solid ${PINK}`,
        fontFamily: BEBAS, fontSize: 50, color: light ? NAVY : WHITE}}>{label}</div>
    </div>
  );
};
export const Cover: React.FC = () => (
  <AbsoluteFill style={{background: `radial-gradient(70% 45% at 50% 45%, #16285e 0%, ${NAVY2} 50%, ${NAVY} 100%)`}}>
    <Fonts />
    <Card f="ph_3668.jpg" x={72} label="ДО" rot={-3} />
    <Card f="ph_3671.jpg" x={558} label="ПОСЛЕ" light rot={3} />
    <div style={{position: 'absolute', left: 72, width: 936, top: 1170, textAlign: 'center'}}>
      <div style={{fontFamily: BEBAS, fontSize: 190, lineHeight: 0.88, color: WHITE, textShadow: '0 8px 30px rgba(0,8,24,0.6)'}}>ГРУДЬ</div>
      <div style={{fontFamily: BEBAS, fontSize: 124, lineHeight: 0.95, color: WHITE, textShadow: '0 8px 30px rgba(0,8,24,0.6)'}}>ПОСЛЕ <span style={{color: PINK}}>КОРМЛЕНИЯ</span></div>
      <div style={{marginTop: 18, fontFamily: MONT, fontWeight: 300, fontSize: 38, color: WHITE}}>История пациентки. 4 месяца спустя</div>
    </div>
    <Logo />
  </AbsoluteFill>
);
