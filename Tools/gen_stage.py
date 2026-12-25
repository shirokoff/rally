#!/usr/bin/env python3
"""SS07 Ridge Climb generator. Units: metres, UE axes (x north/forward, y east/right, z up).
A positive curvature is therefore a RIGHT turn."""
import json, os, numpy as np
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter1d, gaussian_filter, zoom
from scipy.spatial import cKDTree
from PIL import Image
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Build_Data'); os.makedirs(OUT, exist_ok=True)
RUNTIME = os.path.join(OUT, '..', 'Content', 'StageData'); os.makedirs(RUNTIME, exist_ok=True)
rng = np.random.default_rng(707)
N, CELL = 4033, 0.75; HALF = (N - 1) * CELL / 2
LENGTH = 6420.0; LEAD = 70.0     # run-up road before the start line and after the finish
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))

# ---------------------------------------------------------------- noise
_perm = rng.permutation(512); _g = rng.normal(size=(512, 2)); _g /= np.linalg.norm(_g, axis=1)[:, None]
def perlin(x, y):
    xi, yi = np.floor(x).astype(int), np.floor(y).astype(int); xf, yf = x - xi, y - yi
    def d(ix, iy):
        g = _g[_perm[(_perm[(xi + ix) & 511] + yi + iy) & 511]]; return g[..., 0] * (xf - ix) + g[..., 1] * (yf - iy)
    f = lambda t: t * t * t * (t * (6 * t - 15) + 10); u, v = f(xf), f(yf)
    return (d(0, 0) * (1 - u) + d(1, 0) * u) * (1 - v) + (d(0, 1) * (1 - u) + d(1, 1) * u) * v
def fbm(x, y, wl, octs, gain=0.5, ridged=False):
    s, a = 0, 1.0
    for o in range(octs):
        n = perlin(x / wl * 2 ** o + 17.3 * o, y / wl * 2 ** o - 9.1 * o) * 1.5
        s = s + a * ((1 - 2 * np.abs(n)) if ridged else n); a *= gain
    return s
LAKE_Z = 20.0
def natural(x, y):
    """Mountain side falling north to a lake valley; also used for the far backdrop."""
    wx = x + 120 * fbm(x, y, 900, 2); wy = y + 120 * fbm(x + 500, y, 900, 2)
    side = smooth(1650, -1500, wx)
    z = 30 + 500 * side + 34 * fbm(wx, wy, 520, 3) * (0.35 + side) + 9 * fbm(wx, wy, 130, 3) + 26 * np.maximum(0, fbm(wx, wy, 330, 3, ridged=True)) * (0.3 + side)
    r = np.hypot(x - 2600, y - 500)                                  # valley bowl and lake
    z -= 65 * smooth(1700, 500, r)
    far = smooth(2300, 7500, np.hypot(x - 1200, y))                   # big ranges around the valley
    gap = smooth(0.30, 0.75, np.abs(np.arctan2(y - 100, x + 200) - 0.42))   # open notch towards the sun
    z += far * (0.20 + 0.80 * gap) * (260 + 900 * np.maximum(0, fbm(wx, wy, 4200, 5, 0.48, True)) + 260 * fbm(wx, wy, 1500, 4))
    return z

# ---------------------------------------------------------------- centreline
# (x, y, corner radius): straights joined by arcs, so every corner has a designed severity
C = np.array([(960,-1290,0),(985,-1100,90),(905,-960,45),(960,-800,60),(925,-560,140),(1010,-420,32),(930,-250,55),(985,-20,120),(925,210,38),
 (1010,400,60),(935,610,15),(790,455,42),(820,250,75),(700,90,24),(745,-130,65),(640,-330,48),(690,-560,95),(590,-800,13.5),(455,-640,34),(520,-420,80),
 (400,-250,30),(455,-20,55),(345,170,100),(400,420,40),(290,560,28),(355,790,70),(230,985,14),(85,830,36),(140,600,85),(20,420,26),(70,190,58),
 (-60,20,44),(-10,-230,110),(-130,-420,22),(-60,-640,50),(-190,-830,75),(-150,-1050,0)], float)
def resample(P, step=None, n=None):
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    t = np.linspace(0, s[-1], n or int(round(s[-1] / step)) + 1); return np.c_[np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])], s[-1]
def curve(scale):
    c = C[:, :2] * scale; out = [c[0]]
    for k in range(1, len(c) - 1):
        u, v = c[k - 1] - c[k], c[k + 1] - c[k]; lu, lv = np.linalg.norm(u), np.linalg.norm(v); u, v = u / lu, v / lv
        th = np.arccos(np.clip(u @ v, -1, 1)); R = C[k, 2]; tl = min(R / np.tan(th / 2), .47 * lu, .47 * lv); R = tl * np.tan(th / 2)
        bis = (u + v) / np.linalg.norm(u + v); cen = c[k] + bis * R / np.sin(th / 2); p0, p1 = c[k] + u * tl, c[k] + v * tl
        a0, a1 = np.arctan2(*(p0 - cen)[::-1]), np.arctan2(*(p1 - cen)[::-1]); da = (a1 - a0 + np.pi) % (2 * np.pi) - np.pi
        for q in np.linspace(0, 1, 40): out.append(cen + R * np.array([np.cos(a0 + da * q), np.sin(a0 + da * q)]))
    P, _ = resample(np.array(out + [c[-1]]), 1.0); s = np.arange(len(P)); env = np.clip(np.minimum(s, s[-1] - s) / 150, 0, 1)
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; Nn = np.c_[-T[:, 1], T[:, 0]]
    w = env * 3.2 * np.sin(s / 34 + 2 * np.sin(s / 260))          # gentle kinks so straights are never dead
    return resample(gaussian_filter1d(P + Nn * w[:, None], 4, axis=0, mode='nearest'), 1.0)
a, b = 0.5, 1.6
for _ in range(30):
    m = (a + b) / 2
    if curve(m)[1] < LENGTH + 2 * LEAD: a = m
    else: b = m
P, L = curve(m); P, L = resample(P, n=int(LENGTH + 2 * LEAD) + 1); P = gaussian_filter1d(P, 2, axis=0, mode='nearest')
s = np.arange(len(P)) * 1.0 - LEAD
T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; NR = np.c_[-T[:, 1], T[:, 0]]     # NR points right
K = np.gradient(np.unwrap(np.arctan2(T[:, 1], T[:, 0]))); K = gaussian_filter1d(K, 3)
W = 6.2 + 0.5 * np.sin(s / 97) + 1.6 * np.clip(np.abs(gaussian_filter1d(K, 12)) / 0.05, 0, 1)          # full width
Z = gaussian_filter1d(natural(P[:, 0], P[:, 1]), 55, mode='nearest')
for _ in range(400):                                                                                 # limit gradient to 11 %
    g = np.gradient(Z)
    if np.abs(g).max() <= .10: break
    Z = gaussian_filter1d(Z, 14, mode='nearest')
straight = 1 - smooth(0.004, 0.018, gaussian_filter1d(np.abs(K), 18))
Z += .5 * straight * np.sin(s / 27 + 2 * np.sin(s / 300))
last = 150                                                       # crests and jumps wherever the road runs straight enough
qk = np.abs(gaussian_filter1d(K, 5)); hump = 0; lastbig = -9
for k in range(int(LEAD) + 150, len(s) - 200):
    if k - last > 150 and qk[k - 20:k + 34].max() < .015:
        big = qk[k - 26:k + 48].max() < .023 and hump - lastbig >= 2                  # real jumps need room to land
        Z += (1.05 if big else .55) * np.exp(-((s - s[k]) / (11.5 if big else 12.5)) ** 2); last = k; hump += 1
        if big: lastbig = hump
Z = gaussian_filter1d(Z, 2.2)
Bank = np.clip(gaussian_filter1d(K, 14) * 2.2, -.075, .075)                                             # tan(bank); right turn => right side low
print(f'length {LENGTH} scale {m:.3f} minR {1/np.abs(K).max():.1f} z {Z.min():.0f}..{Z.max():.0f} maxgrade {np.abs(np.gradient(Z)).max():.3f}')

# ---------------------------------------------------------------- terrain with the road cut in
ax = np.arange(N) * CELL - HALF
def full_grid(f, step=4):
    c = np.arange(0, N, step) * CELL - HALF; X, Y = np.meshgrid(c, c, indexing='xy'); g = f(X, Y)
    return zoom(g, (N / 1) / g.shape[0] if False else ((N) / g.shape[0],) * 2, order=1, grid_mode=False)[:N, :N]
H = full_grid(natural)                                                    # H[row=y, col=x]
X, Y = np.meshgrid(ax, ax, indexing='xy')
H += .55 * fbm(X, Y, 19, 3) + .16 * fbm(X, Y, 4.2, 2)
D2 = np.c_[X.ravel(), Y.ravel()]; tree = cKDTree(P)
d, i = tree.query(D2, distance_upper_bound=70, workers=-1); near = np.isfinite(d); idx = i[near]
off = D2[near] - P[idx]; lat = (off * NR[idx]).sum(1); lon = np.clip((off * T[idx]).sum(1), -1, 1); ad = np.abs(lat); ad = np.maximum(ad, d[near] * (d[near] > 25))
zc = np.interp(idx + lon, np.arange(len(Z)), Z); hw = W[idx] / 2; hn = H.ravel()[near]
rut = -.055 * (np.exp(-((ad - .85) / .33) ** 2)) + .035 * np.exp(-(lat / .35) ** 2)
road = zc - Bank[idx] * np.clip(lat, -hw - 1.5, hw + 1.5) + rut
ditch = -.32 * np.exp(-((ad - hw - 1.7) / .7) ** 2)
diff = hn - zc
reach = np.clip(np.abs(diff) * 1.5, 5, 34)                                # ~34 deg cut and fill banks
t = smooth(0, 1, (ad - hw - 1.0) / reach); hs = road + ditch * (diff > -1.0) + (hn - road) * t
Hf = H.ravel().copy(); Hf[near] = hs; H = Hf.reshape(N, N)
Dn = np.full(N * N, 99.); Dn[near] = ad - hw; Dn = Dn.reshape(N, N)
ZMIN, ZMAX = H.min() - 5, H.max() + 5
gy, gx = np.gradient(H, CELL); slope = np.hypot(gx, gy)

# ---------------------------------------------------------------- landscape weight layers
n1 = fbm(X, Y, 23, 3); n2 = fbm(X, Y, 7, 2)
wr = smooth(.55, -.35, Dn + .5 * n2); we = smooth(2.3, .3, Dn + .8 * n1) * (1 - wr)
rk = smooth(.62, .95, gaussian_filter(slope, 1) + .14 * n1) * (1 - wr) * (1 - we)
gr = smooth(-.15, .45, n1 + .75 * smooth(14, 2, Dn)); rest = (1 - wr - we - rk).clip(0)
layers = {'Road': wr, 'Dirt': we, 'Rock': rk, 'Grass': rest * gr, 'Forest': rest * (1 - gr)}
acc = np.zeros((N, N), int)
for k in ('Road', 'Dirt', 'Rock', 'Grass'):
    q = np.minimum((layers[k] * 255).round().astype(int), 255 - acc); acc += q; q.astype(np.uint8).tofile(f'{OUT}/w_{k}.r8')
(255 - acc).astype(np.uint8).tofile(f'{OUT}/w_Forest.r8')
h16 = ((H - ZMIN) / (ZMAX - ZMIN) * 65535).round().astype(np.uint16); h16.tofile(f'{RUNTIME}/height.bin'); Hv = H - .14 * smooth(-.5, -1.3, Dn); ((Hv - ZMIN) / (ZMAX - ZMIN) * 65535).round().astype(np.uint16).tofile(f'{OUT}/height.r16')      # the drawn terrain dips under the road mesh, physics keeps the graded surface

# ---------------------------------------------------------------- pacenotes
Ks = gaussian_filter1d(K, 6); notes = []; j = int(LEAD)
while j < len(s) - LEAD:
    if abs(Ks[j]) < 1 / 170: j += 1; continue
    sg = np.sign(Ks[j]); e = j
    while e < len(s) - 1 and Ks[e] * sg > 1 / 200: e += 1
    ang = np.degrees(abs(K[j:e].sum())); R = 1 / np.abs(Ks[j:e]).max()
    if ang > 11:
        sev = 0 if (R < 21 and ang > 105) else int(1 + np.searchsorted([17, 26, 40, 62, 100], R))
        rin, rout = np.abs(Ks[j:j + (e - j) // 3 + 1]).max(), np.abs(Ks[e - (e - j) // 3 - 1:e]).max()
        notes.append(dict(s=float(s[j]), e=float(s[e]), dir=int(sg), sev=sev, ang=float(ang), R=float(R),
             mod='tightens' if rout > 1.5 * rin else 'opens' if rin > 1.7 * rout else 'long' if e - j > 85 else ''))
    j = max(e, j + 1)
Kv = -gaussian_filter1d(np.gradient(np.gradient(Z)), 3); crests = []
for j in range(int(LEAD) + 60, len(s) - int(LEAD) - 60):
    if Kv[j] > .0062 and Kv[j] == Kv[j - 25:j + 26].max(): crests.append(dict(s=float(s[j]), jump=bool(Kv[j] > .0125)))
splits = [LENGTH * f for f in (.25, .5, .75)]
print(len(notes), 'corners; severities', np.bincount([n['sev'] for n in notes], minlength=7), 'crests', len(crests), 'jumps', sum(c['jump'] for c in crests))
stage = dict(name='RIDGE CLIMB', code='SS07', length=LENGTH, lead=LEAD, n=N, cell=CELL, half=HALF, zmin=float(ZMIN), zmax=float(ZMAX), lake=LAKE_Z,
    step=1.0, points=[[round(float(v), 3) for v in r] for r in np.c_[P, Z, W, Bank, K * 1000]], notes=notes, crests=crests, splits=splits)
json.dump(stage, open(f'{RUNTIME}/stage.json', 'w'))

# ---------------------------------------------------------------- scatter: name -> [x,y,z,yaw,pitch,roll,scale]
def hz(x, y):
    fx, fy = (np.asarray(x) + HALF) / CELL, (np.asarray(y) + HALF) / CELL; ix, iy = np.clip(fx.astype(int), 0, N - 2), np.clip(fy.astype(int), 0, N - 2); u, v = fx - ix, fy - iy
    return (H[iy, ix] * (1 - u) + H[iy, ix + 1] * u) * (1 - v) + (H[iy + 1, ix] * (1 - u) + H[iy + 1, ix + 1] * u) * v
samp = lambda A, x, y: A[np.clip(((y + HALF) / CELL).round().astype(int), 0, N - 1), np.clip(((x + HALF) / CELL).round().astype(int), 0, N - 1)]
def jitter(step):
    c = np.arange(-HALF + step, HALF - step, step); gx_, gy_ = np.meshgrid(c, c); q = np.c_[gx_.ravel(), gy_.ravel()]; return q + rng.uniform(-.48, .48, q.shape) * step
KS = gaussian_filter1d(K, 9)
def road_relief(q_, L_, w_):
    """what the cars have done to the surface: metres above the graded road, driven-line mask, loose-stone mask. Lines sweep to the inside of corners"""
    q_, L_ = np.asarray(q_, float), np.asarray(L_, float); k = np.interp(q_, np.arange(len(P)), KS); c_ = .30 * fbm(q_, q_ * 0 + 5, 46, 2) + np.clip(k * 24, -1.15, 1.15); x_ = L_ - c_; e_ = np.abs(L_) - w_ / 2
    a = np.exp(-((np.abs(x_) - .82) / .34) ** 2); b = .55 * np.exp(-((np.abs(x_ + .55 * np.sign(k + 1e-9)) - .95) / .30) ** 2) * smooth(.004, .02, np.abs(k)); m_ = np.maximum(a, b)     # a second pair of lines where people cut in or run wide
    mid = np.exp(-(x_ / .30) ** 2); out = np.exp(-((np.abs(x_) - 1.52) / .30) ** 2); berm = np.exp(-((e_ + .28) / .42) ** 2); lump = fbm(q_, L_, .9, 2); wob = fbm(q_, L_, 3.4, 2)
    h_ = -.012 - .020 * a - .012 * b + .034 * mid + .030 * out + .065 * berm * (.75 + .6 * wob) + .014 * lump * (1 - .7 * m_) + .012 * wob; return h_, np.clip(m_ * (1 - .8 * berm), 0, 1), np.clip(.9 * berm + .6 * out + .45 * mid, 0, 1)
S = {}
def add(name, q, sc, sink=0., tilt=0., yaw=None):
    n = len(q); z = hz(q[:, 0], q[:, 1]) - sink * sc
    S.setdefault(name, []).append(np.c_[q, z, rng.uniform(0, 360, n) if yaw is None else yaw, rng.uniform(-tilt, tilt, (n, 2)), np.broadcast_to(sc, n)])
q = jitter(5.0); dq, _ = tree.query(q, workers=-1); hwq = 3.6
dens = .74 + .5 * fbm(q[:, 0], q[:, 1], 150, 3); sl = samp(slope, q[:, 0], q[:, 1]); view = fbm(q[:, 0] + 900, q[:, 1], 260, 2)
downhill = hz(q[:, 0], q[:, 1]) < Z[tree.query(q)[1]] - 1.5
dens = np.where((dq < 60) & downhill & (view > .12), dens * .22, dens)      # open windows onto the valley
dens = np.where(dq > 160, dens * .8, dens); keep = (rng.random(len(q)) < dens) & (dq > hwq + 2.9) & (sl < 1.0) & (hz(q[:, 0], q[:, 1]) > LAKE_Z + 2)
MENU, VA = P[5820], np.radians(24.); mv = q - MENU; mr = np.hypot(*mv.T); ma = np.abs((np.arctan2(mv[:, 1], mv[:, 0]) - VA + np.pi) % (2 * np.pi) - np.pi)      # clear sight line from the menu car to the lake
keep &= ~((mr < 120) & (ma < np.radians(24)) & (rng.random(len(q)) > .02)) & ~(mr < 9)
# sun lanes: whatever stands between the road and the low sun is thinned in streaks, so light falls across the gravel
SA = np.radians(27.); sv = np.array([np.cos(SA), np.sin(SA)]); shade_ = np.zeros(len(q), bool)
for back in (7, 13, 20, 28, 37, 47): d_, j_ = tree.query(q - sv * back, workers=-1); shade_ |= d_ < W[j_] / 2 + 1.
lane = fbm(q @ np.array([-sv[1], sv[0]]), q @ sv * .12, 26, 2); keep &= ~(shade_ & (lane > -.10) & (rng.random(len(q)) < .90))
keep &= rng.random(len(q)) < np.interp(dq, [45, 80, 160, 260], [1, .55, .30, .22])      # hidden depth of the forest: fewer, larger trees
q, dq = q[keep], dq[keep]; big = rng.random(len(q))
grove = fbm(q[:, 0] + 400, q[:, 1] - 700, 70, 2)      # tall bare-stemmed stands alternate with skirted trees
kind = np.where(big < .17, 3, np.where(big + .5 * grove < .46, 1, np.where(big + .5 * grove < .74, 0, 2)))
for nm, kd in (('fir_a', 0), ('fir_b', 1), ('fir_c', 2), ('fir_d', 3)):
    k = kind == kd; near_ = k & (dq < 22); far_ = k & (dq >= 22) & (dq < 34); lo_ = k & (dq >= 34); add(nm + '_lo', q[lo_], rng.uniform(.85, 1.35, lo_.sum()) * np.interp(dq[lo_], [55, 200], [1, 1.22]), .02, 2)
    add(nm + '_near', q[near_], rng.uniform(.75, 1.25, near_.sum()), .02, 2); add(nm, q[far_], rng.uniform(.7, 1.4, far_.sum()), .02, 2)
# the menu picture is framed by tall firs on its right
for k_, (r_, a_) in enumerate(((19, 27), (24, 21), (29, 30), (33, 17.5), (38, 24), (44, 15.5), (47, 28), (56, 19), (64, 14.5), (70, 24), (30, -27), (52, -21), (75, -17))):
    m_ = MENU + r_ * np.array([np.cos(VA + np.radians(a_)), np.sin(VA + np.radians(a_))]); dm_ = tree.query(m_)
    if dm_[0] > W[dm_[1]] / 2 + 2: add(('fir_a', 'fir_c', 'fir_b')[k_ % 3], m_[None], np.array([.85 + .1 * (k_ % 4)]), .02, 1)
def band(n, lo, hi, side=None):
    i = rng.integers(5, len(P) - 5, n); sd = rng.choice([-1, 1], n) if side is None else side; o = W[i] / 2 + lo + (hi - lo) * rng.random(n) ** 1.5
    q = P[i] + NR[i] * (sd * o)[:, None]; dd, jj = tree.query(q); ok = dd > W[jj] / 2 + lo * .9; return q[ok]
qs = band(7000, 3.4, 26); add('fir_d', qs, rng.uniform(.25, .95, len(qs)), .02, 4); qf = band(120000, 1.3, 19); qf = qf[fbm(qf[:, 0], qf[:, 1], 24, 3) > -.12]; add('fern', qf, rng.uniform(.9, 1.7, len(qf)))
add('shrub_a', band(16000, 2.0, 22), 1.05); add('shrub_b', band(16000, 1.7, 20), 1.6); add('nettle', band(7000, 1.6, 9), 1.); add('flower', band(6000, 1.2, 7), .9)
for nm, n, lo, hi, a_, b_ in (('rock_s', 11000, .7, 18, .2, .8), ('rock_m', 1500, 2.6, 24, .7, 1.7), ('boulder', 650, 3.5, 30, .8, 2.2), ('log', 260, 5, 24, .8, 1.3), ('stump', 420, 3.5, 22, .7, 1.2), ('branch', 2200, 1.4, 14, .7, 1.4)):
    qq = band(n, lo, hi); add(nm, qq, rng.uniform(a_, b_, len(qq)), .12 if nm in ('rock_m', 'boulder') else .03, 14 if 'rock' in nm or nm == 'boulder' else 4)
# cliffs lean out of the uphill bank
for c in range(40, len(P) - 40, 9):
    for sd in (-1, 1):
        o = W[c] / 2 + rng.uniform(5.5, 8); q0 = P[c] + NR[c] * sd * o; rise = hz(*(P[c] + NR[c] * sd * (o + 6))) - Z[c]
        if rise > 4.2 and tree.query(q0)[0] > W[c] / 2 + 4.5 and fbm(np.array([c / 1.]), np.array([sd * 50.]), 70, 2)[0] > -.12:
            yaw = np.degrees(np.arctan2(*(-NR[c] * sd)[::-1])); add(rng.choice(['cliff_a', 'cliff_b', 'cliff_c']), q0[None] + NR[c] * sd * 1.6, np.array([rng.uniform(.8, 1.35)]), 1., 5, yaw - 90 + rng.uniform(-18, 18))
# man-made props, built along the outside of corners
props = []; tapes = []
def rp(k, sd, o): k = int(np.clip(k, 0, len(P) - 1)); q = P[k] + NR[k] * sd * (W[k] / 2 + o); return [float(q[0]), float(q[1]), float(hz(*q))], float(np.degrees(np.arctan2(T[k][1], T[k][0])))
for n in notes:
    a0, e0 = int(n['s'] + LEAD), int(n['e'] + LEAD); out = -n['dir']; mid = (a0 + e0) // 2
    if n['sev'] <= 4:
        for k in range(a0 + (e0 - a0) // 3, e0, 9 if n['sev'] < 3 else 13): p, yw = rp(k, out, 2.1); props.append(dict(t='chevron_r' if n['dir'] > 0 else 'chevron_l', p=p, yaw=yw + n['dir'] * 22))
        tapes.append([rp(k, out, 3.0)[0] for k in range(max(a0 - 14, 0), min(e0 + 14, len(P) - 1), 5)])
        if n['sev'] <= 2: tapes.append([rp(k, -out, 3.4)[0] for k in range(mid - 9, mid + 10, 4)])
        p, yw = rp(a0 - 18, out, 2.2); props.append(dict(t='marker', p=p, yaw=yw))
    if n['sev'] <= 3:
        p, yw = rp(e0 + 3, out, 5.2); props.append(dict(t='banner', p=p, yaw=yw + n['dir'] * 35))
        for g in range(rng.integers(5, 13)): p, yw = rp(mid + rng.integers(-14, 14), out, rng.uniform(5, 8.5)); props.append(dict(t=f'person_{rng.integers(0,4)}', p=p, yaw=yw + 90 * (-out) + float(rng.uniform(-30, 30))))
for c in range(90, len(P) - 90, 170):
    sd = 1 if hz(*(P[c] + NR[c] * 14)) < hz(*(P[c] - NR[c] * 14)) else -1
    for k in range(c, c + 46, 3):
        a_, _ = rp(k, sd, 1.9); b_, _ = rp(k + 3, sd, 1.9); props.append(dict(t='fence', p=a_, yaw=float(np.degrees(np.arctan2(b_[1] - a_[1], b_[0] - a_[0]))), pitch=float(np.degrees(np.arctan2(b_[2] - a_[2], np.hypot(b_[0] - a_[0], b_[1] - a_[1]))))))
for tp in tapes:
    for q_ in tp: props.append(dict(t='tpost', p=q_, yaw=0.))
for nm, k in (('start', LEAD), ('finish', LEAD + LENGTH)): k = int(k); props.append(dict(t='gate_' + nm, p=[float(P[k][0]), float(P[k][1]), float(Z[k])], yaw=float(np.degrees(np.arctan2(T[k][1], T[k][0])))))
for f in splits:
    for sd in (-1, 1): p, yw = rp(f + LEAD, sd, 1.4); props.append(dict(t='split_flag', p=p, yaw=yw))
os.makedirs(f'{OUT}/scatter', exist_ok=True)
_v = np.array([np.cos(VA), np.sin(VA)]); _m = MENU + _v * 5.2 + np.array([-_v[1], _v[0]]) * 3.3; props.append(dict(t='marker', p=[float(_m[0]), float(_m[1]), float(hz(*_m))], yaw=24.))
for p in props: S.setdefault('prop_' + p['t'], []).append(np.array([[*p['p'], p['yaw'], p.get('pitch', 0.), 0., 1.]]))
qg = band(150000, -4.2, 1.1); _, jg = tree.query(qg); Lg = ((qg - P[jg]) * NR[jg]).sum(1); rg, mg, bg = road_relief(jg, Lg, W[jg]); kp = rng.random(len(qg)) < np.clip(.16 + .95 * bg - .5 * mg, .03, 1); qg, rg, bg = qg[kp], rg[kp], bg[kp]
S['gravel_road'] = [np.c_[qg, hz(qg[:, 0], qg[:, 1]) + rg - .004, rng.uniform(0, 360, len(qg)), rng.uniform(-6, 6, (len(qg), 2)), rng.uniform(.45, 1.15, len(qg)) * (1 + .7 * bg)]]
for f in os.listdir(f'{OUT}/scatter'): os.remove(f'{OUT}/scatter/{f}')
for k, v in S.items(): v = np.concatenate(v).astype(np.float32); v.tofile(f'{OUT}/scatter/{k}.f32'); print(k, len(v), end='; ')
json.dump(dict(tapes=tapes), open(f'{OUT}/props.json', 'w')); print('\nprops', len(props), 'tapes', len(tapes))

# ---------------------------------------------------------------- meshes written straight to glTF (UE x,y,z -> glTF x,z,y)
import struct
def glb(path, name, V, UV, F, Nrm, mat, col=None):
    conv = lambda a: np.stack([a[:, 0], a[:, 2], a[:, 1]], 1).astype('<f4'); F = F[:, ::-1]                 # mirrored axes flip the winding
    bl = [conv(V), conv(Nrm), UV.astype('<f4')] + ([col.astype('<f4')] if col is not None else []) + [F.astype('<u4').ravel()]; bufs = [b_.tobytes() for b_ in bl]; views, acc, o = [], [], 0
    for k, (b_, r_) in enumerate(zip(bl, bufs)):
        last = k == len(bl) - 1; views.append(dict(buffer=0, byteOffset=o, byteLength=len(r_), target=34963 if last else 34962)); o += len(r_)
        acc.append(dict(bufferView=k, componentType=5125 if last else 5126, count=len(b_), type='SCALAR' if last else {2: 'VEC2', 3: 'VEC3', 4: 'VEC4'}[b_.shape[1]], **(dict(min=b_.min(0).tolist(), max=b_.max(0).tolist()) if k == 0 else {})))
    at = dict(POSITION=0, NORMAL=1, TEXCOORD_0=2); at.update(dict(COLOR_0=3) if col is not None else {})
    j = json.dumps(dict(asset=dict(version='2.0'), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0, name=name)], materials=[dict(name=mat)], meshes=[dict(name=name, primitives=[dict(attributes=at, indices=len(bl) - 1, material=0)])], accessors=acc, bufferViews=views, buffers=[dict(byteLength=o)])).encode(); j += b' ' * (-len(j) % 4); B = b''.join(bufs)
    open(path, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(B)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(B), 0x004E4942) + B)
def gridfaces(r, c): i = np.arange(r * c).reshape(r, c); a_, b_, c_, d_ = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(); return np.r_[np.c_[a_, c_, b_], np.c_[b_, c_, d_]]
def norms(G): du, dv = np.gradient(G, axis=0), np.gradient(G, axis=1); n_ = np.cross(du, dv); n_ *= np.sign(n_[..., 2:3]); return n_ / np.linalg.norm(n_, axis=-1, keepdims=True)
MD = f'{OUT}/meshes'; os.makedirs(MD, exist_ok=True)
q = np.arange(3, len(P) - 4, .25); pi = np.c_[np.interp(q, np.arange(len(P)), P[:, 0]), np.interp(q, np.arange(len(P)), P[:, 1])]; ni = np.c_[np.interp(q, np.arange(len(P)), NR[:, 0]), np.interp(q, np.arange(len(P)), NR[:, 1])]; wi = np.interp(q, np.arange(len(P)), W)
NC = 61; ll = np.linspace(-1, 1, NC); hwm = wi[:, None] / 2 + .9; Lm = ll[None] * hwm; GX = pi[:, None] + ni[:, None] * Lm[..., None]; qq = np.broadcast_to(q[:, None], Lm.shape)
rel, rutm, loose = road_relief(qq, Lm, wi[:, None]); base = hz(GX[..., 0], GX[..., 1]); edge = smooth(wi[:, None] / 2 + .8, wi[:, None] / 2 - .5, np.abs(Lm)); rel = rel * smooth(1, .84, np.abs(ll))[None]
pud = smooth(.30, .55, fbm(q[:, None], Lm * 2.2, 11, 2) + .55 * fbm(q[:, None] + 300, Lm * 0, 140, 2)) * smooth(.35, .8, rutm + .25) * edge
GZ = base + np.where(pud > .55, np.minimum(rel, -.004), rel) + .012 * smooth(1, .9, np.abs(ll))[None]; G3 = np.dstack([GX, GZ])
glb(f'{MD}/road.glb', 'road', G3.reshape(-1, 3), np.dstack([Lm, qq]).reshape(-1, 2), gridfaces(len(q), NC), norms(G3).reshape(-1, 3), 'Road', np.dstack([rutm, pud, loose, edge]).reshape(-1, 4))
u = np.linspace(-1, 1, 901); c = np.sign(u) * (np.abs(u) * 1300 + np.abs(u) ** 2.6 * 11500); BX, BY = np.meshgrid(c, c, indexing='ij'); BZ = natural(BX, BY); BZ -= 30 * smooth(HALF + 40, HALF - 60, np.maximum(np.abs(BX), np.abs(BY))); G3 = np.dstack([BX, BY, BZ])
Fb = gridfaces(901, 901); cen = np.maximum(np.abs(G3.reshape(-1, 3)[Fb][:, :, 0]).max(1), np.abs(G3.reshape(-1, 3)[Fb][:, :, 1]).max(1)); glb(f'{MD}/backdrop.glb', 'backdrop', G3.reshape(-1, 3), G3[..., :2].reshape(-1, 2) / 100, Fb[cen > HALF - 40], norms(G3).reshape(-1, 3), 'Backdrop')
# cheap forest cover for the far slopes
fq = rng.uniform(-5200, 5200, (90000, 2)); fz = natural(fq[:, 0], fq[:, 1]); mx = np.maximum(np.abs(fq[:, 0]), np.abs(fq[:, 1])); fk = (mx > HALF + 4) & (fz > LAKE_Z + 3) & (fz < 760) & (fbm(fq[:, 0], fq[:, 1], 420, 3) > -.25) & (rng.random(len(fq)) < smooth(5200, 1800, mx) + .1)
S['fir_far'] = [np.c_[fq[fk], fz[fk] - .3, rng.uniform(0, 360, fk.sum()), np.zeros((fk.sum(), 2)), rng.uniform(.8, 1.5, fk.sum())]]; np.concatenate(S['fir_far']).astype(np.float32).tofile(f'{OUT}/scatter/fir_far.f32'); print('far trees', fk.sum())

# ---------------------------------------------------------------- preview
st = 4; h = H[::st, ::st]; gy2, gx2 = np.gradient(h, CELL * st); shade = np.clip(.55 + .45 * (gx2 * .8 + gy2 * .3) / np.sqrt(1 + gx2 ** 2 + gy2 ** 2) * 1.6, 0, 1)
img = np.stack([shade * 120, shade * 150, shade * 90], -1); img[Dn[::st, ::st] < 0] = (250, 240, 200)
for n in notes:
    k = int((n['s'] + n['e']) / 2 + LEAD); r_, c_ = int((P[k][1] + HALF) / CELL / st), int((P[k][0] + HALF) / CELL / st); img[r_ - 3:r_ + 4, c_ - 3:c_ + 4] = [(255, 0, 255), (255, 0, 0), (255, 90, 0), (255, 180, 0), (255, 255, 0), (90, 255, 90), (90, 200, 255)][n['sev']]
Image.fromarray(img.astype(np.uint8)).rotate(90).save(f'{OUT}/preview.png')
