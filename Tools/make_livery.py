#!/usr/bin/env python3
"""Paints the car livery atlas (8192) + mask (R=glass, G=gloss/black trim, B=dirt bias, A unused). Layout must match make_car.py."""
import os, numpy as np, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); OUT = R + '/Build_Data/car'; F = R + '/SourceAssets/fonts/'
S = 8192; PM = 1240; AT = dict(left=(0, 0), right=(0, .23), top=(0, .46), front=(0, .76), back=(.30, .76)); random.seed(3)
WHITE, RED, BLACK, GOLD, GREY = (236, 235, 230), (200, 16, 24), (13, 14, 17), (226, 172, 44), (92, 94, 98)
img = Image.new('RGB', (S, S), WHITE); msk = Image.new('RGB', (S, S), (0, 0, 0)); di, dm = ImageDraw.Draw(img), ImageDraw.Draw(msk)
def P(view, *c):
    u0, v0 = AT[view]
    if view == 'left': u, v = 2.15 - c[0], 1.5 - c[1]
    elif view == 'right': u, v = c[0] + 2.1, 1.5 - c[1]
    elif view == 'top': u, v = 2.15 - c[0], .97 + c[1]
    elif view == 'front': u, v = .97 + c[0], 1.5 - c[1]
    else: u, v = .97 - c[0], 1.5 - c[1]
    return (u0 * S + u * PM, v0 * S + v * PM)
def poly(view, pts, col, glass=0, trim=0):
    q = [P(view, *p) for p in pts]; di.polygon(q, fill=col); dm.polygon(q, fill=(255 if glass else 0, 255 if trim else 0, 0))
def line(view, pts, w=.0045, col=(20, 20, 22)): di.line([P(view, *p) for p in pts], fill=col, width=int(w * PM), joint='curve')
def rect(view, a, b, col, **k): poly(view, [(a[0], a[1]), (b[0], a[1]), (b[0], b[1]), (a[0], b[1])], col, **k)
font = lambda n, s: ImageFont.truetype(F + n + '.ttf', int(s * PM))
def text(view, c, s, h, col, fn='Barlow-BlackItalic', bg=None, pad=.014, rot=0):
    f = font(fn, h); b = f.getbbox(s); w, hh = b[2] - b[0], b[3] - b[1]; p = int(pad * PM) if bg else 4
    t = Image.new('RGBA', (w + 2 * p, hh + 2 * p), (*bg, 255) if bg else (0, 0, 0, 0)); ImageDraw.Draw(t).text((p - b[0], p - b[1]), s, font=f, fill=(*col, 255))
    if rot: t = t.rotate(rot, expand=True, resample=Image.BICUBIC)
    x, y = P(view, *c); img.paste(t, (int(x - t.width / 2), int(y - t.height / 2)), t)
def logo(view, c, h, dark=True):   # two-tone APEX badge
    f = font('Barlow-BlackItalic', h * .8); w = int(f.getlength('APEX')) + int(h * .5 * PM); H = int(h * PM); t = Image.new('RGBA', (w, H), (0, 0, 0, 0)); d = ImageDraw.Draw(t)
    k = int(H * .25); d.polygon([(k, 0), (w, 0), (w - k, H), (0, H)], fill=(*BLACK, 255) if dark else (*WHITE, 255)); d.polygon([(int(w * .60), 0), (w, 0), (w - k, H), (int(w * .60) - k, H)], fill=(*RED, 255))
    b = f.getbbox('APEX'); d.text(((w - (b[2] - b[0])) // 2 - b[0], (H - (b[3] - b[1])) // 2 - b[1]), 'APEX', font=f, fill=(255, 255, 255, 255)); x, y = P(view, *c); img.paste(t, (int(x - w / 2), int(y - H / 2)), t)
for v in ('left', 'right'):
    # upper half black, red roof line, white flanks, a big red/black slash low on the doors
    poly(v, [(2.2, .74), (1.80, .775), (1.30, .80), (.86, .90), (.30, .80), (-.05, .80), (-.42, .97), (-1.2, .98), (-1.75, .84), (-2.2, .90), (-2.2, 1.6), (2.2, 1.6)], BLACK)
    poly(v, [(.98, .885), (.86, .955), (.0, .96), (-.12, .90), (.10, .77), (.60, .80)], RED); poly(v, [(-.12, .90), (.0, .96), (-.42, .97), (-.42, .80), (-.05, .70), (.26, .67), (.10, .77)], BLACK)
    poly(v, [(2.2, .70), (1.78, .745), (1.42, .765), (1.12, .86), (1.05, .83), (1.36, .70), (1.76, .69), (2.2, .64)], RED)
    poly(v, [(1.16, .93), (.98, .965), (.20, 1.355), (-.95, 1.40), (-.95, 1.44), (.2, 1.44)], RED)
    poly(v, [(.86, .20), (.52, .47), (-.45, .56), (-.98, .62), (-.52, .20)], RED); poly(v, [(.74, .225), (.46, .435), (-.40, .52), (-.18, .225)], BLACK)
    poly(v, [(-1.10, .20), (-.78, .47), (-.70, .47), (-1.0, .20)], RED); poly(v, [(-2.2, .20), (-2.2, .74), (-1.86, .72), (-1.72, .60), (-1.90, .20)], RED)
    poly(v, [(1.70, .20), (-1.8, .20), (-1.8, .235), (1.70, .235)], BLACK, trim=1)
    poly(v, [(1.10, .92), (.99, .985), (.22, 1.345), (-1.35, 1.36), (-1.88, .93), (-1.6, .935)], BLACK, trim=1); poly(v, [(1.10, .955), (.99, 1.01), (.20, 1.362), (.20, 1.325), (.93, .985)], RED)
    poly(v, [(.80, 1.00), (.26, 1.265), (-.30, 1.285), (-.30, .985)], (16, 18, 20), glass=1); poly(v, [(-.40, .995), (-.40, 1.28), (-.92, 1.262), (-1.12, 1.13), (-1.05, 1.06), (-.8, 1.0)], (16, 18, 20), glass=1)
    poly(v, [(-.45, 1.04), (-.45, 1.235), (-.64, 1.23), (-.64, 1.04)], (196, 148, 24)); text(v, (-.545, 1.135), '27', .12, BLACK)
    line(v, [(.80, .22), (.80, .93), (.86, .97)]); line(v, [(-.34, .30), (-.34, .96)]); line(v, [(.80, .32), (-.34, .32)]); line(v, [(1.70, .20), (1.70, .63), (2.2, .63)]); line(v, [(-1.74, .20), (-1.74, .70), (-2.1, .70)])
    rect(v, (-.15, .835), (-.29, .868), (40, 41, 44), trim=1)
    logo(v, (.44, .60), .20); text(v, (-.42, .685), 'KESTREL OIL', .078, BLACK); text(v, (.17, .375), 'KESTREL OIL', .07, WHITE); text(v, (.98, .72), 'NORDVIK', .036, RED); text(v, (-1.33, 1.17), 'VANTA', .055, WHITE); text(v, (-1.34, 1.09), 'TYRES', .040, WHITE); text(v, (-.93, .30), 'HALDEN', .040, BLACK)
    text(v, (1.93, .555), '27', .085, BLACK); text(v, (-.72, .925), 'J. MARTIN', .032, WHITE, 'BarlowSemiCondensed-Bold')
# top
poly('top', [(2.2, 1), (-2.1, 1), (-2.1, -1), (2.2, -1)], WHITE)
poly('top', [(1.95, 1), (1.95, .60), (1.62, .47), (.95, .60), (.95, 1)], BLACK); poly('top', [(1.95, -1), (1.95, -.62), (1.50, -.52), (.95, -.42), (.95, -1)], BLACK)
poly('top', [(2.2, .32), (2.2, .04), (1.90, .08), (.95, .30), (.95, .60), (1.62, .47)], RED); poly('top', [(2.2, -.66), (1.78, -.60), (1.36, -.33), (1.30, -.42), (1.66, -.70), (2.2, -.74)], RED)
for s in (1, -1):
    poly('top', [(.24, s * .9), (.24, s * .50), (-.55, s * .47), (-.95, s * .9)], RED); poly('top', [(-.55, s * .47), (-.95, s * .9), (-2, s * .9), (-1.4, s * .44)], BLACK)
poly('top', [(1.03, .82), (1.06, 0), (1.03, -.82), (.17, -.62), (.21, 0), (.17, .62)], BLACK, trim=1); poly('top', [(.985, .74), (1.02, 0), (.985, -.74), (.25, -.56), (.29, 0), (.25, .56)], (16, 18, 20), glass=1)
poly('top', [(.33, .57), (.36, 0), (.33, -.57), (.21, -.57), (.24, 0), (.21, .57)], BLACK)
poly('top', [(-1.33, .62), (-1.33, -.62), (-1.95, -.82), (-1.95, .82)], BLACK, trim=1); poly('top', [(-1.40, .52), (-1.40, -.52), (-1.72, -.66), (-1.72, .66)], (16, 18, 20), glass=1)
line('top', [(1.90, .69), (.985, .69), (.985, -.69), (1.90, -.69), (1.90, .69)])
text('top', (1.17, -.04), 'KESTREL OIL', .085, RED, rot=-90); text('top', (.285, 0), 'APEX  RALLY', .055, WHITE, rot=-90); text('top', (-.80, 0), '27', .34, BLACK, rot=90)
# front
poly('front', [(-1, 1.5), (1, 1.5), (1, 0), (-1, 0)], WHITE); poly('front', [(.42, .80), (.10, .80), (-.04, .53), (.26, .53)], RED)
for s in (1, -1): poly('front', [(s, .15), (s * .66, .15), (s * .60, .24), (s, .30)], RED)
poly('front', [(-.57, .53), (.57, .53), (.50, .15), (-.50, .15)], BLACK, trim=1); line('front', [(-1, .63), (1, .63)]); logo('front', (-.50, .575), .042); logo('front', (.50, .575), .042); text('front', (-.72, .565), '27', .05, BLACK)
d_ = [P('front', y, z) for y, z in ((-.085, .645), (-.05, .69), (.05, .69), (.085, .645), (.05, .60), (-.05, .60))]; di.polygon(d_, fill=BLACK); text('front', (0, .645), 'A', .065, WHITE)
# back
poly('back', [(-1, 1.5), (1, 1.5), (1, 0), (-1, 0)], WHITE); poly('back', [(-.90, 1.0), (.90, 1.0), (.90, .77), (.46, .765), (.30, .80), (0, .83), (-.30, .80), (-.46, .765), (-.90, .77)], BLACK, trim=1)
poly('back', [(1, .77), (.24, .77), (.46, .60), (.64, .50), (.64, .15), (1, .15)], RED); poly('back', [(-1, .72), (-.86, .72), (-.86, .15), (-1, .15)], RED); poly('back', [(.60, .49), (.60, .475), (-.60, .475), (-.60, .49)], RED)
poly('back', [(-.56, .475), (.56, .475), (.64, .15), (-.64, .15)], BLACK, trim=1); line('back', [(-1, .70), (-.6, .70)]); line('back', [(1, .70), (.6, .70)]); line('back', [(-.50, .77), (-.45, .57), (-.40, .55), (.40, .55), (.45, .57), (.50, .77)])
logo('back', (0, .68), .085); text('back', (-.27, .60), 'NORDVIK', .030, BLACK); text('back', (0, .515), 'KESTREL OIL', .036, RED); logo('back', (-.53, .52), .042); logo('back', (.53, .52), .042)
img.save(OUT + '/livery.png'); msk.save(OUT + '/livery_mask.png'); print('livery ok')
