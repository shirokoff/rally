#!/usr/bin/env python3
"""Paints the glove and the wheel badge into Build_Data/tex."""
import os, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); O = R + '/Build_Data/tex/'; F = R + '/SourceAssets/fonts/'; fnt = lambda n, s: ImageFont.truetype(F + n + '.ttf', s); rng = np.random.default_rng(3)
# badge: black | red, italic lettering
im = Image.new('RGB', (1024, 564), (12, 12, 13)); d = ImageDraw.Draw(im); d.polygon([(560, 0), (1024, 0), (1024, 564), (440, 564)], fill=(188, 14, 20)); d.rectangle([6, 6, 1017, 557], outline=(196, 194, 190), width=14); d.text((512, 290), 'APEX', font=fnt('Barlow-BlackItalic', 330), fill=(236, 234, 230), anchor='mm'); im.save(O + 'S_badge.png')
# glove, left hand, seen from the driver: u = away from the hub, v = up
W, H = 1024, 1812; im = Image.new('RGB', (W * 2, H * 2), (48, 47, 47)); d = ImageDraw.Draw(im); X = lambda y: (y - .06) / .26 * W * 2; Y = lambda z: (1 - (z + .36) / .46) * H * 2; PX = W * 2 / .26
def curve(P, n=80):
    P = np.array(P, float); Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); r = []
    for s in np.linspace(0, len(P) - 1 - 1e-6, n): i = int(s); u = s - i; a, b, c, e = Q[i:i + 4]; r.append(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - e) * u * u + (3 * b - a - 3 * c + e) * u ** 3))
    return [(X(p[0]), Y(p[1])) for p in r]
def line(P, w, col):
    c = curve(P); r = w * PX / 2
    for (x0, y0), (x1, y1) in zip(c[:-1], c[1:]):
        for t in np.linspace(0, 1, 6): x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t; d.ellipse([x - r, y - r, x + r, y + r], fill=col)
WH, RD = (214, 210, 202), (176, 16, 20)
d.rectangle([0, Y(-.118), W * 2, H * 2], fill=(56, 55, 55))                                                      # sleeve
line([(.196, .078), (.186, .046), (.197, .012), (.186, -.022), (.200, -.060), (.196, -.104)], .0062, WH); line([(.186, -.022), (.162, -.006), (.140, .040), (.118, .066)], .0052, WH); line([(.232, .040), (.216, .004), (.222, -.040), (.206, -.075)], .0046, WH)
for zz in (.052, .028, .004): line([(.200, zz), (.214, zz + .002)], .0030, (84, 82, 80))
line([(.150, -.108), (.200, -.117), (.262, -.104)], .0085, WH); line([(.150, -.119), (.200, -.128), (.262, -.115)], .0050, RD)
for k in range(3): line([(.165 + k * .013, -.160 - k * .012), (.215 + k * .02, -.180 - k * .02), (.262 + k * .02, -.250 - k * .02)], .0065, (RD, WH, RD)[k])
base = im
for name, flip in (('S_glove', False), ('S_glove_l', True)):      # the left hand is a mirrored mesh, so its lettering is painted mirrored
    im = base.copy(); rng = np.random.default_rng(3); p = Image.new('RGBA', (900, 460), (0, 0, 0, 0)); q = ImageDraw.Draw(p); q.rounded_rectangle([0, 0, 899, 459], 60, fill=RD + (255,)); q.text((450, 235), 'APEX', font=fnt('Barlow-BlackItalic', 330), fill=WH + (255,), anchor='mm'); p = (p.transpose(Image.FLIP_LEFT_RIGHT) if flip else p).resize((int(.026 * PX), int(.0135 * PX)), Image.LANCZOS).rotate(62, expand=True, resample=Image.BICUBIC); im.paste(p, (int(X(.209) - p.width / 2), int(Y(-.012) - p.height / 2)), p)
    im = im.resize((W, H), Image.LANCZOS); a = np.array(im).astype(float); n = np.array(Image.fromarray((rng.random((H // 6, W // 6)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)) / 255; g = rng.random((H, W)); weave = .90 + .10 * ((np.add.outer(np.arange(H) // 3, np.arange(W) // 3) % 2)); a = a * (weave * (.86 + .22 * n + .08 * g))[..., None]; dirt = np.clip(np.array(Image.fromarray((rng.random((24, 14)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)) / 255 - .52, 0, 1)[..., None] * .55
    Image.fromarray(np.clip(a * (1 - dirt) + np.array([86, 68, 48]) * dirt, 0, 255).astype(np.uint8)).save(O + name + '.png')
