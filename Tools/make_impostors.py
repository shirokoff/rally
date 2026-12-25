#!/usr/bin/env python3
"""Tools/.venv/bin/python Tools/make_impostors.py [preview.png] : pictures of each spruce from 8 sides, for trees far from the camera.
T_imp_x_D = colour + coverage, T_imp_x_O = surface direction in the tree's own axes + occlusion. Also writes the card (imp_x) and a simple shadow caster (shade_x)."""
import os, sys, json, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
import make_trees as mt
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); TX = R + '/Build_Data/tex/'; CW, CH, SS, NV = 256, 1024, 2, 8; rng = np.random.default_rng(3)
got = {}; real = mt.write; mt.write = lambda path, name, prims: got.__setitem__(name, prims)
src = open(mt.__file__).read(); exec('if 1:\n' + src[src.index("if __name__ == '__main__':") + 26:], mt.__dict__)      # the same eight trees make_trees writes
rd = lambda n: np.asarray(Image.open(TX + n).convert('RGBA')).astype(np.float32) / 255
twig, bark = rd('T_fir_tree_01_twig_D.png'), rd('T_fir_tree_01_bark_D.png'); info = {}; prev = []
for name, prims in got.items():
    if not name.endswith(('_lo', '_mid')): continue
    allv = np.concatenate([p[1] for p in prims]); half = float(np.percentile(np.hypot(allv[:, 0], allv[:, 1]), 99.95)) * 1.02; top = float(allv[:, 2].max()) * 1.005; w, h = CW * SS, CH * SS; px = min(2 * half / w, top / h)
    zb = [np.full(w * h, -1e9, np.float32) for _ in range(NV)]; col = [np.zeros((w * h, 3), np.float32) for _ in range(NV)]; nor = [np.zeros((w * h, 4), np.float32) for _ in range(NV)]
    for mat, V, N, UV, C, F in prims:
        leaf = 'twig' in mat; F = np.asarray(F).reshape(-1, 3); a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; ar = .5 * np.linalg.norm(np.cross(b - a, c - a), axis=1); cnt = rng.poisson(ar / px ** 2 * 1.6); tx = twig if leaf else bark; H_, W_ = tx.shape[:2]
        for s in np.array_split(np.arange(len(F)), max(1, int(cnt.sum() / 4e6))):
            i = np.repeat(s, cnt[s]); r1 = np.sqrt(rng.random(len(i), np.float32)); r2 = rng.random(len(i), np.float32); B = np.stack([1 - r1, r1 * (1 - r2), r1 * r2], 1); mix = lambda A: (A[F[i]] * B.reshape(-1, 3, *([1] * (A.ndim - 1)))).sum(1)
            uv = mix(UV); t = tx[(uv[:, 1] * H_).astype(int) % H_, (uv[:, 0] * W_).astype(int) % W_]
            if leaf: k = t[:, 3] > .38; i, B, t = i[k], B[k], t[k]
            p, n, oc = mix(V), mix(N), mix(np.asarray(C, float)); rgb = t[:, :3] ** 2.2
            if not leaf: rgb = rgb * np.array([1.25, .92, 1.6]); oc = oc * 0 + .78
            for v in range(NV):
                an = 2 * np.pi * v / NV; d = np.array([np.cos(an), np.sin(an)]); u = ((p[:, 0] * d[1] - p[:, 1] * d[0]) / (2 * half) + .5) * w; y = (1 - p[:, 2] / top) * h; ok = (u >= 0) & (u < w) & (y >= 0) & (y < h); q = y[ok].astype(int) * w + u[ok].astype(int); z = (p[ok, :2] @ d).astype(np.float32)
                np.maximum.at(zb[v], q, z); f = z >= zb[v][q]; col[v][q[f]] = rgb[ok][f]; nor[v][q[f]] = np.c_[n[ok][f], oc[ok][f]]
    D, O = [], []
    for v in range(NV):
        cov = (zb[v] > -1e8).reshape(h, w).astype(np.float32); box = lambda a: a.reshape(CH, SS, CW, SS, -1).mean((1, 3)); al = box(cov); c_ = box(col[v].reshape(h, w, 3)); n_ = box(nor[v].reshape(h, w, 4)); a0 = al.copy()
        for sg in (1.5, 5, 18, 70):      # spread colour into the gaps so distant mips do not darken
            g = lambda a: np.dstack([gaussian_filter(a[..., j], sg) for j in range(a.shape[2])]); w_ = np.clip(1 - a0, 0, 1); ga = g(al) ; c_ = c_ + g(box(col[v].reshape(h, w, 3))) * w_ ; n_ = n_ + g(box(nor[v].reshape(h, w, 4))) * w_; a0 = a0 + ga * w_
        c_ = c_ / np.maximum(a0, 1e-5); n_ = n_ / np.maximum(a0, 1e-5); al[:, :2] = al[:, -2:] = 0; al[:1] = 0; D.append(np.dstack([np.clip(c_, 0, 1) ** (1 / 2.2), np.clip(al, 0, 1)])); nn = n_[..., :3]; nn = nn / np.maximum(np.linalg.norm(nn, axis=2, keepdims=True), 1e-5); O.append(np.dstack([nn * .5 + .5, np.clip(n_[..., 3:], 0, 1)]))
    sv = lambda a, s: Image.fromarray((np.concatenate(a, 1) * 255 + .5).clip(0, 255).astype(np.uint8), 'RGBA').save(f'{TX}T_imp_{name}_{s}.png', compress_level=1); sv(D, 'D'); sv(O, 'O')
    # card hugging the silhouette: half width at a few heights, over all views
    A = np.max([x[..., 3] for x in D], 0) > .2; xs = np.abs((np.arange(CW) + .5) / CW - .5) * 2; ys = np.linspace(0, 1, 7); prof = [max((xs * A[max(0, int((1 - min(1, t + .17)) * CH)):max(1, int((1 - max(0, t - .17)) * CH))].any(0)).max() + .02, .06) for t in ys]
    P = np.array([[0, s * k * half, t * top] for t, k in zip(ys, prof) for s in (-1, 1)]); U = np.array([[.5 + s * k / 2, 1 - t] for t, k in zip(ys, prof) for s in (-1, 1)]); Fc = np.concatenate([[[2 * j, 2 * j + 1, 2 * j + 3], [2 * j, 2 * j + 3, 2 * j + 2]] for j in range(6)]); real(f'{mt.OUT}/imp_{name}.glb', f'imp_{name}', [(f'imp_{name}', P, np.tile([1., 0, 0], (14, 1)), U, np.ones(14), Fc)])
    H = top; low = 4.6 if name.startswith('fir_c') else .3; ang = np.arange(7) * np.pi / 3; Vs, Fs = [], []
    for z0, z1, r0, r1 in ((0, low + 1, .22, .18), (low, H * .55, half * .66, half * .26), (H * .45, H * .8, half * .46, half * .16), (H * .72, H, half * .28, .02)):
        o = sum(map(len, Vs)); Vs.append(np.array([[r * np.cos(x), r * np.sin(x), z] for z, r in ((z0, r0), (z1, r1)) for x in ang])); Fs += [[o + j, o + j + 1, o + j + 8] for j in range(6)] + [[o + j, o + j + 8, o + j + 7] for j in range(6)]
    Vs = np.concatenate(Vs); real(f'{mt.OUT}/shade_{name}.glb', f'shade_{name}', [('Shade', Vs, mt.unit(Vs * [1, 1, 0] + [0, 0, .01]), Vs[:, :2], np.ones(len(Vs)), np.array(Fs))])
    info[name] = dict(half=half, top=top); print(name, info[name], 'coverage', round(float(np.mean([x[..., 3].mean() for x in D])), 3)); prev.append(D)
json.dump(info, open(R + '/Build_Data/impostors.json', 'w'))
if len(sys.argv) > 1:
    o = Image.new('RGB', (8 * 2 * 170, 680), (120, 140, 165))
    for t, D in enumerate(prev):
        for k in range(2): im = Image.fromarray((D[k * 3 % 8] * 255).astype(np.uint8), 'RGBA').resize((170, 680)); o.paste(im, ((t * 2 + k) * 170, 0), im)
    o.save(sys.argv[1])
