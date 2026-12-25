#!/usr/bin/env python3
"""Downloads the CC0 Poly Haven assets used by the stage into SourceAssets/. Safe to re-run."""
import json, os, urllib.request, hashlib
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'SourceAssets')
UA = {"User-Agent": "asset-fetch"}
MODELS = {a: '2k' for a in """fir_tree_01 fir_sapling_medium fir_sapling fern_02 grass_medium_01 grass_medium_02
 shrub_02 shrub_04 rock_moss_set_01 rock_moss_set_02 namaqualand_cliff_02 rock_face_01 rock_face_02 mountainside
 boulder_01 dead_tree_trunk tree_stump_01 dry_branches_medium_01 celandine_01 nettle_plant pine_tree_01""".split()}
TEXTURES = {a: '2k' for a in """gravel_road rocky_trail gravel_floor_02 forrest_ground_01 forest_ground_04 grass_ground
 mossy_rock cliff_side rock_face_03 aerial_grass_rock brown_mud_rocks_01 wood_planks_grey""".split()}
HDRIS = {a: '4k' for a in ["belfast_sunset_puresky", "industrial_sunset_puresky", "industrial_sunset_02_puresky", "evening_road_01_puresky",
 "kloppenheim_06_puresky", "drakensberg_solitary_mountain_puresky", "pizzo_pernice_puresky", "lonely_road_afternoon_puresky"]}
def api(a): return json.load(urllib.request.urlopen(urllib.request.Request("https://api.polyhaven.com/files/" + a, headers=UA)))
def grab(url, dst, md5=None):
    if os.path.exists(dst) and (not md5 or hashlib.md5(open(dst, 'rb').read()).hexdigest() == md5): return
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    data = urllib.request.urlopen(urllib.request.Request(url, headers=UA)).read()
    assert not md5 or hashlib.md5(data).hexdigest() == md5, url
    open(dst, 'wb').write(data)
def model(a, r):
    f = api(a)['gltf']; f = (f.get(r) or f['1k'])['gltf']; d = os.path.join(ROOT, 'models', a)
    grab(f['url'], os.path.join(d, a + '.gltf'), f['md5'])
    for p, i in f['include'].items():
        dst = os.path.normpath(os.path.join(d, p)); assert dst.startswith(os.path.normpath(d) + os.sep), p
        grab(i['url'], dst, i['md5'])
def texture(a, r):
    f = api(a)
    for k in ('Diffuse', 'nor_dx', 'Rough', 'AO', 'Displacement'):
        if k in f: x = f[k][r].get('jpg') or f[k][r]['png']; grab(x['url'], os.path.join(ROOT, 'textures', f'{a}_{k}.' + x['url'].split('.')[-1]), x['md5'])
def hdri(a, r):
    x = api(a)['hdri'][r]['hdr']; grab(x['url'], os.path.join(ROOT, 'hdri', a + '.hdr'), x['md5'])
    grab(f"https://cdn.polyhaven.com/asset_img/primary/{a}.png?height=360", os.path.join(ROOT, 'hdri', a + '_preview.png'))
def run(j):
    try: j[0](*j[1:]); print('ok', j[1], flush=True)
    except Exception as e: print('FAIL', j[1], repr(e), flush=True)
with ThreadPoolExecutor(8) as ex:
    list(ex.map(run, [(hdri, *x) for x in HDRIS.items()] + [(texture, *x) for x in TEXTURES.items()] + [(model, *x) for x in MODELS.items()]))
# opacity maps are not part of the glTF bundles
ALPHA = {'fir_tree_01': 'twig_alpha', 'fir_sapling_medium': 'twigs_alpha', 'fern_02': 'Alpha', 'grass_medium_01': 'Alpha', 'grass_medium_02': 'Alpha',
         'shrub_02': 'Alpha', 'shrub_04': 'Alpha', 'nettle_plant': 'Alpha', 'celandine_01': 'Alpha'}
for a, k in ALPHA.items():
    f = api(a)[k]['2k']; x = f.get('png') or f.get('jpg'); grab(x['url'], os.path.join(ROOT, 'models', a, 'textures', a + '_ALPHA.' + x['url'].split('.')[-1]), x['md5'])
