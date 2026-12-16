import React, {useMemo} from 'react';
import {ThreeCanvas} from '@remotion/three';
import * as THREE from 'three';
import {Environment, Lightformer} from '@react-three/drei';
import {useThree} from '@react-three/fiber';
import {K, S, eo, io, spr, lerp, clamp, PINK, NAVY, MONT, BEBAS, WHITE, W, H} from './lib';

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
const FOV = 32, CAMZ = 10, SCALE = 0.42;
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
const Medical: React.FC<{t: number; a: number; view: View; props: BodyProps; focus: number[]; dist?: number; arrows?: React.ReactNode; labels?: Label[];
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
      {/* cut at the knees: the legs fade into the background (only while the whole figure is in view) */}
      <div style={{position: 'absolute', left: 0, top: 1560, width: W, height: H - 1560, opacity: 1 - k, background: `linear-gradient(180deg, rgba(0,12,40,0) 0%, ${NAVY} 45%, ${NAVY} 100%)`}} />
      {labels.map((L, i) => {
        const p = eo(t, L.a, 0.45); if (p <= 0) return null;
        const q = toScreen(toWorld(v, L.at), cp, at);
        const ty = spot.y - 70 * (labels.length - 1) + i * 140, tx = 700;
        return (
          <React.Fragment key={i}>
            <svg width={W} height={H} style={{position: 'absolute', left: 0, top: 0, opacity: p}}>
              <circle cx={q.x} cy={q.y} r={7} fill={WHITE} stroke={NAVY} strokeWidth={2} />
              <polyline points={`${q.x},${q.y} ${lerp(q.x, tx - 10, 0.6)},${ty} ${tx - 10},${ty}`} fill="none" stroke={WHITE} strokeWidth={2.5} />
            </svg>
            <div style={{position: 'absolute', left: tx, top: ty - 26, padding: '10px 18px', borderRadius: 14, background: 'rgba(0,12,40,0.72)', whiteSpace: 'nowrap',
              fontFamily: MONT, fontWeight: 500, fontSize: 26, letterSpacing: 1.5, color: WHITE, opacity: p, transform: `translateX(${(1 - p) * 24}px)`}}>{L.text}</div>
          </React.Fragment>
        );
      })}
    </>
  );
};

const nipOf = (d: BodyData, b: number) => d.anchors.base_nip.map((v, i) => lerp(v, d.anchors.breast_nip[i], b));

/** «грудь немножечко потеряла форму»: the figure, the camera glides to the breast, the layers open, the breast lets go of its shape */
export const Deflate3D: React.FC<{t: number; d: BodyData | null}> = ({t, d}) => {
  if (!d) return null;
  const a = S.deflate, b = 1 - io(t, a + 1.5, 1.4);
  const nip = nipOf(d, b), sw = eo(t, a + 1.1, 0.5);
  const view = {pos: [-0.63, -0.91, 0], rotY: -0.35};
  const arr = eo(t, a + 1.6, 0.7);
  const arrows = <Arrow from={[nip[0] * 1.3, nip[1] + 0.5, nip[2] + 0.2]} to={[nip[0] * 1.3, nip[1] - 0.45, nip[2] + 0.2]} p={arr} r={0.03} />;
  return <Medical t={t} a={a} view={view} focus={nipOf(d, 1)} arrows={arrows}
    props={{d, breast: b, skinWin: [{c: nip, r: 0.62 * sw}], fatWin: [{c: [nip[0] - 0.05, nip[1] + 0.05, nip[2]], r: 0.3 * sw}], fib: [1, 0.3, 0]}}
    labels={[{text: 'КОЖА', at: [nip[0] + 0.5, nip[1] + 0.25, nip[2] - 0.05], a: a + 1.5},
      {text: 'ЖИР И ЖЕЛЕЗА', at: [nip[0] + 0.25, nip[1] - 0.05, nip[2] - 0.05], a: a + 1.8},
      {text: 'МЫШЦА', at: [nip[0] - 0.05, nip[1] + 0.05, nip[2] - 0.35], a: a + 2.1}]} />;
};

/** «ямки на ягодицах»: the back; the camera glides to the hip dip, opened: little volume, a thin fat layer; arrows point in */
export const Dips3D: React.FC<{t: number; a: number; d: BodyData | null}> = ({t, a, d}) => {
  if (!d) return null;
  const dip = d.anchors.base_dip, sw = eo(t, a + 1.1, 0.5);
  const view = {pos: [-0.63, -0.91, 0], rotY: Math.PI - 0.95};
  const arr = eo(t, a + 1.5, 0.6);
  const D = (sg: number) => [dip[0] * sg * 0.97, dip[1], dip[2] - 0.12];
  const arrows = <Arrow from={[-dip[0] - 0.9, dip[1] + 0.25, -0.7]} to={[-dip[0] - 0.12, dip[1], -0.25]} p={arr} r={0.035} />;
  return <Medical t={t} a={a} view={view} focus={D(-1)} dist={5.5} spot={{x: 470, y: 1000}} arrows={arrows}
    props={{d, skinWin: [{c: D(1), r: 0.5 * sw}, {c: D(-1), r: 0.5 * sw}], fatWin: [{c: D(1), r: 0.24 * sw}, {c: D(-1), r: 0.24 * sw}], fib: [0.3, 1, 0]}}
    labels={[{text: 'ЯМКА: МАЛО ОБЪЁМА', at: [D(-1)[0], D(-1)[1] + 0.3, D(-1)[2]], a: a + 1.6},
      {text: 'ТОНКИЙ СЛОЙ ЖИРА', at: [D(-1)[0] - 0.05, D(-1)[1] - 0.2, D(-1)[2]], a: a + 1.9}]} />;
};

/** «сделали импланты»: the figure, the camera glides to the breast; the implant goes under the gland, on the muscle; the breast fills (arrow up) */
export const Implant3D: React.FC<{t: number; d: BodyData | null}> = ({t, d}) => {
  if (!d) return null;
  const a = S.xray, imp = io(t, a + 1.0, 0.7), b = io(t, a + 1.2, 1.0);
  const nip = nipOf(d, b), sw = eo(t, a + 0.9, 0.45);
  const view = {pos: [-0.63, -0.91, 0], rotY: -0.35};
  const impC = [nip[0] * 0.9, nip[1] + 0.12, 0.62];
  const arr = eo(t, a + 1.6, 0.6);
  const arrows = <Arrow from={[nip[0] * 1.3, nip[1] - 0.45, nip[2] + 0.25]} to={[nip[0] * 1.3, nip[1] + 0.45, nip[2] + 0.25]} p={arr} r={0.03} />;
  return <Medical t={t} a={a} view={view} focus={nipOf(d, 0.5)} zoomAt={0.1} arrows={arrows}
    props={{d, breast: b, skinWin: [{c: nip, r: 0.66 * sw}], fatWin: [{c: [nip[0], nip[1] + 0.05, nip[2]], r: 0.4 * sw}], implant: imp, impC, fib: [1, 0.3, 0]}}
    labels={[{text: 'ИМПЛАНТ', at: [impC[0] - 0.1, impC[1], impC[2] + 0.25], a: a + 1.3},
      {text: 'ЖЕЛЕЗА', at: [nip[0] + 0.4, nip[1] + 0.2, nip[2] - 0.1], a: a + 1.6}]} />;
};
