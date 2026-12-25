#!/usr/bin/env python3
"""Tools/.venv/bin/python Tools/make_road_tex.py : tileable gravel for the stage road, built from the rocky_trail scan.
T_road_loose = stones packed on top of each other, T_road_line = the same ground pressed smooth by tyres. RGB colour, A height."""
import os, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); T = R + '/SourceAssets/textures/'; O = R + '/Build_Data/tex/'; N = 2048; rng = np.random.default_rng(5)
rd = lambda n, m: np.asarray(Image.open(f'{T}{n}.jpg').convert(m).resize((N, N))).astype(np.float32) / 255
g = lambda a, s: gaussian_filter(a, s, mode='wrap')
C = rd('rocky_trail_Diffuse', 'RGB') ** 2.2; H = rd('rocky_trail_Displacement', 'L'); H = H - g(H, 90); AO = rd('rocky_trail_AO', 'L')
def half(a): b = a[::2, ::2] if a.ndim == 2 else a[::2, ::2]; return np.concatenate([np.concatenate([b, b], 1)] * 2, 0)
def layer(a, k, dy, dx, small): a = half(a) if small else a; return np.roll(np.rot90(a, k, (0, 1)), (dy, dx), (0, 1))
hs, cs = [], []
for i, (k, small, w) in enumerate(((0, 0, 1.), (1, 0, 1.), (2, 0, .95), (3, 0, .95), (1, 1, .62), (3, 1, .62), (0, 1, .58))):      # keep whichever copy sticks out furthest: stones pile up, sand disappears
    dy, dx = rng.integers(0, N, 2); hs.append(layer(H, k, dy, dx, small) * w); cs.append((k, dy, dx, small))
hs = np.stack(hs); top = hs.argmax(0); Hl = hs.max(0); Cl = np.zeros_like(C)
for i, (k, dy, dx, small) in enumerate(cs): m = top == i; Cl[m] = (layer(C, k, dy, dx, small) * layer(AO, k, dy, dx, small)[..., None])[m]
norm = lambda h: np.clip((h - np.percentile(h, .5)) / (np.percentile(h, 99.7) - np.percentile(h, .5)), 0, 1)
Hl = norm(Hl)
def grade(c, sat, tint, con): l = c @ np.array([.21, .72, .07], np.float32); c = l[..., None] * (1 - sat) + c * sat; c = c / c.mean() ; return np.clip(c ** con * np.array(tint, np.float32), 0, 1)
cav = np.clip((g(Hl, 14) - Hl) * 3.2, 0, 1)[..., None]
loose = grade(Cl, .34, (.150, .132, .108), 1.25) * (1 - .62 * cav); dust = np.clip((.42 - Hl) * 3, 0, 1)[..., None]; loose = loose * (1 - .45 * dust) + np.array([.105, .084, .058]) * .45 * dust
F = rd('gravel_floor_02_Diffuse', 'RGB') ** 2.2; Hf = rd('gravel_floor_02_Displacement', 'L'); Hf = norm(Hf - g(Hf, 40)); Hp = norm(np.clip(H, np.percentile(H, 2), np.percentile(H, 97))); Hn = Hp * .72 + Hf * .28
line = grade(C * AO[..., None], .55, (.250, .200, .138), 1.0) * .78 + grade(F, .4, (.250, .205, .145), 1.) * .22; line *= (1 - .5 * np.clip((g(Hn, 10) - Hn) * 2.5, 0, 1))[..., None]
def save(n, c, h, k):
    a = np.dstack([np.clip(c, 0, 1) ** (1 / 2.2), h]); Image.fromarray((a * 255 + .5).astype(np.uint8), 'RGBA').save(O + n + '_D.png', compress_level=1)
    hh = g(h, .8); dx = (np.roll(hh, -1, 1) - np.roll(hh, 1, 1)) * k; dy = (np.roll(hh, -1, 0) - np.roll(hh, 1, 0)) * k; n_ = np.dstack([-dx, -dy, np.ones_like(dx)]); n_ /= np.linalg.norm(n_, axis=2, keepdims=True); Image.fromarray(((n_ * .5 + .5) * 255).astype(np.uint8)).save(O + n + '_N.png', compress_level=1)
save('T_road_loose', loose, Hl, 15.); save('T_road_line', line, Hn, 7.)
p = Image.new('RGB', (2000, 1000)); [p.paste(Image.open(O + n).convert('RGB').resize((500, 500)), (x * 500, 0)) for x, n in enumerate(('T_road_loose_D.png', 'T_road_loose_N.png', 'T_road_line_D.png', 'T_road_line_N.png'))]; [p.paste(Image.open(O + n).convert('RGB').crop((0, 0, 700, 500)).resize((1000, 714)).crop((0, 0, 1000, 500)), (x * 1000, 500)) for x, n in enumerate(('T_road_loose_D.png', 'T_road_line_D.png'))]; import sys; p.save(sys.argv[1]) if len(sys.argv) > 1 else None
