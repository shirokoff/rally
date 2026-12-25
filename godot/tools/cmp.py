#!/usr/bin/env python3
"""cmp.py out.png a b c : Unreal (left) beside Godot (right) for the same shots; prints mean colour of a 4x3 grid ratio"""
import sys, os, numpy as np
from PIL import Image
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'); o = []; W = int(os.environ.get('CW', 1000))
for n in sys.argv[2:]:
    u = Image.open(f'{R}/Saved/Shots/u_{n}.png').convert('RGB').resize((W, W * 9 // 16), Image.LANCZOS); g = Image.open(f'{R}/godot/tools/shots/g_{n}.png').convert('RGB').resize((W, W * 9 // 16), Image.LANCZOS); o.append((u, g)); a, b = np.asarray(u).astype(float), np.asarray(g).astype(float)
    print(f'{n:10s} mean U {a.mean((0,1)).round()} G {b.mean((0,1)).round()}  pct5/50/95 U {np.percentile(a.mean(2),[5,50,95]).round()} G {np.percentile(b.mean(2),[5,50,95]).round()}  diff {np.abs(a-b).mean():.1f}')
im = Image.new('RGB', (W * 2, W * 9 // 16 * len(o))); [(im.paste(u, (0, i * W * 9 // 16)), im.paste(g, (W, i * W * 9 // 16))) for i, (u, g) in enumerate(o)]; im.save(sys.argv[1])
