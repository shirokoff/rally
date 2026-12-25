"""blender -b -P Tools/make_props.py : roadside furniture. Blender (x, -y, z) == UE (x, y, z). Signs face -X, towards the oncoming car."""
import bpy, bmesh, os, math, json, random
import numpy as np
from mathutils import Vector, Matrix
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); OUT = R + '/Build_Data/meshes'; random.seed(5); bpy.ops.wm.read_factory_settings(use_empty=True); M = {}
class G:
    def __init__(s): s.b = bmesh.new(); s.u = s.b.loops.layers.uv.new('UVMap'); s.m = []
    def fin(s, fs, m, uvs=None):
        if m not in s.m: s.m.append(m)
        for f in fs:
            f.material_index = s.m.index(m); n = f.normal
            for k, l in enumerate(f.loops): c = l.vert.co; l[s.u].uv = uvs[k] if uvs else ((c.x + c.y) * .8, c.z * .8)
    def quad(s, p, m, uv=((0, 0), (1, 0), (1, 1), (0, 1))): f = s.b.faces.new([s.b.verts.new(q) for q in p]); f.normal_update(); s.fin([f], m, uv); return s
    def box(s, c, d, m, rot=Matrix.Identity(4), bev=0):
        vs = bmesh.ops.create_cube(s.b, size=1)['verts']; bmesh.ops.transform(s.b, matrix=Matrix.Translation(c) @ rot @ Matrix.Diagonal((*d, 1)), verts=vs); s.fin({f for v in vs for f in v.link_faces}, m); return s
    def tube(s, pts, rs, m, seg=8):
        P = [Vector(p) for p in pts]; rings = []
        for i, p in enumerate(P):
            d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized(); a = d.cross(Vector((1, .01, 0))).normalized(); c = d.cross(a); r = rs[i] if isinstance(rs, (list, tuple)) else rs; rings.append([s.b.verts.new(p + (a * math.cos(q) + c * math.sin(q)) * r) for q in [2 * math.pi * k / seg for k in range(seg)]])
        fs = [s.b.faces.new((rings[i][k], rings[i][(k + 1) % seg], rings[i + 1][(k + 1) % seg], rings[i + 1][k])) for i in range(len(P) - 1) for k in range(seg)] + [s.b.faces.new(rings[0][::-1]), s.b.faces.new(rings[-1])]; bmesh.ops.recalc_face_normals(s.b, faces=fs); [setattr(f, 'smooth', True) for f in fs]; s.fin(fs, m); return s
    def ball(s, c, r, m, sc=(1, 1, 1)): vs = bmesh.ops.create_uvsphere(s.b, u_segments=12, v_segments=8, radius=r)['verts']; bmesh.ops.transform(s.b, matrix=Matrix.Translation(c) @ Matrix.Diagonal((*sc, 1)), verts=vs); fs = {f for v in vs for f in v.link_faces}; [setattr(f, 'smooth', True) for f in fs]; s.fin(fs, m); return s
    def sign(s, x, y0, y1, z0, z1, m, back='Black'):       # readable from -X; seen from there +Y(blender) is on the left
        s.quad([(x, y1, z0), (x, y0, z0), (x, y0, z1), (x, y1, z1)], m); return s.quad([(x + .02, y0, z0), (x + .02, y1, z0), (x + .02, y1, z1), (x + .02, y0, z1)], back)
    def out(s, n):
        me = bpy.data.meshes.new(n); s.b.to_mesh(me); o = bpy.data.objects.new(n, me); bpy.context.collection.objects.link(o)
        for m in s.m: me.materials.append(M.setdefault(m, bpy.data.materials.new(m)))
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.ops.export_scene.gltf(filepath=f'{OUT}/{n}.glb', use_selection=True, export_materials='EXPORT', export_image_format='NONE', export_animations=False); print('PROP', n, len(me.polygons)); bpy.data.objects.remove(o)
for k in 'lr': G().sign(0, -.62, .62, .55, 1.30, f'S_chevron_{k}').box((.05, .40, .6), (.05, .06, 1.35), 'Wood').box((.05, -.40, .6), (.05, .06, 1.35), 'Wood').out(f'prop_chevron_{k}')
G().sign(0, -.20, .20, .05, 1.75, 'S_marker').box((.055, 0, .85), (.07, .40, 1.8), 'Black').out('prop_marker')
G().sign(0, -1.9, 1.9, .55, 1.95, 'S_banner').tube([(.05, -1.95, -.4), (.05, -1.95, 2.1)], .035, 'Wood').tube([(.05, 1.95, -.4), (.05, 1.95, 2.1)], .035, 'Wood').out('prop_banner')
for k in ('start', 'finish'):
    g = G().sign(-.32, -5.2, 5.2, 4.3, 5.6, f'S_gate_{k}').box((0, 0, 4.95), (.6, 10.4, 1.34), 'Black'); 
    for sd in (-1, 1): g.box((0, sd * 5.0, 2.2), (.5, .5, 5.0), 'Black').sign(-.27, sd * 5.0 - .25, sd * 5.0 + .25, .6, 3.6, 'S_marker').box((0, sd * 5.0, .1), (1.4, 1.2, .5), 'Black')
    g.out(f'prop_gate_{k}')
G().tube([(0, 0, -.3), (0, 0, 3.2)], [.03, .015], 'Alloy').quad([(0, -.02, .9), (0, -.75, .95), (0, -.70, 3.1), (0, -.02, 3.15)], 'S_flag').quad([(.01, -.75, .95), (.01, -.02, .9), (.01, -.02, 3.15), (.01, -.70, 3.1)], 'S_flag').out('prop_split_flag')
G().tube([(0, 0, -.3), (0, 0, 1.12)], [.03, .024], 'Wood', 7).out('prop_tpost')
G().tube([(0, 0, -.35), (.01, 0, 1.0)], [.075, .06], 'Wood', 8).tube([(-.05, .05, .82), (1.5, .06, .80), (3.05, .05, .83)], [.05, .045, .05], 'Wood', 7).tube([(-.05, .05, .42), (1.5, .06, .44), (3.05, .05, .41)], .045, 'Wood', 7).out('prop_fence')
JK = [('RedPart', 'Denim', 'Black'), ('Orange', 'Black', 'White'), ('BluePart', 'Denim', 'RedPart'), ('White', 'Black', 'Orange')]
for i, (jk, tr, hat) in enumerate(JK):                          # spectators, facing +X
    g = G(); up = i in (1, 3); h = 1 + .03 * (i - 1.5)
    for sd in (-1, 1):
        g.tube([(0, sd * .10, .06), (.01, sd * .10, .46), (0, sd * .085, .86)], [.055, .062, .088], tr).box((.05, sd * .10, .04), (.27, .10, .09), 'Black')
        g.tube([(0, sd * .20, 1.42), (.05, sd * .33, 1.62), (.10, sd * .26, 1.92)] if up and (sd > 0 or i == 3) else [(0, sd * .20, 1.42), (-.02, sd * .27, 1.18), (.14, sd * .20, 1.02)], [.062, .05, .038], jk)
        e = (.10, sd * .26, 1.96) if up and (sd > 0 or i == 3) else (.18, sd * .18, 1.02); g.ball(e, .045, 'Skin')
    g.tube([(0, 0, .82), (.01, 0, 1.05), (0, 0, 1.30), (0, 0, 1.46), (0, 0, 1.52)], [.150, .165, .195, .165, .06], jk, 12).tube([(0, 0, 1.48), (.01, 0, 1.58)], .05, 'Skin').ball((.02, 0, 1.67), .098, 'Skin', (1, .86, 1.18)).ball((.005, 0, 1.715), .104, hat, (1.02, .9, .82)); g.out(f'prop_person_{i}')
g = G()                                                                    # red and white tape strung between its posts
for tp in json.load(open(R + '/Build_Data/props.json'))['tapes']:
    u = 0
    for a, b in zip(tp[:-1], tp[1:]):
        a, b = Vector((a[0], -a[1], a[2] + 1.02)), Vector((b[0], -b[1], b[2] + 1.02)); L = (b - a).length; sag = random.uniform(.04, .16); tw = random.uniform(-.6, .6)
        pt = [a.lerp(b, k / 8) - Vector((0, 0, sag * 4 * (k / 8) * (1 - k / 8))) for k in range(9)]
        for k in range(8): w0, w1 = [Vector((math.sin(tw * j) * .02, math.cos(tw * j) * .02, .037)) for j in (k, k + 1)]; u1 = u + L / 8 / .6; g.quad([pt[k] - w0, pt[k + 1] - w1, pt[k + 1] + w1, pt[k] + w0], 'S_tape', ((u, 0), (u1, 0), (u1, 1), (u, 1))); u = u1
g.out('tapes')
