#!/usr/bin/env python3
"""Tools/.venv/bin/python Tools/make_trees.py : dense spruces built from the needle sprays of the fir_tree_01 atlas.
Vertex colour R = occlusion (dark near the trunk, bright at the tips). UE axes, metres, pivot at the base."""
import numpy as np, json, struct, os
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Build_Data', 'meshes')
# sprays in the atlas: base x,y / tip y / x range, in 1/700 of the texture
SPR = [(338, 545, 281, 215, 450), (552, 582, 317, 443, 668), (566, 260, 28, 456, 658), (214, 219, 32, 132, 300)]
unit = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)
def write(path, name, prims):
    conv = lambda a: np.stack([a[:, 0], a[:, 2], a[:, 1]], 1).astype('<f4'); views, acc, blob, ps, o = [], [], [], [], 0
    def put(b, kind, target):
        nonlocal o
        r = b.tobytes(); views.append(dict(buffer=0, byteOffset=o, byteLength=len(r), target=target)); o += len(r); blob.append(r)
        acc.append(dict(bufferView=len(views) - 1, componentType=5125 if kind == 'SCALAR' else 5126, count=b.size if kind == 'SCALAR' else len(b), type=kind, **(dict(min=b.min(0).tolist(), max=b.max(0).tolist()) if kind == 'VEC3' else {}))); return len(acc) - 1
    for i, (mat, V, N, UV, C, F) in enumerate(prims):
        at = dict(POSITION=put(conv(V), 'VEC3', 34962), NORMAL=put(conv(N), 'VEC3', 34962), TEXCOORD_0=put(UV.astype('<f4'), 'VEC2', 34962), COLOR_0=put(np.c_[C, C, C, np.ones(len(C))].astype('<f4'), 'VEC4', 34962)); ps.append(dict(attributes=at, indices=put(F[:, ::-1].astype('<u4').copy(), 'SCALAR', 34963), material=i))
    j = json.dumps(dict(asset=dict(version='2.0'), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0, name=name)], materials=[dict(name=p[0]) for p in prims], meshes=[dict(name=name, primitives=ps)], accessors=acc, bufferViews=views, buffers=[dict(byteLength=o)])).encode(); j += b' ' * (-len(j) % 4); B = b''.join(blob)
    open(path, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(B)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(B), 0x004E4942) + B)
def tube(pts, rad, sides, vlen):
    """tapered tube through pts"""
    k = len(pts); d = unit(np.gradient(pts, axis=0)); ref = np.array([0, 0, 1.]) if abs(d[0, 2]) < .8 else np.array([1., 0, 0]); u = unit(np.cross(d, ref)); w = np.cross(d, u); a = np.linspace(0, 2 * np.pi, sides + 1)
    n = np.cos(a)[None, :, None] * u[:, None] + np.sin(a)[None, :, None] * w[:, None]; V = pts[:, None] + n * np.asarray(rad)[:, None, None]; UV = np.dstack(np.broadcast_arrays((a / (2 * np.pi))[None], (np.linspace(0, vlen, k))[:, None]))
    i = np.arange(k * (sides + 1)).reshape(k, -1); p, q, r, s = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(); return V.reshape(-1, 3), n.reshape(-1, 3), UV.reshape(-1, 2), np.r_[np.c_[p, q, r], np.c_[q, s, r]]
def tree(name, H, R, bare, seed, size=.62, whorl=.34, per=6, droop=.5, dens=1., lo=False):
    g = np.random.default_rng(seed); B, D, W, Nn, L_, A, wood = [], [], [], [], [], [], []
    lean = g.uniform(-.012, .012, 2); axis = lambda h: np.array([lean[0] * h + .05 * np.sin(h * .5), lean[1] * h + .04 * np.sin(h * .37 + 1), h]); zz = np.linspace(-.5, H, 7 if lo else 22); r0 = .010 * H + .03
    wood.append(tube(np.array([axis(h) for h in zz]), r0 * np.clip(1 - zz / H, .03, 1.1) ** .85 * (1 + .55 * np.exp(-np.clip(zz, 0, 9) * 2.6)), 5 if lo else 9, H / 1.6))
    h, off = bare, 0.
    while h < H - .25:
        t = (h - bare) / (H - bare); prof = (1 - t) ** .66 * (.72 + .28 * min(1, t / .10)); n = max(3, int(round(per * (1 - .35 * t)))); off += 2.4
        for i in range(n):
            a = off + i * 2 * np.pi / n + g.normal(0, .22); hb = h + g.uniform(-.5, .5) * whorl; Lb = max(.28, R * prof * g.uniform(.66, 1.14)); out = np.array([np.cos(a), np.sin(a), 0]); sd = np.array([-np.sin(a), np.cos(a), 0]); rise = -.32 + .95 * t ** 1.3 + g.normal(0, .07); dr = droop * (1 - t * .8) * g.uniform(.7, 1.3); bend = g.normal(0, .10)
            def P(s): return axis(hb) + out * (Lb * s * .97) + sd * (bend * Lb * s * s) + np.array([0, 0, Lb * (rise * s - dr * s ** 2 + .62 * dr * s ** 3)])
            if Lb > .7 and not lo: q = np.array([P(s) for s in np.linspace(0, .9, 5)]); wood.append(tube(q, np.linspace(.010 + .009 * Lb, .004, 5), 4, Lb))
            m = max(2, int(Lb / (.155 / dens))); sz = size * (.62 + .38 * min(1, Lb / 1.6))
            for s in np.linspace(.12, 1, m) + g.uniform(-.02, .02, m):
                p = P(s); f = unit(P(s + .03) - P(s - .03)); up = unit(np.cross(np.cross(f, [0, 0, 1.]), f)); lat = np.cross(f, up); occ = .16 + .84 * np.clip(s, 0, 1) ** 1.15; tip = s > .93
                for side in ((0,) if tip else (-1, 1)):
                    ang = g.normal(0, .15) if tip else side * g.uniform(.62, 1.05); d = unit(f * np.cos(ang) + lat * np.sin(ang) + up * g.normal(-.16, .16)); w = unit(np.cross(up, d) + up * g.normal(0, .34)); B.append(p); D.append(d); W.append(w); Nn.append(out); L_.append(sz * g.uniform(.72, 1.15) * (1 - .30 * s)); A.append(occ)
                if g.random() < .62 * dens: d = unit(f * .55 + np.array([0, 0, -1.]) * g.uniform(.45, 1.) + lat * g.normal(0, .5)); w = unit(np.cross(d, out) + lat * g.normal(0, .8)); B.append(p); D.append(d); W.append(w); Nn.append(out); L_.append(sz * g.uniform(.6, .95)); A.append(occ * .72)      # hanging twigs close the gaps seen from the side
        h += whorl * (1 - .45 * t) * g.uniform(.8, 1.2)
    for k in range(5): a = k * 1.257; B.append(axis(H - .55 + .1 * k)); D.append(unit(np.array([np.cos(a) * .22, np.sin(a) * .22, 1.]))); W.append(np.array([-np.sin(a), np.cos(a), 0])); Nn.append(np.array([np.cos(a), np.sin(a), 0])); L_.append(.55); A.append(1.)
    for k in range(0 if lo else int(bare * 7)):       # dead sticks under the crown
        a, hh = g.uniform(0, 6.28), g.uniform(.8, bare + .6); l = g.uniform(.3, 1.3); o = np.array([np.cos(a), np.sin(a), -.25]); wood.append(tube(np.array([axis(hh) + o * l * s + np.array([0, 0, -.12 * l * s * s]) for s in (0, .5, 1)]), [.016, .010, .003], 3, l))
    B, D, W, Nn, L_, A = map(np.array, (B, D, W, Nn, L_, A)); n = len(B); k = g.choice(4, n, p=[.38, .27, .25, .10]); sp = np.array(SPR, float)[k]; ht = sp[:, 1] - sp[:, 2]; sc = (L_ / ht)[:, None]; cn = unit(np.cross(D, W)); cn *= np.sign(cn[:, 2:] + 1e-6)
    V, U = [], []
    for along in (0, 1):
        for x in (sp[:, 3], sp[:, 0], sp[:, 4]):
            dx = (x - sp[:, 0])[:, None]; V.append(B + W * dx * sc + D * (along * L_[:, None]) - cn * (np.abs(dx) * sc * .22 + along * .07 * L_[:, None])); U.append(np.c_[x / 700, (sp[:, 1] if along == 0 else sp[:, 2]) / 700])
    V, U = np.stack(V, 1).reshape(-1, 3), np.stack(U, 1).reshape(-1, 2); N = np.repeat(unit(cn * .62 + Nn * .55 + np.array([0, 0, .22])), 6, 0); occ = np.repeat(A, 6) * np.tile([.80, .80, .80, 1.12, 1.12, 1.12], n); hz = V[:, 2] / H; occ = np.clip(occ * (.72 + .34 * hz), 0, 1)
    b = np.arange(n)[:, None] * 6; F = np.concatenate([b + np.array(t) for t in ((0, 1, 4), (0, 4, 3), (1, 2, 5), (1, 5, 4))]); o = 0; T = [[], [], [], []]
    for v, nn, uv, f in wood: T[0].append(v); T[1].append(nn); T[2].append(uv); T[3].append(f + o); o += len(v)
    T = [np.concatenate(x) for x in T]; cb = np.clip(.45 + .5 * (np.hypot(T[0][:, 0], T[0][:, 1]) < r0 * 1.8), 0, 1)
    write(f'{OUT}/{name}.glb', name, [('fir_tree_01_twig', V, N, U, occ, F), ('fir_tree_01_bark', T[0], T[1], T[2], cb, T[3])]); print(name, 'sprays', n, 'tris', len(F) + len(T[3]))
if __name__ == '__main__':
    tree('fir_a', 19, 3.0, .5, 1, size=.72, whorl=.40, per=7); tree('fir_b', 14.5, 2.8, .25, 2, size=.70, whorl=.38, per=7); tree('fir_c', 22.5, 2.7, 5.0, 3, size=.72, whorl=.40, per=7); tree('fir_d', 6.2, 1.6, .12, 4, size=.48, whorl=.27, per=6)
    # light versions for everything well away from the road
    lo = dict(size=1.45, whorl=.80, per=5, dens=.36, lo=True); tree('fir_a_lo', 19, 3.0, .5, 1, **lo); tree('fir_b_lo', 14.5, 2.8, .25, 2, **lo); tree('fir_c_lo', 22.5, 2.7, 4.0, 3, **lo); tree('fir_d_lo', 6.2, 1.6, .12, 4, size=1.0, whorl=.6, per=5, dens=.36, lo=True)
    # middle versions: what the trees beside the road turn into some 30 m from the camera
    mid = dict(size=1.18, whorl=.64, per=6, dens=.50, lo=True); tree('fir_a_mid', 19, 3.0, .5, 1, **mid); tree('fir_b_mid', 14.5, 2.8, .25, 2, **mid); tree('fir_c_mid', 22.5, 2.7, 5.0, 3, **mid); tree('fir_d_mid', 6.2, 1.6, .12, 4, size=.68, whorl=.38, per=5, dens=.62, lo=True)
