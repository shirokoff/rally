#!/usr/bin/env python3
"""Tools/.venv/bin/python godot/tools/prep.py : turns the shared source data (Build_Data) into what the Godot game loads.
Copies textures/voice/fonts, packs terrain maps, bakes far sun shadow + sky light, cuts the long road and hills into pieces."""
import os, sys, json, struct, shutil, subprocess, glob, numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'); B = R + '/Build_Data/'; G = R + '/godot/'; W = G + 'tools/work/'; os.makedirs(W, exist_ok=True)
st = json.load(open(R + '/Content/StageData/stage.json')); N, CELL, HALF, Z0, Z1 = st['n'], st['cell'], st['half'], st['zmin'], st['zmax']
what = sys.argv[1:] or ['copy', 'maps', 'bake', 'sky', 'cut']
AZ, EL = np.radians(27.), np.radians(15.)
def glb(f):
    b = open(f, 'rb'); h = b.read(20); j = json.loads(b.read(struct.unpack('<I', h[12:16])[0])); b.read(8); d = b.read(); T = {5126: 'f4', 5125: 'u4', 5123: 'u2', 5121: 'u1'}; C = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4); P = []
    def acc(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); n = C[a['type']]; t = np.dtype(T[a['componentType']]); s = v.get('byteStride', 0)
        if s and s != n * t.itemsize: r = np.lib.stride_tricks.as_strided(np.frombuffer(d, t, offset=o, count=(a['count'] - 1) * s // t.itemsize + n), (a['count'], n), (s, t.itemsize))
        else: r = np.frombuffer(d, t, a['count'] * n, o).reshape(a['count'], n)
        return r.astype(np.float32) / 255 if a.get('normalized') and t.itemsize == 1 else r.astype(np.float32) / 65535 if a.get('normalized') else r
    for m in j['meshes']:
        for p in m['primitives']: P.append((j['materials'][p['material']]['name'], {k: acc(v) for k, v in p['attributes'].items()}, acc(p['indices']).ravel().astype(np.int64)))
    return P
def readhdr(f):
    b = open(f, 'rb').read(); i = b.index(b'\n\n') + 2; e = b.index(b'\n', i); t = b[i:e].split(); h, w = int(t[1]), int(t[3]); p = e + 1; u = np.frombuffer(b, np.uint8); o = np.zeros((h, 4, w), np.uint8)
    for y in range(h):
        p += 4
        for c in range(4):
            x = 0; r = o[y, c]
            while x < w:
                n = b[p]
                if n > 128: r[x:x + n - 128] = b[p + 1]; x += n - 128; p += 2
                else: r[x:x + n] = u[p + 1:p + 1 + n]; x += n; p += n + 1
    return (o[:, :3].transpose(0, 2, 1).astype(np.float32) * np.ldexp(1., o[:, 3].astype(int) - 136)[..., None]).astype(np.float32)
def cut(name, prims, key, size):
    """raw pieces: u32 nv, ni, flags(1 uv, 2 colour) then pos, nrm, uv, colour(u8x4), idx"""
    out = open(W + name + '.cut', 'wb'); n = 0
    for mat, A, I in prims:
        F = I.reshape(-1, 3); P = A['POSITION']; c = P[F].mean(1); k = key(c); o = np.argsort(k, kind='stable'); ks = k[o]; b = np.flatnonzero(np.r_[True, ks[1:] != ks[:-1]]); e = np.r_[b[1:], len(ks)]
        for s, t in zip(b, e):
            f = F[o[s:t]]; u, inv = np.unique(f, return_inverse=True); uv, co = A.get('TEXCOORD_0'), A.get('COLOR_0')
            out.write(struct.pack('<III', len(u), f.size, (uv is not None) + 2 * (co is not None))); out.write(P[u].astype('<f4').tobytes()); out.write(A['NORMAL'][u].astype('<f4').tobytes())
            if uv is not None: out.write(uv[u].astype('<f4').tobytes())
            if co is not None: cc = co[u]; cc = np.c_[cc, np.ones(len(cc))] if cc.shape[1] == 3 else cc; out.write((cc * 255 + .5).clip(0, 255).astype(np.uint8).tobytes())
            out.write(inv.ravel().astype('<i4').tobytes()); n += 1
    print(name, n, 'pieces')
if 'copy' in what:
    for f in glob.glob(B + 'tex/*.png'):
        n = os.path.basename(f)
        if any(x in n for x in ('fir_sapling', 'trunk_a', 'trunk_b', 'trunk_c', 'T_rocky_trail', 'forest_ground_04', 'grass_ground', 'wood_planks', 'dead_branches', 'boulder_01', 'rock_face_02')): continue      # not used by any mesh or material
        shutil.copy2(f, G + 'tex/' + n)
    for f in glob.glob(B + 'voice/*.wav'): shutil.copy2(f, G + 'audio/')
    for n in ('BarlowSemiCondensed-SemiBold', 'BarlowSemiCondensed-Bold', 'BarlowSemiCondensed-Medium', 'Barlow-BlackItalic'): shutil.copy2(f'{R}/SourceAssets/fonts/{n}.ttf', G + 'fonts/')
    for n in ('stage.json', 'bench.txt'): shutil.copy2(f'{R}/Content/StageData/{n}', G + 'data/')
    shutil.copy2(B + 'impostors.json', G + 'data/'); shutil.copy2(B + 'tex/nature_materials.json', G + 'data/')
    for f in glob.glob(B + 'scatter/*.f32'): shutil.copy2(f, G + 'data/' + os.path.basename(f)[:-4] + '.bin')
    print('copied')
H = np.fromfile(B + 'height.r16', '<u2').reshape(N, N)            # row = Y, column = X (stage axes)
Hm = Z0 + H / 65535. * (Z1 - Z0)
if 'maps' in what:
    H.tofile(G + 'data/ground.bin'); w = {k: np.fromfile(f'{B}w_{k}.r8', np.uint8).reshape(N, N) for k in ('Grass', 'Rock', 'Dirt', 'Road', 'Forest')}; print({k: round(float(v.mean()), 1) for k, v in w.items()}, 'sum', sum(v.astype(int) for v in w.values()).min(), sum(v.astype(int) for v in w.values()).max())
    np.dstack([w[k] for k in ('Grass', 'Rock', 'Dirt', 'Road')]).tofile(G + 'data/weights.bin')
    gy, gx = np.gradient(Hm, CELL); n = np.dstack([-gx, -gy, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2, keepdims=True); ((n[..., :2] * .5 + .5) * 255 + .5).astype(np.uint8).tofile(G + 'data/normal.bin')
def sweep(S, cell, reach):
    """height below which a point is in the sun's shadow"""
    S = S.copy(); d = cell; yy, xx = np.mgrid[0:S.shape[0], 0:S.shape[1]].astype(np.float32); t = np.tan(EL)
    while d < reach: S = np.maximum(S, map_coordinates(S, [yy + np.sin(AZ) * d / cell, xx + np.cos(AZ) * d / cell], order=1, mode='constant', cval=-1e4) - d * t); d *= 2
    return S
if 'bake' in what:
    bd = np.load(B + 'backdrop.npz'); print({k: bd[k].shape for k in bd})
    P = glb(B + 'meshes/backdrop.glb')[0][1]['POSITION']; BN, BH = 1024, 12800.; q = np.full((BN, BN), -100., np.float32); ij = ((P[:, [2, 0]] + BH) / (2 * BH) * (BN - 1) + .5).astype(int).clip(0, BN - 1); np.maximum.at(q, (ij[:, 0], ij[:, 1]), P[:, 1]); hole = q < -99
    from scipy.ndimage import distance_transform_edt; ix = distance_transform_edt(hole, return_distances=False, return_indices=True); q = q[tuple(ix)]; c = 2 * BH / (BN - 1); far = sweep(q, c, 9000); np.clip(far - q, 0, 2000).astype('<f2').tofile(G + 'data/shade_far.bin')
    M = 2016; g = (np.arange(M) + .5) * 2 * HALF / M; k = 2 * HALF / M; Hs = map_coordinates(Hm, np.meshgrid(g / CELL, g / CELL, indexing='ij'), order=1).astype(np.float32); T = np.full((M, M), -1e3, np.float32)
    inf = json.load(open(B + 'impostors.json')); wj = (g - HALF + BH) / (2 * BH) * (BN - 1); seed = map_coordinates(far, np.meshgrid(wj, wj, indexing='ij'), order=1)
    # the big hills throw their shadow in from outside; inside the stage area only the fine ground counts
    ter = np.maximum(sweep(Hs, k, 3000), np.where(seed > Hs + 25, seed, -1e4)); cov = np.zeros((M, M), np.float32)
    for f in glob.glob(B + 'scatter/fir*.f32'):
        n = os.path.basename(f)[4:5]; n = 'b' if n not in 'abcd' else n; d = np.fromfile(f, '<f4').reshape(-1, 7); tp, hf = inf[f'fir_{n}_lo']['top'] * d[:, 6], inf[f'fir_{n}_lo']['half'] * d[:, 6] * .72; x, y = (d[:, 0] + HALF) / k - .5, (d[:, 1] + HALF) / k - .5
        for ox in range(-2, 3):
            for oy in range(-2, 3):
                ix, iy = np.round(x + ox).astype(int), np.round(y + oy).astype(int); r = np.hypot(ix - x, iy - y) * k; ok = (r < hf) & (ix >= 0) & (iy >= 0) & (ix < M) & (iy < M); np.maximum.at(T, (iy[ok], ix[ok]), (d[:, 2] + tp * (1 - r / hf * .92))[ok]); cov[iy[ok], ix[ok]] = 1
    tree = sweep(np.where(T > -500, T, -1e3), k, 220); np.dstack([np.clip(ter - Hs, 0, 500), np.clip(tree - Hs, 0, 500)]).astype('<f2').tofile(G + 'data/shade.bin')
    lit = (1 - np.clip((ter - Hs) / 2, 0, 1)) * (1 - .85 * np.clip((tree - Hs) / 3, 0, 1)); vis = np.zeros((M, M), np.float32); yy, xx = np.mgrid[0:M, 0:M].astype(np.float32); D = 14; can = np.where(T > -500, T, -1e3)
    for a in np.arange(D) * 2 * np.pi / D:
        ho = np.zeros((M, M), np.float32); hc = np.zeros((M, M), np.float32)
        for r in (3, 6, 10, 16, 25, 40, 70, 130, 260, 520): cc = [yy + np.sin(a) * r / k, xx + np.cos(a) * r / k]; ho = np.maximum(ho, (map_coordinates(Hs, cc, order=1, mode='nearest') - Hs - .5) / r); hc = np.maximum(hc, (map_coordinates(can, cc, order=0, mode='constant', cval=-1e3) - Hs - .5) / r) if r < 100 else hc
        f = lambda t: 1 / (1 + t * t); vis += (.38 * f(ho) + .62 * f(np.maximum(ho, hc))) / D      # crowns let some of the sky through
    vis = gaussian_filter(vis, 1.); bl = gaussian_filter(lit, 6.); np.dstack([(vis * 255).clip(0, 255), (bl * 255).clip(0, 255)]).astype(np.uint8).tofile(G + 'data/light.bin'); print('lit', lit.mean(), 'vis', vis.mean(), np.percentile(vis, [5, 50, 95]))
    from PIL import Image; Image.fromarray(np.dstack([vis * 255, lit * 255, bl * 255]).astype(np.uint8)[::2, ::2]).save(W + 'bake.png')
if 'sky' in what:
    shutil.copy2(R + '/SourceAssets/hdri/sky_8k.hdr', G + 'sky/sky_8k.hdr'); w, h = 2048, 1024
    a = readhdr(R + '/SourceAssets/hdri/sky_8k.hdr'); a = a.reshape(h, a.shape[0] // h, w, a.shape[1] // w, 3).mean((1, 3))
    l = a.sum(2); i = np.unravel_index(np.argmax(gaussian_filter(l, 3)), l.shape); print('sky', a.shape, 'max', a.max(), 'mean', a.mean((0, 1)), 'sun at u', i[1] / w, 'elev', 90 - i[0] / h * 180, 'percentiles', np.percentile(l, [50, 90, 99, 99.9]))
    np.save(W + 'sky.npy', a)
if 'cut' in what:
    pts = np.array(st['points'])[:, :2]; from scipy.spatial import cKDTree; tr = cKDTree(pts); cut('road', glb(B + 'meshes/road.glb'), lambda c: tr.query(c[:, [0, 2]], workers=-1)[1] // 24, 0)
    cut('tapes', glb(B + 'meshes/tapes.glb'), lambda c: (np.floor(c[:, 0] / 60) * 1000 + np.floor(c[:, 2] / 60)).astype(int), 0)
    cut('backdrop', glb(B + 'meshes/backdrop.glb'), lambda c: (np.floor(c[:, 0] / 2560) * 100 + np.floor(c[:, 2] / 2560)).astype(int), 0)
if 'plants' in what:      # thinner versions of plants for the middle distance: fewer, wider blades covering the same area
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    for n, fr in dict(grass_a=(.6, .22, .07), grass_b=(.6, .22, .07), grass_c=(.6, .22, .08), nettle=(.6, .25), shrub_b=(.5, .15), shrub_a=(.6, .25), fern=(.8, .45), flower=(.8, .4)).items():
        m, A, I = glb(B + f'meshes/{n}.glb')[0]; P = A['POSITION']; F = I.reshape(-1, 3); w = np.unique((P * 1e4).round(), axis=0, return_inverse=True)[1].ravel(); E = w[F]; g = coo_matrix((np.ones(len(E) * 2), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 2]])), shape=(w.max() + 1,) * 2); k, l = connected_components(g, False); cf = l[E[:, 0]]; cv = l[w]
        ar = np.bincount(cf, .5 * np.linalg.norm(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]), axis=1), k); rng = np.random.default_rng(5); order = np.argsort(-ar * rng.random(k) ** .5)
        for q, f in enumerate(fr):
            keep = np.zeros(k, bool); keep[order[:max(3, int(k * f))]] = True; wide = min((ar.sum() / ar[keep].sum()) ** .9, 3.2); V = P.copy()
            for c in np.flatnonzero(keep):
                i = np.flatnonzero(cv == c); X = P[i]; m0 = X.mean(0); u, s, vt = np.linalg.svd(X - m0, full_matrices=False); d = vt[1]; V[i] = X + ((X - m0) @ d)[:, None] * d * (wide - 1)
            cut(f'{n}_{q + 1}', [(m, dict(A, POSITION=V), F[keep[cf]].ravel())], lambda c: np.zeros(len(c), int), 0)
if 'sh' in what:      # in the Unreal level the sky that lights and is reflected stands 123.2 degrees (twice the cubemap angle) round from the one you see; same here. Sky light as 9 numbers per colour, upper half of the sky only (Unreal's sky light has a black lower half)
    a = np.load(W + 'sky.npy'); h, w = a.shape[:2]; el = (90 - (np.arange(h) + .5) / h * 180) * np.pi / 180; az = np.radians(27 - 123.2 + ((np.arange(w) + .5) / w - .6025) * 360); E, Z = np.meshgrid(el, az, indexing='ij'); x, y, z = np.cos(E) * np.cos(Z), np.sin(E), np.cos(E) * np.sin(Z); dw = np.cos(E) * (np.pi / h) * (2 * np.pi / w); L = a * (E > 0)[..., None] * 1.9 * (np.array([255, 240, 235]) / 255.) ** 2.2
    bs = [.282095 + 0 * x, .488603 * y, .488603 * z, .488603 * x, 1.092548 * x * y, 1.092548 * y * z, .315392 * (3 * z * z - 1), 1.092548 * x * z, .546274 * (x * x - y * y)]; A = [1, 2 / 3, 2 / 3, 2 / 3, .25, .25, .25, .25, .25]
    c = [(L * (b * dw)[..., None]).sum((0, 1)) * k for b, k in zip(bs, A)]; print('mean sky', c[0] * .282095)
    open(G + 'shaders/sky_sh.gdshaderinc', 'w').write('// written by tools/prep.py sh: average sky brightness seen by a surface facing n\nvec3 sky_irr(vec3 n) {\n\treturn max(vec3(0.0), ' + '\n\t\t+ '.join(f'vec3({v[0]:.5f}, {v[1]:.5f}, {v[2]:.5f}) * {e}' for v, e in zip(c, ('.282095', '(.488603 * n.y)', '(.488603 * n.z)', '(.488603 * n.x)', '(1.092548 * n.x * n.y)', '(1.092548 * n.y * n.z)', '(.315392 * (3.0 * n.z * n.z - 1.0))', '(1.092548 * n.x * n.z)', '(.546274 * (n.x * n.x - n.y * n.y))'))) + ');\n}\n')
if 'scatter' in what:      # position, scale, rotation as a quaternion, in Godot space
    from scipy.spatial.transform import Rotation as Ro
    tot = {}
    for f in sorted(glob.glob(B + 'scatter/*.f32')):
        d = np.fromfile(f, '<f4').reshape(-1, 7).astype(float); p, y, r = np.radians(d[:, 4]), np.radians(d[:, 3]), np.radians(d[:, 5]); sp, cp, sy, cy, sr, cr = np.sin(p), np.cos(p), np.sin(y), np.cos(y), np.sin(r), np.cos(r); o = 0 * p
        X, Y, Z = np.c_[cp * cy, cp * sy, sp], np.c_[sr * sp * cy - cr * sy, sr * sp * sy + cr * cy, -sr * cp], np.c_[-(cr * sp * cy + sr * sy), cy * sr - cr * sp * sy, cr * cp]; sw = lambda v: v[:, [0, 2, 1]]
        M = np.stack([sw(X), sw(Z), sw(Y)], 2); assert np.allclose(np.linalg.det(M), 1); q = Ro.from_matrix(M).as_quat(); n = os.path.basename(f)[:-4]; np.c_[d[:, 0], d[:, 2], d[:, 1], d[:, 6], q].astype('<f4').tofile(G + 'data/' + n + '.bin'); tot[n] = len(d)
    print(tot)
