"""blender -b -P Tools/make_car.py : builds the Apex R4 rally hatch. Blender axes: +X forward, +Y LEFT, +Z up, metres, origin on the ground
midway between the axles. (UE import flips Y, giving X forward / Y right.)"""
import bpy, bmesh, os, math, json
import numpy as np
from mathutils import Vector, Matrix
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); OUT = os.environ.get('CAR_OUT') or os.path.join(R, 'Build_Data', 'car'); os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
AXF, AXR, TRK, WR = 1.29, -1.28, .815, .325              # axle x, half track, wheel radius
PX = 1240 / 8192                                          # livery atlas: metres -> uv ; must match make_livery.py
# atlas origins in uv (top-left based): left, right, top, front, back
AT = dict(left=(0, 0), right=(0, .23), top=(0, .46), front=(0, .76), back=(.30, .76))
def uv_of(view, p):
    x, y, z = p; u0, v0 = AT[view]
    if view == 'left': u, v = 2.15 - x, 1.5 - z           # seen from the left: nose on the left of the picture
    elif view == 'right': u, v = x + 2.1, 1.5 - z
    elif view == 'top': u, v = 2.15 - x, .97 + y
    elif view == 'front': u, v = .97 + y, 1.5 - z
    else: u, v = .97 - y, 1.5 - z
    return (u0 + u * PX, 1 - (v0 + v * PX))
MATS = {}
def mat(n):
    if n not in MATS: MATS[n] = bpy.data.materials.new(n)
    return MATS[n]
I = lambda xs, ys: (lambda x: float(np.interp(x, xs, ys)))
def sm(a, b, x): t = min(max((x - a) / (b - a), 0), 1); return t * t * (3 - 2 * t)
belt = I([-2.05, -1.75, -1.2, -.3, .5, .95, 1.35, 1.75, 2.0, 2.1], [.90, .975, 1.0, .98, .955, .935, .90, .845, .775, .74])
sill = I([-2.1, -1.9, -1.6, 1.55, 1.8, 2.1], [.34, .30, .215, .215, .20, .19])
def outline(th, n, xf, xr, w, bow_f, bow_r):
    c, s = math.cos(th), math.sin(th); X = math.copysign(abs(c) ** (2 / n), c); Y = math.copysign(abs(s) ** (2 / n), s)
    x = (xf - bow_f * Y * Y) * X if X > 0 else (xr - bow_r * Y * Y) * X
    return x, w * Y
def flare(x, z):
    """box arches: extra half width around each wheel"""
    e = 0
    for ax, f0, f1, b0, b1 in ((AXF, .56, .86, .38, .52), (AXR, .38, .54, .46, .74)):       # blistered arches that run out to the bumper corners
        d = x - ax; ex = 1 - (sm(f0, f1, d) if d > 0 else sm(b0, b1, -d)); top = 1 - sm(.715, .80, z + .10 * sm(.25, .8, abs(d))); e = max(e, ex * top * (1 if ax > 0 else 1 + .72 * (1 - sm(-.30, .15, d))))       # the tail tapers, so its arches have to stand out more to cover the tyres
    return .108 * e
def loft(rows, M, caps):
    """rows: f(th)->list of (pos, view hint) grid; returns bmesh"""
    pass
TH = np.linspace(0, 2 * math.pi, 361)[:-1]
bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); part = bm.faces.layers.int.new('part')     # part 1 lower side, 2 lower cap, 3 greenhouse, 4 roof
def lower(th, v):
    # v 0 sill .. 1 shoulder
    bulge = 1 - (2 * v - 1.05) ** 2 * .10; xf = 2.02 + .075 * (1 - sm(.35, .75, v)) - .10 * sm(.72, 1, v); xr = 1.955 + .05 * (1 - sm(.45, .62, v)) - .05 * sm(.62, 1, v)
    w = .845 * bulge + .012 * math.exp(-((v - .80) / .05) ** 2)
    x, y = outline(th, 5.2, xf, xr, w, .20, .10); z0, z1 = sill(x), belt(x); z = z0 + (z1 - z0) * v
    tuck = .05 * (1 - sm(0, .16, v)); y -= math.copysign(tuck, y) * min(abs(y) / .3, 1)
    y += math.copysign(flare(x, z), y) * sm(.45, .62, abs(y)); return Vector((x, y, z))
def cap(th, t):
    p = lower(th, 1.0); y = p.y * t; x = p.x * (1 - .02 * (1 - t)); z = belt(p.x) + .055 * (1 - t ** 2.6) * sm(2.0, 1.5, p.x) + .012 * (1 - t ** 8)
    if .9 < x < 1.9: z += .012 * math.exp(-((abs(y) - .46) / .05) ** 2)             # bonnet creases
    return Vector((x, y, z))
def green(th, v):
    xf = 1.06 + (.20 - 1.06) * v ** 1.0; xr = 1.80 + (1.36 - 1.80) * v ** 1.15; w = .80 + (.585 - .80) * v ** 1.12 + .018 * math.sin(math.pi * v)
    x, y = outline(th, 4.6, xf + .06 * math.sin(math.pi * v), xr + .03 * math.sin(math.pi * v), w, .16 * (1 - .35 * v), .10)
    zb = belt(x) - .03; zt = 1.315 + .035 * sm(-1.4, -.4, x) - .02 * sm(-.3, .3, x); return Vector((x, y, zb + (zt - zb) * v))
def roof(th, t):
    p = green(th, 1.0); tt = 1 - t; return Vector((p.x * (1 - .03 * tt), p.y * t, p.z + .035 * (1 - t ** 3) ))
def grid(f, vs, pid):
    V = [[bm.verts.new(f(th, v)) for th in TH] for v in vs]; n = len(TH)
    for a in range(len(vs) - 1):
        for b in range(n):
            q = [V[a][b], V[a][(b + 1) % n], V[a + 1][(b + 1) % n], V[a + 1][b]]
            fc = bm.faces.new(q); fc[part] = pid; fc.smooth = True
grid(lower, np.linspace(0, 1, 34), 1); grid(cap, np.r_[1, .985, .96, np.linspace(.92, 0, 16)], 2)
grid(green, np.linspace(0, 1, 18), 3); grid(roof, np.r_[1, .98, .95, np.linspace(.9, 0, 14)], 4)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0004); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
# cabin floor of the cap is hidden by the greenhouse: drop it
bmesh.ops.delete(bm, geom=[f for f in bm.faces if f[part] == 2 and -1.62 < f.calc_center_median().x < .80 and abs(f.calc_center_median().y) < .70], context='FACES')
CUTS = [(1.70, 0), (.985, 0), (.80, 0), (-.34, 0), (-1.74, 0), (1.90, 0), (.63, 2), (.70, 2), (.32, 2), (.69, 1), (-.69, 1)]
for v, a in CUTS:
    no = Vector((0, 0, 0)); no[a] = 1; co = no * v
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, dist=1e-5)
# wheel openings: cut the ring then delete inside
def arch(ax):
    N = 26; r = .405
    for k in range(N):
        a = math.pi * (k + .5) / N - .0; d = Vector((math.cos(a), 0, math.sin(a))); co = Vector((ax, 0, WR)) + d * r
        fs = [f for f in bm.faces if f[part] == 1 and abs(f.calc_center_median().x - ax) < .62 and abs(math.atan2(f.calc_center_median().z - WR, f.calc_center_median().x - ax) - a) < .12]
        g = set(fs); [g.update(f.edges) for f in fs]; [g.update(f.verts) for f in fs]
        if fs: bmesh.ops.bisect_plane(bm, geom=list(g), plane_co=co, plane_no=d, dist=1e-5)
    dead = [f for f in bm.faces if f[part] == 1 and abs((c := f.calc_center_median()).x - ax) < r and (c.z < WR and abs(c.x - ax) < r - .004 or math.hypot(c.x - ax, c.z - WR) < r * .9995) and abs(c.y) > .3]
    bmesh.ops.delete(bm, geom=dead, context='FACES')
arch(AXF); arch(AXR)
bm.normal_update()
def view_of(f):
    c = f.calc_center_median(); n = f.normal; p = f[part]
    if p in (2, 4): return 'top'
    if p == 3: return ('top' if abs(n.y) < .62 else 'left' if c.y > 0 else 'right')
    if abs(c.y) < .69 and abs(c.x) > 1.70: return 'front' if c.x > 0 else 'back'
    return 'left' if c.y > 0 else 'right'
def panel(f):
    c = f.calc_center_median(); p = f[part]
    if p == 1:
        if c.x > 1.70 and c.z < .63: return 'bumper_f'
        if c.x < -1.74 and c.z < .70: return 'bumper_r'
        if -.34 < c.x < .80 and c.z > .32: return 'door_l' if c.y > 0 else 'door_r'
        if .80 < c.x < 1.70: return 'fender_l' if c.y > 0 else 'fender_r'
    if p == 2 and .985 < c.x < 1.90 and abs(c.y) < .69: return 'bonnet'
    return 'body'
for f in bm.faces:
    vw = view_of(f)
    for l in f.loops: l[uvl].uv = uv_of(vw, l.vert.co)
PARTS = {}
for f in bm.faces: PARTS.setdefault(panel(f), set()).add(f.index if f.index >= 0 else None)
bm.faces.index_update(); names = {f.index: panel(f) for f in bm.faces}
def emit(name, b, mats, sharp=35):
    me = bpy.data.meshes.new(name); b.to_mesh(me); ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    for m in mats: me.materials.append(mat(m))
    me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(sharp)); return ob
OBJ = {}
for nm in sorted(set(names.values())):
    b = bm.copy(); b.faces.ensure_lookup_table(); bmesh.ops.delete(b, geom=[f for f in b.faces if names.get(f.index) != nm], context='FACES'); OBJ[nm] = emit(nm, b, ['CarPaint'], 42)

# ------------------------------------------------------------------ modelling helpers for bolt-on geometry
class G:
    def __init__(s): s.b = bmesh.new(); s.u = s.b.loops.layers.uv.new('UVMap'); s.m = []
    def _fin(s, fs, m, uv=None):
        if m not in s.m: s.m.append(m)
        for f in fs:
            f.material_index = s.m.index(m)
            for l in f.loops: l[s.u].uv = uv_of(uv, l.vert.co) if uv else (l.vert.co.x * .5 + .5, l.vert.co.z * .5 + l.vert.co.y * .3)
    def poly(s, pts, th, m, uv=None, axis=1, bevel=0):
        """extrude a flat polygon by thickness th along axis (symmetric)"""
        a = Vector((0, 0, 0)); a[axis] = th / 2; v0 = [s.b.verts.new(Vector(p) - a) for p in pts]; v1 = [s.b.verts.new(Vector(p) + a) for p in pts]; n = len(pts)
        fs = [s.b.faces.new(v0), s.b.faces.new(v1[::-1])] + [s.b.faces.new((v0[i], v1[i], v1[(i + 1) % n], v0[(i + 1) % n])) for i in range(n)]
        bmesh.ops.recalc_face_normals(s.b, faces=fs); s._fin(fs, m, uv); return s
    def box(s, c, d, m, rot=None, bev=0, uv=None):
        t = bmesh.ops.create_cube(s.b, size=1); vs = t['verts']; M = Matrix.Translation(c) @ (rot or Matrix.Identity(4)) @ Matrix.Diagonal((*d, 1)); bmesh.ops.transform(s.b, matrix=M, verts=vs)
        fs = list({f for v in vs for f in v.link_faces})
        if bev: r = bmesh.ops.bevel(s.b, geom=list({e for v in vs for e in v.link_edges}) + vs, offset=bev, segments=2, affect='EDGES', profile=.6); fs = list(set(r['faces']) | {f for f in fs if f.is_valid})
        s._fin(fs, m, uv); return s
    def tube(s, pts, r, m, seg=10, closed=False):
        P = [Vector(p) for p in pts]; rings = []; n = len(P); up = None
        for i, p in enumerate(P):
            d = ((P[(i + 1) % n] if closed or i < n - 1 else p) - (P[i - 1] if closed or i else p)).normalized()
            a = d.orthogonal().normalized() if up is None else (up - d * up.dot(d)).normalized(); up = a; c = d.cross(a); rr = r[i] if isinstance(r, (list, tuple)) else r
            rings.append([s.b.verts.new(p + (a * math.cos(q) + c * math.sin(q)) * rr) for q in [2 * math.pi * k / seg for k in range(seg)]])
        fs = [s.b.faces.new((rings[i][k], rings[i][(k + 1) % seg], rings[(i + 1) % n][(k + 1) % seg], rings[(i + 1) % n][k])) for i in range(n if closed else n - 1) for k in range(seg)]
        if not closed: fs += [s.b.faces.new(rings[0][::-1]), s.b.faces.new(rings[-1])]
        bmesh.ops.recalc_face_normals(s.b, faces=fs); s._fin(fs, m); return s
    def lathe(s, prof, m, c=(0, 0, 0), seg=48, axis='y', closed=True):
        """prof: (radius, offset) loop spun around axis"""
        rings = []
        for q in range(seg):
            a = 2 * math.pi * q / seg; ca, sa = math.cos(a), math.sin(a)
            rings.append([s.b.verts.new(Vector(c) + (Vector((r * ca, o, r * sa)) if axis == 'y' else Vector((o, r * ca, r * sa)))) for r, o in prof])
        n = len(prof); fs = [s.b.faces.new((rings[q][k], rings[q][(k + 1) % n], rings[(q + 1) % seg][(k + 1) % n], rings[(q + 1) % seg][k])) for q in range(seg) for k in range(n if closed else n - 1)]
        bmesh.ops.recalc_face_normals(s.b, faces=fs); s._fin(fs, m); return s
    def out(s, name, sharp=32): return emit(name, s.b, s.m, sharp)
def bent(y0, y1, n, f): return [f(y0 + (y1 - y0) * k / (n - 1)) for k in range(n)]
def join(a, b):
    bpy.ops.object.select_all(action='DESELECT'); b.select_set(True); a.select_set(True); bpy.context.view_layer.objects.active = a; bpy.ops.object.join(); return a

from mathutils.bvhtree import BVHTree
bm.faces.ensure_lookup_table(); BVH = BVHTree.FromBMesh(bm)
def sx(y, z, front): h = BVH.ray_cast(Vector((4 if front else -4, y, z)), Vector((-1 if front else 1, 0, 0))); return h[0].x if h[0] else (2.0 if front else -1.9)
def corner(sd, front, y, z):                                         # point + yaw matrix on the body corner
    h = BVH.ray_cast(Vector((4 if front else -4, sd * y, z)), Vector((-1 if front else 1, 0, 0))); return h[0], Matrix.Rotation(math.atan2(h[1].y, h[1].x), 4, 'Z')
def strip(g, m, y0, y1, zlo, zhi, front, off, nu=22, nv=5):          # patch wrapped on the nose or tail; zlo/zhi may be functions of y
    a = [[g.b.verts.new((sx(y, z, front) + (off if front else -off), y, z)) for z in np.linspace(zlo(y) if callable(zlo) else zlo, zhi(y) if callable(zhi) else zhi, nv)] for y in np.linspace(y0, y1, nu)]
    fs = [g.b.faces.new((a[i][j], a[i + 1][j], a[i + 1][j + 1], a[i][j + 1])) for i in range(nu - 1) for j in range(nv - 1)]
    for f_ in fs:
        f_.normal_update()
        if (f_.normal.x > 0) != front: f_.normal_flip()
    g._fin(fs, m)
def patch(g, m, quad, front, off, nu=14, nv=8):                     # (y,z) quad a,b,c,d projected on the nose or tail skin
    A, B, C, D = [Vector((*q, 0)) for q in quad]; a = []
    for i in range(nu):
        u = i / (nu - 1); r = []
        for j in range(nv): w = j / (nv - 1); p = A.lerp(B, u).lerp(D.lerp(C, u), w); r.append(g.b.verts.new((sx(p.x, p.y, front) + (off if front else -off), p.x, p.y)))
        a.append(r)
    fs = [g.b.faces.new((a[i][j], a[i + 1][j], a[i + 1][j + 1], a[i][j + 1])) for i in range(nu - 1) for j in range(nv - 1)]
    for f_ in fs:
        f_.normal_update()
        if (f_.normal.x > 0) != front: f_.normal_flip()
    g._fin(fs, m)
def bead(g, m, pts, front, off, r): g.tube([(sx(y, z, front) + (off if front else -off), y, z) for p, q in zip(pts[:-1], pts[1:]) for y, z in [(p[0] + (q[0] - p[0]) * k / 6, p[1] + (q[1] - p[1]) * k / 6) for k in range(6)]] + [(sx(*pts[-1], front) + (off if front else -off), *pts[-1])], r, m, 6)
# dark inner shell: what you see through gaps, arches and missing panels
g = G()
g.box((0, 0, .40), (3.3, 1.02, .34), 'Black', bev=.04).box((-.35, 0, .68), (2.5, 1.36, .36), 'Black', bev=.05).box((1.35, 0, .60), (.80, .84, .32), 'Engine', bev=.03).box((1.80, 0, .47), (.05, 1.1, .34), 'Mesh')
g.box((1.35, .12, .78), (.44, .30, .08), 'Alloy', bev=.02).tube([(1.55, -.3, .74), (1.5, 0, .80), (1.35, .33, .76)], .035, 'RedPart').box((-1.70, 0, .52), (.10, 1.2, .3), 'Black')
for ax in (AXF, AXR):
    for sd in (-1, 1):
        pass
        g.tube([(ax, sd * .52, .80), (ax, sd * .62, .40)], .045, 'RedPart').tube([(ax - .22, sd * .35, .30), (ax, sd * .66, .29), (ax + .2, sd * .35, .30)], .022, 'Alloy')
for ax in (AXF, AXR):                                                 # arch liners, upper half only
    for sd in (-1, 1):
        A = [[g.b.verts.new((ax + .412 * math.cos(q), sd * y, WR + .412 * math.sin(q))) for y in (.55, .83)] for q in np.linspace(-.05, math.pi + (.05 if ax > 0 else -.55), 25)]
        g._fin([g.b.faces.new((A[k][0], A[k][1], A[k + 1][1], A[k + 1][0])) for k in range(24)], 'Black')
OBJ['chassis'] = g.out('chassis')
# aero, bolted to the panel it moves with
g = G()                                                             # front bumper furniture
g.poly([(2.145, 0, 0), (2.11, .50, 0), (1.99, .80, 0), (1.72, .93, 0), (1.70, .5, 0), (1.70, -.5, 0), (1.72, -.93, 0), (1.99, -.80, 0), (2.11, -.50, 0)], .040, 'Carbon', axis=2); bmesh.ops.translate(g.b, verts=g.b.verts, vec=(0, 0, .180))
patch(g, 'Mesh', [(-.50, .235), (.50, .235), (.57, .53), (-.57, .53)], True, .006, 30, 10)
for k in range(11): bead(g, 'Black', [(-.45 + .09 * k, .25), (-.45 + .09 * k, .515)], True, .009, .004)
bead(g, 'Carbon', [(-.50, .235), (-.57, .53), (.57, .53), (.50, .235)], True, .010, .012)
for sd in (-1, 1):
    q = [(sd * .635, .235), (sd * .835, .25), (sd * .845, .50), (sd * .69, .53)]; patch(g, 'Mesh', q, True, .006); bead(g, 'Carbon', q + q[:1], True, .009, .009)
    patch(g, 'Mesh', [(sd * .565, .245), (sd * .600, .245), (sd * .630, .40), (sd * .598, .40)], True, .006, 4, 6)
    g.poly([(1.92, sd * .87, .20), (1.62, sd * .985, .20), (1.60, sd * .985, .36), (1.78, sd * .93, .33)], .010, 'Carbon')
patch(g, 'Carbon', [(-.40, .632), (.40, .632), (.42, .652), (-.42, .652)], True, .006, 20, 3)
OBJ['bumper_f'] = join(OBJ['bumper_f'], g.out('x'))
g = G()                                                             # rear bumper: diffuser, vents, exhaust
patch(g, 'Black', [(-.60, .345), (.60, .345), (.52, .475), (-.52, .475)], False, .007, 24, 6)
g.box((-1.90, 0, .30), (.16, 1.18, .12), 'Black', bev=.02)
for y in (-.50, -.31, -.16, .16, .31, .50): g.poly([(-1.85, y, .20), (-2.06, y, .215), (-2.06, y, .40), (-1.95, y, .43)], .010, 'Carbon')
g.lathe([(.062, -2.08), (.054, -2.08), (.050, -1.95), (.062, -1.95)], 'Alloy', (0, 0, .375), 28, axis='x').lathe([(.001, -1.97), (.052, -1.97)], 'Black', (0, 0, .375), 28, axis='x', closed=False).box((-1.985, 0, .375), (.05, .19, .16), 'Black', bev=.02)
g.box((-2.05, 0, .225), (.05, .98, .022), 'Carbon', bev=.004)
for sd in (-1, 1):
    q = [(sd * .60, .42), (sd * .84, .30), (sd * .865, .69), (sd * .655, .665)]; patch(g, 'Mesh', q, False, .006, 14, 12); bead(g, 'Carbon', q + q[:1], False, .009, .011)
    for k in range(5): z = .40 + .05 * k; bead(g, 'Carbon', [(sd * (.625 + .008 * k), z + .015), (sd * .845, z)], False, .013, .007)
    patch(g, 'RedPart', [(sd * .70, .275), (sd * .78, .275), (sd * .78, .290), (sd * .70, .290)], False, .006, 4, 2)
OBJ['bumper_r'] = join(OBJ['bumper_r'], g.out('x'))
g = G()                                                             # rear wing
def wing(xc, zc, ch, half, ang, t):
    prof = [(-.5, 0), (-.25, -.10), (.2, -.12), (.5, -.02), (.48, .03), (.15, .03), (-.25, .03), (-.48, .05)]; c, s = math.cos(ang), math.sin(ang)
    rings = [[g.b.verts.new((xc + (px * c - pz * t * s) * ch - .10 * (abs(y) / half) ** 2, y, zc + (px * s + pz * t * c) * ch + .02 * (1 - (abs(y) / half) ** 2))) for px, pz in prof] for y in np.linspace(-half, half, 17)]
    n = len(prof); fs = [g.b.faces.new((rings[a][k], rings[a][(k + 1) % n], rings[a + 1][(k + 1) % n], rings[a + 1][k])) for a in range(16) for k in range(n)] + [g.b.faces.new(rings[0]), g.b.faces.new(rings[-1][::-1])]
    bmesh.ops.recalc_face_normals(g.b, faces=fs); g._fin(fs, 'Carbon', None)
wing(-1.74, 1.375, .33, .675, .20, 1.0); wing(-1.66, 1.215, .27, .66, .12, 1.0)
for sd in (-1, 1):
    g.poly([(-1.50, sd * .68, 1.335), (-1.60, sd * .68, 1.405), (-2.04, sd * .68, 1.445), (-2.00, sd * .68, 1.23), (-1.76, sd * .68, 1.10), (-1.50, sd * .68, 1.14)], .016, 'Carbon')
    g.poly([(-1.46, sd * .69, 1.17), (-1.46, sd * .80, 1.155), (-1.74, sd * .80, 1.135), (-1.74, sd * .69, 1.15)], .012, 'Carbon', axis=2).poly([(-1.46, sd * .80, 1.24), (-1.74, sd * .80, 1.27), (-1.76, sd * .80, 1.09), (-1.48, sd * .80, 1.06)], .012, 'Carbon')
    g.poly([(-1.30, sd * .34, 1.30), (-1.58, sd * .34, 1.375), (-1.80, sd * .34, 1.38), (-1.68, sd * .34, 1.16), (-1.40, sd * .34, 1.16)], .012, 'Carbon')
OBJ['wing'] = g.out('wing')
g = G()                                                             # main body furniture: sills, scoop, antennas, flaps, lamps
for sd in (-1, 1): g.poly([(.84, sd * .78, .195), (.84, sd * .905, .195), (-.80, sd * .92, .195), (-.80, sd * .78, .195)], .022, 'Carbon', axis=2)
g.box((-.12, 0, 1.388), (.40, .44, .050), 'RedPart', Matrix.Rotation(.05, 4, 'Y'), .02).box((.079, 0, 1.383), (.006, .38, .030), 'Mesh')
for x, y, h in ((-.55, .22, .30), (-.75, -.18, .20), (-.95, .05, .05)): g.tube([(x, y, 1.37), (x - .02, y, 1.40), (x - h * .35, y, 1.40 + h)], [.012, .006, .002], 'Black', 6)
def flap(ax, sd, kick):                                              # rubber mud flap: starts tucked under the arch lip, follows it down behind the tyre and flicks back at the foot
    P = [(-.243, .640), (-.303, .583), (-.350, .515), (-.381, .440), (-.396, .360), (-.398, .285), (-.402 - kick * .12, .220), (-.411 - kick * .42, .165), (-.425 - kick, .125), (-.431 - kick * 1.25, .112), (-.434 - kick * 1.35, .106)]
    y0, y1 = .690, .926; rows = []
    for k, (dx, z) in enumerate(P):
        a, b = P[max(k - 1, 0)], P[min(k + 1, len(P) - 1)]; t = Vector((b[0] - a[0], 0, b[1] - a[1])).normalized(); nrm = Vector((t.z, 0, -t.x)); c = {len(P) - 1: .034, len(P) - 2: .014, len(P) - 3: .002}.get(k, 0)
        for o in (.0035, -.0035): rows.append([g.b.verts.new(Vector((ax + dx, sd * (y0 + c + (y1 - y0 - 2 * c) * m / 6), z)) + nrm * o - Vector((.010 * math.sin(math.pi * m / 6) * k / len(P), 0, 0))) for m in range(7)])
    A, B = rows[0::2], rows[1::2]; fs = []
    for R_ in (A, B): fs += [g.b.faces.new((R_[k][m], R_[k + 1][m], R_[k + 1][m + 1], R_[k][m + 1])) for k in range(len(P) - 1) for m in range(6)]
    for m in (0, 6): fs += [g.b.faces.new((A[k][m], A[k + 1][m], B[k + 1][m], B[k][m])) for k in range(len(P) - 1)]
    for k in (0, len(P) - 1): fs += [g.b.faces.new((A[k][m], A[k][m + 1], B[k][m + 1], B[k][m])) for m in range(6)]
    bmesh.ops.recalc_face_normals(g.b, faces=fs); g._fin(fs, 'Rubber')
OBJ['body'] = join(OBJ['body'], g.out('x'))
def lid(x, y): h = BVH.ray_cast(Vector((x, y, 3)), Vector((0, 0, -1))); return h[0].z
g = G()                                                             # bonnet: two louvred vents near the screen, pins
for sd in (-1, 1):
    pr = lambda x0, x1, y0, y1, o, m, n=6: g._fin([g.b.faces.new(q) for v in [[[g.b.verts.new((x, sd * y, lid(x, sd * y) + o)) for y in np.linspace(y0, y1, n)] for x in np.linspace(x0, x1, n)]] for q in [((v[i][j], v[i + 1][j], v[i + 1][j + 1], v[i][j + 1]) if sd > 0 else (v[i][j + 1], v[i + 1][j + 1], v[i + 1][j], v[i][j])) for i in range(n - 1) for j in range(n - 1)]], m)
    pr(1.13, 1.39, .33, .565, .007, 'Mesh')
    for k in range(6): x = 1.145 + .046 * k; g.tube([(x, sd * .34, lid(x, sd * .34) + .014), (x, sd * .46, lid(x, sd * .46) + .014), (x, sd * .555, lid(x, sd * .555) + .014)], .008, 'Carbon', 6)
    for x, y in ((1.80, .40), (1.03, .22)): g.lathe([(.024, 0), (.024, .008), (.001, .010)], 'Black', (x, 0, 0), 12, closed=False) if False else g.box((x, sd * y, lid(x, sd * y) + .006), (.05, .035, .012), 'Black', bev=.004)
OBJ['bonnet'] = join(OBJ['bonnet'], g.out('x'))
for sd, n in ((1, 'mirror_l'), (-1, 'mirror_r')):
    g = G(); g.box((.62, sd * .965, 1.075), (.12, .15, .175), 'Carbon', Matrix.Rotation(sd * .15, 4, 'Z'), .025).box((.558, sd * .965, 1.075), (.004, .12, .14), 'Chrome', Matrix.Rotation(sd * .15, 4, 'Z')).tube([(.70, sd * .78, .985), (.65, sd * .93, 1.005)], .024, 'Carbon'); OBJ[n] = g.out(n)
# wheel (axle along Y, outboard = +Y in Blender for the left side)
g = G(); T = .108; r = .205
g.lathe([(r, T * .92), (.245, T * 1.0), (.285, T * 1.03), (.308, T * .93), (.320, T * .74), (.325, T * .4), (.326, 0), (.325, -T * .4), (.320, -T * .74), (.308, -T * .93), (.285, -T * 1.03), (.245, -T), (r, -T * .92)], 'Tyre', seg=72)
for k in range(30):                                                  # gravel tread blocks
    a = 2 * math.pi * k / 30
    for y, da, w in ((-.078, .0, .042), (-.026, .10, .040), (.026, .0, .040), (.078, .10, .042)):
        M = Matrix.Rotation(-(a + da), 4, 'Y') @ Matrix.Translation((.3235, y, 0)); t = bmesh.ops.create_cube(g.b, size=1)['verts']; bmesh.ops.transform(g.b, matrix=M @ Matrix.Rotation(.25 if y > 0 else -.25, 4, 'X') @ Matrix.Diagonal((.018, w, .044, 1)), verts=t); g._fin(list({f for v in t for f in v.link_faces}), 'Tyre')
g.lathe([(.212, .100), (.205, .108), (.196, .098), (.190, .05), (.185, -.09), (.205, -.105), (.210, -.095), (.200, .04)], 'Rim', seg=64)
for k in range(12):
    a = 2 * math.pi * k / 12; M = Matrix.Rotation(-a, 4, 'Y')
    pts = [(.045, .030), (.196, .092), (.196, .070), (.045, .006)]; hw = [.013, .0085, .0085, .013]
    v0 = [g.b.verts.new(M @ Vector((p, o, -h))) for (p, o), h in zip(pts, hw)]; v1 = [g.b.verts.new(M @ Vector((p, o, h))) for (p, o), h in zip(pts, hw)]
    fs = [g.b.faces.new(v0), g.b.faces.new(v1[::-1])] + [g.b.faces.new((v0[i], v1[i], v1[(i + 1) % 4], v0[(i + 1) % 4])) for i in range(4)]; bmesh.ops.recalc_face_normals(g.b, faces=fs); g._fin(fs, 'Rim')
g.lathe([(.001, .040), (.030, .040), (.052, .034), (.058, .020), (.058, 0), (.001, 0)], 'Rim', seg=32, closed=False)
for k in range(5): a = 2 * math.pi * k / 5; g.lathe([(.001, .046), (.008, .046), (.009, .03)], 'Alloy', (.036 * math.cos(a), 0, .036 * math.sin(a)), 8, closed=False)
OBJ['wheel'] = g.out('wheel')
g = G(); g.lathe([(.075, -.02), (.160, -.02), (.160, .004), (.075, .004)], 'Disc', seg=48).box((.0, -.008, .135), (.13, .07, .06), 'RedPart', bev=.01); OBJ['brake'] = g.out('brake')
# lamps wrapped on the skin
g = G()
for sd in (-1, 1):
    q = [(sd * .40, .655), (sd * .735, .605), (sd * .815, .765), (sd * .70, .790)]; patch(g, 'LampHousing', q, True, .005, 18, 10); bead(g, 'Black', q + q[:1], True, .006, .006)
    patch(g, 'Chrome', [(sd * .54, .650), (sd * .725, .625), (sd * .785, .745), (sd * .68, .762)], True, .008, 10, 6)
    for (y, z) in ((.605, .682), (.700, .690)): patch(g, 'HeadLamp', [(sd * (y - .036), z - .030), (sd * (y + .036), z - .034), (sd * (y + .040), z + .034), (sd * (y - .022), z + .032)], True, .012, 6, 5)
    bead(g, 'HeadLamp', [(sd * .425, .660), (sd * .728, .616), (sd * .800, .752)], True, .010, .0055)
    q = [(sd * .44, .765), (sd * .755, .735), (sd * .765, .858), (sd * .44, .880)]; patch(g, 'LampHousing', q, False, .006, 16, 8)
    for o in (0, .020): bead(g, 'TailLamp', [(sd * .46, .866 - o), (sd * (.752 - o), .846 - o), (sd * (.742 - o), .752 + o), (sd * .56, .772 + o)], False, .011, .0085)
strip(g, 'Black', -.46, .46, lambda y: .80 + .035 * math.cos(y * 6.8), .882, False, .007, 30, 5)
lamps = g.out('x')
lamps.name = 'lamps'; OBJ['lamps'] = lamps

# ------------------------------------------------------------------ cockpit, laid out for an eye at x -.42 y .36 z 1.09 (see references: wheel top at 63 %, dash line at 60 % of the frame)
def quad(g, pts, m, uv=((0, 0), (1, 0), (1, 1), (0, 1))):
    f = g.b.faces.new([g.b.verts.new(p) for p in pts]); g._fin([f], m)
    for l, u in zip(f.loops, uv): l[g.u].uv = u
def sheet(g, rows, m, flip=None):
    """smooth surface through rows of points"""
    vs = [[g.b.verts.new(p) for p in r] for r in rows]; fs = [g.b.faces.new((vs[a][k], vs[a + 1][k], vs[a + 1][k + 1], vs[a][k + 1])) for a in range(len(vs) - 1) for k in range(len(vs[0]) - 1)]
    bmesh.ops.recalc_face_normals(g.b, faces=fs)
    if flip is not None and sum((f.normal.dot(Vector(flip)) for f in fs)) < 0: bmesh.ops.reverse_faces(g.b, faces=fs)
    g._fin(fs, m)
def spline(P, n):
    P = np.array(P, float); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); out = []
    for s in np.linspace(0, len(P) - 1 - 1e-6, n):
        i = int(s); u = s - i; a, b, c, d = Q[i:i + 4]; out.append(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3))
    return np.array(out)
def screw(g, p, n, r=.0065, m='Alloy'):
    n = Vector(n).normalized(); M = n.to_track_quat('X', 'Z').to_matrix(); pr = [(.0001, .004), (r * .75, .004), (r, .0015), (r, 0)]; rg = [[g.b.verts.new(Vector(p) + M @ Vector((o, q * math.cos(a), q * math.sin(a)))) for q, o in pr] for a in [2 * math.pi * k / 10 for k in range(10)]]
    fs = [g.b.faces.new((rg[a][k], rg[a][k + 1], rg[(a + 1) % 10][k + 1], rg[(a + 1) % 10][k])) for a in range(10) for k in range(3)]; bmesh.ops.recalc_face_normals(g.b, faces=fs); g._fin(fs, m)
g = G(); EY = .36
# dash skin: flat dusty shelf, rounded brow, soft face falling into the foot well; a pad swells in front of the co-driver
prof = spline([(1.06, .880), (.86, .908), (.66, .932), (.52, .936), (.455, .915), (.432, .875), (.440, .825), (.475, .770), (.530, .715), (.545, .60)], 40)
def dashp(y, k):
    x, z = prof[k]; e = abs(y) / .75; low = sm(0, 40, k); x += .05 * e ** 4; pad = sm(-.02, -.16, y) * sm(-.74, -.60, y); bul = math.exp(-((k - 19) / 7.) ** 2); x -= .030 * pad * bul; z += .006 * pad * math.exp(-((k - 13) / 5.) ** 2) - .012 * e ** 3
    dr = sm(.17, .0, abs(y - EY)); x += .05 * dr * sm(14, 22, k); return (x, y, z)                       # hollow behind the wheel
sheet(g, [[dashp(y, k) for k in range(40)] for y in np.linspace(-.75, .75, 91)], 'Trim', (-.5, 0, 1))
sheet(g, [[(x, y, z - .012 * (abs(y) / .75) ** 2) for y in np.linspace(-.80, .80, 21)] for x, z in ((1.05, .876), (1.12, .898), (1.24, .905), (1.5, .86))], 'Black', (0, 0, 1))      # cowl under the wipers
g.tube([Vector(dashp(y, 25)) + Vector((-.002, 0, 0)) for y in np.linspace(-.66, -.08, 24)], .0022, 'Black', 6)                                                          # seam of the pad
# binnacle: arched hood with a thick rolled lip
def arch_(x, r, h, zb, n=33, p=.72): return [(x, EY + r * math.copysign(abs(math.cos(a)) ** p, math.cos(a)), zb + h * math.sin(a) ** p) for a in np.linspace(0, math.pi, n)]
sheet(g, [arch_(.350, .163, .118, .862), arch_(.346, .170, .126, .860), arch_(.356, .177, .133, .858), arch_(.45, .184, .130, .862), arch_(.60, .190, .110, .866), arch_(.78, .196, .060, .872)], 'Trim', (0, 0, 1))
sheet(g, [arch_(.350, .163, .118, .862), arch_(.44, .150, .108, .862)], 'Black', (0, 0, -1)); g.tube([p for p in arch_(.349, .1665, .122, .861)], .0048, 'Trim', 8)
g.box((.452, EY, .868), (.012, .27, .15), 'Black', Matrix.Rotation(.16, 4, 'Y')).box((.436, EY, .884), (.014, .212, .106), 'Black', Matrix.Rotation(.16, 4, 'Y'), .008)
for sd in (-1, 1): g.lathe([(.001, -.012), (.0075, -.012), (.009, 0)], 'BluePart' if sd > 0 else 'RedPart', (.432, EY + sd * .128, .872), 12, axis='x', closed=False)
# oval side vents with louvres, one at each end, slim defroster slots on the shelf
for yc in (.595, -.60):
    ov = lambda sc, x: [(x, yc + .098 * sc * math.copysign(abs(math.cos(a)) ** .62, math.cos(a)), .852 + .043 * sc * math.copysign(abs(math.sin(a)) ** .72, math.sin(a))) for a in np.linspace(0, 2 * math.pi, 45)]
    sheet(g, [ov(1.24, .470), ov(1.20, .432), ov(1.10, .416), ov(1.0, .420), ov(.94, .446), ov(.90, .50)], 'Trim', (-1, 0, 0)); sheet(g, [ov(.92, .492), ov(.01, .492)], 'Black', (-1, 0, 0)); g.tube(ov(1.02, .419)[:-1], .0035, 'Chrome2', 8, closed=True)
    for k in range(4): zz = .826 + k * .0175; hw = .088 * (1 - ((zz - .852) / .043) ** 2) ** .4; g.box((.438, yc, zz), (.030, 2 * hw, .0045), 'Black', Matrix.Rotation(.35, 4, 'Y'), .0012)
    g.box((.428, yc, .852), (.012, .007, .066), 'Black', bev=.002)
for y0, y1 in ((.50, .70), (-.70, -.50)):
    for k in range(9): y = y0 + (y1 - y0) * k / 8; g.box((.72 + .02 * abs(k - 4) * 0, y, .926), (.075, .010, .003), 'Black', Matrix.Rotation(.5 * (1 if y > 0 else -1), 4, 'Z'))
# centre stack: carbon plate, switches, dials
g.box((.452, .055, .775), (.05, .20, .20), 'Carbon', Matrix.Rotation(-.18, 4, 'Y'), .012); g.box((.30, -.02, .55), (.40, .20, .28), 'Carbon', bev=.02)
for r_ in range(3):
    for c_ in range(3): y, z = .115 - c_ * .058, .835 - r_ * .052; g.lathe([(.001, -.020), (.010, -.020), (.012, -.002), (.017, -.002), (.017, .004)], ['Black', 'RedPart', 'Alloy', 'BluePart'][(r_ * 2 + c_) % 4], (.424 + r_ * .009, y, z), 16, axis='x', closed=False)
# co-driver display on a bracket by the far pillar, and the switch panel under it
rz = Matrix.Rotation(.30, 4, 'Z'); g.box((.70, -.565, .995), (.030, .185, .128), 'Black', rz, .010).tube([(.72, -.57, .94), (.74, -.58, .90)], .012, 'Black', 8)
ax, up_ = Vector((-math.sin(.30), math.cos(.30), 0)), Vector((0, 0, 1)); fc = Vector((.70, -.565, .995)) + Vector((-math.cos(.30), -math.sin(.30), 0)) * .0158; quad(g, [fc + ax * .083 - up_ * .055, fc - ax * .083 - up_ * .055, fc - ax * .083 + up_ * .055, fc + ax * .083 + up_ * .055], 'DashScreen', ((0, 0), (1, 0), (1, .48), (0, .48)))
nx = Vector((-math.cos(.16), 0, math.sin(.16))); fc = Vector((.436, EY, .884)) + nx * .0078; uz = Vector((math.sin(.16), 0, math.cos(.16))); quad(g, [fc + Vector((0, .098, 0)) - uz * .046, fc - Vector((0, .098, 0)) - uz * .046, fc - Vector((0, .098, 0)) + uz * .046, fc + Vector((0, .098, 0)) + uz * .046], 'DashScreen', ((0, .52), (1, .52), (1, 1), (0, 1)))
# windscreen surround: broad dark pillars and header with rows of screws, white cage in front of them
for sd in (-1, 1):
    pa = spline([(1.09, sd * .715, .885), (.86, sd * .690, 1.010), (.58, sd * .640, 1.165), (.30, sd * .575, 1.300), (.18, sd * .545, 1.350)], 26); inn = [Vector(p) + Vector((-.012, -sd * .030, -.022)) for p in pa]; mid = [Vector(p) + Vector((-.030, -sd * .004, -.030)) for p in pa]; ou = [Vector(p) + Vector((-.034, sd * .085, -.045)) for p in pa]
    sheet(g, [[Vector(p) + Vector((.02, -sd * .028, .012)) for p in pa], inn, mid, ou], 'Trim', (-1, -sd * .6, -.2))
    for k in range(2, 25, 3): screw(g, Vector(mid[k]).lerp(ou[k], .22), (-1, -sd * .35, -.45), .0062)
    # door: sill, card, gusset by the dash, window frame
    g.poly([(1.02, sd * .765, .25), (1.02, sd * .765, .895), (.40, sd * .765, .925), (-.95, sd * .765, .950), (-.95, sd * .765, .25)], .03, 'Trim'); g.tube([(1.0, sd * .750, .900), (.40, sd * .750, .930), (-.95, sd * .750, .955)], .017, 'Rubber', 10)
    g.poly([(.72, sd * .742, .895), (.24, sd * .742, .925), (.40, sd * .742, .70), (.70, sd * .742, .66)], .010, 'Trim'); [screw(g, (x, sd * .736, z), (0, -sd, 0), .0075) for x, z in ((.30, .895), (.42, .74), (.52, .905), (.66, .70), (.36, .82), (.62, .80))]
    g.tube([(-.36, sd * .75, .95), (-.36, sd * .60, 1.33)], .035, 'Trim', 8)
    c_ = spline([(.30, sd * .690, .35), (.265, sd * .700, .70), (.225, sd * .705, .885), (.165, sd * .700, .995), (.02, sd * .665, 1.165), (-.12, sd * .615, 1.290), (-.36, sd * .575, 1.335), (-.80, sd * .570, 1.320), (-.90, sd * .600, .4)], 60) if sd > 0 else spline([(.60, sd * .690, .35), (.62, sd * .700, .80), (.60, sd * .695, .925), (.46, sd * .670, 1.080), (.20, sd * .610, 1.265), (.02, sd * .580, 1.325), (-.36, sd * .575, 1.335), (-.80, sd * .570, 1.320), (-.90, sd * .600, .4)], 60)
    g.tube([tuple(p) for p in c_], .0225, 'Cage', 18); g.tube([(.245, sd * .690, .86), (-.86, sd * .640, .52)], .020, 'Cage', 14).tube([(.27, sd * .690, .52), (-.86, sd * .640, .90)], .020, 'Cage', 14)
    k = 14 if sd > 0 else 13; g.tube([tuple(c_[q]) for q in (k - 1, k, k + 1)], .0265, 'Suede', 16)       # taped joint
g.tube([(-.12, .605, 1.300), (-.10, 0, 1.345), (.02, -.580, 1.325)], .0225, 'Cage', 16).tube([(-.80, -.57, 1.32), (-.80, .57, 1.32)], .0225, 'Cage', 14).tube([(-.80, -.57, 1.32), (-.90, .57, .5)], .021, 'Cage', 12)
hd = [[(x, y, z - .07 * (abs(y) / .60) ** 3) for y in np.linspace(-.62, .62, 25)] for x, z in ((.27, 1.378), (.250, 1.356), (.20, 1.358), (.05, 1.392), (-.4, 1.402), (-1.2, 1.37))]; sheet(g, hd, 'Trim', (0, 0, -1))
[screw(g, (.225, y, 1.355 - .07 * (abs(y) / .60) ** 3), (-.3, 0, -1), .006) for y in np.linspace(-.5, .5, 11)]
g.box((-.05, 0, .25), (1.9, 1.5, .03), 'Black'); g.box((-1.05, 0, .75), (.04, 1.4, .9), 'Black')
# mirror: long rounded housing
def oval(x, hw, hh, p=.34, n=49): return [(x, .305 + hw * math.copysign(abs(math.cos(a)) ** p, math.cos(a)), 1.278 + hh * math.copysign(abs(math.sin(a)) ** p, math.sin(a))) for a in np.linspace(0, 2 * math.pi, n)]
sheet(g, [oval(.2205, .096, .0290), oval(.2170, .100, .0325), oval(.2230, .1045, .0365), oval(.236, .102, .035), oval(.256, .070, .022), oval(.258, .001, .001)], 'Black', (1, 0, 0)); g.tube([(.25, .30, 1.285), (.235, .29, 1.335)], .009, 'Black', 10)
for y, a in ((.44, .35), (-.18, .35)): g.tube([(1.075, y - .02, .915), (1.030, y - .26, .945), (1.000, y - .56, .962)], [.012, .009, .006], 'Black', 6)
# seats' shoulder and belts are behind the eye, so the mirror sees only the cage
OBJ['cockpit'] = g.out('cockpit', 50)
g = G(); mg = oval(.2212, .0965, .0295)[:-1]; f = g.b.faces.new([g.b.verts.new(p) for p in mg]); f.normal_update(); (f.normal_flip() if f.normal.x > 0 else None); g._fin([f], 'Mirror'); OBJ['mirror_glass'] = g.out('mirror_glass')
# ---- steering wheel in its own frame: rim in the YZ plane, driver at -X
g = G(); RIM = .172; rimp = lambda a: (0, RIM * math.sin(a) * 1.02, RIM * math.cos(a) * (1 if math.cos(a) > -.55 else 1 - .16 * sm(-.55, -1, math.cos(a))))
g.tube([rimp(a) for a in np.linspace(0, 2 * math.pi, 97)[:-1]], .0178, 'Suede', 18, closed=True)
for a in (.0, .62, -.62, 1.95, -1.95): p, q = Vector(rimp(a - .010)), Vector(rimp(a + .010)); g.tube([p, q], .0186, 'Stitch' if a else 'Black', 18)
pl = lambda x, sc=1.: [(x, y * sc, z) for y, z in ((-.034, .056), (-.052, .066), (-.112, .074), (-.128, .062), (-.130, .020), (-.122, -.020), (-.108, -.105), (-.085, -.140), (.085, -.140), (.108, -.105), (.122, -.020), (.130, .020), (.128, .062), (.112, .074), (.052, .066), (.034, .056))]
g.poly(pl(.004), .016, 'Carbon', axis=0); g.tube([(-.005, p[1], p[2]) for p in pl(0)], .0028, 'Black', 6, closed=True)
for sd in (-1, 1): g.poly([(.012, sd * .10, .040), (.012, sd * .166, .048), (.012, sd * .168, -.002), (.012, sd * .10, -.040)], .012, 'Carbon', axis=0); g.poly([(.045, sd * .070, .065), (.045, sd * .112, .118), (.045, sd * .134, .122), (.045, sd * .142, .060), (.045, sd * .118, .030)], .006, 'Black', axis=0)      # shift paddles
rp = lambda x, w, h, r=.018, cz=-.024: [(x, sx_ * (w - r) + r * math.cos(a), cz + sz * (h - r) + r * math.sin(a)) for sx_, sz, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for a in [math.radians(a0 + 15 * k) for k in range(7)]]
sheet(g, [rp(-.004, .066, .070) + rp(-.004, .066, .070)[:1], rp(-.018, .063, .067) + rp(-.018, .063, .067)[:1], rp(-.024, .056, .060) + rp(-.024, .056, .060)[:1], rp(-.026, .020, .020, .01) + rp(-.026, .020, .020, .01)[:1], rp(-.026, .0011, .0011, .001) + rp(-.026, .0011, .0011, .001)[:1]], 'Trim', (-1, 0, 0))
quad(g, [(-.0268, .040, -.046), (-.0268, -.040, -.046), (-.0268, -.040, -.002), (-.0268, .040, -.002)], 'S_badge'); [screw(g, (-.0245, y, z), (-1, 0, 0), .004) for y in (-.050, .050) for z in (-.078, .028)]
for y, z, m in ((.098, .066, 'RedPart'), (.112, .044, 'RedPart'), (-.098, .062, 'RedPart'), (-.114, .036, 'BluePart'), (.066, .054, 'Alloy'), (-.074, .056, 'Alloy'), (.085, -.120, 'Alloy'), (-.085, -.120, 'Alloy'), (0, -.112, 'RedPart')): g.lathe([(.001, -.013), (.0062, -.013), (.0072, -.010), (.0072, -.006), (.0095, -.006), (.0095, .002)], m, (-.002, y, z), 16, axis='x', closed=False)
for y, z, m in ((.088, .040, 'RedPart'), (.098, .004, 'BluePart'), (-.088, .034, 'RedPart'), (-.098, -.006, 'White'), (.093, -.046, 'White'), (-.093, -.052, 'BluePart'), (.083, -.088, 'RedPart'), (-.083, -.090, 'White')):
    g.lathe([(.0135, -.0055), (.0158, -.0055), (.0158, .002), (.0135, .002)], m, (-.002, y, z), 24, axis='x'); g.lathe([(.001, -.019), (.0088, -.019), (.0102, -.015), (.0106, -.004), (.013, -.004)], 'Black', (-.002, y, z), 18, axis='x', closed=False); g.box((-.0215, y + .004, z + .004), (.002, .002, .010), 'White', Matrix.Rotation(.8, 4, 'X'))
g.lathe([(.034, .0), (.034, .10), (.03, .10), (.03, 0)], 'Black', (0, 0, 0), 20, axis='x'); OBJ['steering'] = g.out('steering', 40)
# ---- gloved hands at nine and three: metaballs, remeshed; planar UV seen from the driver's eye carries the painted glove
for sd, nm in ((1, 'hand_l'), (-1, 'hand_r')):
    mb = bpy.data.metaballs.new(nm); mb.resolution = .0032; mb.render_resolution = .0032; mb.threshold = .35; mo = bpy.data.objects.new(nm + '_m', mb); bpy.context.collection.objects.link(mo)
    def cap_(a, b, ra, rb, n=7):
        for k in range(n + 1): t = k / n; e = mb.elements.new(); e.co = Vector(a).lerp(Vector(b), t); e.radius = (ra + (rb - ra) * t) * 1.75
    y, z = sd * .1755, .022; o = lambda dx, dy, dz: (dx, y + sd * dy, z + dz)
    for k, (ln, r_) in enumerate(((.0, .0112), (.003, .0118), (.002, .0114), (-.003, .0102))):              # knuckle, over the outside of the rim, tips curl back on the far side
        zz = .043 - k * .0235; cap_(o(-.020, .026 + ln, zz), o(.012, .032 + ln, zz + .004), r_ * 1.12, r_, 5); cap_(o(.012, .032 + ln, zz + .004), o(.034, .010, zz + .004), r_, r_ * .92, 4); cap_(o(.034, .010, zz + .004), o(.030, -.014, zz + .002), r_ * .92, r_ * .85, 3)
        cap_(o(-.024, .024 + ln, zz), o(-.050, .022, -.040), r_ * 1.05, .0155, 6)                             # back of the hand
    cap_(o(-.040, .004, -.030), o(-.034, -.012, .012), .0165, .0145, 5); cap_(o(-.034, -.012, .012), o(-.022, -.040, .040), .0140, .0112, 5); cap_(o(-.022, -.040, .040), o(-.014, -.058, .042), .0112, .0095, 3)        # thumb hooked over the spoke
    cap_(o(-.046, .010, -.024), o(-.074, .024, -.082), .0225, .0230, 6); cap_(o(-.074, .024, -.082), o(-.110, .036, -.130), .0250, .0300, 5); cap_(o(-.110, .036, -.130), o(-.34, .095, -.36), .0310, .0450, 14)
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(mo.evaluated_get(dg)); ob = bpy.data.objects.new(nm, me); bpy.context.collection.objects.link(ob); bpy.data.objects.remove(mo)
    me.materials.clear(); me.materials.append(mat('S_glove_l' if sd > 0 else 'S_glove')); uvl_ = me.uv_layers.new(name='UVMap'); me.shade_smooth()
    for lp in me.loops: c = me.vertices[lp.vertex_index].co; uvl_.data[lp.index].uv = (((sd * c.y) - .06) / .26, (c.z + .36) / .46)
    OBJ[nm] = ob
# collision hulls: one mesh with loose convex pieces
g = G()
def hull(pts):
    vs = [g.b.verts.new(p) for p in pts]; r_ = bmesh.ops.convex_hull(g.b, input=vs); g._fin([f for f in r_['geom'] if isinstance(f, bmesh.types.BMFace)], 'Black')
hull([(x, sd * y, z) for sd in (-1, 1) for x, y, z in ((2.10, .50, .24), (2.10, .50, .60), (1.95, .80, .24), (1.90, .80, .72), (.95, .87, .95), (-1.75, .84, .97), (-1.95, .78, .80), (-2.02, .62, .34), (-1.85, .85, .32), (1.6, .90, .30), (1.2, .70, .19), (-1.2, .70, .19), (-.9, .93, .30), (.9, .93, .30))])
hull([(x, sd * y, z) for sd in (-1, 1) for x, y, z in ((.98, .72, .90), (.22, .54, 1.33), (-.4, .55, 1.39), (-1.30, .52, 1.36), (-1.85, .70, .95))])
OBJ['collision'] = g.out('collision')
# mud flaps: placed by hand in Art/mudflaps.blend if that file exists (Tools/flap_edit.py makes it), else where flap() puts them
HAND = os.path.join(R, 'Art', 'mudflaps.blend')
if os.path.exists(HAND) and not os.environ.get('FLAPS_AUTO'):
    with bpy.data.libraries.load(HAND) as (src, dst): dst.objects = [n for n in src.objects if n.lower().startswith('flap')]
    got = [o for o in dst.objects if o and o.type == 'MESH']; assert got, 'no flap objects in Art/mudflaps.blend'
    for o in dst.objects: bpy.context.collection.objects.link(o)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); flaps = []
    for o in got:                                                    # bake position, scale and mirroring
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_world); me.materials.clear(); me.materials.append(mat('Rubber')); me.polygons.foreach_set('material_index', [0] * len(me.polygons))
        b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free(); n = bpy.data.objects.new('x', me); bpy.context.collection.objects.link(n); flaps.append(n)
        print('FLAP by hand', o.name, [round(c, 3) for v in (min(p.co[i] for p in me.vertices) for i in range(3)) for c in (v,)], len(me.vertices))
    for o in list(dst.objects): bpy.data.objects.remove(o)
else:
    flaps = []
    for nm, ax, k in (('flap_front', AXF, .018), ('flap_rear', AXR, .034)):
        for sd in (1, -1): g = G(); flap(ax, sd, k); flaps.append(g.out(f"{nm}_{'l' if sd > 0 else 'r'}"))
if os.environ.get('FLAPS_AUTO'): bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/car_open.blend')
for o in flaps: OBJ['body'] = join(OBJ['body'], o)
bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/car.blend')
for n, o in OBJ.items():
    bpy.ops.object.select_all(action='DESELECT'); o.name = n; o.data.name = n; o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.gltf(filepath=f'{OUT}/{n}.glb', use_selection=True, export_materials='EXPORT', export_image_format='NONE', export_animations=False, export_yup=True)
    print('CAR', n, len(o.data.vertices), len(o.data.polygons), [round(x, 2) for x in o.dimensions], [m.name for m in o.data.materials])
