import React from 'react';
import {AbsoluteFill, Img, staticFile} from 'remotion';
import {BEBAS, MONT, NAVY, PINK, WHITE} from './lib';
import {Fonts, Logo} from './Reel';

/** the cover: the surgeon in camera, «НОВАЯ ОПЕРАЦИЯ УБЕРЁТ СТАРЫЙ РУБЕЦ?» */
export const Cover: React.FC = () => {
  const lines = ['НОВАЯ ОПЕРАЦИЯ', 'УБЕРЁТ *СТАРЫЙ*', '*РУБЕЦ?*'];
  return (
    <AbsoluteFill style={{background: NAVY}}>
      <Fonts />
      <Img src={staticFile('cover.jpg')} style={{position: 'absolute', width: 1080, height: 1920, objectFit: 'cover', transform: 'scaleX(-1)'}} />
      <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(0,12,40,0.0) 0%, rgba(0,12,40,0.0) 45%, rgba(0,12,40,0.75) 70%, rgba(0,12,40,0.92) 100%)'}} />
      <div style={{position: 'absolute', left: 72, width: 936, top: 900}}>
        {lines.map((l, i) => (
          <div key={i} style={{fontFamily: BEBAS, fontSize: i ? 170 : 132, lineHeight: 0.92, color: WHITE, textShadow: '0 8px 30px rgba(0,5,20,0.6)'}}>
            {l.split(/(\*[^*]+\*)/).map((p, j) => p.startsWith('*') ? <span key={j} style={{color: PINK}}>{p.slice(1, -1)}</span> : <span key={j}>{p}</span>)}
          </div>
        ))}
      </div>
      <Logo />
    </AbsoluteFill>
  );
};
