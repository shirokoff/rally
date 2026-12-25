"""blender -b -P Tools/prep_nature.py : turns raw library models into game meshes (Build_Data/meshes/*.glb, pivot at base, metres)."""
import bpy, os, math, random, sys
from mathutils import Matrix, Vector
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); OUT = os.path.join(R, 'Build_Data', 'meshes'); os.makedirs(OUT, exist_ok=True)
random.seed(4)
def load(a):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f'{R}/SourceAssets/models/{a}/{a}.gltf')
    return {o.name: o for o in bpy.data.objects if o.type == 'MESH'}
def make(name, parts, target=None, base=True, thumb=True):
    """parts: [(obj, Matrix)]"""
    objs = []
    for o, M in parts:
        c = o.copy(); c.data = o.data.copy(); bpy.context.collection.objects.link(c); c.parent = None
        rs = o.matrix_world.copy(); rs.translation = (0, 0, 0); c.matrix_world = M @ rs; objs.append(c)
    bpy.ops.object.select_all(action='DESELECT')
    for c in objs: c.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    n = len(ob.data.polygons)
    if target and n > target * 1.1:
        m = ob.modifiers.new('d', 'DECIMATE'); m.ratio = target / n; bpy.ops.object.modifier_apply(modifier='d')
    zs = [v.co.z for v in ob.data.vertices]; cx = [v.co.x for v in ob.data.vertices]; cy = [v.co.y for v in ob.data.vertices]
    if base: ob.data.transform(Matrix.Translation((0, 0, -min(zs))))
    ob.name = ob.data.name = name
    for l in list(ob.data.uv_layers)[1:]: ob.data.uv_layers.remove(l)
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=f'{OUT}/{name}.glb', use_selection=True, export_materials='EXPORT', export_image_format='NONE', export_animations=False, export_yup=True, export_tangents=False)
    print('MESH', name, n, '->', len(ob.data.polygons), [round(max(a) - min(a), 2) for a in (cx, cy, zs)], [s.name for s in ob.data.materials], flush=True)
    bpy.data.objects.remove(ob)
I = Matrix.Identity(4)
def patch(objs, n, rad, s0, s1):
    r = []
    for i in range(n):
        a = i * 2.39996; d = rad * math.sqrt((i + .3) / n)
        r.append((objs[i % len(objs)], Matrix.Translation((d * math.cos(a), d * math.sin(a), 0)) @ Matrix.Rotation(random.uniform(0, 6.28), 4, 'Z') @ Matrix.Scale(random.uniform(s0, s1), 4)))
    return r
only = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else None
def group(*names): return not only or any(n in only for n in names)
if False:      # superseded by make_trees.py
    o = load('fir_tree_01')
    for k, t in (('c', 260000), ('b', 380000), ('a', 520000)): make('fir_' + k, [(o[f'fir_tree_01_{k}_LOD0'], I)], t)
if group('sapling'): o = load('fir_sapling_medium'); make('sapling', [(o['fir_sapling_medium_c_LOD0'], Matrix.Scale(.55, 4))], 90000)
if group('fern'): o = load('fern_02'); make('fern', patch([o['fern_02_b'], o['fern_02_c'], o['fern_02_a']], 3, .45, .7, 1.1), 3200)
if group('shrub'):
    o = load('shrub_02'); make('shrub_a', [(o['shrub_02_a'], Matrix.Scale(.8, 4))]); o = load('shrub_04'); make('shrub_b', patch([o['shrub_04']], 3, .3, 1, 1.5), 9000)
if group('small'):
    o = load('nettle_plant'); make('nettle', patch([o['nettle_plant_tall_a_LOD0'], o['nettle_plant_tall_b_LOD0'], o['nettle_plant_medium_a_LOD0']], 9, .35, 1.6, 2.6), 6000)
    o = load('celandine_01'); make('flower', patch([o['celandine_01_a_LOD0'], o['celandine_01_b_LOD0'], o['celandine_01_e_LOD0']], 5, .35, .9, 1.4))
if group('grass'):
    o = load('grass_medium_01'); g = lambda *k: [o[f'grass_medium_01_{x}_LOD0'] for x in k]
    make('grass_a', patch(g('tall_a', 'tall_b', 'mid_b', 'tall_c', 'small_a'), 13, .42, 1.1, 1.9), 3200); make('grass_b', patch(g('small_a', 'small_b', 'mid_b', 'tall_c'), 11, .42, 1., 1.6), 3200)
    o = load('grass_medium_02'); make('grass_c', patch([o['grass_medium_02_e'], o['grass_medium_02_c'], o['grass_medium_02_d']], 7, .4, .9, 1.5), 4000)
if group('rocks'):
    o = load('rock_moss_set_02'); make('rock_s', [(o['rock_moss_set_02_rock08'], I)])
    o = load('rock_moss_set_01'); make('rock_m', [(o['rock_moss_set_01_rock04'], Matrix.Scale(.7, 4))]); make('boulder', [(o['rock_moss_set_01_rock02'], I)])
    for n, a, k in (('log', 'dead_tree_trunk', 'dead_tree_trunk'), ('stump', 'tree_stump_01', 'tree_stump_01')): o = load(a); make(n, [(o[k], I)], 30000)
    o = load('dry_branches_medium_01'); make('branch', patch([o['dry_branches_medium_01_a'], o['dry_branches_medium_01_b'], o['dry_branches_medium_01_c']], 3, .4, .9, 1.2), 5000)
    # gravel lying on the road, cut from the same rocks
    o = load('rock_moss_set_02'); make('gravel', patch([o[f'rock_moss_set_02_rock{k:02d}'] for k in range(8, 13)], 16, .55, .018, .055), 1100, base=False)
if group('cliff'):
    o = load('mountainside'); make('cliff_a', [(o['mountainside'], I)]); o = load('namaqualand_cliff_02'); make('cliff_b', [(o['drone_rock_02_LOD0'], Matrix.Scale(.6, 4))])
    o = load('rock_face_01'); make('cliff_c', [(o['rock_face_01'], Matrix.Scale(1.4, 4))])
