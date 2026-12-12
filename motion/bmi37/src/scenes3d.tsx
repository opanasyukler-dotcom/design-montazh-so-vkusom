import React from 'react';
import {ThreeCanvas} from '@remotion/three';
import {staticFile} from 'remotion';
import * as THREE from 'three';
import {RoundedBox} from '@react-three/drei';
import {Studio, NumTile, MetalText, Arc, Wire, PhotoSlab, useTex, breastGeo, glass, champagne, ceramic, acrylic, Floor} from './three3d';
import {K, S, eo, io, spr, lerp, clamp, PINK} from './lib';


/** 0–2.9 s: the photo in a glass slab, a champagne «37» flying in, a glass gauge filling to 37 */
export const Hook3D: React.FC<{t: number}> = ({t}) => {
  const sIn = spr(t, 0.0, 14), sN = spr(t, 0.22, 11, 1, 100);
  const out = io(t, 2.25, 0.6);                                          // the camera dives into the number
  const ring = io(t, 0.55, 1.2) * 37 / 50;
  const tex = useTex(staticFile('photo_clean.png'));
  return (
    <ThreeCanvas width={1080} height={1920} camera={{position: [0, 0, lerp(9, 4.2, out)], fov: 35}} gl={{antialias: true}}>
      <Studio />
      <group position={[0, -0.02, 0]} rotation={[0.04 * Math.sin(t * 1.3), lerp(-0.9, 0.08 * Math.sin(t * 0.9), sIn), 0]} scale={lerp(0.85, 1, sIn)}>
        <PhotoSlab tex={tex} w={2.36} h={2.55} />
      </group>
      <group position={[0, lerp(-0.2, -0.82, sN), lerp(-9, 0.9, sN)]} rotation={[lerp(1.4, 0.06 * Math.sin(t * 1.6), sN), lerp(4.2, -0.18 + 0.1 * Math.sin(t * 1.1), sN), lerp(0.6, 0, sN)]}>
        <MetalText text="37" size={0.85} depth={0.26} />
        <group position={[0, 0.68, 0]}><MetalText text="ИМТ" size={0.22} depth={0.06} /></group>
        <group position={[0, 0.05, -0.15]}>
          <Arc r={0.86} tube={0.028} p={1} mat={{...glass, thickness: 0.2, transmission: 0.9, opacity: 0.5, transparent: true}} />
          <Arc r={0.86} tube={0.05} p={ring} mat={{color: PINK, metalness: 0.6, roughness: 0.25, clearcoat: 1, emissive: PINK, emissiveIntensity: 0.15}} />
        </group>
      </group>
      <Floor y={-2.4} o={0.35} />
    </ThreeCanvas>
  );
};

/** a section number: an acrylic tile with a metal number, spun in on several axes, then floating (drawn over video) */
export const Tile3D: React.FC<{t: number; a: number; b: number; text: string}> = ({t, a, b, text}) => {
  const s = spr(t, a, 12, 1, 110), o = io(t, b - 0.4, 0.4);
  if (t < a || t >= b) return null;
  return (
    <ThreeCanvas width={440} height={440} camera={{position: [0, 0, 5], fov: 30}} gl={{alpha: true, antialias: true}} style={{position: 'absolute', left: 44, top: 240}}>
      <Studio bg={false} />
      <group rotation={[lerp(-1.2, 0.18 * Math.sin(t * 1.2), s) + o * 1.2, lerp(3.4, -0.32 + 0.12 * Math.sin(t), s) - o * 2.5, lerp(-0.5, 0.05, s)]} scale={lerp(0.2, 1, s) * (1 - o * 0.6)}
        position={[0, 0.06 * Math.sin(t * 1.7), 0]}>
        <NumTile text={text} overVideo w={1.45} h={1.45} size={0.92} />
      </group>
    </ThreeCanvas>
  );
};

/** the diastasis: two acrylic muscle bands apart, champagne stitches pull them together; then a glass ring narrows (the waist) */
export const Abd3D: React.FC<{t: number}> = ({t}) => {
  const join = io(t, K.dia + 0.5, 0.9); const gap = lerp(0.9, 0.06, join);
  const sIn = spr(t, S.abd + 0.1, 13);
  const waist = spr(t, K.tal + 0.15, 11); const r = lerp(1.55, 1.08, waist);
  return (
    <ThreeCanvas width={1080} height={752} camera={{position: [0, 0, 6.2], fov: 32}} gl={{antialias: true}} style={{position: 'absolute', left: 0, top: 1168}}>
      <Studio />
      <group position={[0.75, -0.05, 0]} rotation={[0.18 + 0.04 * Math.sin(t), -0.35 + 0.1 * Math.sin(t * 0.7), 0]} scale={lerp(0.5, 1, sIn)}>
        {[-1, 1].map((sg) => (
          <mesh key={sg} position={[sg * (gap / 2 + 0.3), 0, 0]}>
            <capsuleGeometry args={[0.3, 1.5, 12, 32]} />
            <meshPhysicalMaterial color="#e2a39c" roughness={0.22} clearcoat={1} clearcoatRoughness={0.08} sheen={0.5} sheenColor="#ffffff" />
          </mesh>
        ))}
        {[0, 1, 2, 3, 4].map((i) => {
          const s = spr(t, K.dia + 0.45 + i * 0.16, 12);
          return (
            <mesh key={i} position={[0, -0.7 + i * 0.35, 0.18]} rotation={[0, Math.PI / 2, 0]} scale={[s, s, lerp(1.6, 1, join) * s]}>
              <torusGeometry args={[0.2, 0.035, 16, 48]} />
              <meshPhysicalMaterial {...champagne} />
            </mesh>
          );
        })}
        <mesh rotation={[Math.PI / 2 - 0.25, 0, 0]} scale={[r * clamp(waist * 1.3), r * clamp(waist * 1.3), 1]}>
          <torusGeometry args={[1, 0.045, 24, 128]} />
          <meshPhysicalMaterial {...glass} thickness={0.3} />
        </mesh>
        {[-1, 1].map((sg) => (
          <mesh key={'c' + sg} position={[sg * lerp(2.4, r + 0.32, waist), 0, 0]} rotation={[0, 0, sg * Math.PI / 2]} scale={clamp(waist * 1.4)}>
            <coneGeometry args={[0.14, 0.38, 32]} />
            <meshPhysicalMaterial {...champagne} />
          </mesh>
        ))}
      </group>
      <Floor y={-1.4} o={0.35} />
    </ThreeCanvas>
  );
};

/** a point on the dome (unit radius, height h) in its local frame, a little in front of the surface */
const onDome = (x: number, y: number, h = 0.62): [number, number, number] => [x, y, h * Math.sqrt(Math.max(0, 1 - x * x - y * y)) + 0.035];
const keyhole = Array.from({length: 40}, (_, i) => { const a = Math.PI * 0.62 + (i / 39) * Math.PI * 1.76; return onDome(0.22 * Math.cos(a), 0.12 + 0.22 * Math.sin(a)); });
const legL = [onDome(-0.13, -0.06), onDome(-0.22, -0.34), onDome(-0.3, -0.62)], legR = legL.map(([x, y]) => onDome(-x, y));
const fold = Array.from({length: 30}, (_, i) => { const u = -0.82 + (i / 29) * 1.64; return onDome(u, -0.62 - 0.22 * (1 - (u / 0.82) ** 2)); });
const scarV = [onDome(0, -0.1), onDome(0, -0.45), onDome(0, -0.8)];

/** the breast: ceramic domes; the anchor (inverted-T) pattern drawn on them in champagne wire; smaller and higher after; a glass coin «2» */
export const Breast3D: React.FC<{t: number}> = ({t}) => {
  const sIn = spr(t, S.breast + 0.05, 13); const m = spr(t, K.umn + 0.1, 15, 1, 90);
  const pk = io(t, K.tobr, 0.6), pl = io(t, K.tobr + 0.45, 0.35), pf = io(t, K.tobr + 0.75, 0.5);
  const coin = spr(t, K.dvo - 0.05, 10);
  return (
    <ThreeCanvas width={1080} height={1920} camera={{position: [0, 0, 9], fov: 35}} gl={{antialias: true}}>
      <Studio />
      <group position={[0, lerp(-0.6, 0.1, sIn), 0]} rotation={[-0.42 + 0.03 * Math.sin(t), 0.1 * Math.sin(t * 0.6), 0]} scale={lerp(0.5, 0.72, sIn)}>
        {[-1, 1].map((sg) => (
          <group key={sg} position={[sg * 0.98, lerp(-0.25, 0.22, m), 0]} rotation={[0, sg * 0.28, 0]} scale={[lerp(0.86, 0.68, m), lerp(1.06, 0.68, m), lerp(0.86, 0.72, m)]}>
            <mesh geometry={breastGeo} rotation={[Math.PI / 2, 0, 0]}><meshPhysicalMaterial {...ceramic} /></mesh>
            <mesh position={onDome(0, lerp(-0.22, 0.12, m))}><circleGeometry args={[0.15, 48]} /><meshPhysicalMaterial color="#c98f8a" roughness={0.6} /></mesh>
            <group>
              <Wire pts={keyhole} p={pk * (1 - m)} r={0.022} />
              <Wire pts={legL} p={pl * (1 - m)} r={0.022} /><Wire pts={legR} p={pl * (1 - m)} r={0.022} />
              <Wire pts={fold} p={Math.max(pf, m > 0.01 ? 1 : 0)} r={0.022} />
              <Wire pts={scarV} p={m} r={0.022} />
            </group>
          </group>
        ))}
      </group>
      <group position={[0.25, -1.45, 0.6]} rotation={[0.1, lerp(Math.PI * 1.5, -0.25 + 0.15 * Math.sin(t * 1.4), coin), 0]} scale={coin}>
        <mesh rotation={[Math.PI / 2, 0, 0]}><cylinderGeometry args={[0.46, 0.46, 0.14, 64]} /><meshPhysicalMaterial {...glass} thickness={0.3} /></mesh>
        <group position={[0, 0, 0.08]}><MetalText text="2" size={0.5} depth={0.1} /></group>
      </group>
      <Floor y={-2.3} o={0.3} />
    </ThreeCanvas>
  );
};

/** one glass slab, «ОПЕРАЦИЯ», splits in two: «1» and «2», each an «ЭТАП» */
export const Split3D: React.FC<{t: number}> = ({t}) => {
  const sIn = spr(t, S.split - 0.1, 13); const sp = spr(t, K.dva - 0.22, 12, 1, 100);
  const out = io(t, S.plan - 0.15, 0.45);
  return (
    <ThreeCanvas width={1080} height={1920} camera={{position: [0, 0, lerp(12, 10.5, io(t, S.split, 1.6))], fov: 35}} gl={{antialias: true}}>
      <Studio />
      <group position={[0, lerp(-1.2, 0.1, sIn) + out * -2.2, 0]} rotation={[lerp(0.9, 0.1 + 0.03 * Math.sin(t), sIn), 0.1 * Math.sin(t * 0.8), 0]} scale={(1 - out * 0.4)}>
        {[-1, 1].map((sg, i) => (
          <group key={sg} position={[sg * lerp(0.81, 1.15, sp), 0, sp * 0.35]} rotation={[0, sg * -0.32 * sp, sg * 0.04 * sp]}>
            <RoundedBox args={[1.6, 1.9, 0.36]} radius={0.14} smoothness={6}><meshPhysicalMaterial {...glass} /></RoundedBox>
            <group position={[0, 0.12, 0.12]} scale={clamp(sp * 1.2)}><MetalText text={String(i + 1)} size={0.95} depth={0.16} /></group>
            <group position={[0, -0.62, 0.12]} scale={clamp(sp * 1.2)}><MetalText text="ЭТАП" size={0.24} depth={0.05} /></group>
          </group>
        ))}
        <group position={[0, 0, 0.3]} scale={1 - clamp(sp * 1.6)}><MetalText text="ОПЕРАЦИЯ" size={0.42} depth={0.1} /></group>
      </group>
      <Floor y={-1.9} o={0.35} />
    </ThreeCanvas>
  );
};
