#!/usr/bin/env python3
"""A realistic female torso for the implants reel, from the MakeHuman base mesh and targets (both CC0):
base.obj + caucasian-female-young + breast targets; the torso from below the neck to the hips, without the
head and the arms (a sculpture bust, nothing identifiable), with morph states for the breast:
  smooth: a moderate cup, average firmness (a smooth, sloped upper pole)
  full:   a larger cup, max firmness (a fuller, rounder upper pole)
Writes JSON {index, pos: {state: flat xyz}, nip: [x,y,z] ...} for three.js.

usage: python3 tools/torso_mh.py <base.obj> <makehuman/data/targets dir> <out.json>
"""
import sys, json, numpy as np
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
B = V + target('macrodetails/caucasian-female-young') + target('breast/nipple-point-decr') + target('breast/nipple-size-decr')
br = 'breast/female-young-averagemuscle-averageweight-'
S = {'smooth': B + target(br + 'maxcup-averagefirmness', 0.35),
     'full': B + target(br + 'maxcup-maxfirmness', 1.0)}
# the torso: from the hips to the base of the neck, the arms off at the shoulders; the openings capped flat
Y0, Y1 = 0.55, 5.55
def keep(p): return Y0 < p[1] < Y1 and abs(p[0]) < 1.52 + 0.6 * max(0.0, p[1] - 3.85)
ok = np.array([keep(p) for p in B])
tris = []
for f in F:
    if all(ok[i] for i in f):
        tris += [[f[0], f[1], f[2]]] + ([[f[0], f[2], f[3]]] if len(f) == 4 else [])
tris = np.array(tris)
used = np.unique(tris); remap = -np.ones(len(V), int); remap[used] = np.arange(len(used)); T = remap[tris]
St = {k: v[used] for k, v in S.items()}
# drop small islands (bits of the arms left at the cut): keep the largest connected part
import trimesh
m = trimesh.Trimesh(St['full'], T, process=False)
parts = trimesh.graph.connected_components(m.face_adjacency, nodes=np.arange(len(T)))
big = max(parts, key=len); T = T[np.sort(big)]
used = np.unique(T); remap = -np.ones(len(St['full']), int); remap[used] = np.arange(len(used)); T = remap[T]; St = {k: v[used] for k, v in St.items()}
# caps: each boundary loop filled by a fan around its centre (a new vertex per state)
from collections import defaultdict
cnt = defaultdict(int); dirn = {}
for a, b, c in T:
    for u, v in ((a, b), (b, c), (c, a)):
        k = (min(u, v), max(u, v)); cnt[k] += 1; dirn[k] = (u, v)
nxt = {}
for k, n in cnt.items():
    if n == 1: u, v = dirn[k]; nxt[v] = u                  # the cap runs against the face winding
caps = []; seen = set()
for s0 in list(nxt):
    if s0 in seen: continue
    loop = [s0]; seen.add(s0); c = nxt[s0]
    while c != s0 and c not in seen: loop.append(c); seen.add(c); c = nxt.get(c, s0)
    if len(loop) > 5: caps.append(loop)
# the cut edges flattened onto their best-fit planes (clean rims), then each opening closed by three rings and a fan
for L in caps:
    for k in St:
        P = St[k][L]; c0 = P.mean(0); nrm = np.linalg.svd(P - c0)[2][2]
        St[k][L] = P - np.outer((P - c0) @ nrm, nrm)
for L in caps:
    rings = [L]
    for r in (0.7, 0.42, 0.18):
        base = len(St['full'])
        for k in St:
            P = St[k][L]; c0 = P.mean(0); St[k] = np.vstack([St[k], c0 + (P - c0) * r])
        rings.append(list(range(base, base + len(L))))
    for A, Bq in zip(rings[:-1], rings[1:]):
        n = len(L); T = np.vstack([T, [[A[i], A[(i + 1) % n], Bq[(i + 1) % n]] for i in range(n)] + [[A[i], Bq[(i + 1) % n], Bq[i]] for i in range(n)]])
    ci = len(St['full'])
    for k in St: St[k] = np.vstack([St[k], St[k][L].mean(0, keepdims=True)])
    In = rings[-1]; n = len(In); T = np.vstack([T, [[In[i], In[(i + 1) % n], ci] for i in range(n)]])
# the nipples smoothed away (a smooth breast, nothing explicit): Laplacian smoothing of the tip of each breast
nb = defaultdict(set)
for a, b, c in T: nb[a] |= {b, c}; nb[b] |= {a, c}; nb[c] |= {a, b}
for k in St:
    P = St[k]
    for sg in (1, -1):
        sel = (P[:, 0] * sg > 0.3) & (P[:, 1] > 1.8) & (P[:, 1] < 4.5)
        tip = P[np.where(sel)[0][np.argmax(P[sel][:, 2])]]
        near = [i for i in range(len(P)) if np.linalg.norm(P[i] - tip) < 0.5]
        for _ in range(30):
            Q = P.copy()
            for i in near:
                w = 1 - np.linalg.norm(P[i] - tip) / 0.5
                Q[i] = P[i] + min(1.0, 1.6 * w) * (P[list(nb[i])].mean(0) - P[i])
            P = Q
    St[k] = P
print('verts', len(St['full']), 'tris', len(T), 'caps', [len(L) for L in caps])
# one loop subdivision for a smooth silhouette (the same topology for every state)
out = {}
for k, P in St.items():
    v2, f2 = trimesh.remesh.subdivide_loop(P, T, iterations=1); out[k] = v2
T2 = f2
c = out['full'].mean(0); c[1] = 3.0
# the right breast's nipple, and its profile line (the most forward point per height, through the nipple's x) per state
info = {}
for k, P in out.items():
    Q = P - c; band = Q[(np.abs(Q[:, 0] - 0.95) < 0.1) & (Q[:, 1] > -1.2) & (Q[:, 1] < 1.8)]   # one slice through the right breast for both states
    nip = band[np.argmax(band[:, 2])]
    prof = []
    for yy in np.linspace(nip[1] - 0.9, nip[1] + 1.6, 26):
        b = band[np.abs(band[:, 1] - yy) < 0.07]
        if len(b): prof.append([float(nip[0]), float(yy), float(b[:, 2].max())])
    info[k] = {'nip': nip.round(3).tolist(), 'prof': np.round(prof, 3).tolist()}
json.dump({'index': T2.astype(int).ravel().tolist(), 'pos': {k: np.round(v - c, 4).ravel().tolist() for k, v in out.items()},
           'center': c.round(3).tolist(), 'info': info}, open(OUT, 'w'))
print(json.dumps({k: v['nip'] for k, v in info.items()}))
print('out', len(out['full']), 'verts', len(T2), 'tris')
if len(sys.argv) > 4:                                       # a debug plot: front and side, a grid line every unit
    import cv2
    used = np.unique(np.concatenate([np.array(f) for f in F])); P = S['full'][used]
    im = np.full((800, 1000, 3), 255, np.uint8); k = 60
    for g in range(-6, 9):
        cv2.line(im, (0, int(400 - (g - 3) * k)), (1000, int(400 - (g - 3) * k)), (220, 220, 220), 1); cv2.putText(im, str(g), (2, int(400 - (g - 3) * k)), 0, 0.4, (0, 0, 0))
    for g in range(-5, 6): cv2.line(im, (int(250 + g * k), 0), (int(250 + g * k), 800), (220, 220, 220), 1); cv2.line(im, (int(750 + g * k), 0), (int(750 + g * k), 800), (220, 220, 220), 1)
    for X, Y, Z in P:
        cv2.circle(im, (int(250 + X * k), int(400 - (Y - 3) * k)), 1, (200, 0, 0), -1); cv2.circle(im, (int(750 + Z * k), int(400 - (Y - 3) * k)), 1, (0, 0, 200), -1)
    cv2.imwrite(sys.argv[4], im)
