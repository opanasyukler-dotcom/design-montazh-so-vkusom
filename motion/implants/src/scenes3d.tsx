import React, {useMemo} from 'react';
import {ThreeCanvas} from '@remotion/three';
import * as THREE from 'three';
import {RoundedBox} from '@react-three/drei';
import {Studio, MetalText, Wire, PhotoSlab, Floor} from './three3d';
import {K, S, eo, io, spr, lerp, clamp, PINK, W, H} from './lib';

/* ------------------------------------------------------------------ materials */
/** cohesive silicone gel in a textured shell: a warm translucent amber */
export const gel = {color: '#f7dfa8', transmission: 0.6, thickness: 1.0, roughness: 0.16, ior: 1.42, clearcoat: 1, clearcoatRoughness: 0.08,
  attenuationColor: '#f5d9a0', attenuationDistance: 4, sheen: 0.5, sheenColor: '#fff6e2', envMapIntensity: 1.6, emissive: '#7a5a22', emissiveIntensity: 0.18};
/** the same gel seen inside the body cut: opaque, so it reads through the frosted tissue */
const gelSolid = {color: '#f0c779', roughness: 0.28, metalness: 0, clearcoat: 1, clearcoatRoughness: 0.1, sheen: 0.5, sheenColor: '#fff2d0', emissive: '#6b4a12', emissiveIntensity: 0.25};
/** the body: frosted rosy glass */
const tissue = {color: '#f4cbc3', roughness: 0.3, clearcoat: 0.8, clearcoatRoughness: 0.2, sheen: 0.4, sheenColor: '#ffffff', envMapIntensity: 1.2,
  transparent: true, opacity: 0.5, depthWrite: false, side: THREE.DoubleSide};

const lacquer = {color: '#0d2152', roughness: 0.16, metalness: 0.35, clearcoat: 1, clearcoatRoughness: 0.04, envMapIntensity: 1.6};
const gold = {color: '#f7e3c2', metalness: 1, roughness: 0.32, envMapIntensity: 3, emissive: '#8a6a3c', emissiveIntensity: 0.35};

/* ------------------------------------------------------------------ an implant: a lathe dome; anat 0 = round, 1 = anatomical (teardrop) */
const implantGeo = (anat: number) => {
  const pts: THREE.Vector2[] = [new THREE.Vector2(0, 0)];
  const R = 1, Hh = 0.46, er = 0.07;
  pts.push(new THREE.Vector2(R - er, 0));
  for (let i = 0; i <= 6; i++) { const a = -Math.PI / 2 + (i / 6) * Math.PI / 2; pts.push(new THREE.Vector2(R - er + Math.cos(a) * er, er + Math.sin(a) * er)); }
  for (let i = 1; i <= 40; i++) { const a = (i / 40) * Math.PI / 2; pts.push(new THREE.Vector2(R * Math.pow(Math.cos(a), 0.55), er + (Hh - er) * Math.pow(Math.sin(a), 0.85))); }
  pts[pts.length - 1].x = 0;
  const g = new THREE.LatheGeometry(pts, 96); g.rotateX(Math.PI / 2);          // the base in the xy plane, the dome toward +z
  const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) {
    let x = p.getX(i), y = p.getY(i), z = p.getZ(i); const u = (y / R + 1) / 2;   // 0 at the lower pole, 1 at the upper
    x *= lerp(1, lerp(1.04, 0.7, Math.pow(u, 1.3)), anat);
    z *= lerp(1, lerp(1.35, 0.42, Math.pow(u, 0.9)), anat);
    y = y * lerp(1, 1.1, anat) - 0.05 * anat;
    p.setXYZ(i, x, y, z);
  }
  g.computeVertexNormals(); return g;
};
const GEO_ROUND = implantGeo(0), GEO_ANAT = implantGeo(1);
export const Implant: React.FC<{anat?: boolean; squish?: number}> = ({anat, squish = 0}) => (
  <mesh geometry={anat ? GEO_ANAT : GEO_ROUND} scale={[1 + squish * 0.12, 1 - squish * 0.08, 1 - squish * 0.3]}><meshPhysicalMaterial {...gel} /></mesh>
);

/* ------------------------------------------------------------------ the side profile of a chest; upper 0 = a smooth sloped upper pole, 1 = a full one */
const bez = (a: number[], b: number[], c: number[], d: number[], n: number) => Array.from({length: n + 1}, (_, i) => {
  const t = i / n, m = 1 - t; return [m * m * m * a[0] + 3 * m * m * t * b[0] + 3 * m * t * t * c[0] + t * t * t * d[0], m * m * m * a[1] + 3 * m * m * t * b[1] + 3 * m * t * t * c[1] + t * t * t * d[1]];
});
const profile = (upper: number) => {
  const L = (a: number[], b: number[]) => [lerp(a[0], b[0], upper), lerp(a[1], b[1], upper)];
  const top = [0.12, 1.1], c1 = L([0.42, 0.78], [0.78, 1.14]), c2 = L([1.1, 0.12], [1.52, 0.62]), nip = L([1.45, -0.3], [1.56, -0.22]);
  const up = bez(top, c1, c2, nip, 30);
  const low = bez(nip, [nip[0] + 0.06, -0.85], [0.9, -1.32], [0.18, -1.02], 30);
  return {up, low, nip};
};
/** a torso in profile, neck base to waist, facing right */
const bustGeo = (upper: number) => {
  const {up, low} = profile(upper); const s = new THREE.Shape();
  s.moveTo(-1.35, 2.3); s.lineTo(-0.12, 2.3); s.bezierCurveTo(0.04, 1.9, 0.1, 1.4, 0.12, 1.1);
  for (const [x, y] of up.slice(1)) s.lineTo(x, y);
  for (const [x, y] of low.slice(1)) s.lineTo(x, y);
  s.bezierCurveTo(0.14, -1.4, 0.22, -1.9, 0.18, -2.3); s.lineTo(-1.2, -2.3); s.bezierCurveTo(-1.45, -1.2, -1.55, 0.6, -1.35, 2.3);
  const g = new THREE.ExtrudeGeometry(s, {depth: 1.0, bevelEnabled: true, bevelThickness: 0.14, bevelSize: 0.1, bevelSegments: 6, curveSegments: 10});
  g.translate(0, 0, -0.5); g.computeVertexNormals(); return g;
};
const implantCut = (anat: boolean) => {
  const s = new THREE.Shape();
  if (anat) { s.moveTo(0.2, 0.82); s.bezierCurveTo(0.44, 0.62, 0.98, 0.05, 0.94, -0.45); s.bezierCurveTo(0.9, -0.88, 0.46, -0.98, 0.2, -0.94); }
  else { s.moveTo(0.2, 0.74); s.bezierCurveTo(0.7, 0.78, 1.0, 0.36, 1.0, -0.1); s.bezierCurveTo(1.0, -0.56, 0.7, -0.98, 0.2, -0.94); }
  s.closePath();
  const g = new THREE.ExtrudeGeometry(s, {depth: 0.55, bevelEnabled: true, bevelThickness: 0.1, bevelSize: 0.06, bevelSegments: 5, curveSegments: 24});
  g.translate(0, 0, -0.275); g.computeVertexNormals(); return g;
};
const CUT_ANAT = implantCut(true), CUT_ROUND = implantCut(false);

/** the chest in profile, in frosted glass; a pink line traces the upper pole; an implant may sit inside */
const Bust: React.FC<{upper: number; line: number; implant?: 'anat' | 'round'; imp?: number}> = ({upper, line, implant, imp = 0}) => {
  const key = Math.round(upper * 60);
  const geo = useMemo(() => bustGeo(key / 60), [key]);
  const pts = useMemo(() => profile(key / 60).up.map(([x, y]) => [x + 0.08, y + 0.03, 0.7] as [number, number, number]), [key]);
  return (
    <group>
      <mesh geometry={geo}><meshPhysicalMaterial {...tissue} /></mesh>
      {implant && imp > 0 && <mesh geometry={implant === 'anat' ? CUT_ANAT : CUT_ROUND} position={[lerp(0.9, 0, imp), 0, 0]} scale={lerp(0.6, 1, imp)}>
        <meshPhysicalMaterial {...gelSolid} transparent opacity={clamp(imp * 2)} /></mesh>}
      <Wire pts={pts} p={line} r={0.028} mat={{color: PINK, emissive: PINK, emissiveIntensity: 0.6, roughness: 0.3, metalness: 0.2}} />
    </group>
  );
};

/* ------------------------------------------------------------------ the scenes (full screen, the brand navy studio) */
const Full: React.FC<{children: React.ReactNode; cam?: [number, number, number]; fov?: number}> = ({children, cam = [0, 0, 8], fov = 32}) => (
  <ThreeCanvas width={W} height={H} camera={{position: cam, fov}} gl={{antialias: true}} style={{position: 'absolute', left: 0, top: 0}}>
    <Studio />
    {children}
  </ThreeCanvas>
);

/** «Пациент ставит задачу»: the profile; a full upper pole, then a smooth contour */
/* ------------------------------------------------------------------ the realistic torso (MakeHuman base mesh, CC0; tools/torso_mh.py) */
export type TorsoData = {geo: THREE.BufferGeometry; info: Record<'smooth' | 'full', {nip: number[]; prof: number[][]}>};
export const buildTorso = (d: any): TorsoData => {
  const g = new THREE.BufferGeometry();
  const base = new Float32Array(d.pos.smooth), full = new Float32Array(d.pos.full);
  const delta = new Float32Array(full.length); for (let i = 0; i < full.length; i++) delta[i] = full[i] - base[i];
  g.setAttribute('position', new THREE.BufferAttribute(base, 3)); g.setIndex(d.index);
  g.morphAttributes.position = [new THREE.BufferAttribute(delta, 3)]; g.morphTargetsRelative = true;
  g.computeVertexNormals();
  // normals of the full state, so the morph shades right
  const g2 = new THREE.BufferGeometry(); g2.setAttribute('position', new THREE.BufferAttribute(full, 3)); g2.setIndex(d.index); g2.computeVertexNormals();
  const n0 = g.attributes.normal.array as Float32Array, n1 = g2.attributes.normal.array as Float32Array, dn = new Float32Array(n0.length);
  for (let i = 0; i < n0.length; i++) dn[i] = n1[i] - n0[i];
  g.morphAttributes.normal = [new THREE.BufferAttribute(dn, 3)];
  return {geo: g, info: d.info};
};
const skin = {color: '#e9bba6', roughness: 0.52, metalness: 0, sheen: 0.7, sheenRoughness: 0.5, sheenColor: '#ffd8c8', clearcoat: 0.15, clearcoatRoughness: 0.5, envMapIntensity: 0.9};
const xray = {color: '#9fc3ff', roughness: 0.3, metalness: 0, emissive: '#2c5aa8', emissiveIntensity: 0.55, clearcoat: 0.6, envMapIntensity: 1.2, transparent: true, depthWrite: false};
/** the torso: full = 0 smooth upper pole, 1 full; x = 0 skin, 1 «X-ray» (bluish see-through, the implant glowing inside) */
const Torso: React.FC<{d: TorsoData; full: number; x?: number; line?: number; implant?: 'anat' | 'round'; imp?: number}> = ({d, full, x = 0, line = 0, implant, imp = 0}) => {
  const L = (a: number[], b: number[]) => a.map((v, i) => lerp(v, b[i], full));
  const nip = L(d.info.smooth.nip, d.info.full.nip);
  const n = Math.min(d.info.smooth.prof.length, d.info.full.prof.length);
  const prof = Array.from({length: n}, (_, i) => L(d.info.smooth.prof[i], d.info.full.prof[i]))
    .filter((p) => p[1] >= nip[1] - 0.02 && p[1] <= nip[1] + 1.35).map((p) => [p[0], p[1], p[2] + 0.025] as [number, number, number]);
  const kq = Math.round(line * 40) / 40;
  return (
    <group>
      <mesh geometry={d.geo} morphTargetInfluences={[full]} renderOrder={2}>
        <meshPhysicalMaterial {...skin} transparent opacity={1 - 0.78 * x} depthWrite={x < 0.5} />
      </mesh>
      {x > 0.01 && <mesh geometry={d.geo} morphTargetInfluences={[full]} scale={1.002} renderOrder={3}><meshPhysicalMaterial {...xray} opacity={0.42 * x} /></mesh>}
      {implant && imp > 0 && <group position={[nip[0], nip[1] + (implant === 'round' ? 0.12 : 0.02), 0.42]} scale={[0.6 * lerp(0.3, 1, imp), 0.6 * lerp(0.3, 1, imp), 0.75 * lerp(0.3, 1, imp)]} renderOrder={1}>
        <mesh geometry={implant === 'anat' ? GEO_ANAT : GEO_ROUND}><meshPhysicalMaterial {...gelSolid} emissiveIntensity={0.6} transparent opacity={clamp(imp * 2)} /></mesh>
      </group>}
    </group>
  );
};

/** «Пациент ставит задачу»: the torso turning to profile; the upper pole fills, then becomes a smooth slope */
export const Task3D: React.FC<{t: number; d: TorsoData | null}> = ({t, d}) => {
  if (!d) return null;
  const a = S.task, sIn = spr(t, a, 14, 1, 90);
  const full = 0.5 + 0.5 * io(t, K.verh - 0.1, 0.9) - io(t, K.nat - 0.35, 1.0);
  return (
    <Full cam={[0, 0, 9]}>
      <group position={[-0.75, -0.15, 0]} rotation={[0.04, lerp(0.2, 1.22, sIn) + 0.05 * Math.sin(t * 0.6), 0]} scale={lerp(0.5, 0.62, sIn)}>
        <Torso d={d} full={clamp(full)} line={io(t, K.verh, 0.7)} />
      </group>
    </Full>
  );
};

/** «анатомических … формообразующий»: the teardrop implant turning in the light */
export const Anat3D: React.FC<{t: number}> = ({t}) => {
  const a = S.anat3d, s = spr(t, a, 12, 1, 95);
  return (
    <Full cam={[0, 0, 7]}>
      <group position={[0, 0.05, 0]} rotation={[lerp(-1.2, 0.12, s) + 0.05 * Math.sin(t), lerp(2.6, 0, s) + (t - a) * 0.5 - 0.45, lerp(0.4, 0, s)]} scale={lerp(0.25, 0.8, s)}>
        <Implant anat />
      </group>
      <Floor y={-1.25} o={0.35} />
    </Full>
  );
};

/** the cut: the anatomical implant in a smooth, natural profile; or the round one with a fuller upper pole */
/** the cut: the torso turns to X-ray, the anatomical implant (a smooth slope) or the round one (a fuller upper pole) inside */
export const Cut3D: React.FC<{t: number; a: number; kind: 'anat' | 'round'; d: TorsoData | null}> = ({t, a, kind, d}) => {
  if (!d) return null;
  const sIn = spr(t, a, 14, 1, 90), x = io(t, a + 0.3, 0.6), imp = io(t, a + 0.55, 0.8);
  const full = kind === 'anat' ? 0.1 : lerp(0.4, 1, io(t, a + 0.7, 0.9));
  return (
    <Full cam={[0, 0, 9]}>
      <group position={[-0.75, -0.15, 0]} rotation={[0.04, lerp(0.6, 1.3, sIn) + 0.04 * Math.sin(t * 0.7), 0]} scale={lerp(0.5, 0.62, sIn)}>
        <Torso d={d} full={full} x={x} line={io(t, a + 1.2, 0.7)} implant={kind} imp={imp} />
      </group>
    </Full>
  );
};

/** the result: three glass slabs on a turning ring, each collage comes to the front in turn */
export const Carousel3D: React.FC<{t: number; tex: (THREE.Texture | null)[]}> = ({t, tex}) => {
  const a = S.result, sIn = spr(t, a, 14, 1, 90);
  const steps = [a + 1.45, a + 2.95];
  const turn = io(t, steps[0], 0.55) + io(t, steps[1], 0.55);
  const R = 2.9, w = 1.5, h = w * 1920 / 1080;
  return (
    <Full cam={[0, 0, 11]} fov={30}>
      <group position={[0, -0.12, lerp(-6, -R, sIn)]} rotation={[0, turn * (Math.PI / 6), 0]}>
        {tex.map((tx, i) => {
          const ang = -i * Math.PI / 6;
          return <group key={i} position={[Math.sin(ang) * R, 0, Math.cos(ang) * R]} rotation={[0, ang, 0]}><PhotoSlab tex={tx} w={w} h={h} /></group>;
        })}
      </group>
    </Full>
  );
};

/** «ваша задача … а задача уже моя»: two glass tiles, ВЫ above and ХИРУРГ below */
export const Split3D: React.FC<{t: number}> = ({t}) => {
  const s1 = spr(t, S.you + 0.1, 12, 1, 100), s2 = spr(t, K.vybr - 0.1, 12, 1, 100);
  return (
    <Full cam={[0, 0, 10]}>
      <group position={[0, 1.46, 0]} rotation={[lerp(-1.1, 0.08 * Math.sin(t), s1), lerp(2.6, 0.22 * Math.sin(t * 0.7), s1), 0]} scale={lerp(0.2, 1, s1)}>
        <RoundedBox args={[1.9, 1.1, 0.3]} radius={0.15} smoothness={6}><meshPhysicalMaterial {...lacquer} /></RoundedBox>
        <group position={[0, 0, 0.2]}><MetalText text="ВЫ" size={0.66} depth={0.14} mat={gold} /></group>
      </group>
      {s2 > 0.001 && <group position={[0, -0.22, 0]} rotation={[lerp(-1.1, 0.08 * Math.sin(t + 1), s2), lerp(-2.6, 0.22 * Math.sin(t * 0.7 + 1), s2), 0]} scale={lerp(0.2, 1, s2)}>
        <RoundedBox args={[2.4, 1.1, 0.3]} radius={0.15} smoothness={6}><meshPhysicalMaterial {...lacquer} /></RoundedBox>
        <group position={[0, 0, 0.2]}><MetalText text="ХИРУРГ" size={0.56} depth={0.13} mat={gold} /></group>
      </group>}
    </Full>
  );
};
