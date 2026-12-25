import bpy, os, sys, math
from mathutils import Vector
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); D = R + '/Build_Data/car/'; out = sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=D + 'car.blend'); sc = bpy.context.scene
ONLY = os.environ.get('ONLY', '').split()
COL = dict(LampHousing=((.01,)*3, .1, 0), Black=((.012,)*3, .6, 0), Carbon=((.02,)*3, .3, 0), Mesh=((.008,)*3, .9, 0), Alloy=((.6,)*3, .3, 1), RedPart=((.6, .01, .01), .4, 0), BluePart=((.02, .08, .5), .4, 0), Rubber=((.02,)*3, .9, 0), Tyre=((.022, .02, .018), .9, 0), Rim=((.75,)*3, .35, 0), Disc=((.3,)*3, .3, 1), HeadLamp=((.8,)*3, .1, 0), TailLamp=((.5, .005, .005), .2, 0), Engine=((.08,)*3, .5, 1), Chrome=((.8,)*3, .05, 1), Dash=((.025,)*3, .8, 0), Cage=((.62,)*3, .4, 0), Suede=((.02,)*3, .95, 0), Screen=((.01,)*3, .1, 0), Screen2=((.01,)*3, .1, 0), Mirror=((.6,)*3, .02, 1), Glove=((.03,)*3, .8, 0), GloveWhite=((.7,)*3, .8, 0), Suit=((.05,)*3, .9, 0))
COL.update(Trim=((.045, .043, .041), .75, 0), Stitch=((.03, .03, .03), .9, 0), Chrome2=((.05, .05, .05), .3, 0), Suede=((.028, .026, .024), .95, 0), Cage=((.62, .60, .56), .45, 0), DashScreen=((.3, .02, .02), .2, 0), White=((.6, .6, .57), .6, 0))
for m in bpy.data.materials:
    m.use_nodes = True; p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    if m.name == 'CarPaint':
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(D + 'livery.png'); m.node_tree.links.new(t.outputs[0], p.inputs['Base Color']); p.inputs['Roughness'].default_value = .3
    elif m.name in COL: c, r, me = COL[m.name]; p.inputs['Base Color'].default_value = (*c, 1); p.inputs['Roughness'].default_value = r; p.inputs['Metallic'].default_value = me
O = bpy.data.objects
for n in ('collision',): O[n].hide_render = True
w, b = O['wheel'], O['brake']
for x in (1.29, -1.28):
    for s in (1, -1):
        for o in (w, b): c = o.copy(); bpy.context.collection.objects.link(c); c.location = (x, s * .815, .325); c.rotation_euler = (0, 0, 0 if s > 0 else math.pi)
w.hide_render = b.hide_render = True; O['steering'].location = (.22, .36, .835); O['steering'].rotation_euler = (0, .35, 0)
TX = R + '/Build_Data/tex/'
for nn in ('S_badge', 'S_glove', 'S_glove_l'):
    m = bpy.data.materials.get(nn)
    if m: m.use_nodes = True; p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(TX + nn + '.png'); m.node_tree.links.new(t.outputs[0], p.inputs['Base Color']); p.inputs['Roughness'].default_value = .7
for h in ('hand_l', 'hand_r'): O[h].parent = O['steering']
bpy.ops.mesh.primitive_plane_add(size=60); g = bpy.context.object; m = bpy.data.materials.new('g'); m.use_nodes = True; next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (.2, .17, .13, 1); g.data.materials.append(m)
wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; e = wd.node_tree.nodes.new('ShaderNodeTexEnvironment'); e.image = bpy.data.images.load(R + '/SourceAssets/hdri/evening_road_01_puresky.hdr'); wd.node_tree.links.new(e.outputs[0], next(n for n in wd.node_tree.nodes if n.type == 'BACKGROUND').inputs[0])
s = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN')); s.data.energy = 3; s.rotation_euler = (1.0, 0, 2.2); bpy.context.collection.objects.link(s)
sc.render.engine = 'CYCLES'; sc.cycles.samples = 40; sc.cycles.use_denoising = True
try: bpy.context.preferences.addons['cycles'].preferences.compute_device_type = 'METAL'; bpy.context.preferences.addons['cycles'].preferences.get_devices(); sc.cycles.device = 'GPU'
except Exception as ex: print(ex)
cam = O.new('c', bpy.data.cameras.new('c')); bpy.context.collection.objects.link(cam); sc.camera = cam; sc.render.resolution_x, sc.render.resolution_y = 1100, 700
EXT = ['body', 'bonnet', 'bumper_f', 'bumper_r', 'door_l', 'door_r', 'fender_l', 'fender_r', 'wing', 'mirror_l', 'mirror_r', 'lamps', 'chassis']; INT = ['cockpit', 'steering', 'hand_l', 'hand_r', 'mirror_glass']
for nm, pos, tgt, fl in (('rear', (-5.2, -2.9, 2.0), (0, 0, .65), 45), ('front', (5.2, 2.9, 1.5), (0, 0, .65), 45), ('side', (4.6, -1.6, .9), (0, 0, .6), 42), ('cockpit', (-.42, .36, 1.09), (.58, .31, 1.075), 22)):
    ck = nm == 'cockpit'
    if ONLY and nm not in ONLY: continue
    for n in INT: O[n].hide_render = not ck
    for n in EXT: O[n].hide_render = ck and n not in ('bonnet', 'fender_l', 'fender_r')
    cam.location = pos; cam.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = fl; cam.data.clip_start = .02; sc.render.filepath = f'{out}/car_{nm}.png'; bpy.ops.render.render(write_still=True)
