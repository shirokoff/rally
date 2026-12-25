"""FLAPS_AUTO=1 CAR_OUT=/some/dir blender -b -P Tools/make_car.py ; blender -b -P Tools/flap_edit.py -- /some/dir
Makes Art/mudflaps.blend: the car locked, the two left flaps free to move, the right ones mirrored. make_car.py then takes the flaps from that file. Never overwrites it."""
import bpy, os, sys, math
from mathutils import Vector, Matrix
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); D = sys.argv[-1]; F = R + '/Art/mudflaps.blend'
assert not os.path.exists(F), F + ' exists already; move it away first'
bpy.ops.wm.open_mainfile(filepath=D + '/car_open.blend'); O = bpy.data.objects; sc = bpy.context.scene; col = bpy.data.collections
COL = dict(LampHousing=((.01,)*3, .1, 0), Black=((.012,)*3, .6, 0), Carbon=((.02,)*3, .3, 0), Mesh=((.008,)*3, .9, 0), Alloy=((.6,)*3, .3, 1), RedPart=((.6, .01, .01), .4, 0), Tyre=((.022, .02, .018), .9, 0), Rim=((.45,)*3, .4, .5), Disc=((.3,)*3, .4, 1))
for m in bpy.data.materials:
    m.use_nodes = True; p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    if m.name == 'CarPaint':
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(R + '/Build_Data/car/livery.png'); m.node_tree.links.new(t.outputs[0], p.inputs['Base Color']); p.inputs['Roughness'].default_value = .35
    elif m.name in COL: c, r, me = COL[m.name]; p.inputs['Base Color'].default_value = (*c, 1); p.inputs['Roughness'].default_value = r; p.inputs['Metallic'].default_value = me
fm = bpy.data.materials.new('FlapHighlight'); fm.use_nodes = True; next(n for n in fm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (.02, .35, .9, 1)
for n in ('flap_front_r', 'flap_rear_r', 'collision', 'cockpit', 'steering', 'hand_l', 'hand_r', 'mirror_glass'):
    if n in O: O.remove(O[n])
car = col.new('Car (locked)'); fl = col.new('MUD FLAPS'); sc.collection.children.link(car); sc.collection.children.link(fl)
def put(o, c): [k.objects.unlink(o) for k in list(o.users_collection)]; c.objects.link(o)
for n in ('wheel', 'brake'):
    for x in (1.29, -1.28):
        for s in (1, -1): c = O[n].copy(); car.objects.link(c); c.location = (x, s * .815, .325); c.rotation_euler = (0, 0, 0 if s > 0 else math.pi)
    O.remove(O[n])
centre = O.new('flap_mirror_centre', None); car.objects.link(centre); centre.empty_display_size = .1
for o in list(sc.objects):
    if o.name.startswith('flap_') and o.type == 'MESH':
        put(o, fl); o.name = o.name[:-2]; o.data.materials.clear(); o.data.materials.append(fm); v = [p.co.copy() for p in o.data.vertices]; top = max(p.z for p in v); t = [p for p in v if p.z > top - .02]
        c = sum(t, Vector()) / len(t); o.data.transform(Matrix.Translation(-c)); o.location = c                     # pivot at the top edge, so it swings like a real flap
        m = o.modifiers.new('Mirror to right side', 'MIRROR'); m.use_axis = (False, True, False); m.mirror_object = centre; m.use_clip = m.use_mirror_merge = False
    elif o is not centre: put(o, car)
for o in car.objects: o.hide_select = True
bpy.ops.object.select_all(action='DESELECT'); r = O['flap_rear']; r.select_set(True); bpy.context.view_layer.objects.active = r
for s in bpy.data.screens:
    for a in s.areas:
        if a.type == 'VIEW_3D':
            v = a.spaces.active; v.shading.type = 'MATERIAL'; v.clip_start = .01; rg = v.region_3d; rg.view_perspective = 'PERSP'; rg.view_location = (-1.45, .6, .4); rg.view_distance = 2.6; rg.view_rotation = Vector((-1.0, .85, .35)).to_track_quat('Z', 'Y')
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=F); print('SAVED', F, [o.name for o in fl.objects])
