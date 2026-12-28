import React from 'react';
import {AbsoluteFill, Img, staticFile} from 'remotion';
import {BEBAS, MONT, NAVY, PINK, WHITE} from './lib';
import {Fonts, Logo} from './Reel';

/** the covers: main — the surgeon in the operating room; friend — the patient in the green blouse (her face blurred) */
export const Cover: React.FC<{kind: 'main' | 'friend'}> = ({kind}) => {
  const main = kind === 'main';
  const lines = main ? ['«ТЯЖЕЛО ДАЖЕ', 'НАГНУТЬСЯ, КОГДА', '*ТАКОЙ ЖИВОТ»*'] : ['«ТЫ МНЕ ТЕПЕРЬ', '*НЕ ПОДРУГА!*»'];
  return (
    <AbsoluteFill style={{background: NAVY}}>
      <Fonts />
      <Img src={staticFile(main ? 'cover_main.jpg' : 'cover_friend.jpg')} style={{position: 'absolute', width: 1080, height: 1920, objectFit: 'cover'}} />
      <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(0,12,40,0.0) 0%, rgba(0,12,40,0.0) 45%, rgba(0,12,40,0.75) 72%, rgba(0,12,40,0.9) 100%)'}} />
      <div style={{position: 'absolute', left: 72, width: 936, top: 940}}>
        {lines.map((l, i) => (
          <div key={i} style={{fontFamily: BEBAS, fontSize: main ? 128 : 150, lineHeight: 0.92, color: WHITE, textShadow: '0 8px 30px rgba(0,5,20,0.6)'}}>
            {l.split(/(\*[^*]+\*)/).map((p, j) => p.startsWith('*') ? <span key={j} style={{color: PINK}}>{p.slice(1, -1)}</span> : <span key={j}>{p}</span>)}
          </div>
        ))}
        <div style={{display: 'inline-block', marginTop: 26, padding: '8px 26px', borderRadius: 40, border: `2px solid ${PINK}`, fontFamily: MONT, fontWeight: 400, fontSize: 34, color: WHITE}}>
          {main ? 'убираю его за одну операцию' : '3 недели после операции'}</div>
      </div>
      <Logo />
    </AbsoluteFill>
  );
};
