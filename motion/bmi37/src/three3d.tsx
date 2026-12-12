import React, {useEffect, useMemo, useState} from 'react';
import * as THREE from 'three';
import {continueRender, delayRender} from 'remotion';
import {Environment, Lightformer, RoundedBox, ContactShadows} from '@react-three/drei';
import {FontLoader} from 'three/examples/jsm/loaders/FontLoader.js';
import {TextGeometry} from 'three/examples/jsm/geometries/TextGeometry.js';
import bebas from './gen/bebas.json';
import {CHAMP, PINK, NAVY} from './lib';

/** the studio: soft area lights reflected in glass and metal, a rim in the brand pink */
const glowTex = (() => {
  if (typeof document === 'undefined') return null;
  const c = document.createElement('canvas'); c.width = c.height = 512; const g = c.getContext('2d')!;
  const r = g.createRadialGradient(256, 230, 10, 256, 256, 256);
  r.addColorStop(0, '#3b3f66'); r.addColorStop(0.4, '#14214a'); r.addColorStop(1, '#000c28');
  g.fillStyle = r; g.fillRect(0, 0, 512, 512); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
})();
/** a soft lit backdrop far behind, so glass has light to bend */
export const Backplate: React.FC = () => (
  <mesh position={[0, 0.5, -6]}><planeGeometry args={[30, 30]} /><meshBasicMaterial map={glowTex} toneMapped={false} /></mesh>
);
export const Studio: React.FC<{bg?: boolean}> = ({bg = true}) => (
  <>
    {bg && <color attach="background" args={[NAVY]} />}
    {bg && <Backplate />}
    <ambientLight intensity={0.25} />
    <directionalLight position={[3, 5, 6]} intensity={1.6} />
    <directionalLight position={[-4, -2, 3]} intensity={0.5} color={PINK} />
    <Environment resolution={128} frames={1}>
      <Lightformer form="rect" intensity={3.2} position={[0, 4, 4]} scale={[8, 2.2, 1]} />
      <Lightformer form="rect" intensity={1.6} color={PINK} position={[-5, 0, 2]} rotation-y={Math.PI / 2} scale={[4, 6, 1]} />
      <Lightformer form="rect" intensity={1.4} position={[5, 1, 1]} rotation-y={-Math.PI / 2} scale={[3, 6, 1]} />
      <Lightformer form="ring" intensity={2} color={CHAMP} position={[0, -3, 3]} scale={2.5} />
    </Environment>
  </>
);

export const glass = {transmission: 1, thickness: 0.8, roughness: 0.12, color: '#fff6f4', iridescence: 0.25, iridescenceIOR: 1.3, ior: 1.5, clearcoat: 1, clearcoatRoughness: 0.05, attenuationColor: '#f3dcd8', attenuationDistance: 3, envMapIntensity: 1.3};
/** for canvases drawn over video, where transmission has nothing to see through: a clear acrylic */
export const acrylic = {color: '#f6e9e6', transparent: true, opacity: 0.42, roughness: 0.08, metalness: 0, clearcoat: 1, clearcoatRoughness: 0.04, envMapIntensity: 1.6};
export const champagne = {color: '#f0d9b5', metalness: 1, roughness: 0.28, envMapIntensity: 2.2};
export const ceramic = {color: '#ecc9c2', roughness: 0.55, metalness: 0, clearcoat: 0.35, clearcoatRoughness: 0.4, sheen: 0.4, sheenColor: '#ffffff'};

/** extruded Bebas text in polished champagne metal, bevelled (geometry built synchronously, so the frame never waits) */
const FONT = new FontLoader().parse(bebas as any);
const _tg: Record<string, THREE.BufferGeometry> = {};
export const textGeo = (text: string, size: number, depth: number) => {
  const k = `${text}|${size}|${depth}`;
  if (!_tg[k]) {
    const g = new TextGeometry(text, {font: FONT, size, depth, curveSegments: 10, bevelEnabled: true, bevelSize: size * 0.025, bevelThickness: size * 0.03, bevelSegments: 4});
    g.center(); g.computeVertexNormals(); _tg[k] = g;
  }
  return _tg[k];
};
export const MetalText: React.FC<{text: string; size?: number; depth?: number; mat?: any}> = ({text, size = 1, depth = 0.25, mat}) => (
  <mesh geometry={textGeo(text, size, depth)}><meshPhysicalMaterial {...(mat || champagne)} /></mesh>
);

/** a glass (or acrylic) tile with a metal number standing in it */
export const NumTile: React.FC<{text: string; w?: number; h?: number; overVideo?: boolean; size?: number}> = ({text, w = 1.5, h = 1.5, overVideo, size = 0.9}) => (
  <group>
    <RoundedBox args={[w, h, 0.32]} radius={0.16} smoothness={6}>
      <meshPhysicalMaterial {...(overVideo ? acrylic : glass)} />
    </RoundedBox>
    <group position={[0, 0, 0.1]}><MetalText text={text} size={size} depth={0.16} /></group>
  </group>
);

/** an arc of a torus (a gauge), p = filled part 0..1 */
export const Arc: React.FC<{r: number; tube: number; p: number; mat: any}> = ({r, tube, p, mat}) => {
  const geo = useMemo(() => new THREE.TorusGeometry(r, tube, 24, 160, Math.max(0.001, p) * Math.PI * 2), [r, tube, Math.round(p * 400)]);
  return <mesh geometry={geo} rotation={[0, 0, Math.PI / 2]} scale={[-1, 1, 1]}><meshPhysicalMaterial {...mat} /></mesh>;
};

/** a metal line drawn along points, p = drawn part */
export const Wire: React.FC<{pts: [number, number, number][]; p: number; r?: number; mat?: any; closed?: boolean}> = ({pts, p, r = 0.02, mat, closed}) => {
  const geo = useMemo(() => new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts.map((v) => new THREE.Vector3(...v)), closed), 160, r, 10, closed), [JSON.stringify(pts), r]);
  const n = geo.index ? geo.index.count : 0; geo.setDrawRange(0, Math.floor(n * Math.max(0, Math.min(1, p)) / 60) * 60);
  if (p <= 0) return null;
  return <mesh geometry={geo}><meshPhysicalMaterial {...(mat || champagne)} /></mesh>;
};

/** an image as a texture, loaded before the frame is captured */
export const useTex = (src: string) => {
  const [tex, set] = useState<THREE.Texture | null>(null);
  const [h] = useState(() => delayRender('tex ' + src));
  useEffect(() => {
    new THREE.TextureLoader().load(src, (t) => { t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; set(t); continueRender(h); }, undefined, () => continueRender(h));
  }, [src]);
  return tex;
};

/** a rounded-rectangle photo plane, set in a thick glass frame */
export const PhotoSlab: React.FC<{tex: THREE.Texture | null; w: number; h: number}> = ({tex, w, h}) => {
  const shape = useMemo(() => {
    const s = new THREE.Shape(), r = 0.12, x = -w / 2, y = -h / 2;
    s.moveTo(x + r, y); s.lineTo(x + w - r, y); s.quadraticCurveTo(x + w, y, x + w, y + r); s.lineTo(x + w, y + h - r); s.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
    s.lineTo(x + r, y + h); s.quadraticCurveTo(x, y + h, x, y + h - r); s.lineTo(x, y + r); s.quadraticCurveTo(x, y, x + r, y); return s;
  }, [w, h]);
  const geo = useMemo(() => { const g = new THREE.ShapeGeometry(shape, 12); const uv = g.attributes.uv; const pos = g.attributes.position;
    for (let i = 0; i < uv.count; i++) uv.setXY(i, (pos.getX(i) + w / 2) / w, (pos.getY(i) + h / 2) / h); return g; }, [shape]);
  return (
    <group>
      <RoundedBox args={[w + 0.16, h + 0.16, 0.18]} radius={0.16} smoothness={6} position={[0, 0, -0.1]}><meshPhysicalMaterial {...glass} thickness={0.4} /></RoundedBox>
      {tex && <mesh geometry={geo} position={[0, 0, 0.002]}><meshBasicMaterial map={tex} toneMapped={false} /></mesh>}
    </group>
  );
};

/** a stylised breast: a lathe of a soft teardrop, turned to face the camera */
export const breastGeo = (() => {
  const pts: THREE.Vector2[] = [];
  for (let i = 0; i <= 40; i++) { const a = (i / 40) * Math.PI / 2; pts.push(new THREE.Vector2(Math.cos(a) * 1.0, Math.sin(a) * 0.62)); }
  return new THREE.LatheGeometry(pts, 96);
})();

export const Floor: React.FC<{y: number; o?: number}> = ({y, o = 0.45}) => <ContactShadows position={[0, y, 0]} opacity={o} blur={2.6} scale={10} far={4} />;
