import React, {useMemo} from 'react';
import {ThreeCanvas} from '@remotion/three';
import * as THREE from 'three';
import {Environment, Lightformer} from '@react-three/drei';
import {useThree} from '@react-three/fiber';
import {eo, io, lerp, clamp, PINK, NAVY, MONT, WHITE, W, H} from './lib';

/* ------------------------------------------------------------------ the body (MakeHuman base mesh, CC0), the neck to the feet;
   morph 0 «breast» (negative = a lower, emptier breast). Object units: the pubic line y ≈ 1.3, the navel ≈ 2.6, the xiphoid ≈ 3.95 */
export type BodyData = {geo: THREE.BufferGeometry; pos: Float32Array};
export const buildBody = (d: any): BodyData => {
  const g = new THREE.BufferGeometry();
  const base = new Float32Array(d.pos);
  g.setAttribute('position', new THREE.BufferAttribute(base, 3)); g.setIndex(d.index); g.computeVertexNormals();
  const n0 = g.attributes.normal.array as Float32Array;
  const pm: THREE.BufferAttribute[] = [], nm: THREE.BufferAttribute[] = [];
  for (const k of ['breast', 'glutes', 'flat']) {
    const dl = new Float32Array(d.d[k]); pm.push(new THREE.BufferAttribute(dl, 3));
    const full = new Float32Array(base.length); for (let i = 0; i < full.length; i++) full[i] = base[i] + dl[i];
    const g2 = new THREE.BufferGeometry(); g2.setAttribute('position', new THREE.BufferAttribute(full, 3)); g2.setIndex(d.index); g2.computeVertexNormals();
    const n1 = g2.attributes.normal.array as Float32Array, dn = new Float32Array(n0.length);
    for (let i = 0; i < n0.length; i++) dn[i] = n1[i] - n0[i];
    nm.push(new THREE.BufferAttribute(dn, 3));
  }
  g.morphAttributes.position = pm; g.morphAttributes.normal = nm; g.morphTargetsRelative = true;
  return {geo: g, pos: base};
};
/** the front surface point nearest to (x, y) */
export const surf = (d: BodyData, x: number, y: number): number[] => {
  let best = 1e9, bz = 0.8; const p = d.pos;
  for (let i = 0; i < p.length; i += 3) {
    if (p[i + 2] < 0) continue;
    const q = (p[i] - x) ** 2 + (p[i + 1] - y) ** 2; if (q < best) { best = q; bz = p[i + 2]; }
  }
  return [x, y, bz];
};

/* ------------------------------------------------------------------ the skin: one shader.
   uSag   the excess (1 = before: an apron hanging over the pubic line, horizontal rolls; 0 = tight)
   uNar   the waist narrowed by the vertical closure
   the fleur-de-lis marking (in the skin's own coordinates, so it moves with the skin):
     H  the low transverse lens, hip to hip (closes downward: uCH) → the low horizontal scar
     V  the midline lens, the xiphoid to the pubic line (closes sideways: uCV) → the vertical scar
   uDraw  the marking drawn from the top down; uFill the excised skin tinted */
const YL = (x: string) => `(1.30 + 0.16 * ${x} * ${x})`;
const YU = (x: string) => `(2.55 - 0.40 * ${x} * ${x})`;
const GLSL_DISP = `
uniform float uSag; uniform float uNar;
float bell(float v, float c, float w) { float q = (v - c) / w; return exp(-q * q); }
vec3 disp(vec3 p) {
  float front = smoothstep(-0.1, 0.45, p.z);
  float wx = 1.0 - smoothstep(0.8, 1.75, abs(p.x));
  float apron = bell(p.y, 1.95, 0.55) * front * wx;
  float rolls = bell(p.y, 3.0, 0.75) * front * wx * sin((p.y - 1.2) * 10.5);
  float sideRolls = bell(p.y, 2.6, 0.9) * smoothstep(0.7, 1.4, abs(p.x)) * sin((p.y - 1.0) * 8.0);
  vec3 o = vec3(0.0);
  o.z += uSag * (0.26 * apron + 0.045 * rolls);
  o.y -= uSag * 0.30 * bell(p.y, 2.1, 0.7) * front * wx;
  o.x += uSag * 0.05 * sign(p.x) * sideRolls;
  o.x -= uNar * 0.07 * p.x * bell(p.y, 2.6, 1.1);
  return o;
}`;
export const useSkin = () => useMemo(() => {
  const u = {uSag: {value: 1}, uNar: {value: 0}, uCH: {value: 0}, uCV: {value: 0}, uDraw: {value: 0}, uFill: {value: 0}, uScar: {value: 0},
    uOld: {value: 0}, uOldC: {value: new THREE.Color('#9b4a52')}, uZB: {value: 0}, uZG: {value: 0}, uZA: {value: 0}, uZC: {value: new THREE.Color('#ff7f8c')}, uScan: {value: -9}, uLipo: {value: 0}, uLipoC: {value: new THREE.Color('#7d5fd0')}, uInk: {value: new THREE.Color('#4b2f8f')}, uCut: {value: new THREE.Color('#d8646f')}, uScarC: {value: new THREE.Color('#9e3550')}};
  const m = new THREE.MeshPhysicalMaterial({color: '#e2ab93', roughness: 0.55, sheen: 0.5, sheenColor: '#ffd6c6', clearcoat: 0.1, clearcoatRoughness: 0.4, envMapIntensity: 0.6});
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, u);
    sh.vertexShader = GLSL_DISP + '\nvarying vec3 vObj;\n' + sh.vertexShader
      .replace('#include <defaultnormal_vertex>', `{
        vec3 p0 = position; float e = 0.02;
        float gx = (disp(p0 + vec3(e, 0.0, 0.0)).z - disp(p0 - vec3(e, 0.0, 0.0)).z) / (2.0 * e);
        float gy = (disp(p0 + vec3(0.0, e, 0.0)).z - disp(p0 - vec3(0.0, e, 0.0)).z) / (2.0 * e);
        objectNormal = normalize(objectNormal - vec3(gx, gy, 0.0) * smoothstep(0.0, 0.5, objectNormal.z));
      }
      #include <defaultnormal_vertex>`)
      .replace('#include <morphtarget_vertex>', '#include <morphtarget_vertex>\n  vObj = position;\n  transformed += disp(position);');
    sh.fragmentShader = 'uniform float uOld; uniform vec3 uOldC; uniform float uZB; uniform float uZG; uniform float uZA; uniform vec3 uZC; uniform float uScan; uniform float uLipo; uniform vec3 uLipoC; uniform float uCH; uniform float uCV; uniform float uDraw; uniform float uFill; uniform float uScar; uniform vec3 uInk; uniform vec3 uCut; uniform vec3 uScarC;\nvarying vec3 vObj;\n' +
      sh.fragmentShader.replace('#include <color_fragment>', `#include <color_fragment>
  {
    // the liposuction zone: the flanks and the waist, round to the back, a fine dot pattern
    float side = smoothstep(0.62, 1.0, abs(vObj.x)) * smoothstep(1.75, 2.15, vObj.y) * (1.0 - smoothstep(3.45, 3.85, vObj.y));
    float dots = smoothstep(0.32, 0.2, length(fract(vec2(vObj.y, vObj.z + vObj.x) * 9.0) - 0.5));
    diffuseColor.rgb = mix(diffuseColor.rgb, uLipoC, side * uLipo * (0.3 + 0.4 * dots));
    // the zones lit: the breast (front), the buttocks (back), the belly (front), a fine grid over each; a scan line sweeping down
    vec2 bq = vec2((abs(vObj.x) - 0.62) / 0.55, (vObj.y - 4.65) / 0.55);
    float zB = smoothstep(1.0, 0.7, length(bq)) * smoothstep(0.0, 0.35, vObj.z);
    vec2 gq = vec2((abs(vObj.x) - 0.62) / 0.78, (vObj.y - 1.35) / 0.8);
    float zG = smoothstep(1.0, 0.7, length(gq)) * smoothstep(-0.3, -0.7, vObj.z);
    vec2 aq = vec2(vObj.x / 1.15, (vObj.y - 2.45) / 1.25);
    float zA = smoothstep(1.0, 0.75, length(aq)) * smoothstep(0.0, 0.3, vObj.z);
    float grid = max(smoothstep(0.08, 0.0, abs(fract(vObj.y * 6.0) - 0.5) - 0.42), smoothstep(0.08, 0.0, abs(fract(vObj.x * 6.0) - 0.5) - 0.42));
    float z = max(max(zB * uZB, zG * uZG), zA * uZA);
    diffuseColor.rgb = mix(diffuseColor.rgb, uZC, z * (0.55 + 0.3 * grid));
    float sl = smoothstep(0.06, 0.0, abs(vObj.y - uScan));
    diffuseColor.rgb = mix(diffuseColor.rgb, vec3(1.0, 0.92, 0.94), sl * 0.85);
  }
  if (vObj.z > 0.15) {
    float x = vObj.x, y = vObj.y;
    float yl = ${YL('x')}, yu = mix(${YU('x')}, yl, uCH);
    float dH = min(y - yl, yu - y);
    float s = clamp((y - 1.30) / (3.95 - 1.30), 0.0, 1.0);
    float hw = 0.40 * pow(sin(3.14159 * s), 0.7) * (1.0 - uCV);
    float dV = (y > 1.30 && y < 3.95 && uCV < 0.999) ? hw - abs(x) : -1.0;
    float d = max(dH, dV);
    float inside = step(0.0, d);
    diffuseColor.rgb = mix(diffuseColor.rgb, uCut, inside * uFill * 0.55);
    float closed = min(uCH, uCV);
    float line = 1.0 - smoothstep(0.012, 0.026, abs(d));
    float dash = mix(step(0.45, fract((x * 0.7 + y) * 7.0)), 1.0, uScar);
    float drawn = step(mix(4.4, 0.9, uDraw), y);
    vec3 lc = mix(uInk, uScarC, uScar);
    diffuseColor.rgb = mix(diffuseColor.rgb, lc, line * dash * drawn * 0.95);
    // the old scar (after the appendicitis): an oblique line low on her right side, inside the skin that is taken away
    vec2 pa = vec2(x, y) - vec2(-0.52, 2.18), ba = vec2(-0.98, 1.70) - vec2(-0.52, 2.18);
    float hq = clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0);
    float od = length(pa - ba * hq);
    diffuseColor.rgb = mix(diffuseColor.rgb, uOldC, (1.0 - smoothstep(0.02, 0.04, od)) * uOld);
    diffuseColor.rgb = mix(diffuseColor.rgb, vec3(1.0, 0.85, 0.88), (1.0 - smoothstep(0.05, 0.12, od)) * smoothstep(0.02, 0.05, od) * uOld * 0.35);
  }`);
  };
  (m as any).__u = u; return m;
}, []);

/** a medical arrow: a shaft and a head, drawn from `from` to `to` (p = how much is drawn) */
export const Arrow: React.FC<{from: number[]; to: number[]; p: number; color?: string; r?: number}> = ({from, to, p, color = PINK, r = 0.035}) => {
  if (p <= 0.01) return null;
  const A = new THREE.Vector3(...from), B = new THREE.Vector3(...to), d = B.clone().sub(A), L = d.length() * p;
  const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.clone().normalize());
  const head = Math.min(r * 4.5, L * 0.5);
  return (
    <group position={A.toArray() as any} quaternion={q}>
      <mesh position={[0, (L - head) / 2, 0]}><cylinderGeometry args={[r, r, Math.max(0.001, L - head), 16]} /><meshStandardMaterial color={color} emissive={color} emissiveIntensity={0.6} roughness={0.4} /></mesh>
      <mesh position={[0, L - head / 2, 0]}><coneGeometry args={[r * 2.6, head, 24]} /><meshStandardMaterial color={color} emissive={color} emissiveIntensity={0.6} roughness={0.4} /></mesh>
    </group>
  );
};

const Lights: React.FC = () => (
  <>
    <color attach="background" args={[NAVY]} />
    <ambientLight intensity={0.35} />
    <directionalLight position={[3, 5, 7]} intensity={1.5} />
    <directionalLight position={[-5, 1, 3]} intensity={0.45} color="#ffe2da" />
    <directionalLight position={[0, 3, -6]} intensity={0.6} color="#bcd0ff" />
    <directionalLight position={[0, 8, 2]} intensity={0.55} />
    <Environment resolution={64} frames={1}>
      <Lightformer form="rect" intensity={2.2} position={[0, 4, 5]} scale={[8, 3, 1]} />
      <Lightformer form="rect" intensity={1.0} position={[-5, 0, 2]} rotation-y={Math.PI / 2} scale={[4, 6, 1]} />
      <Lightformer form="rect" intensity={1.0} position={[5, 1, 1]} rotation-y={-Math.PI / 2} scale={[3, 6, 1]} />
    </Environment>
  </>
);
const FOV = 32, SC = 0.42;
const Look: React.FC<{p: number[]; at: number[]}> = ({p, at}) => {
  const {camera} = useThree(); camera.position.set(p[0], p[1], p[2]); camera.lookAt(at[0], at[1], at[2]); camera.updateMatrixWorld(); return null;
};


/** a neutral torso, its skin set by a few dials; the camera at a given turn; labels outside */
const Torso: React.FC<{d: BodyData; skin: THREE.Material; rotY: number; dist: number; fy: number; dx?: number}> = ({d, skin, rotY, dist, fy, dx = 0}) => (
  <ThreeCanvas width={W} height={H} camera={{position: [0, 0, 10], fov: FOV}} gl={{antialias: true}} style={{position: 'absolute', left: 0, top: 0}}>
    <Lights />
    <Look p={[0, 0.05, dist]} at={[0, 0, 0]} />
    <group position={[dx, -fy * SC, 0]} rotation={[0, rotY, 0]} scale={SC}>
      <mesh geometry={d.geo} material={skin} morphTargetInfluences={[-0.35, 0, 0]} />
    </group>
  </ThreeCanvas>
);
const Fade: React.FC = () => <div style={{position: 'absolute', left: 0, top: 1380, width: W, height: H - 1380, background: `linear-gradient(180deg, rgba(8,53,74,0) 0%, ${NAVY} 40%, ${NAVY} 100%)`}} />;

/** the apron in profile: the torso turns to the side, the excess hangs over the pubic line, its zone tinted and outlined */
export const Apron3D: React.FC<{t: number; a: number; b: number; d: BodyData | null; clean?: boolean}> = ({t, a, b, d, clean}) => {
  const skin = useSkin();
  if (!d) return null;
  const u = (skin as any).__u;
  u.uSag.value = 1.35; u.uNar.value = 0; u.uCH.value = 0; u.uCV.value = 1; u.uDraw.value = io(t, a + 0.3, 0.9); u.uFill.value = 0.9 * eo(t, a + 0.9, 0.5); u.uScar.value = 0; u.uLipo.value = 0;
  const rotY = lerp(-0.7, -1.38, io(t, a, 1.4)) + 0.03 * Math.sin((t - a) * 0.8);
  const o = eo(t, a + 1.0, 0.4) * (1 - io(t, b - 0.3, 0.3));
  return (
    <>
      <Torso d={d} skin={skin} rotY={rotY} dist={lerp(9.2, 7.6, io(t, a, 2.2))} fy={2.6} dx={-0.1} />
      <Fade />
      {!clean && <div style={{position: 'absolute', left: 72, top: 300, opacity: o, transform: `translateY(${(1 - o) * 20}px)`}}>
        <div style={{display: 'inline-block', padding: '8px 26px 2px', borderRadius: 40, background: PINK, fontFamily: 'Bebas', fontSize: 64, color: NAVY, lineHeight: 1.05}}>КОЖНО-ЖИРОВОЙ ФАРТУК</div>
        <div style={{marginTop: 12, fontFamily: MONT, fontWeight: 300, fontSize: 30, color: WHITE}}>избыток кожи и жира внизу живота</div>
      </div>}
    </>
  );
};

/** the operation on the torso, front on: 01 the abdominoplasty zone (the low lens) drawn and tinted, 02 the liposuction zone (the flanks) */
export const Zones3D: React.FC<{t: number; a: number; b: number; d: BodyData | null; clean?: boolean; one?: boolean}> = ({t, a, b, d, clean, one}) => {
  const skin = useSkin();
  if (!d) return null;
  const u = (skin as any).__u, z2 = a + (one ? 1.0 : 2.2);
  u.uSag.value = 0.9; u.uNar.value = 0; u.uCH.value = 0; u.uCV.value = 1; u.uDraw.value = io(t, a + 0.2, 0.8); u.uFill.value = 0.9 * eo(t, a + 0.7, 0.4); u.uScar.value = 0;
  u.uLipo.value = eo(t, z2, 0.6);
  const rotY = lerp(-0.55, -0.15, io(t, a, b - a)) ;
  const o = 1 - io(t, b - 0.3, 0.3);
  const title = (n: string, text: string, ta: number, y: number) => {
    const p = eo(t, ta, 0.5); if (p <= 0) return null;
    return <div style={{position: 'absolute', left: 72, top: y, display: 'flex', alignItems: 'baseline', gap: 18, opacity: clamp(p * 2) * o, transform: `translateX(${(1 - p) * -50}px)`}}>
      <div style={{fontFamily: 'Bebas', fontSize: 92, color: PINK, lineHeight: 1}}>{n}</div>
      <div style={{fontFamily: 'Bebas', fontSize: 92, color: WHITE, lineHeight: 1, textShadow: '0 6px 24px rgba(0,5,20,0.6)'}}>{text}</div>
    </div>;
  };
  return (
    <>
      <Torso d={d} skin={skin} rotY={rotY} dist={8.4} fy={2.75} dx={0.3} />
      <Fade />
      {!clean && (one ? <>{title('', 'АБДОМИНОПЛАСТИКА', a + 0.3, 270)}{title('+', 'ЛИПОСАКЦИЯ', z2, 380)}</>
        : <>{title('01.', 'АБДОМИНОПЛАСТИКА', a + 0.3, 270)}{title('02.', 'ЛИПОСАКЦИЯ', z2, 380)}</>)}
    </>
  );
};

/** the whole body (no labels): a turn, a distance, a height to look at; the zones lit, the volumes set by the morphs; uSag keeps the apron */
export const Body3D: React.FC<{d: BodyData | null; rotY: number; dist: number; fy: number; dx?: number; zB?: number; zG?: number; zA?: number; scan?: number;
  breast?: number; glutes?: number; flat?: number; sag?: number; nar?: number; w?: number; h?: number}> =
  ({d, rotY, dist, fy, dx = 0, zB = 0, zG = 0, zA = 0, scan = -9, breast = -0.2, glutes = 0, flat = 0, sag = 0.7, nar = 0, w = W, h = H}) => {
  const skin = useSkin();
  if (!d) return null;
  const u = (skin as any).__u;
  u.uSag.value = sag; u.uNar.value = nar; u.uCH.value = 0; u.uCV.value = 1; u.uDraw.value = 0; u.uFill.value = 0; u.uScar.value = 0; u.uLipo.value = 0;
  u.uZB.value = zB; u.uZG.value = zG; u.uZA.value = zA; u.uScan.value = scan;
  return (
    <ThreeCanvas width={w} height={h} camera={{position: [0, 0, 10], fov: FOV}} gl={{antialias: true}} style={{position: 'absolute', left: 0, top: 0}}>
      <Lights />
      <Look p={[0, 0.05, dist]} at={[0, 0, 0]} />
      <group position={[dx, -fy * SC, 0]} rotation={[0, rotY, 0]} scale={SC}>
        <mesh geometry={d.geo} material={skin} morphTargetInfluences={[breast, glutes, flat]} />
      </group>
    </ThreeCanvas>
  );
};

/** the abdominoplasty, front on: the lens of skin to go is drawn and tinted — the old scar lies inside it — then the wound closes
   downward into one low horizontal scar and the old scar is gone with the skin. p: 0..1 the drawing, c: 0..1 the closing */
export const Abdo3D: React.FC<{d: BodyData | null; p: number; c: number; old: number; rotY?: number}> = ({d, p, c, old, rotY = -0.12}) => {
  const skin = useSkin();
  if (!d) return null;
  const u = (skin as any).__u;
  u.uSag.value = lerp(0.85, 0.12, c); u.uNar.value = 0; u.uCH.value = c; u.uCV.value = 1; u.uDraw.value = p; u.uFill.value = 0.75 * clamp(p * 1.5 - 0.3) * (1 - c * 0.85);
  u.uScar.value = clamp((c - 0.6) / 0.4); u.uLipo.value = 0; u.uZB.value = 0; u.uZG.value = 0; u.uZA.value = 0; u.uScan.value = -9;
  u.uOld.value = old * (1 - clamp((c - 0.15) / 0.5));
  return (
    <ThreeCanvas width={W} height={H} camera={{position: [0, 0, 10], fov: FOV}} gl={{antialias: true}} style={{position: 'absolute', left: 0, top: 0}}>
      <Lights />
      <Look p={[0, 0.05, 5.6]} at={[0, -0.05, 0]} />
      <group position={[0, -2.35 * SC, 0]} rotation={[0, rotY, 0]} scale={SC}>
        <mesh geometry={d.geo} material={skin} morphTargetInfluences={[-0.35, 0, 0]} />
      </group>
    </ThreeCanvas>
  );
};

/* ------------------------------------------------------------------ the layers of the abdominal wall: a curved slab cut open,
   from the inside out — the muscles (two bands, the diastasis between them), the fat, the skin with an old scar on it */
const sector = (r0: number, r1: number, a0: number, a1: number) => {
  const sh = new THREE.Shape();
  sh.absarc(0, 0, r1, a0, a1, false); sh.absarc(0, 0, r0, a1, a0, true); sh.closePath();
  return new THREE.ExtrudeGeometry(sh, {depth: 2.6, bevelEnabled: false, curveSegments: 48});
};
export const Layers3D: React.FC<{t: number; a: number; lD: number; lS: number; lF: number; lR: number}> = ({t, a, lD, lS, lF, lR}) => {
  const C = Math.PI / 2, TH = 0.95;
  const gap = lerp(0.03, 0.16, io(t, lD, 0.8));
  const geo = useMemo(() => ({skin: sector(2.9, 3.0, C - TH, C + TH), fat: sector(2.3, 2.9, C - TH, C + TH)}), []);
  const musL = useMemo(() => sector(2.05, 2.3, C - TH, C - 0.03), []), musR = useMemo(() => sector(2.05, 2.3, C + 0.03, C + TH), []);
  const musLg = sector(2.05, 2.3, C - TH, C - gap), musRg = sector(2.05, 2.3, C + gap, C + TH);
  const scarCurve = useMemo(() => new THREE.CatmullRomCurve3([0.66, 0.5, 0.34, 0.2].map((ang, i) => {
    const q = C + ang; return new THREE.Vector3(3.02 * Math.cos(q), 3.02 * Math.sin(q), 0.3 + i * 0.7);
  })), []);
  const hl = (x: number) => eo(t, x - 0.1, 0.35);
  const fin = eo(t, lR, 0.5);                                    // at the last word, the rest goes see-through and the scar alone is lit
  const mat = (c: string, on: number, k: string) => <meshStandardMaterial key={k} color={c} emissive={c} emissiveIntensity={0.05 + 0.55 * on * (1 - fin)} roughness={0.55}
    transparent opacity={1 - 0.75 * fin} depthWrite={fin < 0.5} />;
  const rot = lerp(-0.55, -0.25, io(t, a, 9)) + 0.04 * Math.sin((t - a) * 0.7);
  return (
    <ThreeCanvas width={W} height={H} camera={{position: [0, 0, 10], fov: 30}} gl={{antialias: true}} style={{position: 'absolute', left: 0, top: 0}}>
      <Lights />
      <Look p={[0, 2.8, 20]} at={[0, 0.3, 0]} />
      <group rotation={[0.5, rot, 0]} position={[0, 0.6, 0]}>
        <group position={[0, -2.2, -1.3]}>
          <mesh geometry={musLg}>{mat('#c4484f', hl(lD), 'm1')}</mesh>
          <mesh geometry={musRg}>{mat('#c4484f', hl(lD), 'm2')}</mesh>
          <mesh geometry={geo.fat}>{mat('#efc96e', hl(lF), 'f')}</mesh>
          <mesh geometry={geo.skin}>{mat('#e7b096', hl(lS), 's')}</mesh>
          <mesh><tubeGeometry args={[scarCurve, 48, 0.075, 12, false]} /><meshStandardMaterial color="#8e3a44" emissive={PINK} emissiveIntensity={1.2 * fin + 0.25 * hl(lR)} roughness={0.5} /></mesh>
        </group>
      </group>
    </ThreeCanvas>
  );
};

/* ------------------------------------------------------------------ the diastasis: the skin goes see-through, the two straight muscles show
   wide apart (the white line stretched), then they are sewn together from the bottom up. op: skin opacity 1→0.3; g: 0..1 the gap; sew: 0..1 */
const strip = (d: BodyData, x0: number, x1: number, y0: number, y1: number, inset: number) => {
  const nx = 16, ny = 90, pos: number[] = [], idx: number[] = [], col: number[] = [];
  for (let j = 0; j <= ny; j++) for (let i = 0; i <= nx; i++) {
    const y = y0 + (y1 - y0) * j / ny, v = (y - y0) / (y1 - y0), taper = 0.45 + 0.55 * Math.sin(Math.min(1, v * 1.25) * Math.PI / 2);
    // the inner edge stays on the line; the outer edge narrows towards the pubis
    const inner = Math.abs(x0) < Math.abs(x1) ? x0 : x1, outer = inner === x0 ? x1 : x0, u = i / nx;
    const x = inner + (outer - inner) * u * taper;
    const z = surf(d, x, y)[2] - inset; pos.push(x, y, z);
    const fib = 0.93 + 0.07 * Math.sin(u * 22), band = Math.max(...[0.42, 0.62, 0.8].map((b) => clamp(1 - Math.abs(v - b) / 0.018))) * 0.8;
    col.push(lerp(0.72 * fib, 0.93, band), lerp(0.2 * fib, 0.86, band), lerp(0.24 * fib, 0.82, band));
  }
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const a = j * (nx + 1) + i; idx.push(a, a + 1, a + nx + 1, a + 1, a + nx + 2, a + nx + 1); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); g.setIndex(idx); g.computeVertexNormals(); return g;
};
export const Diastasis3D: React.FC<{d: BodyData | null; op: number; g: number; sew: number; rotY?: number}> = ({d, op, g, sew, rotY = 0.18}) => {
  const skin = useSkin();
  const gx = lerp(0.02, 0.25, g);                 // half the gap between the two muscles
  const key = Math.round(gx * 400);
  // the muscles built where they are on this frame, each point on the body's own curve (moving whole strips cut through the line)
  const mus = useMemo(() => {
    if (!d) return null;
    const h = key / 400;
    return {l: strip(d, -h - 0.62, -h, 1.45, 3.9, 0.05), r: strip(d, h, h + 0.62, 1.45, 3.9, 0.05), line: strip(d, -Math.max(h, 0.03), Math.max(h, 0.03), 1.45, 3.9, 0.1)};
  }, [d, key]);
  const stitches = useMemo(() => {
    if (!d) return [] as THREE.Vector3[][];
    const out: THREE.Vector3[][] = [];
    for (let k = 0; k < 14; k++) { const y = 1.6 + k * 0.165; out.push([new THREE.Vector3(-0.07, y, surf(d, -0.07, y)[2] - 0.03), new THREE.Vector3(0.07, y + 0.07, surf(d, 0.07, y + 0.07)[2] - 0.03)]); }
    return out;
  }, [d]);
  if (!d || !mus) return null;
  const u = (skin as any).__u;
  u.uSag.value = 0.45 * g; u.uNar.value = 0; u.uCH.value = 0; u.uCV.value = 1; u.uDraw.value = 0; u.uFill.value = 0; u.uScar.value = 0; u.uLipo.value = 0;
  u.uZB.value = 0; u.uZG.value = 0; u.uZA.value = 0; u.uScan.value = -9;
  (skin as any).transparent = true; (skin as any).opacity = op; (skin as any).depthWrite = op > 0.95;
  const mo = clamp((1 - op) * 1.6);
  return (
    <ThreeCanvas width={W} height={H} camera={{position: [0, 0, 10], fov: FOV}} gl={{antialias: true}} style={{position: 'absolute', left: 0, top: 0}}>
      <Lights />
      <Look p={[0, 0.0, 4.9]} at={[0, -0.12, 0]} />
      <group position={[0, -2.55 * SC, 0]} rotation={[0, rotY, 0]} scale={SC}>
        <mesh geometry={mus.line} renderOrder={1}><meshStandardMaterial color="#efd9d2" side={THREE.DoubleSide} roughness={0.6} transparent opacity={0.75 * (1 - op) * clamp(g * 1.5)} depthWrite={false} /></mesh>
        <mesh geometry={mus.l} renderOrder={2}><meshStandardMaterial vertexColors side={THREE.DoubleSide} roughness={0.5} transparent={mo < 0.999} opacity={mo} polygonOffset polygonOffsetFactor={-1} polygonOffsetUnits={-1} /></mesh>
        <mesh geometry={mus.r} renderOrder={2}><meshStandardMaterial vertexColors side={THREE.DoubleSide} roughness={0.5} transparent={mo < 0.999} opacity={mo} polygonOffset polygonOffsetFactor={-1} polygonOffsetUnits={-1} /></mesh>
        {stitches.map((s, k) => sew * 14 > k ? <mesh key={k} renderOrder={3}><tubeGeometry args={[new THREE.LineCurve3(s[0], s[1]), 2, 0.012, 6, false]} />
          <meshStandardMaterial color={PINK} emissive={PINK} emissiveIntensity={0.8} /></mesh> : null)}
        <mesh geometry={d.geo} material={skin} morphTargetInfluences={[-0.1, 0, 0]} renderOrder={4} />
      </group>
    </ThreeCanvas>
  );
};
