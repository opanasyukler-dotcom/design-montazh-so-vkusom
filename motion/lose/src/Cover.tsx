import React from 'react';
import {AbsoluteFill, Img, staticFile} from 'remotion';
import {BEBAS, MONT, NAVY, PINK, WHITE} from './lib';
import {Fonts, Logo} from './Reel';

/** the cover: the surgeon in camera, «ХУДЕЕТЕ РАДИ ЖИВОТА? А ЧТО БУДЕТ С ГРУДЬЮ?» */
export const Cover: React.FC = () => {
  const lines = ['ХУДЕЕТЕ', 'РАДИ *ЖИВОТА?*'];
  return (
    <AbsoluteFill style={{background: NAVY}}>
      <Fonts />
      <Img src={staticFile('cover.jpg')} style={{position: 'absolute', width: 1080, height: 1920, objectFit: 'cover', transform: 'scaleX(-1)'}} />
      <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(0,12,40,0.0) 0%, rgba(0,12,40,0.0) 45%, rgba(0,12,40,0.75) 70%, rgba(0,12,40,0.92) 100%)'}} />
      <div style={{position: 'absolute', left: 72, width: 936, top: 950}}>
        {lines.map((l, i) => (
          <div key={i} style={{fontFamily: BEBAS, fontSize: i ? 150 : 190, lineHeight: 0.92, color: WHITE, textShadow: '0 8px 30px rgba(0,5,20,0.6)'}}>
            {l.split(/(\*[^*]+\*)/).map((p, j) => p.startsWith('*') ? <span key={j} style={{color: PINK}}>{p.slice(1, -1)}</span> : <span key={j}>{p}</span>)}
          </div>
        ))}
        <div style={{display: 'inline-block', marginTop: 26, padding: '10px 30px 2px', borderRadius: 40, background: PINK, fontFamily: BEBAS, fontSize: 72, color: NAVY, lineHeight: 1.05}}>
          А ЧТО БУДЕТ С ГРУДЬЮ?</div>
      </div>
      <Logo />
    </AbsoluteFill>
  );
};
