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
const surf = (d: BodyData, x: number, y: number): number[] => {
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
    uInk: {value: new THREE.Color('#4b2f8f')}, uCut: {value: new THREE.Color('#d8646f')}, uScarC: {value: new THREE.Color('#9e3550')}};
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
    sh.fragmentShader = 'uniform float uCH; uniform float uCV; uniform float uDraw; uniform float uFill; uniform float uScar; uniform vec3 uInk; uniform vec3 uCut; uniform vec3 uScarC;\nvarying vec3 vObj;\n' +
      sh.fragmentShader.replace('#include <color_fragment>', `#include <color_fragment>
  if (vObj.z > 0.15) {
    float x = vObj.x, y = vObj.y;
    float yl = ${YL('x')}, yu = mix(${YU('x')}, yl, uCH);
    float dH = min(y - yl, yu - y);
    float s = clamp((y - 1.30) / (3.95 - 1.30), 0.0, 1.0);
    float hw = 0.40 * pow(sin(3.14159 * s), 0.7) * (1.0 - uCV);
    float dV = (y > 1.30 && y < 3.95) ? hw - abs(x) : -1.0;
    float d = max(dH, dV);
    float inside = step(0.0, d);
    diffuseColor.rgb = mix(diffuseColor.rgb, uCut, inside * uFill * 0.55);
    float closed = min(uCH, uCV);
    float line = 1.0 - smoothstep(0.012, 0.026, abs(d));
    float dash = mix(step(0.45, fract((x * 0.7 + y) * 7.0)), 1.0, uScar);
    float drawn = step(mix(4.4, 0.9, uDraw), y);
    vec3 lc = mix(uInk, uScarC, uScar);
    diffuseColor.rgb = mix(diffuseColor.rgb, lc, line * dash * drawn * 0.95);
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

/** the times (reel seconds) the scheme follows: the marking, the horizontal closure, the vertical closure, the result */
export type FdlKeys = {a: number; draw: number; hor: number; ver: number; res: number; b: number};
/** abdominoplasty fleur-de-lis as a 3D scheme: the torso after a big weight loss (the apron, the rolls), the marking (the low
    transverse lens and the midline lens), the skin pulled down (the horizontal scar), then from the sides to the midline (the
    vertical scar): the inverted T. Labels sit beside the torso, inside the safe area. */
export const FleurDeLis3D: React.FC<{t: number; k: FdlKeys; d: BodyData | null; clean?: boolean}> = ({t, k, d, clean = false}) => {
  const skin = useSkin();
  const anchors = useMemo(() => d ? {
    hScar: surf(d, 0.95, 1.30 + 0.16 * 0.95 * 0.95), vScar: surf(d, 0.0, 3.3),
    aL: surf(d, -1.35, 2.35), aR: surf(d, 1.35, 2.35), top: surf(d, 0.55, 3.2), topL: surf(d, -0.55, 3.2),
  } : null, [d]);
  if (!d || !anchors) return null;
  const draw = io(t, k.draw, 1.6), fill = eo(t, k.draw + 1.2, 0.6);
  const cH = io(t, k.hor + 0.25, 1.3), cV = io(t, k.ver + 0.25, 1.3);
  const scar = io(t, k.ver + 1.2, 0.6);
  const u = (skin as any).__u;
  u.uSag.value = 1 - 0.85 * cH - 0.15 * cV; u.uNar.value = cV; u.uCH.value = cH; u.uCV.value = cV; u.uDraw.value = draw; u.uFill.value = fill * (1 - scar); u.uScar.value = scar;
  // the camera: from a three-quarter view of the whole torso, in to the tummy, turning to the front, then a slow turn on the result
  const zin = io(t, k.a + 0.1, 2.0);
  const rotY = lerp(-0.62, -0.12, io(t, k.a + 0.2, 2.6)) + 0.22 * io(t, k.res, 3.0) + 0.02 * Math.sin((t - k.a) * 0.6);
  const dist = lerp(10.5, 8.0, zin);
  const fy = lerp(3.7, 3.41, zin) * SC;              // the focus (object y) in world units
  const at = [0, 0, 0], cp = [0, 0.05, dist];
  const pos = [0.42, -fy, 0];
  // screen position of an object point
  const scr = (p: number[]) => {
    const m = new THREE.Matrix4().compose(new THREE.Vector3(...pos), new THREE.Quaternion().setFromEuler(new THREE.Euler(0, rotY, 0)), new THREE.Vector3(SC, SC, SC));
    const w = new THREE.Vector3(...p).applyMatrix4(m);
    const cam = new THREE.PerspectiveCamera(FOV, W / H, 0.1, 100); cam.position.set(cp[0], cp[1], cp[2]); cam.lookAt(at[0], at[1], at[2]); cam.updateMatrixWorld(); cam.updateProjectionMatrix();
    const s = w.project(cam); return {x: (s.x + 1) / 2 * W, y: (1 - s.y) / 2 * H};
  };
  const z0 = 0.35;   // arrows float in front of the skin
  const aH = eo(t, k.hor, 0.6) * (1 - io(t, k.res + 0.5, 0.5)), aV = eo(t, k.ver, 0.6) * (1 - io(t, k.res + 0.5, 0.5));
  const yd = lerp(0, -0.5, cH);
  const arrows = <>
    <Arrow from={[0.55, 3.25 + yd * 0.3, anchors.top[2] + z0]} to={[0.55, 2.35 + yd, anchors.top[2] + z0]} p={aH} />
    <Arrow from={[-0.55, 3.25 + yd * 0.3, anchors.topL[2] + z0]} to={[-0.55, 2.35 + yd, anchors.topL[2] + z0]} p={aH} />
    <Arrow from={[-1.55, 2.75, anchors.aL[2] + z0]} to={[-0.55 + 0.25 * cV, 2.75, anchors.aL[2] + z0 + 0.25]} p={aV} />
    <Arrow from={[1.55, 2.75, anchors.aR[2] + z0]} to={[0.55 - 0.25 * cV, 2.75, anchors.aR[2] + z0 + 0.25]} p={aV} />
  </>;
  const labels = [
    {text: 'ГОРИЗОНТАЛЬНЫЙ РУБЕЦ', at: anchors.hScar, a: k.hor + 0.9, side: 'r' as const, y: 1270},
    {text: 'ВЕРТИКАЛЬНЫЙ РУБЕЦ', at: anchors.vScar, a: k.ver + 0.9, side: 'r' as const, y: 760},
  ];
  const o = 1 - io(t, k.b - 0.3, 0.3);
  return (
    <>
      <ThreeCanvas width={W} height={H} camera={{position: [0, 0, 10], fov: FOV}} gl={{antialias: true}} style={{position: 'absolute', left: 0, top: 0}}>
        <Lights />
        <Look p={cp} at={at} />
        <group position={pos as any} rotation={[0, rotY, 0]} scale={SC}>
          <mesh geometry={d.geo} material={skin} morphTargetInfluences={[-0.35, 0, 0]} />
          {arrows}
        </group>
      </ThreeCanvas>
      {/* the figure fades out above the bottom edge of the safe area */}
      <div style={{position: 'absolute', left: 0, top: 1380, width: W, height: H - 1380, background: `linear-gradient(180deg, rgba(0,12,40,0) 0%, ${NAVY} 40%, ${NAVY} 100%)`}} />
      {!clean && labels.map((L, i) => {
        const p = eo(t, L.a, 0.45) * o; if (p <= 0) return null;
        const q = scr(L.at);
        const tx = 590, ty = L.y;
        return (
          <React.Fragment key={i}>
            <svg width={W} height={H} style={{position: 'absolute', left: 0, top: 0, opacity: p}}>
              <circle cx={q.x} cy={q.y} r={8} fill={WHITE} stroke={NAVY} strokeWidth={2.5} />
              <polyline points={`${q.x},${q.y} ${lerp(q.x, tx - 12, 0.55)},${ty} ${tx - 12},${ty}`} fill="none" stroke={WHITE} strokeWidth={3} />
            </svg>
            <div style={{position: 'absolute', left: tx, top: ty - 28, padding: '10px 18px', borderRadius: 14, background: 'rgba(0,12,40,0.78)', whiteSpace: 'nowrap',
              border: '1.5px solid rgba(233,197,193,0.6)', fontFamily: MONT, fontWeight: 600, fontSize: 23, letterSpacing: 1, color: WHITE, opacity: p,
              transform: `translateX(${(1 - p) * 24}px)`}}>{L.text}</div>
          </React.Fragment>
        );
      })}
    </>
  );
};
