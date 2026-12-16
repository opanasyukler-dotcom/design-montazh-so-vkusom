import React from 'react';
import {AbsoluteFill, Img, staticFile} from 'remotion';
import {MONT, NAVY, WHITE} from './lib';
import {Words} from './ui';
import {Fonts, useBody} from './Reel';
import {Mirror3D} from './scenes3d';

/** the cover: the mirror, the reflection already the body she wanted; the headline above */
export const Cover: React.FC = () => {
  const body = useBody();
  return (
    <AbsoluteFill style={{background: NAVY}}>
      <Fonts />
      <Mirror3D t={10} a={0} d={body} final />
      <div style={{position: 'absolute', left: -200, width: 1480, top: 120, height: 760,
        background: 'radial-gradient(50% 50% at 50% 50%, rgba(0,12,40,0.85) 0%, rgba(0,12,40,0.55) 45%, rgba(0,12,40,0) 100%)'}} />
      <div style={{position: 'absolute', left: 80, width: 920, top: 260}}>
        <Words t={9} a={0} text="Я *ГОД* БОЯЛАСЬ ОПЕРАЦИИ. А ПОТОМ РЕШИЛАСЬ *ЗА НЕДЕЛЮ*" size={104} align="center" />
        <div style={{marginTop: 22, fontFamily: MONT, fontWeight: 300, fontSize: 40, color: WHITE, textAlign: 'center'}}>История моей пациентки после двух родов</div>
      </div>
      <div style={{position: 'absolute', left: 0, top: 1300, width: 1080, height: 620, background: 'linear-gradient(180deg, rgba(0,12,40,0) 0%, rgba(0,12,40,0.6) 60%, rgba(0,12,40,0.85) 100%)'}} />
      <Img src={staticFile('logo.png')} style={{position: 'absolute', left: 390, top: 1545, width: 300, opacity: 0.92, filter: 'brightness(0) invert(1)'}} />
    </AbsoluteFill>
  );
};
