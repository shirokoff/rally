#!/usr/bin/env python3
"""Packs library textures (RGB colour + A roughness or opacity) and paints signs, sprites and noise into Build_Data/tex."""
import json, os, glob, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); O = R + '/Build_Data/tex'; os.makedirs(O, exist_ok=True); TX = R + '/SourceAssets/textures/'; F = R + '/SourceAssets/fonts/'
def save(n, im): im.save(f'{O}/{n}.png', compress_level=1)
for g in ('rocky_trail', 'forrest_ground_01', 'forest_ground_04', 'mossy_rock', 'grass_ground', 'wood_planks_grey'):
    d = Image.open(f'{TX}{g}_Diffuse.jpg').convert('RGB'); r = Image.open(f'{TX}{g}_Rough.jpg').convert('L').resize(d.size); d.putalpha(r); save(f'T_{g}_D', d); save(f'T_{g}_N', Image.open(f'{TX}{g}_nor_dx.jpg').convert('RGB'))
MAT = {}
for g in glob.glob(R + '/SourceAssets/models/*/*.gltf'):
    j = json.load(open(g)); d = os.path.dirname(g); al = (glob.glob(d + '/textures/*_ALPHA*') + [None])[0]
    if 'pine_tree' in g: continue
    for m in j['materials']:
        p = m.get('pbrMetallicRoughness', {}); src = lambda t: Image.open(os.path.join(d, j['images'][j['textures'][t['index']]['source']]['uri']))
        if 'baseColorTexture' not in p: print('no texture', m['name']); continue
        c = src(p['baseColorTexture']).convert('RGB'); leaf = al and (m['name'].endswith(('twig', 'twigs')) or len(j['materials']) == 1)
        if leaf: a = Image.open(al); a = a.convert('I').point(lambda v: v / 256).convert('L') if a.mode.startswith('I') else a.convert('L')
        else: a = src(p['metallicRoughnessTexture']).convert('RGB').split()[1] if 'metallicRoughnessTexture' in p else Image.new('L', c.size, 200)
        c.putalpha(a.resize(c.size)); n = m['name']; save(f'T_{n}_D', c); MAT[n] = 'leaf' if leaf else 'solid'
        if 'normalTexture' in m:
            nn = np.array(src(m['normalTexture']).convert('RGB')); nn[..., 1] = 255 - nn[..., 1]; save(f'T_{n}_N', Image.fromarray(nn))
json.dump(MAT, open(f'{O}/nature_materials.json', 'w'), indent=1)
# ---- signs
RED, WH, BK = (190, 18, 22), (232, 230, 224), (16, 16, 18); fnt = lambda n, s: ImageFont.truetype(F + n + '.ttf', s); rng = np.random.default_rng(1)
def grime(im, k=.35):
    a = np.array(im).astype(float); h, w = a.shape[:2]; n = np.array(Image.fromarray((rng.random((h // 40 + 2, w // 40 + 2)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)) / 255.; n2 = np.array(Image.fromarray((rng.random((h // 6, w // 6)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)) / 255.
    m = (np.clip(n * .8 + n2 * .5 - .45 + np.linspace(-.1, .35, h)[:, None], 0, 1) * k * 1.6)[..., None]; return Image.fromarray((a * (1 - m) + np.array([92, 76, 56]) * m).astype(np.uint8))
for nm, flip in (('chevron_r', 0), ('chevron_l', 1)):
    im = Image.new('RGB', (1024, 640), WH); d = ImageDraw.Draw(im); [d.polygon([(x, 0), (x + 170, 0), (x + 420, 320), (x + 170, 640), (x, 640), (x + 250, 320)], fill=RED) for x in (-190, 150, 490, 830)]; save('S_' + nm, grime(im.transpose(Image.FLIP_LEFT_RIGHT) if flip else im))
def badge(d, x, y, h, col=WH): f = fnt('Barlow-BlackItalic', h); d.text((x, y), 'APEX', font=f, fill=col, anchor='mm'); w = f.getlength('APEX') / 2; d.polygon([(x - w * 1.08, y + h * .38), (x - w * .5, y + h * .12), (x + .02 * w, y - h * .05), (x - w * .1, y + h * .05), (x - w * .5, y + h * .22)], fill=RED); d.polygon([(x + w * .4, y), (x + w * 1.15, y - h * .42), (x + w * .8, y - h * .06)], fill=RED)
im = Image.new('RGB', (2048, 768), BK); d = ImageDraw.Draw(im); badge(d, 780, 350, 440); d.text((1690, 370), 'RALLY', font=fnt('BarlowSemiCondensed-Medium', 190), fill=WH, anchor='mm'); save('S_banner', grime(im, .3))
im = Image.new('RGB', (2048, 768), RED); d = ImageDraw.Draw(im); d.text((1024, 384), 'KESTREL OIL', font=fnt('Barlow-BlackItalic', 330), fill=WH, anchor='mm'); save('S_banner2', grime(im, .3))
im = Image.new('RGB', (256, 1024), BK); d = ImageDraw.Draw(im); badge(d, 128, 120, 92); d.text((128, 260), 'SS07', font=fnt('BarlowSemiCondensed-Bold', 100), fill=WH, anchor='mm')
for k, c in enumerate((WH, WH, (214, 150, 60))): y = 380 + k * 190; d.polygon([(30, y), (128, y + 70), (226, y), (226, y + 75), (128, y + 145), (30, y + 75)], fill=c)
save('S_marker', grime(im, .25))
for nm, t in (('start', 'START'), ('finish', 'FINISH')):
    im = Image.new('RGB', (4096, 512), BK if t == 'START' else RED); d = ImageDraw.Draw(im); badge(d, 560, 256, 270); d.text((2048, 262), t, font=fnt('Barlow-BlackItalic', 400), fill=WH, anchor='mm'); d.text((3500, 256), 'SS07 RIDGE CLIMB', font=fnt('BarlowSemiCondensed-Bold', 150), fill=WH, anchor='mm'); save('S_gate_' + nm, grime(im, .2))
im = Image.new('RGB', (256, 32), WH); d = ImageDraw.Draw(im); [d.polygon([(x, 0), (x + 64, 0), (x + 48, 32), (x - 16, 32)], fill=RED) for x in (0, 128, 256)]; save('S_tape', im)
im = Image.new('RGB', (256, 768), (222, 92, 20)); d = ImageDraw.Draw(im); badge(d, 128, 330, 96); save('S_flag', grime(im, .2))
# ---- dust sprite: billowy noise in a soft disc, 2x2 variants
S = 512; at = Image.new('RGBA', (S * 2, S * 2)); y, x = np.mgrid[0:S, 0:S] / S * 2 - 1
for k in range(4):
    n = sum(np.array(Image.fromarray((rng.random((2 ** o + 1,) * 2) * 255).astype(np.uint8)).resize((S, S), Image.BICUBIC)) / 255. * .55 ** (o - 2) for o in range(2, 8)); n = (n - n.min()) / (n.max() - n.min()); r = np.hypot(x, y); a = np.clip((1 - r) * 1.6 - (1 - n) * .95, 0, 1) ** 1.2 * np.clip((1 - r) * 5, 0, 1); lit = np.clip(.62 + .5 * (n - .5) - .28 * y, 0, 1)
    at.paste(Image.fromarray((np.dstack([lit, lit, lit, a]) * 255).astype(np.uint8), 'RGBA'), (k % 2 * S, k // 2 * S))
save('T_dust', at)
def tile(res, base, octs, seed):
    g = np.random.default_rng(seed); s = np.zeros((res, res))
    for o in range(octs): n = base * 2 ** o; a = g.random((n, n)); a = np.pad(a, ((2, 3), (2, 3)), 'wrap'); im = Image.fromarray((a * 65535).astype(np.uint16).astype(np.int32), 'I').convert('F').resize(((n + 5) * res // n,) * 2, Image.BICUBIC); q = 2 * res // n; s += np.array(im)[q:q + res, q:q + res] / 65535 * .55 ** o
    return ((s - s.min()) / (s.max() - s.min()) * 255).astype(np.uint8)
save('T_noise', Image.fromarray(np.dstack([tile(1024, 4, 7, 1), tile(1024, 8, 6, 2), tile(1024, 32, 4, 3)])))
h = tile(1024, 8, 6, 9).astype(float); gx, gy = np.roll(h, -1, 1) - np.roll(h, 1, 1), np.roll(h, -1, 0) - np.roll(h, 1, 0); n = np.dstack([-gx * .05, -gy * .05, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True); save('T_water_N', Image.fromarray(((n * .5 + .5) * 255).astype(np.uint8)))
for n in ('livery', 'livery_mask'): os.system(f'cp "{R}/Build_Data/car/{n}.png" "{O}/T_{n}.png"')
print(len(os.listdir(O)), 'textures', MAT)
