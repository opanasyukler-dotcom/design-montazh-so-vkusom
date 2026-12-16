#!/usr/bin/env python3
"""A realistic female figure for the «зеркало» reel, from the MakeHuman base mesh and targets (both CC0,
github.com/makehumancommunity/makehuman): a young woman after two births, from the base of the neck to the feet,
without the head and the arms (a sculpture, nothing identifiable), the nipples smoothed away.

  base  (before): the breast emptied and lower (min firmness), the buttocks flatter, the hip dips («ямки») pressed in
  morph «breast» : the breast after augmentation (fuller cup, max firmness, a full upper pole)
  morph «glutes» : the buttocks after lipofilling (more volume, the hip dips filled)
  morph «flat»   : no breast (the pectoral muscle surface, drawn as the muscle layer under the gland)

Writes JSON {index, pos (base), d: {breast, glutes} (deltas), anchors} for three.js.
usage: python3 tools/body_mh.py <base.obj> <makehuman/data/targets dir> <out.json> [debug.png]
"""
import sys, json, numpy as np
from collections import defaultdict
import trimesh
OBJ, TG, OUT = sys.argv[1:4]
V, F, grp = [], [], None
for ln in open(OBJ):
    if ln.startswith('v '): V.append([float(x) for x in ln.split()[1:4]])
    elif ln.startswith('g '): grp = ln.split()[1]
    elif ln.startswith('f ') and grp == 'body': F.append([int(p.split('/')[0]) - 1 for p in ln.split()[1:]])
V = np.array(V)
def target(name, w=1.0):
    d = np.zeros_like(V)
    for ln in open(f"{TG}/{name}.target"):
        if ln[0] in '#\n': continue
        i, x, y, z = ln.split(); d[int(i)] += [float(x), float(y), float(z)]
    return d * w
br = 'breast/female-young-averagemuscle-averageweight-'
B = V + target('macrodetails/caucasian-female-young') + target('breast/nipple-point-decr') + target('breast/nipple-size-decr') \
      + target('stomach/stomach-pregnant-incr', 0.25)
# the hip dips: a soft dent on the side of each hip, between the waist and the hip bone, a little to the back
def dips(P, depth):
    out = P.copy()
    for sg in (1, -1):
        lat = sg * P[:, 0]
        w = np.exp(-((P[:, 1] - 0.15) / 0.38) ** 2 - ((P[:, 2] + 0.15) / 0.55) ** 2) * np.clip((lat - 1.2) / 0.3, 0, 1)
        out[:, 0] -= sg * depth * w
    return out
BEFORE = dips(B + target(br + 'maxcup-minfirmness', 0.7) + target('buttocks/buttocks-volume-decr', 0.35), 0.16)
AFTER_BR = B + target(br + 'maxcup-maxfirmness', 0.95)                           # the breast after
AFTER_GL = B + target('buttocks/buttocks-volume-incr', 0.45)                      # the buttocks after (no dips)
S = {'base': BEFORE,
     'breast': BEFORE + (AFTER_BR - (B + target(br + 'maxcup-minfirmness', 0.7))),
     'glutes': BEFORE + (dips(AFTER_GL, 0.0) - dips(B + target('buttocks/buttocks-volume-decr', 0.35), 0.16)),
     # the muscle layer under the breast: the chest with no breast at all (a flat pectoral surface)
     'flat': BEFORE + (B + target(br + 'mincup-maxfirmness', 1.0) - (B + target(br + 'maxcup-minfirmness', 0.7)))}
# the figure: mid-thigh to the base of the neck, the arms off at the shoulders; openings capped
Y0, Y1 = -9.0, 5.55
def keep(p): return Y0 < p[1] < Y1 and abs(p[0]) < 1.52 + 0.6 * max(0.0, p[1] - 3.85) + (9 if p[1] < 2.6 else 0)
ok = np.array([keep(p) for p in B])
tris = []
for f in F:
    if all(ok[i] for i in f): tris += [[f[0], f[1], f[2]]] + ([[f[0], f[2], f[3]]] if len(f) == 4 else [])
T = np.array(tris)
def compact(T, St):
    used = np.unique(T); remap = -np.ones(len(V) + 100000, int); remap[used] = np.arange(len(used)); return remap[T], {k: v[used] for k, v in St.items()}
T, St = compact(T, S)
m = trimesh.Trimesh(St['base'], T, process=False)
parts = trimesh.graph.connected_components(m.face_adjacency, nodes=np.arange(len(T)))
T = T[np.sort(max(parts, key=len))]
used = np.unique(T); remap = -np.ones(len(St['base']), int); remap[used] = np.arange(len(used)); T = remap[T]; St = {k: v[used] for k, v in St.items()}
cnt = defaultdict(int); dirn = {}
for a, b, c in T:
    for u, v in ((a, b), (b, c), (c, a)):
        k = (min(u, v), max(u, v)); cnt[k] += 1; dirn[k] = (u, v)
nxt = {}
for k, n in cnt.items():
    if n == 1: u, v = dirn[k]; nxt[v] = u
caps, seen = [], set()
for s0 in list(nxt):
    if s0 in seen: continue
    loop = [s0]; seen.add(s0); c = nxt[s0]
    while c != s0 and c not in seen: loop.append(c); seen.add(c); c = nxt.get(c, s0)
    if len(loop) > 5: caps.append(loop)
for L in caps:
    for k in St:
        P = St[k][L]; c0 = P.mean(0); nrm = np.linalg.svd(P - c0)[2][2]; St[k][L] = P - np.outer((P - c0) @ nrm, nrm)
for L in caps:
    rings = [L]
    for r in (0.7, 0.42, 0.18):
        base = len(St['base'])
        for k in St: P = St[k][L]; c0 = P.mean(0); St[k] = np.vstack([St[k], c0 + (P - c0) * r])
        rings.append(list(range(base, base + len(L))))
    n = len(L)
    for A, Bq in zip(rings[:-1], rings[1:]):
        T = np.vstack([T, [[A[i], A[(i + 1) % n], Bq[(i + 1) % n]] for i in range(n)] + [[A[i], Bq[(i + 1) % n], Bq[i]] for i in range(n)]])
    ci = len(St['base'])
    for k in St: St[k] = np.vstack([St[k], St[k][L].mean(0, keepdims=True)])
    In = rings[-1]; T = np.vstack([T, [[In[i], In[(i + 1) % n], ci] for i in range(n)]])
# the nipples smoothed away
nb = defaultdict(set)
for a, b, c in T: nb[a] |= {b, c}; nb[b] |= {a, c}; nb[c] |= {a, b}
TIP = {}
for sg in (1, -1):                                                   # the nipple: the most forward point of the firm breast (same vertex in every state)
    P = St['breast']; sel = np.where((P[:, 0] * sg > 0.3) & (P[:, 1] > 1.8) & (P[:, 1] < 4.5))[0]
    TIP[sg] = sel[np.argmax(P[sel][:, 2])]
def flatten(P, c, r0=0.42, r1=0.85):
    """the nipple pressed into the breast: the points near c are set onto a quadric z = f(x, y) fitted to the ring around them"""
    d = np.linalg.norm(P[:, :2] - c[:2], axis=1) + 2 * np.abs(P[:, 2] - c[2])
    ring = (d > r0) & (d < r1) & (P[:, 2] > c[2] - 0.6); inner = d < r1
    x, y = P[ring, 0] - c[0], P[ring, 1] - c[1]
    A = np.stack([np.ones_like(x), x, y, x * x, x * y, y * y], 1); co = np.linalg.lstsq(A, P[ring, 2], rcond=None)[0]
    xi, yi = P[inner, 0] - c[0], P[inner, 1] - c[1]
    fit = np.stack([np.ones_like(xi), xi, yi, xi * xi, xi * yi, yi * yi], 1) @ co
    w = np.clip((r1 - d[inner]) / (r1 - r0), 0, 1); w = w * w * (3 - 2 * w)
    Q = P.copy(); Q[inner, 2] = P[inner, 2] + w * (fit - P[inner, 2]); return Q
for k in St:
    P = St[k]
    for sg in (1, -1): P = flatten(P, P[TIP[sg]].copy())
    St[k] = P
print('caps', [len(L) for L in caps], 'verts', len(St['base']))
out = {}
for k, P in St.items():
    v2, f2 = trimesh.remesh.subdivide_loop(P, T, iterations=1); out[k] = v2
c = out['base'].mean(0); c[1] = (Y0 + Y1) / 2
anch = {}
for k, P in out.items():
    Q = P - c; band = Q[(np.abs(Q[:, 0] - 0.95) < 0.1) & (Q[:, 1] + c[1] > 2.0) & (Q[:, 1] + c[1] < 4.5)]
    anch[k + '_nip'] = band[np.argmax(band[:, 2])].round(3).tolist()
    side = Q[(Q[:, 1] + c[1] > -0.3) & (Q[:, 1] + c[1] < 0.6)]
    anch[k + '_dip'] = [float(side[:, 0].max()), 0.15 - c[1], -0.15]
json.dump({'index': f2.astype(int).ravel().tolist(), 'pos': np.round(out['base'] - c, 4).ravel().tolist(),
           'd': {k: np.round(out[k] - out['base'], 4).ravel().tolist() for k in ('breast', 'glutes', 'flat')}, 'anchors': anch},
          open(OUT, 'w'))
print('out', len(out['base']), 'verts', len(f2), 'tris', anch)
