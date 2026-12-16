import React, {useMemo} from 'react';
import {ThreeCanvas} from '@remotion/three';
import * as THREE from 'three';
import {Studio, Floor, Wire, champagne} from './three3d';
import {K, S, eo, io, spr, lerp, clamp, PINK, W, H} from './lib';

/* ------------------------------------------------------------------ the body (MakeHuman base mesh, CC0; tools/body_mh.py)
   base = before (a softer, lower breast, hip dips); morph 0 «breast» = after the implants; morph 1 «glutes» = the dips filled */
export type BodyData = {geo: THREE.BufferGeometry; anchors: Record<string, number[]>};
export const buildBody = (d: any): BodyData => {
  const g = new THREE.BufferGeometry();
  const base = new Float32Array(d.pos);
  g.setAttribute('position', new THREE.BufferAttribute(base, 3)); g.setIndex(d.index); g.computeVertexNormals();
  const n0 = g.attributes.normal.array as Float32Array;
  const pm: THREE.BufferAttribute[] = [], nm: THREE.BufferAttribute[] = [];
  for (const k of ['breast', 'glutes']) {
    const dl = new Float32Array(d.d[k]); pm.push(new THREE.BufferAttribute(dl, 3));
    const full = new Float32Array(base.length); for (let i = 0; i < full.length; i++) full[i] = base[i] + dl[i];
    const g2 = new THREE.BufferGeometry(); g2.setAttribute('position', new THREE.BufferAttribute(full, 3)); g2.setIndex(d.index); g2.computeVertexNormals();
    const n1 = g2.attributes.normal.array as Float32Array, dn = new Float32Array(n0.length);
    for (let i = 0; i < n0.length; i++) dn[i] = n1[i] - n0[i];
    nm.push(new THREE.BufferAttribute(dn, 3));
  }
  g.morphAttributes.position = pm; g.morphAttributes.normal = nm; g.morphTargetsRelative = true;
  return {geo: g, anchors: d.anchors};
};

const skin = {color: '#d6a088', roughness: 0.55, metalness: 0, sheen: 0.5, sheenRoughness: 0.5, sheenColor: '#ffd0bd', clearcoat: 0.1, clearcoatRoughness: 0.5, envMapIntensity: 0.55};
const xray = {color: '#9fc3ff', roughness: 0.3, metalness: 0, emissive: '#2c5aa8', emissiveIntensity: 0.55, clearcoat: 0.6, envMapIntensity: 1.2, transparent: true, depthWrite: false};
const gelSolid = {color: '#f0c779', roughness: 0.28, metalness: 0, clearcoat: 1, clearcoatRoughness: 0.1, sheen: 0.5, sheenColor: '#fff2d0', emissive: '#6b4a12', emissiveIntensity: 0.6};
const goldDrop = {color: '#f6d58c', roughness: 0.18, metalness: 0.2, clearcoat: 1, emissive: '#a8781e', emissiveIntensity: 0.5};

/** a round implant: a soft lathe dome */
const IMPLANT = (() => {
  const pts: THREE.Vector2[] = [new THREE.Vector2(0, 0)];
  for (let i = 0; i <= 8; i++) { const a = -Math.PI / 2 + (i / 8) * Math.PI / 2; pts.push(new THREE.Vector2(0.93 + Math.cos(a) * 0.07, 0.07 + Math.sin(a) * 0.07)); }
  for (let i = 1; i <= 40; i++) { const a = (i / 40) * Math.PI / 2; pts.push(new THREE.Vector2(Math.pow(Math.cos(a), 0.55), 0.07 + 0.42 * Math.pow(Math.sin(a), 0.85))); }
  pts[pts.length - 1].x = 0;
  const g = new THREE.LatheGeometry(pts, 80); g.rotateX(Math.PI / 2); g.computeVertexNormals(); return g;
})();
const DROP = new THREE.SphereGeometry(1, 24, 16);

/** the body; breast / glutes = morph weights; x = 0 skin … 1 «X-ray» */
export const Body: React.FC<{d: BodyData; breast?: number; glutes?: number; x?: number; implant?: number}> = ({d, breast = 0, glutes = 0, x = 0, implant = 0}) => {
  const nip = d.anchors.base_nip.map((v, i) => lerp(v, d.anchors.breast_nip[i], breast));
  return (
    <group>
      <mesh geometry={d.geo} morphTargetInfluences={[breast, glutes]} renderOrder={2}>
        <meshPhysicalMaterial {...skin} transparent={x > 0} opacity={1 - 0.8 * x} depthWrite={x < 0.5} />
      </mesh>
      {x > 0.01 && <mesh geometry={d.geo} morphTargetInfluences={[breast, glutes]} scale={1.002} renderOrder={3}><meshPhysicalMaterial {...xray} opacity={0.42 * x} /></mesh>}
      {implant > 0 && [1, -1].map((sg) => (
        <group key={sg} position={[nip[0] * sg * 0.9, nip[1] - 0.02, nip[2] - 0.6]} rotation={[0, sg * 0.3, 0]} scale={[0.46 * lerp(0.3, 1, implant), 0.46 * lerp(0.3, 1, implant), 0.7 * lerp(0.3, 1, implant)]} renderOrder={1}>
          <mesh geometry={IMPLANT}><meshPhysicalMaterial {...gelSolid} transparent opacity={clamp(implant * 2)} /></mesh>
        </group>
      ))}
    </group>
  );
};

const Full: React.FC<{children: React.ReactNode; cam?: [number, number, number]; fov?: number; look?: [number, number, number]}> = ({children, cam = [0, 0, 9], fov = 32}) => (
  <ThreeCanvas width={W} height={H} camera={{position: cam, fov}} gl={{antialias: true}} style={{position: 'absolute', left: 0, top: 0}}>
    <Studio />
    {children}
  </ThreeCanvas>
);

/* ------------------------------------------------------------------ the mirror: an arched champagne frame; she stands before it (her back to us),
   the reflection shows her front, and at «с красивой грудью» the reflection becomes the body she remembers */
const archPts = (w: number, h: number) => {
  const r = w / 2, pts: [number, number, number][] = [];
  pts.push([-r, -h / 2, 0]); pts.push([r, -h / 2, 0]); pts.push([r, h / 2 - r, 0]);
  for (let i = 1; i < 24; i++) { const a = (i / 24) * Math.PI; pts.push([Math.cos(a) * r, h / 2 - r + Math.sin(a) * r, 0]); }
  pts.push([-r, h / 2 - r, 0]);
  return pts;
};
const ARCH = archPts(2.5, 5.4);
const archShape = (() => {
  const r = 1.25, h = 5.4, s = new THREE.Shape();
  s.moveTo(-r, -h / 2); s.lineTo(r, -h / 2); s.lineTo(r, h / 2 - r); s.absarc(0, h / 2 - r, r, 0, Math.PI, false); s.lineTo(-r, -h / 2);
  return new THREE.ShapeGeometry(s, 24);
})();
export const Mirror3D: React.FC<{t: number; a: number; d: BodyData | null; final?: boolean}> = ({t, a, d, final}) => {
  if (!d) return null;
  const sIn = spr(t, a, 15, 1, 80);
  const dream = final ? 1 : io(t, K.krasiv - 0.4, 1.0);
  const sh = 0.5 + 0.5 * Math.sin((t - a) * 1.1);
  return (
    <Full cam={[0, 0.2, 10]}>
      <group position={[0, -0.05, 0]} rotation={[0, -0.1 + 0.04 * Math.sin((t - a) * 0.5), 0]} scale={lerp(0.9, 1, sIn)}>
        {/* the glass: navy, a light sheen sweeping across */}
        <mesh geometry={archShape} position={[0, 0, -1.4]}>
          <meshPhysicalMaterial color="#13285e" roughness={0.08} metalness={0.4} clearcoat={1} envMapIntensity={1.4} />
        </mesh>
        {/* the reflection: her front */}
        <group position={[0, -0.45, -1.25]} rotation={[0, 0.25 * Math.sin((t - a) * 0.6) - 0.05, 0]} scale={0.47}>
          <Body d={d} breast={dream} glutes={dream * 0.6} />
        </group>
        <mesh geometry={archShape} position={[lerp(-2.6, 2.6, sh) * 0, 0, -0.98]}>
          <meshBasicMaterial color="#ffffff" transparent opacity={0.05 + 0.05 * dream} />
        </mesh>
        <group position={[0, 0, -1.0]}><Wire pts={ARCH} p={1} r={0.075} mat={champagne} closed /></group>
        <group position={[0, 0, -1.0]} scale={1.045}><Wire pts={ARCH} p={1} r={0.025} mat={{...champagne, color: PINK}} closed /></group>
      </group>
    </Full>
  );
};

/** «грудь немножечко потеряла форму»: the chest, three quarters; the breast lets go of its shape */
export const Deflate3D: React.FC<{t: number; d: BodyData | null}> = ({t, d}) => {
  if (!d) return null;
  const a = S.deflate, sIn = spr(t, a, 15, 1, 80);
  const b = 1 - io(t, a + 0.35, 1.2);
  return (
    <Full cam={[0, 0, 9]}>
      <group position={[0, -1.0, 0]} rotation={[0.05, lerp(-0.2, -0.5, sIn) + 0.05 * Math.sin(t), 0]} scale={lerp(0.66, 0.72, sIn)}>
        <Body d={d} breast={b} />
      </group>
    </Full>
  );
};

/** «ямки на ягодицах»: the back; pink rings drawn around the hip dips */
const ring = (r: number) => Array.from({length: 40}, (_, i) => { const a = (i / 40) * Math.PI * 2; return [Math.cos(a) * r, Math.sin(a) * r * 1.3, 0] as [number, number, number]; });
const RING = ring(0.32);
export const Dips3D: React.FC<{t: number; a: number; d: BodyData | null; fill?: boolean}> = ({t, a, d, fill}) => {
  if (!d) return null;
  const sIn = spr(t, a, 15, 1, 80);
  const g = fill ? io(t, a + 0.35, 0.8) : 0;
  const dip = d.anchors.base_dip;
  const rings = fill ? 1 - g : eo(t, a + 0.3, 0.6);
  return (
    <Full cam={[0, 0, 9]}>
      <group position={[0, 0.45, 0]} rotation={[0.02, Math.PI + lerp(0.55, 0.3, sIn) + 0.04 * Math.sin(t), 0]} scale={lerp(0.55, 0.6, sIn)}>
        <Body d={d} glutes={g} />
        {[1, -1].map((sg) => (
          <group key={sg} position={[dip[0] * sg * 0.8, dip[1] + 0.1, -0.9]} rotation={[0, Math.PI + sg * 0.5, 0]}>
            {rings > 0.01 && <Wire pts={RING} p={rings} r={0.03} closed mat={{color: PINK, emissive: PINK, emissiveIntensity: 0.8, roughness: 0.3}} />}
          </group>
        ))}
        {/* липофилинг: small golden drops of her own fat fly into the dips */}
        {fill && [1, -1].map((sg) => Array.from({length: 7}, (_, i) => {
          const t0 = a + 0.1 + i * 0.09, p = io(t, t0, 0.55); if (p <= 0 || p >= 1) return null;
          const ang = i * 2.1 + sg;
          const from = [dip[0] * sg * 0.8 + sg * (0.9 + 0.3 * Math.cos(ang)), dip[1] + 0.8 * Math.sin(ang), -1.6];
          const pos = from.map((v, k) => lerp(v, [dip[0] * sg * 0.8, dip[1] + 0.1, -0.9][k], p));
          return <mesh key={`${sg}${i}`} geometry={DROP} position={pos as any} scale={0.11 * (1 - p * 0.5)}><meshPhysicalMaterial {...goldDrop} /></mesh>;
        }))}
      </group>
    </Full>
  );
};

/** «сделали импланты»: the chest turns to X-ray, the implants settle in, the breast takes its shape */
export const XRay3D: React.FC<{t: number; d: BodyData | null}> = ({t, d}) => {
  if (!d) return null;
  const a = S.xray, sIn = spr(t, a, 15, 1, 80);
  const x = io(t, a + 0.1, 0.45), imp = io(t, a + 0.3, 0.6), b = io(t, a + 0.45, 0.75);
  return (
    <Full cam={[0, 0, 9]}>
      <group position={[0, -1.05, 0]} rotation={[0.05, lerp(0.25, 0.4, sIn), 0]} scale={lerp(0.66, 0.72, sIn)}>
        <Body d={d} breast={b} x={x * (1 - 0.6 * io(t, a + 1.1, 0.4))} implant={imp} />
      </group>
    </Full>
  );
};
