import React, {useMemo} from 'react';
import {ThreeCanvas} from '@remotion/three';
import * as THREE from 'three';
import {Environment, Lightformer} from '@react-three/drei';
import {useThree} from '@react-three/fiber';
import {eo, io, spr, lerp, clamp, PINK, NAVY, MONT, WHITE, W, H} from './lib';

/* ------------------------------------------------------------------ the body (MakeHuman base mesh, CC0; tools/body_mh.py), the neck to the feet
   base = before (a heavier, lower breast; hip dips); morphs: 0 «breast» = after the implants, 1 «glutes» = the dips filled,
   2 «flat» = no breast (the chest wall: drawn as the muscle layer) */
export type BodyData = {geo: THREE.BufferGeometry; anchors: Record<string, number[]>};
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
  return {geo: g, anchors: d.anchors};
};

/* ------------------------------------------------------------------ the medical layers: one shader for skin, fat and muscle
   each layer is the body surface pushed inward (uOff) and opened by up to two round windows (uC/uR), with a pale cut edge;
   fat gets small lobules, muscle gets fibres */
type Win = {c: number[]; r: number};
const LAYER = {
  skin: {color: '#e2ab93', roughness: 0.55, sheen: 0.5, sheenColor: '#ffd6c6', edge: '#f6d9cf', kind: 0},
  fat: {color: '#f2c45a', roughness: 0.42, sheen: 0.3, sheenColor: '#fff0b8', edge: '#fff1c8', kind: 1},
  muscle: {color: '#b3403f', roughness: 0.5, sheen: 0.3, sheenColor: '#ff9a8a', edge: '#e6a39a', kind: 2},
};
const useLayerMat = (kind: keyof typeof LAYER) => useMemo(() => {
  const L = LAYER[kind];
  const u = {uOff: {value: 0}, uKeep: {value: 1e3}, uC: {value: new THREE.Vector3()}, uR: {value: -10}, uC2: {value: new THREE.Vector3()}, uR2: {value: -10},
    uEdge: {value: new THREE.Color(L.edge)}, uFib: {value: new THREE.Vector3(1, 0.35, 0).normalize()}};
  const m = new THREE.MeshPhysicalMaterial({color: L.color, roughness: L.roughness, sheen: L.sheen, sheenColor: L.sheenColor, clearcoat: kind === 'skin' ? 0.1 : 0.35,
    clearcoatRoughness: 0.4, envMapIntensity: 0.6, side: kind === 'skin' ? THREE.DoubleSide : THREE.FrontSide});
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, u);
    sh.vertexShader = 'uniform float uOff;\nvarying vec3 vObj;\n' + sh.vertexShader.replace('#include <morphtarget_vertex>',
      '#include <morphtarget_vertex>\n  transformed -= normalize(objectNormal) * uOff;\n  vObj = transformed;');
    sh.fragmentShader = 'uniform vec3 uC; uniform float uR; uniform vec3 uC2; uniform float uR2; uniform vec3 uEdge; uniform vec3 uFib; uniform float uKeep;\nvarying vec3 vObj;\n' +
      sh.fragmentShader.replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>
  float dd = min(distance(vObj, uC) - uR, distance(vObj, uC2) - uR2);
  if (dd < 0.0) discard;
  if (min(distance(vObj, uC), distance(vObj, uC2)) > uKeep) discard;`).replace('#include <color_fragment>', `#include <color_fragment>
  ${L.kind === 1 ? 'float lob = sin(vObj.x * 46.0 + 2.0 * sin(vObj.y * 31.0)) * sin(vObj.y * 43.0 + 2.0 * sin(vObj.z * 29.0)) * sin(vObj.z * 47.0 + 2.0 * sin(vObj.x * 23.0));\n  diffuseColor.rgb *= 0.86 + 0.2 * smoothstep(-0.4, 0.6, lob);' : ''}
  ${L.kind === 2 ? 'float fib = sin(dot(vObj, uFib) * 150.0 + 3.0 * sin(dot(vObj, vec3(0.0, 1.0, 0.4)) * 9.0));\n  diffuseColor.rgb *= 0.78 + 0.3 * smoothstep(-0.8, 0.9, fib);' : ''}
  float rim = 1.0 - smoothstep(0.0, 0.045, dd);
  diffuseColor.rgb = mix(diffuseColor.rgb, uEdge, rim * 0.9);`);
  };
  (m as any).__u = u; return m;
}, [kind]);
const setLayer = (m: THREE.Material, off: number, w1?: Win, w2?: Win, fib?: number[], keep = 1e3) => {
  const u = (m as any).__u; u.uOff.value = off; u.uKeep.value = keep;
  if (w1) { u.uC.value.set(w1.c[0], w1.c[1], w1.c[2]); u.uR.value = w1.r; } else u.uR.value = -10;
  if (w2) { u.uC2.value.set(w2.c[0], w2.c[1], w2.c[2]); u.uR2.value = w2.r; } else u.uR2.value = -10;
  if (fib) u.uFib.value.set(fib[0], fib[1], fib[2]).normalize();
};

/** a round implant: a soft lathe dome (the base in the xy plane, the dome toward +z) */
const IMPLANT = (() => {
  const pts: THREE.Vector2[] = [new THREE.Vector2(0, 0)];
  for (let i = 0; i <= 8; i++) { const a = -Math.PI / 2 + (i / 8) * Math.PI / 2; pts.push(new THREE.Vector2(0.93 + Math.cos(a) * 0.07, 0.07 + Math.sin(a) * 0.07)); }
  for (let i = 1; i <= 40; i++) { const a = (i / 40) * Math.PI / 2; pts.push(new THREE.Vector2(Math.pow(Math.cos(a), 0.55), 0.07 + 0.42 * Math.pow(Math.sin(a), 0.85))); }
  pts[pts.length - 1].x = 0;
  const g = new THREE.LatheGeometry(pts, 80); g.rotateX(Math.PI / 2); g.computeVertexNormals(); return g;
})();
const gel = {color: '#dfe9f2', roughness: 0.12, metalness: 0, transmission: 0.0, clearcoat: 1, clearcoatRoughness: 0.05, sheen: 0.6, sheenColor: '#ffffff',
  emissive: '#5c7da8', emissiveIntensity: 0.12, transparent: true};

/** a medical arrow: a shaft and a head, drawn from `from` to `to` (p = how much is drawn) */
const Arrow: React.FC<{from: number[]; to: number[]; p: number; color?: string; r?: number}> = ({from, to, p, color = PINK, r = 0.035}) => {
  if (p <= 0.01) return null;
  const A = new THREE.Vector3(...from), B = new THREE.Vector3(...to), d = B.clone().sub(A), L = d.length() * p;
  const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.clone().normalize());
  const head = Math.min(r * 4.5, L * 0.5);
  return (
    <group position={A.toArray() as any} quaternion={q}>
      <mesh position={[0, (L - head) / 2, 0]}><cylinderGeometry args={[r, r, Math.max(0.001, L - head), 16]} /><meshStandardMaterial color={color} emissive={color} emissiveIntensity={0.55} roughness={0.4} /></mesh>
      <mesh position={[0, L - head / 2, 0]}><coneGeometry args={[r * 2.6, head, 24]} /><meshStandardMaterial color={color} emissive={color} emissiveIntensity={0.55} roughness={0.4} /></mesh>
    </group>
  );
};

/** the layered body: skin over fat over muscle; windows open the layers; an implant may sit on the muscle under the breast */
type BodyProps = {d: BodyData; breast?: number; glutes?: number; skinWin?: Win[]; fatWin?: Win[]; implant?: number; impC?: number[]; fib?: number[]};
const Layered: React.FC<BodyProps> = ({d, breast = 0, glutes = 0, skinWin = [], fatWin = [], implant = 0, impC, fib}) => {
  const skin = useLayerMat('skin'), fat = useLayerMat('fat'), muscle = useLayerMat('muscle');
  setLayer(skin, 0, skinWin[0], skinWin[1]);
  // the inner layers exist only around the windows (elsewhere they would poke through thin parts, the toes)
  const keep = (skinWin[0]?.r ?? 0) + 0.12;
  setLayer(fat, 0.035, fatWin[0], fatWin[1], undefined, keep);
  (fat as any).__u.uC.value.set(...(fatWin[0]?.c ?? skinWin[0]?.c ?? [0, 0, 0])); (fat as any).__u.uC2.value.set(...(fatWin[1]?.c ?? skinWin[1]?.c ?? skinWin[0]?.c ?? [0, 0, 0]));
  setLayer(muscle, 0.16, undefined, undefined, fib, keep);
  (muscle as any).__u.uC.value.set(...(skinWin[0]?.c ?? [0, 0, 0])); (muscle as any).__u.uC2.value.set(...(skinWin[1]?.c ?? skinWin[0]?.c ?? [0, 0, 0]));
  const inf = [breast, glutes, 0];
  return (
    <group>
      <mesh geometry={d.geo} material={skin} morphTargetInfluences={inf} />
      {(skinWin.length > 0) && <mesh geometry={d.geo} material={fat} morphTargetInfluences={inf} />}
      {(skinWin.length > 0) && <mesh geometry={d.geo} material={muscle} morphTargetInfluences={[0, glutes, 1]} />}
      {implant > 0 && impC && [1].map((sg) => (
        <group key={sg} position={[impC[0] * sg, impC[1], impC[2]]} rotation={[0.05, sg * 0.3, 0]} scale={[0.5 * lerp(0.4, 1, implant), 0.5 * lerp(0.4, 1, implant), 0.62 * lerp(0.4, 1, implant)]}>
          <mesh geometry={IMPLANT}><meshPhysicalMaterial {...gel} opacity={clamp(implant * 2)} /></mesh>
        </group>
      ))}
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
    <Environment resolution={64} frames={1}>
      <Lightformer form="rect" intensity={2.2} position={[0, 4, 5]} scale={[8, 3, 1]} />
      <Lightformer form="rect" intensity={1.0} position={[-5, 0, 2]} rotation-y={Math.PI / 2} scale={[4, 6, 1]} />
      <Lightformer form="rect" intensity={1.0} position={[5, 1, 1]} rotation-y={-Math.PI / 2} scale={[3, 6, 1]} />
    </Environment>
  </>
);

/* ------------------------------------------------------------------ the composition, one calm camera move: first the figure
   (neck to knees) on plain navy, then the camera glides in to the opened spot, which settles left of centre; the labels
   (small navy plates, so they read over skin too) stand in a column on the right with thin leader lines */
const FOV = 32, CAMZ = 15, SCALE = 0.42;   // the whole figure fits Instagram's safe area (y 234–1600)
/** sets the camera where it should be and points it (R3F would otherwise aim every camera at the origin) */
const Look: React.FC<{p: number[]; at: number[]}> = ({p, at}) => {
  const {camera} = useThree(); camera.position.set(p[0], p[1], p[2]); camera.lookAt(at[0], at[1], at[2]); camera.updateMatrixWorld(); return null;
};
type View = {pos: number[]; rotY: number};
const toWorld = (v: View, p: number[]) => {
  const m = new THREE.Matrix4().compose(new THREE.Vector3(...v.pos), new THREE.Quaternion().setFromEuler(new THREE.Euler(0, v.rotY, 0)), new THREE.Vector3(SCALE, SCALE, SCALE));
  return new THREE.Vector3(...p).applyMatrix4(m);
};
const toScreen = (w: THREE.Vector3, camPos: number[], at: number[]) => {
  const cam = new THREE.PerspectiveCamera(FOV, W / H, 0.1, 100); cam.position.set(camPos[0], camPos[1], camPos[2]); cam.lookAt(at[0], at[1], at[2]);
  cam.updateMatrixWorld(); cam.updateProjectionMatrix();
  const s = w.clone().project(cam); return {x: (s.x + 1) / 2 * W, y: (1 - s.y) / 2 * H};
};
export type Label = {text: string; at: number[]; a: number};
export const Medical: React.FC<{t: number; a: number; view: View; props: BodyProps; focus: number[]; dist?: number; arrows?: React.ReactNode; labels?: Label[];
  zoomAt?: number; spot?: {x: number; y: number}}> = ({t, a, view, props, focus, dist = 5.0, arrows, labels = [], zoomAt = 0.5, spot = {x: 400, y: 1000}}) => {
  const sIn = spr(t, a, 16, 1, 90);
  const v = {...view, rotY: view.rotY + 0.025 * Math.sin((t - a) * 0.5)};
  const fw = toWorld(v, focus);
  // the close camera: straight in front of the spot, shifted so the spot lands at `spot` on the screen
  const ppu = H / (2 * dist * Math.tan((FOV / 2) * Math.PI / 180));
  const ox = (540 - spot.x) / ppu, oy = (spot.y - 960) / ppu;
  const k = io(t, a + zoomAt, 1.0);
  const at = [lerp(0, fw.x + ox, k), lerp(0, fw.y + oy, k), lerp(0, fw.z, k)];
  const cp = [lerp(0, fw.x + ox, k), lerp(0, fw.y + oy, k), lerp(CAMZ, fw.z + dist, k)];
  return (
    <>
      <ThreeCanvas width={W} height={H} camera={{position: [0, 0, CAMZ], fov: FOV}} gl={{antialias: true}} style={{position: 'absolute', left: 0, top: 0}}>
        <Lights />
        <Look p={cp} at={at} />
        <group position={v.pos as any} rotation={[0, v.rotY, 0]} scale={SCALE * lerp(0.96, 1, sIn)}>
          <Layered {...props} />
          {arrows}
        </group>
      </ThreeCanvas>
      {/* the figure fades out above the bottom edge of the safe area */}
      <div style={{position: 'absolute', left: 0, top: 1440, width: W, height: H - 1440, background: `linear-gradient(180deg, rgba(0,12,40,0) 0%, ${NAVY} 45%, ${NAVY} 100%)`}} />
      {labels.map((L, i) => {
        const p = eo(t, L.a, 0.45); if (p <= 0) return null;
        const q = toScreen(toWorld(v, L.at), cp, at);
        const ty = spot.y - 70 * (labels.length - 1) + i * 140, tx = 610;   // the plates end before x 1018
        return (
          <React.Fragment key={i}>
            <svg width={W} height={H} style={{position: 'absolute', left: 0, top: 0, opacity: p}}>
              <circle cx={q.x} cy={q.y} r={7} fill={WHITE} stroke={NAVY} strokeWidth={2} />
              <polyline points={`${q.x},${q.y} ${lerp(q.x, tx - 10, 0.6)},${ty} ${tx - 10},${ty}`} fill="none" stroke={WHITE} strokeWidth={2.5} />
            </svg>
            <div style={{position: 'absolute', left: tx, top: ty - 26, padding: '10px 18px', borderRadius: 14, background: 'rgba(0,12,40,0.72)', whiteSpace: 'nowrap',
              fontFamily: MONT, fontWeight: 500, fontSize: 24, letterSpacing: 1.2, color: WHITE, opacity: p, transform: `translateX(${(1 - p) * 24}px)`}}>{L.text}</div>
          </React.Fragment>
        );
      })}
    </>
  );
};

const nipOf = (d: BodyData, b: number) => d.anchors.base_nip.map((v, i) => lerp(v, d.anchors.breast_nip[i], b));
const VIEW = {pos: [-0.63, -0.91, 0], rotY: -0.62};

/** «синдром водопада»: the figure, the camera glides to the breast, the layers open: the implant sits high on the chest,
    the gland has slid down off it (the arrow goes down); then the years — the gland sinks a little more */
export const Waterfall3D: React.FC<{t: number; a: number; d: BodyData | null}> = ({t, a, d}) => {
  if (!d) return null;
  const sink = io(t, a + 2.6, 2.2);                      // the gland goes on sliding down
  const nip = nipOf(d, -0.18 * sink), hi = nipOf(d, 1);
  const sw = eo(t, a + 1.0, 0.6);
  const impC = [hi[0] * 0.9, hi[1] + 0.2, 0.6];
  const arr = eo(t, a + 2.0, 0.8);
  const arrows = <Arrow from={[nip[0] * 1.32, impC[1] - 0.05, nip[2] + 0.3]} to={[nip[0] * 1.32, nip[1] - 0.35, nip[2] + 0.3]} p={arr} r={0.03} />;
  return <Medical t={t} a={a} view={VIEW} focus={[nip[0], (nip[1] + impC[1]) / 2, nip[2]]} dist={7.6} zoomAt={0.35} spot={{x: 400, y: 930}} arrows={arrows}
    props={{d, breast: -0.18 * sink, skinWin: [{c: [nip[0], (nip[1] + impC[1]) / 2, nip[2]], r: 0.78 * sw}], fatWin: [{c: [nip[0], nip[1] + 0.02, nip[2]], r: 0.34 * sw}],
      implant: io(t, a + 1.2, 0.6), impC, fib: [1, 0.3, 0]}}
    labels={[{text: 'ИМПЛАНТ — ВВЕРХУ', at: [impC[0] - 0.05, impC[1] + 0.05, impC[2] + 0.2], a: a + 1.6},
      {text: 'ЖЕЛЕЗА ОПУСТИЛАСЬ', at: [nip[0] + 0.1, nip[1] - 0.15, nip[2] - 0.05], a: a + 2.2}]} />;
};

/** what was done: the gland lifted back over the implant (arrow up), the implant changed and set in place */
export const Lift3D: React.FC<{t: number; a: number; d: BodyData | null}> = ({t, a, d}) => {
  if (!d) return null;
  const b = lerp(-0.18, 1, io(t, a + 0.5, 1.3));
  const nip = nipOf(d, b), hi = nipOf(d, 1);
  const swap = io(t, a + 0.7, 0.9);                       // the old implant goes, the new one settles a little lower
  const impC = [hi[0] * 0.9, lerp(hi[1] + 0.2, hi[1] + 0.1, swap), 0.6];
  const arr = eo(t, a + 0.5, 0.8);
  const arrows = <Arrow from={[nip[0] * 1.32, hi[1] - 0.6, nip[2] + 0.3]} to={[nip[0] * 1.32, hi[1] + 0.25, nip[2] + 0.3]} p={arr} r={0.03} />;
  return <Medical t={t} a={a - 1.0} view={VIEW} focus={[hi[0], hi[1] - 0.05, hi[2]]} dist={7.6} zoomAt={0} spot={{x: 400, y: 930}} arrows={arrows}
    props={{d, breast: b, skinWin: [{c: [hi[0], hi[1] - 0.05, hi[2]], r: 0.78}], fatWin: [{c: [nip[0], nip[1] + 0.02, nip[2]], r: 0.34}],
      implant: 1 - 0.25 * Math.sin(Math.PI * swap), impC, fib: [1, 0.3, 0]}}
    labels={[{text: 'ПОДТЯЖКА ГРУДИ', at: [nip[0] + 0.1, nip[1] - 0.1, nip[2] - 0.05], a: a + 0.6},
      {text: 'ЗАМЕНА ИМПЛАНТОВ', at: [impC[0] - 0.05, impC[1] + 0.05, impC[2] + 0.2], a: a + 1.1}]} />;
};
