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

/* ------------------------------------------------------------------ the composition: the whole body (neck to feet) on the left,
   a round magnified callout of the opened layers on the right, joined by a thin line; labels name the layers */
const FOV = 32, CAMZ = 10, SCALE = 0.42;   // the figure from the neck to the knees (below them it fades into the navy)
/** sets the camera where it should be and points it (R3F would otherwise aim every camera at the origin) */
const Look: React.FC<{p: number[]; at: number[]}> = ({p, at}) => {
  const {camera} = useThree(); camera.position.set(p[0], p[1], p[2]); camera.lookAt(at[0], at[1], at[2]); camera.updateMatrixWorld(); return null;
};
type View = {pos: number[]; rotY: number};
/** where a body-space point lands on the 1080x1920 screen for the main camera */
const project = (v: View, p: number[], camPos = [0, 0, CAMZ], scale = SCALE) => {
  const m = new THREE.Matrix4().compose(new THREE.Vector3(...v.pos), new THREE.Quaternion().setFromEuler(new THREE.Euler(0, v.rotY, 0)), new THREE.Vector3(scale, scale, scale));
  const w = new THREE.Vector3(...p).applyMatrix4(m);
  const cam = new THREE.PerspectiveCamera(FOV, W / H, 0.1, 100); cam.position.set(camPos[0], camPos[1], camPos[2]); cam.updateMatrixWorld(); cam.updateProjectionMatrix();
  const s = w.clone().project(cam); return {x: (s.x + 1) / 2 * W, y: (1 - s.y) / 2 * H, w};
};
const CALL = {x: 805, y: 650, r: 205};                               // the callout circle on screen
export type Label = {text: string; at: number[]; side: 'l' | 'r'; a: number; dy?: number};
const Medical: React.FC<{t: number; a: number; view: View; props: BodyProps; focus: number[]; zoomZ?: number; arrows?: React.ReactNode; callArrows?: React.ReactNode;
  labels?: Label[]; callIn?: number}> = ({t, a, view, props, focus, zoomZ = 2.4, arrows, callArrows, labels = [], callIn = 0.35}) => {
  const sIn = spr(t, a, 16, 1, 90);
  const v = {...view, rotY: view.rotY + 0.03 * Math.sin((t - a) * 0.6)};
  const f = project(v, focus);
  const camC = [f.w.x, f.w.y, f.w.z + zoomZ];
  const c = eo(t, a + callIn, 0.5);
  return (
    <>
      <ThreeCanvas width={W} height={H} camera={{position: [0, 0, CAMZ], fov: FOV}} gl={{antialias: true}} style={{position: 'absolute', left: 0, top: 0}}>
        <Lights />
        <Look p={[0, 0, CAMZ]} at={[0, 0, 0]} />
        <group position={v.pos as any} rotation={[0, v.rotY, 0]} scale={SCALE * lerp(0.96, 1, sIn)}>
          <Layered {...props} />
          {arrows}
        </group>
      </ThreeCanvas>
      {/* cut at the knees: the legs fade into the background */}
      <div style={{position: 'absolute', left: 0, top: 1560, width: W, height: H - 1560, background: `linear-gradient(180deg, rgba(0,12,40,0) 0%, ${NAVY} 45%, ${NAVY} 100%)`}} />
      {/* the line from the spot to the callout */}
      <svg width={W} height={H} style={{position: 'absolute', left: 0, top: 0, opacity: c}}>
        <circle cx={f.x} cy={f.y} r={34} fill="none" stroke={WHITE} strokeWidth={2.5} strokeOpacity={0.9} />
        <line x1={f.x + 34 * Math.cos(Math.atan2(CALL.y - f.y, CALL.x - f.x))} y1={f.y + 34 * Math.sin(Math.atan2(CALL.y - f.y, CALL.x - f.x))}
          x2={lerp(f.x, CALL.x - CALL.r * Math.cos(Math.atan2(CALL.y - f.y, CALL.x - f.x)), c)} y2={lerp(f.y, CALL.y - CALL.r * Math.sin(Math.atan2(CALL.y - f.y, CALL.x - f.x)), c)}
          stroke={WHITE} strokeWidth={2.5} strokeOpacity={0.9} />
      </svg>
      {/* the callout: the same scene, close */}
      <div style={{position: 'absolute', left: CALL.x - CALL.r, top: CALL.y - CALL.r, width: CALL.r * 2, height: CALL.r * 2, borderRadius: '50%', overflow: 'hidden',
        border: `3px solid ${WHITE}`, opacity: c, transform: `scale(${lerp(0.6, 1, c)})`, boxShadow: '0 20px 50px rgba(0,5,20,0.45)'}}>
        <ThreeCanvas width={CALL.r * 2} height={CALL.r * 2} camera={{position: camC as any, fov: FOV}} gl={{antialias: true}} style={{position: 'absolute', left: 0, top: 0}}>
          <Lights />
          <Look p={camC} at={[f.w.x, f.w.y, f.w.z]} />
          <group position={v.pos as any} rotation={[0, v.rotY, 0]} scale={SCALE * lerp(0.96, 1, sIn)}>
            <Layered {...props} />
            {callArrows ?? arrows}
          </group>
        </ThreeCanvas>
      </div>
      {/* the labels, with thin leader lines into the callout */}
      {labels.map((L, i) => {
        const p = eo(t, L.a, 0.35); if (p <= 0) return null;
        const q = project(v, L.at, camC, SCALE);
        // callout camera has the callout's own aspect (1:1): map into the circle
        const cam = new THREE.PerspectiveCamera(FOV, 1, 0.1, 100); cam.position.set(camC[0], camC[1], camC[2]); cam.updateMatrixWorld(); cam.updateProjectionMatrix();
        const s = q.w.clone().project(cam); const px = CALL.x - CALL.r + (s.x + 1) / 2 * CALL.r * 2, py = CALL.y - CALL.r + (1 - s.y) / 2 * CALL.r * 2;
        const ty = CALL.y + CALL.r + 40 + i * 64 + (L.dy ?? 0);
        const tx = L.side === 'l' ? 120 : 660;
        return (
          <React.Fragment key={i}>
            <svg width={W} height={H} style={{position: 'absolute', left: 0, top: 0, opacity: p}}>
              <circle cx={px} cy={py} r={6} fill={WHITE} />
              <polyline points={`${px},${py} ${px},${lerp(py, ty, 0.5)} ${tx + (L.side === 'l' ? 360 : 0)},${ty}`} fill="none" stroke={WHITE} strokeWidth={2} strokeOpacity={0.85} />
            </svg>
            <div style={{position: 'absolute', left: tx, top: ty - 22, width: 360, whiteSpace: 'nowrap', textAlign: L.side === 'l' ? 'right' : 'left', paddingLeft: L.side === 'r' ? 12 : 0, paddingRight: L.side === 'l' ? 12 : 0,
              fontFamily: MONT, fontWeight: 500, fontSize: 24, letterSpacing: 1.5, color: WHITE, opacity: p, transform: `translateX(${(1 - p) * (L.side === 'l' ? -20 : 20)}px)`}}>{L.text}</div>
          </React.Fragment>
        );
      })}
    </>
  );
};

const nipOf = (d: BodyData, b: number) => d.anchors.base_nip.map((v, i) => lerp(v, d.anchors.breast_nip[i], b));

/** «грудь немножечко потеряла форму»: the breast lets go of its shape; the layers show the tissue thinned and sagging */
export const Deflate3D: React.FC<{t: number; d: BodyData | null}> = ({t, d}) => {
  if (!d) return null;
  const a = S.deflate, b = 1 - io(t, a + 0.3, 1.3);
  const nip = nipOf(d, b), sw = eo(t, a + 0.15, 0.4);
  const view = {pos: [-0.63, -0.91, 0], rotY: -0.35};
  const arr = eo(t, a + 0.5, 0.6);
  const arrows = <>
    {[1, -1].map((sg) => <Arrow key={sg} from={[nip[0] * sg * 1.25, nip[1] + 0.55, nip[2] + 0.2]} to={[nip[0] * sg * 1.25, nip[1] - 0.45, nip[2] + 0.2]} p={arr} r={0.03} />)}
  </>;
  return <Medical t={t} a={a} view={view} focus={nip} zoomZ={2.2}
    props={{d, breast: b, skinWin: [{c: nip, r: 0.62 * sw}], fatWin: [{c: [nip[0] - 0.05, nip[1] + 0.05, nip[2]], r: 0.3 * sw}], fib: [1, 0.3, 0]}}
    arrows={arrows}
    labels={[{text: 'КОЖА', at: [nip[0] + 0.55, nip[1] + 0.2, nip[2] - 0.05], side: 'r', a: a + 0.7},
      {text: 'ЖИР И ЖЕЛЕЗА', at: [nip[0] + 0.3, nip[1] - 0.05, nip[2] - 0.05], side: 'r', a: a + 0.85},
      {text: 'МЫШЦА', at: [nip[0] - 0.05, nip[1] + 0.05, nip[2] - 0.35], side: 'r', a: a + 1.0}]} />;
};

/** «ямки на ягодицах»: the back; the hip dips opened: a thin fat layer over the muscle; arrows point at the dips */
export const Dips3D: React.FC<{t: number; a: number; d: BodyData | null}> = ({t, a, d}) => {
  if (!d) return null;
  const dip = d.anchors.base_dip, sw = eo(t, a + 0.15, 0.4);
  const view = {pos: [-0.63, -0.91, 0], rotY: Math.PI - 0.42};
  const arr = eo(t, a + 0.4, 0.5);
  const D = (sg: number) => [dip[0] * sg * 0.97, dip[1], dip[2] - 0.12];
  const arrows = <>{[1, -1].map((sg) => <Arrow key={sg} from={[dip[0] * sg + sg * 0.9, dip[1] + 0.25, -0.7]} to={[dip[0] * sg + sg * 0.12, dip[1], -0.25]} p={arr} r={0.035} />)}</>;
  return <Medical t={t} a={a} view={view} focus={D(-1)} zoomZ={2.4}
    props={{d, skinWin: [{c: D(1), r: 0.5 * sw}, {c: D(-1), r: 0.5 * sw}], fatWin: [{c: D(1), r: 0.24 * sw}, {c: D(-1), r: 0.24 * sw}], fib: [0.3, 1, 0]}}
    arrows={arrows}
    labels={[{text: 'ЯМКА: МАЛО ОБЪЁМА', at: [D(-1)[0], D(-1)[1] + 0.3, D(-1)[2]], side: 'r', a: a + 0.6},
      {text: 'ТОНКИЙ СЛОЙ ЖИРА', at: [D(-1)[0] - 0.05, D(-1)[1] - 0.3, D(-1)[2]], side: 'r', a: a + 0.8}]} />;
};

/** «сделали импланты»: the layers open; the implant goes under the gland, on the muscle; the breast fills and lifts (arrows) */
export const Implant3D: React.FC<{t: number; d: BodyData | null}> = ({t, d}) => {
  if (!d) return null;
  const a = S.xray, imp = io(t, a + 0.25, 0.55), b = io(t, a + 0.45, 0.8);
  const nip = nipOf(d, b), sw = eo(t, a + 0.05, 0.35);
  const view = {pos: [-0.63, -0.91, 0], rotY: -0.35};
  const impC = [nip[0] * 0.9, nip[1] + 0.12, 0.62];
  const arr = eo(t, a + 0.7, 0.5);
  const arrows = <>{[1, -1].map((sg) => <Arrow key={sg} from={[nip[0] * sg * 1.3, nip[1] - 0.45, nip[2] + 0.25]} to={[nip[0] * sg * 1.3, nip[1] + 0.45, nip[2] + 0.25]} p={arr} r={0.03} />)}</>;
  return <Medical t={t} a={a} view={view} focus={nip} zoomZ={2.2} callIn={0.15}
    props={{d, breast: b, skinWin: [{c: nip, r: 0.66 * sw}], fatWin: [{c: [nip[0], nip[1] + 0.05, nip[2]], r: 0.4 * sw}], implant: imp, impC, fib: [1, 0.3, 0]}}
    arrows={arrows}
    labels={[{text: 'ИМПЛАНТ', at: [impC[0] - 0.1, impC[1], impC[2] + 0.25], side: 'r', a: a + 0.55},
      {text: 'ЖЕЛЕЗА', at: [nip[0] + 0.45, nip[1] + 0.2, nip[2] - 0.1], side: 'r', a: a + 0.7}]} />;
};
