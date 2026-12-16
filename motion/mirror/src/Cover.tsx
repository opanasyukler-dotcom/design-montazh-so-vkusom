import React from 'react';
import {AbsoluteFill, Img, staticFile} from 'remotion';
import {BEBAS, MONT, NAVY, PINK, WHITE} from './lib';
import {Collage, Fonts} from './Reel';

/** the cover: the front collage (before | after), the headline in the dark above the shoulders */
export const Cover: React.FC = () => (
  <AbsoluteFill style={{background: NAVY}}>
    <Fonts />
    <Collage t={9} a={0} v="front" />
    <div style={{position: 'absolute', left: 60, width: 960, top: 1180, textAlign: 'center'}}>
      <div style={{fontFamily: BEBAS, fontSize: 96, lineHeight: 1, color: WHITE}}>Я <span style={{color: PINK}}>ГОД</span> БОЯЛАСЬ ОПЕРАЦИИ.</div>
      <div style={{fontFamily: BEBAS, fontSize: 96, lineHeight: 1, color: WHITE}}>А ПОТОМ РЕШИЛАСЬ <span style={{color: PINK}}>ЗА НЕДЕЛЮ</span></div>
      <div style={{marginTop: 14, fontFamily: MONT, fontWeight: 300, fontSize: 34, color: WHITE}}>История моей пациентки после двух родов</div>
    </div>
    <Img src={staticFile('logo.png')} style={{position: 'absolute', left: 390, top: 1545, width: 300, opacity: 0.92, filter: 'brightness(0) invert(1)'}} />
  </AbsoluteFill>
);
