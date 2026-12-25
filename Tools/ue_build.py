"""Runs inside the editor (Tools/world.sh). Imports everything in Build_Data and assembles /Game/Maps/RidgeClimb.
Env RALLY_STEPS picks steps: tex,mesh,mat,level (default all)."""
import unreal as U, os, json, glob, math
P = U.Paths.convert_relative_path_to_full(U.Paths.project_dir()); D = P + 'Build_Data/'; STEPS = os.environ.get('RALLY_STEPS', 'tex,mesh,audio,mat,level').split(',')
EAL, ME, AT = U.EditorAssetLibrary, U.MaterialEditingLibrary, U.AssetToolsHelpers.get_asset_tools(); C = lambda n: getattr(U, 'MaterialExpression' + n)
log = lambda *a: U.log('BUILD ' + ' '.join(map(str, a)))
def load(p): return EAL.load_asset(p) if EAL.does_asset_exist(p) else None
def imp(files, dest):
    ts = []
    for f in files: t = U.AssetImportTask(); t.filename = f; t.destination_path = dest; t.destination_name = os.path.splitext(os.path.basename(f))[0]; t.automated = True; t.replace_existing = True; t.save = False; ts.append(t)
    AT.import_asset_tasks(ts); return ts
def new(name, path, cls, fac):
    if EAL.does_asset_exist(f'{path}/{name}'): EAL.delete_asset(f'{path}/{name}')
    return AT.create_asset(name, path, cls, fac)
# ------------------------------------------------------------------ textures, audio
if 'tex' in STEPS:
    imp(sorted(glob.glob(D + 'tex/*.png')), '/Game/Tex')
    for a in EAL.list_assets('/Game/Tex'):
        t = EAL.load_asset(a); n = t.get_name()
        if n.endswith('_N'): t.set_editor_property('compression_settings', U.TextureCompressionSettings.TC_NORMALMAP); t.set_editor_property('srgb', False)
        elif n in ('T_noise', 'T_livery_mask'): t.set_editor_property('compression_settings', U.TextureCompressionSettings.TC_MASKS); t.set_editor_property('srgb', False)
        elif n.startswith('T_imp_') and n.endswith('_O'): t.set_editor_property('compression_settings', U.TextureCompressionSettings.TC_BC7); t.set_editor_property('srgb', False)
        else: t.set_editor_property('compression_settings', U.TextureCompressionSettings.TC_BC7 if n.startswith(('T_livery', 'S_')) else U.TextureCompressionSettings.TC_DEFAULT)
        t.set_editor_property('virtual_texture_streaming', False)
        if not n.startswith('T_imp_') and any(k in n for k in ('twig', 'grass_medium', 'fern', 'shrub', 'nettle', 'celandine')) and n.endswith('_D'): t.set_editor_property('do_scale_mips_for_alpha_coverage', True); t.set_editor_property('alpha_coverage_thresholds', U.Vector4(0, 0, 0, .4))
        if n.startswith('T_imp_'): t.set_editor_property('do_scale_mips_for_alpha_coverage', False)
    imp([P + 'SourceAssets/hdri/sky_8k.hdr'], '/Game/Sky'); s = load('/Game/Sky/sky_8k'); log('sky', s.get_class().get_name()); s.set_editor_property('max_texture_size', 2048)
    if hasattr(s, 'mip_gen_settings'): pass
if 'audio' in STEPS: imp(sorted(glob.glob(D + 'voice/*.wav')), '/Game/Audio')
EAL.save_directory("/Game", only_if_is_dirty=True, recursive=True)
# ------------------------------------------------------------------ meshes
NAN = lambda n: True      # the tapes too: as one plain mesh spanning the stage they overflowed the shadow queue at start-up
def import_meshes(files, dest, car):
    EAL.make_directory(dest)
    for t in imp(files, dest + '/_in'):
        n = t.destination_name; got = [str(x) for x in t.get_editor_property('imported_object_paths')]; sm = [x for x in got if isinstance(EAL.load_asset(x), U.StaticMesh)]
        if not sm: sm = [x for x in EAL.list_assets(dest + '/_in') if x.split('.')[-1] == n and isinstance(EAL.load_asset(x), U.StaticMesh)]
        if not sm: log('NO MESH', n, got); continue
        if EAL.does_asset_exist(f'{dest}/{n}'): EAL.delete_asset(f'{dest}/{n}')
        EAL.duplicate_asset(sm[0], f'{dest}/{n}'); m = load(f'{dest}/{n}'); fol = n in ('fir_a', 'fir_b', 'fir_c', 'fir_d', 'fir_a_lo', 'fir_b_lo', 'fir_c_lo', 'fir_d_lo', 'fir_a_mid', 'fir_b_mid', 'fir_c_mid', 'fir_d_mid', 'fern', 'shrub_a', 'shrub_b', 'nettle', 'flower', 'grass_a', 'grass_b', 'grass_c')
        U.RallyBuild.setup_mesh(m, (not car) and NAN(n), fol, car, 1.0); b = m.get_bounding_box(); log('mesh', n, [round(x) for x in (b.min.x, b.max.x, b.min.y, b.max.y, b.min.z, b.max.z)], [str(s.material_slot_name) for s in m.static_materials])
if 'mesh' in STEPS:
    import_meshes(sorted(glob.glob(D + 'meshes/*.glb')), '/Game/Nature', False); import_meshes(sorted(glob.glob(D + 'car/*.glb')), '/Game/Car', True)
    U.RallyBuild.make_convex_collision(load('/Game/Car/collision'))
    for n, r, h in (('fir_a', 26, 900), ('fir_b', 22, 800), ('fir_c', 22, 800), ('stump', 40, 90), ('log', 15, 30)): U.RallyBuild.make_capsule_collision(load('/Game/Nature/' + n), r, h) if n != 'log' else U.RallyBuild.make_hull_collision(load('/Game/Nature/log'))
    for n in ('rock_m', 'boulder', 'cliff_a', 'cliff_b', 'cliff_c'): U.RallyBuild.make_hull_collision(load('/Game/Nature/' + n))
EAL.save_directory("/Game", only_if_is_dirty=True, recursive=True)
# ------------------------------------------------------------------ materials
class Mat:
    """tiny node-graph DSL"""
    def __init__(s, name, path, **kw):
        s.m = new(name, path, U.Material, U.MaterialFactoryNew()); [s.m.set_editor_property(k, v) for k, v in kw.items()]
    def n(s, cls, ins=(), **kw):
        e = ME.create_material_expression(s.m, C(cls)); [e.set_editor_property(k, v) for k, v in kw.items()]
        for pin, src in (ins.items() if isinstance(ins, dict) else zip(('A', 'B', 'Alpha'), ins)): s.link(src, e, pin)
        return e
    def link(s, src, e, pin):
        if isinstance(src, (int, float)): src = s.n('Constant', r=float(src))
        if isinstance(src, (list,)): src = s.n('Constant3Vector', constant=U.LinearColor(*src, 1))
        o, out = src if isinstance(src, tuple) else (src, '')
        if not ME.connect_material_expressions(o, out, e, pin): log('LINK FAIL', s.m.get_name(), type(o).__name__, out, type(e).__name__, pin)
    def mul(s, a, b): return s.n('Multiply', (a, b))
    def add(s, a, b): return s.n('Add', (a, b))
    def sub(s, a, b): return s.n('Subtract', (a, b))
    def lerp(s, a, b, t): return s.n('LinearInterpolate', (a, b, t))
    def sat(s, a): return s.n('Saturate', {'': a})
    def pw(s, a, e): return s.n('Power', {'Base': a, 'Exp': e})
    def mask(s, a, ch): return s.n('ComponentMask', {'': a}, **{k: k in ch for k in 'rgba'})
    def tex(s, t, uv=None, param=None, normal=False, linear=False):
        kw = dict(texture=t) if t else {}; e = s.n('TextureSampleParameter2D' if param else 'TextureSample', sampler_type=U.MaterialSamplerType.SAMPLERTYPE_NORMAL if normal else U.MaterialSamplerType.SAMPLERTYPE_MASKS if linear else U.MaterialSamplerType.SAMPLERTYPE_COLOR, sampler_source=U.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS, **kw)
        if param: e.set_editor_property('parameter_name', param)
        if uv is not None: s.link(uv, e, 'UVs')
        return e
    def sp(s, n, v): return s.n('ScalarParameter', parameter_name=n, default_value=float(v))
    def vp(s, n, v): return s.n('VectorParameter', parameter_name=n, default_value=U.LinearColor(*v, 1))
    def out(s, **pins):
        for k, v in pins.items():
            if isinstance(v, (int, float)): v = s.n('Constant', r=float(v))
            if isinstance(v, list): v = s.n('Constant3Vector', constant=U.LinearColor(*v, 1))
            o, ou = v if isinstance(v, tuple) else (v, '')
            if not ME.connect_material_property(o, ou, getattr(U.MaterialProperty, 'MP_' + k)): log('OUT FAIL', s.m.get_name(), k)
        return s
    def done(s, *usage):
        for u in usage: ME.set_material_usage(s.m, getattr(U.MaterialUsage, 'MATUSAGE_' + u))
        ME.recompile_material(s.m); return s.m
T = lambda n: load('/Game/Tex/' + n)
INSTANT = bool(os.environ.get('RALLY_INSTANT'))      # benchmark aid: switch without any fade
MID0, MIDJ, MIDW = (30., 0., .01) if INSTANT else (22., 2., 4.)      # detailed tree -> middle tree: start, spread between trees, length of the fade
FAR0, FAR1 = 55., 95.      # metres: trees start turning into cards / are all cards
def cin(n): c = U.CustomInput(); c.set_editor_property('input_name', n); return c
def inst(name, path, parent, tex={}, sc={}, vec={}):
    i = new(name, path, U.MaterialInstanceConstant, U.MaterialInstanceConstantFactoryNew()); ME.set_material_instance_parent(i, parent)
    for k, v in tex.items(): ME.set_material_instance_texture_parameter_value(i, k, v)
    for k, v in sc.items(): ME.set_material_instance_scalar_parameter_value(i, k, float(v))
    for k, v in vec.items(): ME.set_material_instance_vector_parameter_value(i, k, U.LinearColor(*v, 1))
    ME.update_material_instance(i); return i
if 'mat' in STEPS:
    M = '/Game/Mat'; LY = ['Road', 'Dirt', 'Rock', 'Grass', 'Forest']
    def wuv(m, metres): w = m.n('WorldPosition'); return m.mul(m.mask(w, 'rg'), 1 / (metres * 100.))
    # ---- terrain
    m = Mat('M_Terrain', M); nz = m.tex(T('T_noise'), wuv(m, 61), linear=True); nz2 = m.tex(T('T_noise'), wuv(m, 9.3), linear=True); col = nor = None
    for k, (tx, sz, tint) in dict(Forest=('forrest_ground_01', 3.1, [.36, .37, .22]), Grass=('forrest_ground_01', 2.6, [.33, .41, .17]), Rock=('mossy_rock', 4.2, [.52, .51, .45]), Dirt=('road_loose', 2.6, [1.10, 1.06, .92]), Road=('road_loose', 2.4, [1.1, 1.05, .95])).items():
        c, n = m.tex(T(f'T_{tx}_D'), wuv(m, sz)), m.tex(T(f'T_{tx}_N'), wuv(m, sz), normal=True); cc, rr = m.mul((c, 'RGB'), tint), (.9 if tx == 'road_loose' else (c, 'A'))
        if col is None: col, nor, ro = cc, (n, 'RGB'), rr
        else: w = m.n('LandscapeLayerSample', parameter_name=k); w = m.sat(m.add(m.mul(w, 1.6), m.mul(m.sub((nz2, 'G'), .55), m.mul(m.mul(w, m.sub(1, w)), 5)))); col, nor, ro = m.lerp(col, cc, w), m.lerp(nor, (n, 'RGB'), w), m.lerp(ro, rr, w)
    au = m.sat(m.mul(m.sub((nz, 'R'), .52), 3.2)); col = m.mul(col, m.lerp([1, 1, 1], [1.25, .92, .52], m.mul(au, .55))); col = m.mul(col, m.lerp(.68, 1.22, (nz, 'G')))
    far = m.sat(m.mul(m.sub(m.n('PixelDepth'), 6000), 1 / 16000.)); col = m.mul(col, m.lerp([1, 1, 1], [.50, .66, .52], far)); m.out(BASE_COLOR=col, NORMAL=nor, ROUGHNESS=m.lerp(.72, 1, ro), SPECULAR=.25); GT = {}
    for g, me, de, s0, s1, cu, sh in (('Grass', ['grass_a', 'grass_b', 'grass_c', 'fern', 'flower'], [130, 100, 70, 14, 5], .8, 1.7, 62, False), ('Forest', ['grass_b', 'fern', 'grass_c', 'nettle'], [55, 26, 30, 6], .8, 1.6, 55, False), ('Dirt', ['gravel', 'grass_a', 'grass_c', 'grass_b'], [120, 60, 42, 45], .7, 1.5, 34, False)):
        a = new('GT_' + g, M, U.LandscapeGrassType, U.LandscapeGrassTypeFactory() if hasattr(U, 'LandscapeGrassTypeFactory') else None); U.RallyBuild.set_grass(a, [load('/Game/Nature/' + x) for x in me], [float(x) for x in de], s0, s1, float(cu), sh); GT[g] = a
    U.RallyBuild.add_grass(m.m, list(GT), list(GT.values())); m.done('NANITE')
    # ---- road ribbon: vertex colour R ruts, G puddles, A edge
    m = Mat('M_Road', M, blend_mode=U.BlendMode.BLEND_MASKED, tangent_space_normal=False); vc = m.n('VertexColor'); SZ = 2.3; uv0 = wuv(m, SZ); nz = m.tex(T('T_noise'), wuv(m, 5.1), linear=True); big = m.tex(T('T_noise'), wuv(m, 47), linear=True)
    # stone relief: march the view ray through the height map, then a short march towards the sun for the shadow each stone throws
    AZs, ELs = math.radians(27.), math.radians(17.); pom = m.n('Custom', code="""float fade = saturate(1.25 - Dist / 2400.0); if (fade <= 0) return float3(UV, 1);
float mip = max(0, log2(max(Dist, 1.0) * 0.0070)); float dp = Dp * fade; float2 d = -V.xy / max(V.z, 0.16) * dp; float pt = 0, ph = 1, t = 0, h = 1;
[loop] for (int i = 1; i <= 12; ++i) { t = i / 12.0; h = Tex.SampleLevel(TexSampler, UV + d * t, mip).a; if (h >= 1 - t) break; pt = t; ph = h; }
float a = h - (1 - t), b = (1 - pt) - ph; t = lerp(pt, t, saturate(b / max(a + b, 1e-4))); float2 u = UV + d * t; float hh = 1 - t, oc = 0; float2 s = float2(%f, %f) * dp;
[loop] for (int j = 1; j <= 5; ++j) { float q = j * 0.075; oc = max(oc, (Tex.SampleLevel(TexSampler, u + s * q, mip).a - hh - q) * (1.15 - j * 0.12)); }
return float3(u, 1 - saturate(oc * 5.0) * fade);""" % (math.cos(AZs) / math.tan(ELs), math.sin(AZs) / math.tan(ELs)), output_type=U.CustomMaterialOutputType.CMOT_FLOAT3, description='StoneRelief', inputs=[cin(x) for x in ('Tex', 'UV', 'V', 'Dp', 'Dist')])
    for pin, src in dict(Tex=m.n('TextureObject', texture=T('T_road_loose_D'), sampler_type=U.MaterialSamplerType.SAMPLERTYPE_COLOR), UV=uv0, V=m.n('CameraVectorWS'), Dp=m.mul(m.lerp(.020, .008, (vc, 'R')), 1.), Dist=m.n('PixelDepth')).items(): m.link(src, pom, pin)
    uv = m.mask(pom, 'rg'); sh = m.mask(pom, 'b'); rdx, rdy = [m.mul(m.n(k, {'': uv0}), .42) for k in ('DDX', 'DDY')]
    def crisp(t, u, normal=False, k=1.): e = m.n('TextureSample', texture=T(t), sampler_type=U.MaterialSamplerType.SAMPLERTYPE_NORMAL if normal else U.MaterialSamplerType.SAMPLERTYPE_COLOR, sampler_source=U.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS, mip_value_mode=U.TextureMipValueMode.TMVM_DERIVATIVE); m.link(u, e, 'UVs'); m.link(m.mul(rdx, k) if k != 1 else rdx, e, 'DDX(UVs)'); m.link(m.mul(rdy, k) if k != 1 else rdy, e, 'DDY(UVs)'); return e
    a, an, b, bn = crisp('T_road_loose_D', uv), crisp('T_road_loose_N', uv, True), crisp('T_road_line_D', uv), crisp('T_road_line_N', uv, True); ug = m.add(m.mul(uv, 4.3), .37); g, gn = crisp('T_road_loose_D', ug, False, 4.3), crisp('T_road_loose_N', ug, True, 4.3); near = m.sat(m.sub(1.25, m.mul(m.n('PixelDepth'), 1 / 1300.)))
    ru = m.sat(m.add(m.mul(m.sub(m.add(m.mul((vc, 'R'), 1.35), m.mul(m.sub((nz, 'R'), .5), .55)), m.mul((a, 'A'), .42)), 2.2), -.12)); c = m.lerp(m.mul((a, 'RGB'), [1.08, 1.12, 1.12]), m.mul((b, 'RGB'), [1.42, 1.40, 1.30]), ru); c = m.mul(c, m.lerp(.80, 1.18, (big, 'G'))); c = m.mul(c, m.lerp([1, 1, 1], [1.05, .99, .88], (nz, 'G'))); c = m.mul(c, m.lerp(.40, 1, sh)); c = m.mul(c, m.lerp(1, m.lerp(.52, 1.42, (g, 'A')), m.mul(near, .85)))      # fine grit close to the camera
    hgt = m.lerp((a, 'A'), .35, ru); pw_ = m.sub(m.add((vc, 'G'), m.mul((nz, 'G'), .5)), m.mul(hgt, .22)); pu = m.sat(m.mul(m.sub(pw_, .64), 7)); damp = m.sat(m.mul(m.sub(pw_, .32), 2.2)); c = m.mul(c, m.lerp(1, .50, damp)); nn = m.lerp((an, 'RGB'), (bn, 'RGB'), ru); flat = m.mask(nn, 'rg'); flat = m.add(flat, m.mul(m.mask((gn, 'RGB'), 'rg'), m.mul(near, .55))); fl3 = m.n('AppendVector', (m.mul(flat, 1.25), m.n('Constant', r=0.))); nw = m.n('Normalize', {'VectorInput': m.lerp(m.add(m.n('VertexNormalWS'), fl3), [0, 0, 1], pu)})
    dith = m.n('MaterialFunctionCall', material_function=U.load_asset('/Engine/Functions/Engine_MaterialFunctions02/Utility/DitherTemporalAA')); m.link(m.sat(m.add(m.mul(m.sub(m.add((vc, 'A'), m.mul((a, 'A'), .75)), .66), 4), 0)), dith, 'Alpha Threshold')
    m.out(BASE_COLOR=c, NORMAL=nw, ROUGHNESS=m.lerp(m.lerp(.94, .5, damp), .06, pu), SPECULAR=m.lerp(.28, .5, damp), OPACITY_MASK=dith, AMBIENT_OCCLUSION=m.lerp(m.lerp(.45, 1, hgt), 1, ru)).done('NANITE')
    # ---- nature
    m = Mat('M_Solid', M); uv = m.n('TextureCoordinate'); d, n = m.tex(T('T_mossy_rock_D'), uv, 'D'), m.tex(T('T_mossy_rock_N'), uv, 'N', normal=True); c = m.mul((d, 'RGB'), m.vp('Tint', [1, 1, 1])); up = m.mask(m.n('VertexNormalWS'), 'b'); nz = m.tex(T('T_noise'), wuv(m, 2.1), linear=True); mo = m.mul(m.sat(m.mul(m.sub(m.add(up, m.mul((nz, 'R'), .7)), 1.02), 4)), m.sp('Moss', 0)); mt = m.mul((m.tex(T('T_forrest_ground_01_D'), wuv(m, 1.3)), 'RGB'), [.52, .60, .20])
    m.out(BASE_COLOR=m.lerp(c, mt, mo), NORMAL=(n, 'RGB'), ROUGHNESS=m.lerp(m.lerp(.55, 1, (d, 'A')), 1, mo), SPECULAR=.3).done('NANITE', 'INSTANCED_STATIC_MESHES')
    m = Mat('M_Leaf', M, blend_mode=U.BlendMode.BLEND_MASKED, two_sided=True, shading_model=U.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE, opacity_mask_clip_value=.38); uv = m.n('TextureCoordinate'); d, n = m.tex(T('T_fern_02_D'), uv, 'D'), m.tex(T('T_fern_02_N'), uv, 'N', normal=True)
    rnd = m.n('PerInstanceRandom'); hue = m.lerp(m.vp('TintA', [1, 1, 1]), m.vp('TintB', [1.2, .95, .6]), m.pw(rnd, 1.6)); vc = m.n('VertexColor'); drift = m.tex(T('T_noise'), wuv(m, 43), linear=True); c = m.mul(m.mul((d, 'RGB'), hue), m.lerp(.72, 1.28, (drift, 'G'))); c = m.mul(c, m.lerp(1, m.lerp(.10, 1.25, (vc, 'R')), m.sp('Occ', 0))); wp = m.n('WorldPosition'); tm = m.n('Time')
    ph = m.add(m.mul(m.add(m.mask(wp, 'r'), m.mask(wp, 'g')), .004), m.mul(tm, .30)); lp = m.n('LocalPosition'); sway = m.mul(m.n('Sine', {'': ph}), m.mul(m.mask(lp, 'b'), m.sp('Wind', .02))); flut = m.mul(m.n('Sine', {'': m.add(m.mul(ph, 5.3), m.mul(m.mask(wp, 'b'), .01))}), m.sp('Flutter', .8))
    nr = m.mul((n, 'RGB'), m.lerp(1, m.n('TwoSidedSign'), m.sp('Occ', 0))); m.out(BASE_COLOR=c, NORMAL=nr, ROUGHNESS=.72, SPECULAR=.22, AMBIENT_OCCLUSION=m.lerp(1, (vc, 'R'), m.sp('Occ', 0)), OPACITY_MASK=(d, 'A'), SUBSURFACE_COLOR=m.mul(c, m.vp('Trans', [1.5, 1.45, .55])), WORLD_POSITION_OFFSET=m.n('AppendVector', (m.n('AppendVector', (m.add(sway, flut), m.mul(sway, .6))), m.mul(flut, .4)))).done('NANITE', 'INSTANCED_STATIC_MESHES')
    # ---- far trees: the mesh dissolves while its card appears, using opposite halves of one noise pattern; each tree switches at its own distance
    def fade(m, start=FAR0, spread=20., width=18.):
        piv = m.n('TransformPosition', {'': [0, 0, 0]}, transform_source_type=U.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_INSTANCE, transform_type=U.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD); mid = m.n('TransformPosition', {'': m.n('AppendVector', (m.n('Constant2Vector', r=0., g=0.), m.sp('Zc', 900)))}, transform_source_type=U.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_INSTANCE, transform_type=U.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD); dis = m.n('Distance', (mid, m.n('CameraPositionWS')))      # to the middle of the tree, as the engine's own distance culling does
        h = m.n('Frac', {'': m.add(m.mul(m.n('Frac', {'': m.mul(m.mask(piv, 'r'), .001371)}), 17.3), m.mul(m.n('Frac', {'': m.mul(m.mask(piv, 'g'), .000913)}), 31.7))})
        f = m.sat(m.mul(m.sub(dis, m.add(start * 100., m.mul(h, spread * 100.))), 1 / (width * 100.))); no = m.n('Custom', {}, code='return frac(InterleavedGradientNoise(Parameters.SvPosition.xy, 0) + 0.61803 * (View.StateFrameIndex % 16));', output_type=U.CustomMaterialOutputType.CMOT_FLOAT1, description='FadeNoise', inputs=[]); return piv, dis, h, f, no
    def fircol(m, d, occ, h): return m.mul(m.mul(m.mul((d, 'RGB'), m.lerp([.66, .90, .54], [1.0, 1.02, .46], m.pw(h, 1.6))), m.lerp(.72, 1.28, (m.tex(T('T_noise'), wuv(m, 43), linear=True), 'G'))), m.lerp(.10, 1.25, occ))
    def firmat(name, out, into=None):
        m = Mat(name, M, blend_mode=U.BlendMode.BLEND_MASKED, two_sided=True, shading_model=U.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE, opacity_mask_clip_value=.38); piv, dis, h, f, no = fade(m, *out); fin = fade(m, *into)[3] if into else None; d = m.tex(T('T_fir_tree_01_twig_D')); n = m.tex(T('T_fir_tree_01_twig_N'), None, normal=True); vc = m.n('VertexColor')
        c = fircol(m, d, (vc, 'R'), h); wp = m.n('WorldPosition'); ph = m.add(m.mul(m.add(m.mask(wp, 'r'), m.mask(wp, 'g')), .004), m.mul(m.n('Time'), .30)); sway = m.mul(m.n('Sine', {'': ph}), m.mul(m.mask(m.n('LocalPosition'), 'b'), .010)); flut = m.mul(m.n('Sine', {'': m.add(m.mul(ph, 5.3), m.mul(m.mask(wp, 'b'), .01))}), .5)
        vis = m.mul((d, 'A'), m.n('Step', {'X': fin, 'Y': m.add(no, .0001)})) if into else (d, 'A')
        keep = m.n('ShadowReplace', {'Default': m.mul(vis, m.n('Step', {'X': no, 'Y': m.add(f, .0001)})), 'Shadow': (d, 'A')})
        m.out(BASE_COLOR=c, NORMAL=m.mul((n, 'RGB'), m.n('TwoSidedSign')), ROUGHNESS=.72, SPECULAR=.22, AMBIENT_OCCLUSION=(vc, 'R'), OPACITY_MASK=keep, SUBSURFACE_COLOR=m.mul(c, [1.1, 1.15, .36]), WORLD_POSITION_OFFSET=m.n('AppendVector', (m.n('AppendVector', (m.add(sway, flut), m.mul(sway, .6))), m.mul(flut, .4)))).done('NANITE', 'INSTANCED_STATIC_MESHES')
    FF, NF = (FAR0, 20., 18.), (MID0, MIDJ, MIDW); firmat('M_FirFade', FF); firmat('M_FirNear', NF); firmat('M_FirMid', FF, NF)
    IMP = json.load(open(D + 'impostors.json')); m = Mat('M_FirCard', M, blend_mode=U.BlendMode.BLEND_MASKED, two_sided=True, shading_model=U.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE, opacity_mask_clip_value=.38, tangent_space_normal=False, max_world_position_offset_displacement=1100.); piv, dis, h, f, no = fade(m); half = m.sp('Half', 3.2)
    tv = lambda v: m.n('Transform', {'': v}, transform_source_type=U.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_INSTANCE, transform_type=U.MaterialVectorCoordTransform.TRANSFORM_WORLD); ax, ay = tv([1, 0, 0]), tv([0, 1, 0]); uv = m.n('TextureCoordinate'); to = m.sub(m.n('CameraPositionWS'), piv); cam = m.n('Normalize', {'VectorInput': m.mul(to, [1, 1, 0])})
    wpo = m.n('Custom', code='float y = (UV.x - 0.5) * 2.0 * Half * 100.0; float3 r = float3(Cam.y, -Cam.x, 0); float push = min(Half * 80.0 * length(AX), Dist * 0.2); float k = 1.0 - push / max(Dist, 1.0); return r * (y * length(AY) * k) - AY * y + Cam * push;', output_type=U.CustomMaterialOutputType.CMOT_FLOAT3, description='FaceCamera', inputs=[cin(x) for x in ('UV', 'Half', 'Cam', 'AX', 'AY', 'Dist')])
    for pin, src in dict(UV=uv, Half=half, Cam=cam, AX=ax, AY=ay, Dist=dis).items(): m.link(src, wpo, pin)
    cell = m.n('Custom', code='float a = atan2(dot(Cam, AY), dot(Cam, AX)) / 6.2831853 * 8.0; float v = floor(a + frac(No * 7.13 + 0.37)); v = v - 8.0 * floor(v / 8.0); return float2((v + saturate(UV.x)) / 8.0, UV.y);', output_type=U.CustomMaterialOutputType.CMOT_FLOAT2, description='PickView', inputs=[cin(x) for x in ('UV', 'Cam', 'AX', 'AY', 'No')])
    for pin, src in dict(UV=uv, Cam=cam, AX=ax, AY=ay, No=no).items(): m.link(src, cell, pin)
    # mip level comes from the card itself, the jump between neighbouring views would otherwise pick a blurred one
    dx, dy = [m.mul(m.n(k, {'': uv}), m.n('Constant2Vector', r=.125, g=1.)) for k in ('DDX', 'DDY')]
    def smp(t, par, st): e = m.n('TextureSampleParameter2D', parameter_name=par, texture=t, sampler_type=st, sampler_source=U.SamplerSourceMode.SSM_CLAMP_WORLD_GROUP_SETTINGS, mip_value_mode=U.TextureMipValueMode.TMVM_DERIVATIVE); m.link(cell, e, 'UVs'); m.link(dx, e, 'DDX(UVs)'); m.link(dy, e, 'DDY(UVs)'); return e
    d = smp(T('T_imp_fir_a_D'), 'D', U.MaterialSamplerType.SAMPLERTYPE_COLOR); o = smp(T('T_imp_fir_a_O'), 'O', U.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR); c = m.mul(fircol(m, d, m.pw((o, 'A'), 1.35), h), m.sp('Shade', .82))      # branches shading each other
    nl = m.sub(m.mul((o, 'RGB'), 2), 1); nw = m.n('Normalize', {'VectorInput': m.add(m.add(m.mul(ax, m.mask(nl, 'r')), m.mul(ay, m.mask(nl, 'g'))), m.mul(tv([0, 0, 1]), m.mask(nl, 'b')))})
    m.out(BASE_COLOR=c, NORMAL=nw, ROUGHNESS=.72, SPECULAR=.22, AMBIENT_OCCLUSION=(o, 'A'), OPACITY_MASK=m.mul(m.mul(m.n('Step', {'X': (d, 'A'), 'Y': m.lerp(.22, .72, m.n('Frac', {'': m.add(m.mul(no, 5.27), .19)}))}), m.n('Step', {'X': m.add(m.mul(m.mask(uv, 'g'), m.lerp(1.2, 2.1, (d, 'A'))), .025), 'Y': m.mul(m.n('Abs', {'': m.sub(m.mask(uv, 'r'), .5)}), 2)})), m.n('Step', {'X': f, 'Y': m.add(no, .0001)})), SUBSURFACE_COLOR=m.mul(c, [.66, .69, .22]), WORLD_POSITION_OFFSET=wpo).done('NANITE', 'INSTANCED_STATIC_MESHES')
    kinds = json.load(open(D + 'tex/nature_materials.json')); NM = {}
    for n, k in kinds.items():
        t = dict(D=T(f'T_{n}_D')); nn = T(f'T_{n}_N'); t.update(dict(N=nn) if nn else {})
        if k == 'leaf':
            fir = 'fir' in n; gr = 'grass' in n; NM[n] = inst('MI_' + n, M, load(M + '/M_Leaf'), t, dict(Wind=.010 if fir else .05, Flutter=.5, Occ=1 if n == 'fir_tree_01_twig' else 0), dict(TintA=[.66, .90, .54] if fir else [.62, .80, .36] if gr else [.70, .98, .46], TintB=[1.0, 1.02, .46] if fir else [1.05, .92, .38] if gr else [1.35, .92, .32], Trans=[1.1, 1.15, .36] if fir else [1.3, 1.35, .40]))
        else: rock = any(x in n for x in ('rock', 'boulder', 'mountain')); NM[n] = inst('MI_' + n, M, load(M + '/M_Solid'), t, dict(Moss=1 if rock else .55 if 'dead_tree' in n or 'stump' in n else 0), dict(Tint=[.80, .78, .72] if rock else [1, .92, .84]))
    NM['fir_tree_01_twig'] = load(M + '/M_FirFade'); NM.update({f'imp_{k}': inst(f'MI_imp_{k}', M, load(M + '/M_FirCard'), dict(D=T(f'T_imp_{k}_D'), O=T(f'T_imp_{k}_O')), dict(Half=v['half'], Zc=v['top'] * 50 - 12)) for k, v in IMP.items()})
    # ---- flat colours, signs
    m = Mat('M_Flat', M, two_sided=True); m.out(BASE_COLOR=m.vp('Color', [.5, .5, .5]), ROUGHNESS=m.sp('Rough', .5), METALLIC=m.sp('Metal', 0)).done('NANITE', 'INSTANCED_STATIC_MESHES')
    m = Mat('M_Glow', M); m.out(BASE_COLOR=m.vp('Color', [.5, .01, .01]), EMISSIVE_COLOR=m.mul(m.vp('Color', [.5, .01, .01]), m.sp('Glow', 3)), ROUGHNESS=.15).done()
    m = Mat('M_Sign', M, two_sided=True); m.out(BASE_COLOR=m.mul((m.tex(T('S_banner'), None, 'D'), 'RGB'), .85), ROUGHNESS=.62, SPECULAR=.3).done('NANITE', 'INSTANCED_STATIC_MESHES')
    FL = dict(Black=([.010, .010, .011], .55, 0), Carbon=([.014, .014, .015], .32, 0), Mesh=([.005, .005, .005], .8, 0), Alloy=([.55, .55, .56], .32, 1), RedPart=([.50, .012, .014], .42, 0), BluePart=([.015, .06, .38], .42, 0), Rubber=([.012, .011, .010], .9, 0), Tyre=([.020, .017, .014], .92, 0), Rim=([.62, .60, .57], .38, 0), Disc=([.25, .24, .23], .3, 1), Engine=([.06, .06, .06], .5, 1), Chrome=([.7, .7, .7], .06, 1), LampHousing=([.006, .006, .007], .08, 0),
              Stitch=([.030, .029, .027], .9, 0), Chrome2=([.035, .035, .036], .28, 0), Cage=([.60, .585, .55], .40, 0), Screen=([.002, .002, .003], .15, 0), Screen2=([.004, .012, .010], .15, 0), Glove=([.020, .020, .022], .8, 0), GloveWhite=([.55, .55, .55], .8, 0), Suit=([.030, .030, .036], .9, 0), Wood=([.11, .080, .052], .9, 0), Orange=([.60, .16, .02], .8, 0), White=([.55, .54, .50], .8, 0), Denim=([.035, .055, .11], .9, 0), Skin=([.42, .23, .15], .6, 0))
    FM = {k: inst('MF_' + k, M, load(M + '/M_Flat'), {}, dict(Rough=r, Metal=me), dict(Color=c)) for k, (c, r, me) in FL.items()}; FM['Shade'] = FM['Black']; FM['HeadLamp'] = inst('MF_HeadLamp', M, load(M + '/M_Glow'), {}, dict(Glow=14), dict(Color=[1, .95, .85])); FM['TailLamp'] = inst('MF_TailLamp', M, load(M + '/M_Glow'), {}, dict(Glow=3.5), dict(Color=[.75, .010, .008]))
    for t in [a.split('.')[-1] for a in EAL.list_assets('/Game/Tex') if '/S_' in a]: FM[t] = inst('MI_' + t, M, load(M + '/M_Sign'), dict(D=T(t)))
    # ---- car paint: livery + glass mask + mud creeping up from the sills + scratches (vertex R) + cracked glass
    m = Mat('CarPaint', '/Game/Car', shading_model=U.MaterialShadingModel.MSM_CLEAR_COAT, two_sided=True); uv = m.n('TextureCoordinate'); d = m.tex(T('T_livery'), uv); k = m.tex(T('T_livery_mask'), uv, linear=True); vc = m.n('VertexColor'); lp = m.n('LocalPosition'); n1 = m.tex(T('T_noise'), m.mul(uv, 9), linear=True); n2 = m.tex(T('T_noise'), m.mul(uv, 41), linear=True); dirt = m.sp('Dirt', .35)
    lo = m.sat(m.mul(m.sub(92, m.mask(lp, 'b')), 1 / 78.)); back = m.sat(m.mul(m.sub(-130, m.mask(lp, 'r')), 1 / 90.)); dm = m.sat(m.mul(m.sub(m.add(m.mul(m.add(lo, m.mul(back, .35)), m.add(.35, m.mul(dirt, .9))), m.mul(m.add((n1, 'R'), m.mul((n2, 'B'), .45)), .62)), .92), 2.6)); dm = m.sat(m.add(dm, m.mul(m.mul((n2, 'B'), dirt), .16)))
    sc = m.sat(m.mul(m.sub(m.add((vc, 'R'), m.mul((n2, 'G'), .75)), .85), 5)); sc = m.mul(sc, m.sat(m.mul((vc, 'R'), 4))); c = m.lerp((d, 'RGB'), [.10, .10, .105], sc); c = m.lerp(c, m.lerp([.115, .078, .046], [.22, .16, .10], (n2, 'R')), m.mul(dm, .92)); gl = m.mask(k, 'r')
    cr = m.mul(m.mul(gl, m.sp('Crack', 0)), m.sat(m.add(m.mul(m.sub(.016, m.n('Abs', {'': m.sub((n1, 'G'), .5)})), 60), m.mul(m.sub(.022, m.n('Abs', {'': m.sub((n2, 'R'), .5)})), 26)))); c = m.lerp(c, [.6, .62, .62], cr); ro = m.lerp(m.lerp(.34, .07, gl), .95, m.n('Max', (dm, sc)))
    m.out(BASE_COLOR=c, ROUGHNESS=m.lerp(ro, .6, cr), METALLIC=m.mul(sc, .7), SPECULAR=m.mul(m.sp('Coat', 1), .5)); U.RallyBuild.connect_coat(m.m, m.mul(m.mul(m.sub(1, m.n('Max', (dm, sc))), .9), m.sp('Coat', 1)), m.n('Constant', r=.06)); m.out(EMISSIVE_COLOR=m.mul(c, m.sp('Lift', 0))); m.done(); FM['CarPaint'] = m.m
    # interior trim: fine grain, wear and road dust lying on whatever faces up
    m = Mat('M_Trim', '/Game/Car'); lp = m.n('LocalPosition'); pq = m.n('AppendVector', (m.add(m.mask(lp, 'r'), m.mul(m.mask(lp, 'b'), .6)), m.add(m.mask(lp, 'g'), m.mul(m.mask(lp, 'b'), .8)))); g1 = m.tex(T('T_noise'), m.mul(pq, .021), linear=True); g2 = m.tex(T('T_noise'), m.mul(pq, .19), linear=True); up = m.sat(m.mask(m.n('VertexNormalWS'), 'b')); du = m.sat(m.mul(m.sub(m.add(m.mul(m.pw(up, 2), .55), m.mul((g1, 'R'), .75)), .62), 2.0)); du = m.sat(m.add(m.mul(du, m.sp('Dust', .55)), m.mul(m.sat(m.mul(m.sub((g2, 'G'), .66), 9)), m.mul(up, .30))))
    m.out(BASE_COLOR=m.lerp(m.mul(m.vp('Color', [.050, .048, .046]), m.lerp(.90, 1.12, (g2, 'R'))), [.20, .145, .090], m.mul(du, .55)), ROUGHNESS=m.lerp(m.sp('Rough', .62), .95, du), SPECULAR=.35).done(); FM['Trim'] = inst('MF_Trim', M, m.m); FM['Suede'] = inst('MF_Suede', M, m.m, {}, dict(Rough=.96, Dust=.25), dict(Color=[.036, .033, .030])); FM['Dash'] = FM['Trim']
    m = Mat('M_DashScreen', '/Game/Car', shading_model=U.MaterialShadingModel.MSM_UNLIT); m.out(EMISSIVE_COLOR=m.mul((m.tex(None, m.n('TextureCoordinate'), 'Mirror'), 'RGB'), 1.1)).done(); FM['DashScreen'] = m.m
    m = Mat('M_DashText', '/Game/Car', shading_model=U.MaterialShadingModel.MSM_UNLIT, blend_mode=U.BlendMode.BLEND_MASKED); ft = m.n('FontSampleParameter', parameter_name='Font', font=U.load_asset('/Engine/EngineFonts/RobotoDistanceField')); m.out(EMISSIVE_COLOR=m.mul(m.n('VertexColor'), 2.2), OPACITY_MASK=m.add(m.mul(m.sub((ft, 'R'), .5), 12), .33)).done()
    m = Mat('M_Mirror', '/Game/Car', shading_model=U.MaterialShadingModel.MSM_UNLIT); uv = m.n('LocalPosition'); u = m.add(m.mul(m.add(m.mask(uv, 'g'), 30.5), 1 / 19.6), .5); v = m.sub(.5, m.mul(m.sub(m.mask(uv, 'b'), 127.8), 1 / 6.2)); m.out(EMISSIVE_COLOR=m.mul((m.tex(None, m.n('AppendVector', (u, v)), 'Mirror'), 'RGB'), .34)).done(); FM['Mirror'] = m.m
    # ---- dust, far hills, lake, sky
    m = Mat('M_Dust', '/Game/FX', shading_model=U.MaterialShadingModel.MSM_DEFAULT_LIT, blend_mode=U.BlendMode.BLEND_TRANSLUCENT, two_sided=True, translucency_lighting_mode=U.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL); al, sd, kd = [m.n('PerInstanceCustomData', data_index=i) for i in range(3)]; q = m.n('Floor', {'': m.mul(sd, 3.99)}); off = m.n('AppendVector', (m.mul(m.n('Fmod', (q, 2)), .5), m.mul(m.n('Floor', {'': m.mul(q, .5)}), .5))); t = m.tex(T('T_dust'), m.add(m.mul(m.n('TextureCoordinate'), .5), off))
    c = m.lerp([.52, .39, .25], [.75, .76, .78], m.sat(kd)); m.out(BASE_COLOR=m.mul(c, (t, 'R')), EMISSIVE_COLOR=m.mul(m.mul(c, (t, 'R')), m.sp('Lift', .22)), OPACITY=m.n('DepthFade', {'Opacity': m.mul((t, 'A'), al), 'FadeDistance': 70}), ROUGHNESS=1, SPECULAR=0).done('INSTANCED_STATIC_MESHES')
    m = Mat('M_Backdrop', M); w = m.n('WorldPosition'); n1 = m.tex(T('T_noise'), wuv(m, 900), linear=True); n2 = m.tex(T('T_noise'), wuv(m, 74), linear=True); z = m.mask(w, 'b'); st = m.sat(m.mul(m.sub(.90, m.mask(m.n('VertexNormalWS'), 'b')), 5)); fo = m.lerp([.012, .022, .010], [.032, .042, .014], (n2, 'B')); me_ = m.lerp([.050, .058, .022], [.034, .046, .016], (n1, 'G')); hi = m.sat(m.mul(m.sub(m.add(z, m.mul((n1, 'R'), 34000)), 98000), 1 / 26000.)); g = m.lerp(fo, me_, m.sat(m.mul(m.sub((n1, 'R'), .56), 7))); g = m.lerp(g, m.lerp([.10, .095, .085], [.17, .16, .145], (n2, 'R')), m.sat(m.add(m.mul(hi, .8), m.mul(st, .35)))); m.out(BASE_COLOR=g, ROUGHNESS=.95, SPECULAR=.1).done('NANITE'); FM['Backdrop'] = m.m
    m = Mat('M_Water', M); t1, t2 = [m.n('Panner', {'Coordinate': wuv(m, s)}, speed_x=a, speed_y=b) for s, a, b in ((23, .012, .006), (57, -.004, .008))]; m.out(BASE_COLOR=[.012, .022, .026], ROUGHNESS=.07, SPECULAR=.5, NORMAL=m.n('Normalize', {'VectorInput': m.mul(m.add((m.tex(T('T_water_N'), t1, normal=True), 'RGB'), (m.tex(T('T_water_N'), t2, normal=True), 'RGB')), [.35, .35, 1])})).done()
    m = Mat('M_Sky', '/Game/Sky', shading_model=U.MaterialShadingModel.MSM_UNLIT, two_sided=True, is_sky=True); v = m.n('Normalize', {'VectorInput': m.sub(m.n('WorldPosition'), m.n('CameraPositionWS'))}); e = m.n('TextureSampleParameterCube', parameter_name='Sky', texture=load('/Game/Sky/sky_8k'), sampler_type=U.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR); rot = m.n('RotateAboutAxis', {'NormalizedRotationAxis': [0, 0, 1], 'RotationAngle': m.sp('Yaw', -(34.6 + 27) / 360), 'PivotPoint': [0, 0, 0], 'Position': v}); m.link(m.add(rot, v), e, 'UVs'); sd = m.n('DotProduct', (v, [math.cos(math.radians(27)) * .985, math.sin(math.radians(27)) * .985, .174])); wm = m.lerp([.93, .95, 1.0], [1.75, .95, .50], m.pw(m.sat(sd), 9)); m.out(EMISSIVE_COLOR=m.mul(m.mul(m.pw((e, 'RGB'), 1.35), wm), m.vp('Gain', [.74, .76, .82]))).done()
    FM['Road'] = load(M + '/M_Road'); bad = set()
    for d_ in ('/Game/Nature', '/Game/Car'):
        for a in EAL.list_assets(d_, recursive=False):
            sm = EAL.load_asset(a)
            if not isinstance(sm, U.StaticMesh): continue
            for i, s in enumerate(sm.static_materials):
                k = str(s.material_slot_name); mt = NM.get(k) or FM.get(k)
                if mt: sm.set_material(i, mt)
                else: bad.add((sm.get_name(), k))
    for k in 'abcd':
        for sfx, mt in (('', 'M_FirNear'), ('_mid', 'M_FirMid'), ('_lo', 'M_FirFade')):
            sm = load(f'/Game/Nature/fir_{k}{sfx}'); mi = inst(f'MI_fir_{k}{sfx}', M, load(M + '/' + mt), {}, dict(Zc=IMP[f'fir_{k}_lo']['top'] * 50 - 12)); [sm.set_material(i, mi) for i, s in enumerate(sm.static_materials) if str(s.material_slot_name) == 'fir_tree_01_twig']
    load('/Game/Nature/gravel').set_material(0, inst('MI_gravel', M, load(M + '/M_Solid'), dict(D=T('T_rock_moss_set_02_D'), N=T('T_rock_moss_set_02_N')), dict(Moss=0), dict(Tint=[.92, .92, .88])))
    log('unmapped slots', bad)
for f in ('/Game/Nature/_in', '/Game/Car/_in'):
    if 'mat' in STEPS and EAL.does_directory_exist(f): EAL.delete_directory(f)
EAL.save_directory('/Game', only_if_is_dirty=True, recursive=True)
# ------------------------------------------------------------------ level
if 'level' in STEPS:
    LS = U.get_editor_subsystem(U.LevelEditorSubsystem); AS = U.get_editor_subsystem(U.EditorActorSubsystem); st = json.load(open(P + 'Content/StageData/stage.json')); LS.new_level('/Game/Maps/_tmp') if False else None
    if EAL.does_asset_exist('/Game/Maps/RidgeClimb'): EAL.delete_asset('/Game/Maps/RidgeClimb')
    LS.new_level('/Game/Maps/RidgeClimb', False)
    U.RallyBuild.build_landscape(load('/Game/Mat/M_Terrain'), ['Road', 'Dirt', 'Rock', 'Grass', 'Forest'], D, '/Game/Mat')
    def mesh(n, **kw):
        a = AS.spawn_actor_from_class(U.StaticMeshActor, U.Vector(0, 0, 0)); c = a.static_mesh_component; c.set_static_mesh(load('/Game/Nature/' + n)); a.set_actor_label(n); c.set_collision_profile_name('NoCollision'); [c.set_editor_property(k, v) for k, v in kw.items()]; return a
    mesh('road', cast_shadow=False); mesh('tapes'); mesh('backdrop', cast_shadow=False)
    w = AS.spawn_actor_from_class(U.StaticMeshActor, U.Vector(0, 0, st['lake'] * 100)); w.set_actor_label('Lake'); w.static_mesh_component.set_static_mesh(U.load_asset('/Engine/BasicShapes/Plane')); w.set_actor_scale3d(U.Vector(24000, 24000, 1)); w.static_mesh_component.set_material(0, load('/Game/Mat/M_Water')); w.static_mesh_component.set_collision_profile_name('NoCollision'); w.static_mesh_component.set_cast_shadow(False)
    SC = dict(fir_a=(0, 0), fir_b=(0, 0), fir_c=(0, 0), fir_a_near=(1, 0), fir_b_near=(1, 0), fir_c_near=(1, 0), fir_d=(0, 0), fir_d_near=(0, 0), fir_far=(0, 0), fern=(0, 90), shrub_a=(0, 130), shrub_b=(0, 90), nettle=(0, 60), flower=(0, 50), rock_s=(0, 110), rock_m=(1, 300), boulder=(1, 0), log=(1, 220), stump=(1, 200), branch=(0, 80), cliff_a=(1, 0), cliff_b=(1, 0), cliff_c=(1, 0), gravel_road=(0, 50))
    for f in sorted(glob.glob(D + 'scatter/*.f32')):
        n = os.path.basename(f)[:-4]; pr = n.startswith('prop_'); co, cu = SC.get(n, (0, 0)); det = n.startswith('fir') and not n.endswith(('_lo', '_far')); cu = MID0 + MIDJ + MIDW + 1.5 if det else FAR1 if n.startswith('fir') else cu; me = dict(fir_far='fir_b_lo', gravel_road='gravel').get(n, n.replace('_near', '')); kn = 'Knock' if pr and any(k in n for k in ('chevron', 'marker', 'flag', 'fence', 'tpost')) else 'None'
        me = load('/Game/Nature/' + me); log('scatter', n, U.RallyBuild.scatter(n, me, f, bool(co), float(cu), 1.0, n not in ('flower', 'nettle', 'gravel_road', 'branch', 'fir_far') and not n.endswith('_lo'), kn, 0.))
        if det: log('middle', n, U.RallyBuild.scatter(n + '_mid', load('/Game/Nature/' + n.replace('_near', '') + '_mid'), f, False, FAR1, 1.0, True, 'None', MID0 - 1.5))
        if n.startswith('fir'): k = n.replace('_near', '') + '_mid' if det else dict(fir_far='fir_b_lo').get(n, n); log('cards', n, U.RallyBuild.scatter_far(n, load('/Game/Nature/imp_' + k), None if n == 'fir_far' else load('/Game/Nature/shade_' + k), f, FAR0 - 2., 0. if n.endswith('_lo') else FAR1 - 2.))      # trees well away from the road throw the simple shadow at any distance
    # sun low over the valley; sky dome turned so its painted sun sits in the same place
    AZ, EL = 27.0, 15.0; s = AS.spawn_actor_from_class(U.DirectionalLight, U.Vector(0, 0, 50000), U.Rotator(0, -EL, AZ + 180)); c = s.get_component_by_class(U.DirectionalLightComponent); s.set_actor_label('Sun'); c.set_mobility(U.ComponentMobility.MOVABLE)
    for k, v in dict(intensity=13.0, light_color=U.Color(b=142, g=204, r=255, a=255), light_source_angle=.9, enable_light_shaft_bloom=True, bloom_scale=.12, bloom_threshold=.6, volumetric_scattering_intensity=2.2, indirect_lighting_intensity=1.0, dynamic_shadow_distance_movable_light=30000.).items(): c.set_editor_property(k, v)
    k = AS.spawn_actor_from_class(U.SkyLight, U.Vector(0, 0, 40000)).get_component_by_class(U.SkyLightComponent); k.set_mobility(U.ComponentMobility.MOVABLE); k.set_editor_property('source_type', U.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP); k.set_editor_property('cubemap', load('/Game/Sky/sky_8k')); k.set_editor_property('source_cubemap_angle', 61.6); k.set_editor_property('intensity', 1.9); k.set_editor_property('light_color', U.Color(b=235, g=240, r=255, a=255))
    d = AS.spawn_actor_from_class(U.StaticMeshActor, U.Vector(0, 0, 0)); d.set_actor_label('SkyDome'); d.static_mesh_component.set_static_mesh(U.load_asset('/Engine/EngineSky/SM_SkySphere')); d.set_actor_scale3d(U.Vector(500, 500, 500)); d.static_mesh_component.set_material(0, load('/Game/Sky/M_Sky')); d.static_mesh_component.set_collision_profile_name('NoCollision'); d.static_mesh_component.set_cast_shadow(False)
    f = AS.spawn_actor_from_class(U.ExponentialHeightFog, U.Vector(0, 0, st['lake'] * 100 + 2500)).get_component_by_class(U.ExponentialHeightFogComponent)
    for a, v in dict(fog_density=.011, fog_height_falloff=.045, fog_inscattering_luminance=U.LinearColor(.24, .33, .48, 1), directional_inscattering_luminance=U.LinearColor(1.15, .58, .24, 1), directional_inscattering_exponent=11.0, directional_inscattering_start_distance=3000.0, start_distance=2500.0, fog_max_opacity=.93, enable_volumetric_fog=True, volumetric_fog_scattering_distribution=.75, volumetric_fog_extinction_scale=.7, volumetric_fog_distance=9000.0, volumetric_fog_albedo=U.Color(b=235, g=235, r=240, a=255)).items():
        try: f.set_editor_property(a, v)
        except Exception as e: log('fog prop', a, e)
    v = AS.spawn_actor_from_class(U.PostProcessVolume, U.Vector(0, 0, 0)); v.set_actor_label('Grade'); v.set_editor_property('unbound', True); s = v.get_editor_property('settings')
    for a, x in dict(auto_exposure_method=U.AutoExposureMethod.AEM_HISTOGRAM, auto_exposure_min_brightness=.32, auto_exposure_max_brightness=1.1, auto_exposure_bias=-.45, auto_exposure_speed_up=2.5, auto_exposure_speed_down=1.6, bloom_intensity=.70, motion_blur_amount=.011, motion_blur_max=.4, film_toe=.62, film_slope=.92, color_saturation=U.Vector4(1.0, .97, .93, 1), color_contrast=U.Vector4(1.14, 1.14, 1.14, 1), color_gain_highlights=U.Vector4(1.08, 1.0, .90, 1), color_gain_shadows=U.Vector4(.88, 1.0, 1.04, 1), local_exposure_highlight_contrast_scale=.75, local_exposure_shadow_contrast_scale=.85, lens_flare_intensity=.25, ambient_occlusion_intensity=.6, sharpen=1.1).items():
        try: s.set_editor_property('override_' + a, True); s.set_editor_property(a, x)
        except Exception as e: log('pp prop', a, str(e)[:80])
    v.set_editor_property('settings', s); AS.spawn_actor_from_class(U.PlayerStart, U.Vector(0, 0, 60000)); LS.save_current_level(); EAL.save_directory('/Game', only_if_is_dirty=True, recursive=True); log('LEVEL SAVED')
log('DONE', STEPS)
