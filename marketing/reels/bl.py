"""Shared Blender toolkit for the Aster reels: flowers, materials, keyframes, render."""
import bpy, math, json, sys, os, random
import numpy as np
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view

FPS = 24

def hexc(h, a=1.0):
    h = h.lstrip('#')
    c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return tuple((x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4) for x in c) + (a,)

def smooth(x, a=0., b=1.):
    t = np.clip((np.asarray(x, float)-a)/(b-a), 0, 1)
    return t*t*(3-2*t)

# ---------------------------------------------------------------- scene
def reset(seconds, w=1080, h=1920, samples=32, exposure=0., look='None', transform='Standard', scale=100):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'
    s.cycles.samples = samples; s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_threshold = .04
    s.cycles.use_denoising = True; s.cycles.denoiser = 'OPENIMAGEDENOISE'
    s.cycles.denoising_prefilter = 'FAST'
    s.cycles.max_bounces = 4; s.cycles.diffuse_bounces = 2; s.cycles.glossy_bounces = 2
    s.cycles.transmission_bounces = 4; s.cycles.transparent_max_bounces = 12
    s.cycles.caustics_reflective = s.cycles.caustics_refractive = False
    s.render.use_persistent_data = True
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, scale
    s.render.fps = FPS; s.frame_start = 1; s.frame_end = int(round(seconds*FPS))
    s.view_settings.view_transform = transform
    try: s.view_settings.look = look
    except TypeError: pass
    s.view_settings.exposure = exposure
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_mode = 'RGB'
    s.world = bpy.data.worlds.new('World')
    return s

def world(top, bottom=None, strength=1.):
    w = bpy.context.scene.world; w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    o = nt.nodes.new('ShaderNodeOutputWorld'); b = nt.nodes.new('ShaderNodeBackground')
    b.inputs['Strength'].default_value = strength
    nt.links.new(b.outputs[0], o.inputs[0])
    if bottom is None: b.inputs[0].default_value = hexc(top)
    else:
        tc = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ')
        r = nt.nodes.new('ShaderNodeValToRGB')
        r.color_ramp.elements[0].color = hexc(bottom); r.color_ramp.elements[0].position = .0
        r.color_ramp.elements[1].color = hexc(top); r.color_ramp.elements[1].position = .5
        nt.links.new(tc.outputs['Generated'], sp.inputs[0]); nt.links.new(sp.outputs[2], r.inputs[0])
        nt.links.new(r.outputs[0], b.inputs[0])

def link(o, parent=None):
    bpy.context.scene.collection.objects.link(o)
    if parent: o.parent = parent
    return o

def empty(name, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None); o.location = loc; return link(o, parent)

def camera(loc, target, lens=50, name='CAM_Main', fstop=None):
    c = bpy.data.cameras.new(name); c.lens = lens; c.sensor_fit = 'VERTICAL'; c.sensor_height = 36
    o = link(bpy.data.objects.new(name, c)); o.location = loc
    t = empty('EMPTY_CamTarget', target)
    k = o.constraints.new('TRACK_TO'); k.target = t; k.track_axis = 'TRACK_NEGATIVE_Z'; k.up_axis = 'UP_Y'
    c.clip_end = 2000
    if fstop: c.dof.use_dof = True; c.dof.focus_object = t; c.dof.aperture_fstop = fstop
    bpy.context.scene.camera = o
    return o, t

def light(kind, loc, target, energy, color='#ffffff', size=1., name='LGT'):
    l = bpy.data.lights.new(name, kind); l.energy = energy; l.color = hexc(color)[:3]
    if kind == 'AREA': l.size = size
    elif kind == 'SUN': l.angle = size
    else: l.shadow_soft_size = size
    o = link(bpy.data.objects.new(name, l)); o.location = loc
    o.rotation_euler = (Vector(target)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o

# ---------------------------------------------------------------- keyframes
def _curves(idb):
    a = idb.animation_data.action
    for lay in a.layers:
        for st in lay.strips:
            for cb in st.channelbags:
                yield from cb.fcurves

def key(idb, path, keys, interp='BEZIER', easing='AUTO', index=-1):
    """keys: [(seconds, value), ...]; interp may be SINE, BACK, ELASTIC, CONSTANT..."""
    fr = []
    for t, v in keys:
        f = 1+t*FPS; fr.append(round(f, 3))
        owner, attr = idb, path
        if path.startswith('['): idb.path_resolve(path)
        if index >= 0: getattr(idb, path)[index] = v
        else: setattr(idb, path, v)
        idb.keyframe_insert(path, frame=f, index=index)
    for fc in _curves(idb):
        if fc.data_path == path and (index < 0 or fc.array_index == index):
            for kp in fc.keyframe_points:
                if round(kp.co[0], 3) in fr: kp.interpolation = interp; kp.easing = easing

# ---------------------------------------------------------------- mesh building
class MB:
    """Accumulates grids with a colour, a UV and a material index per vertex/face."""
    _id = np.random.default_rng(99)
    def __init__(s): s.v=[]; s.c=[]; s.uv=[]; s.f=[]; s.m=[]; s.n=0; s.l=[]; s.k=[]
    def join(s, o, V=None):
        s.f += [q+s.n for q in o.f]; s.v += V or o.v; s.c += o.c; s.uv += o.uv; s.m += o.m; s.l += o.l; s.k += o.k; s.n += o.n
    def grid(s, P, C, UV=None, mat=0, closed=False, kind=0., lid=None):
        nu, nv = P.shape[:2]
        s.l.append(np.tile(MB._id.uniform(0, 1, 3) if lid is None else lid, (nu*nv, 1))); s.k.append(np.full(nu*nv, kind))
        s.v.append(P.reshape(-1, 3)); s.c.append(np.broadcast_to(C, (nu, nv, 3)).reshape(-1, 3))
        if UV is None:
            UV = np.stack(np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing='ij'), -1)
        s.uv.append(UV.reshape(-1, 2))
        i, j = np.meshgrid(np.arange(nu-1), np.arange(nv if closed else nv-1), indexing='ij')
        j2 = (j+1) % nv
        q = np.stack([i*nv+j, (i+1)*nv+j, (i+1)*nv+j2, i*nv+j2], -1).reshape(-1, 4)+s.n
        s.f.append(q); s.m.append(np.full(len(q), mat)); s.n += nu*nv
    def verts(s): return np.concatenate(s.v)
    def object(s, name, mats, parent=None, smooth_=True):
        me = bpy.data.meshes.new(name); V = s.verts(); F = np.concatenate(s.f)
        me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype('f').ravel())
        me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.ravel().astype('i'))
        me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, 4, dtype='i'))
        me.polygons.foreach_set('material_index', np.concatenate(s.m).astype('i'))
        me.polygons.foreach_set('use_smooth', np.full(len(F), smooth_))
        me.update(calc_edges=True)
        C = np.concatenate(s.c); at = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
        at.data.foreach_set('color', np.c_[C, np.ones(len(C))].astype('f').ravel())
        for nm, D in (('Lid', np.concatenate(s.l)), ('Uvk', np.c_[np.concatenate(s.uv), np.concatenate(s.k)])):
            at = me.attributes.new(nm, 'FLOAT_VECTOR', 'POINT'); at.data.foreach_set('vector', D.astype('f').ravel())
        uv = me.uv_layers.new(name='UV'); uv.data.foreach_set('uv', np.concatenate(s.uv)[F.ravel()].astype('f').ravel())
        for m in mats: me.materials.append(m)
        me.validate()
        return link(bpy.data.objects.new(name, me), parent)

def rotz(P, a):
    c, s = math.cos(a), math.sin(a); Q = P.copy()
    Q[..., 0] = c*P[..., 0]-s*P[..., 1]; Q[..., 1] = s*P[..., 0]+c*P[..., 1]; return Q

def petal(L, W, r0, pitch, curl, cup=.25, groove=.03, twist=0., nu=11, nv=7, tip=6., blunt=.0, z0=0.):
    """A petal pointing along +X, starting r0 from the axis. pitch in radians (pi/2 = upright)."""
    u = np.linspace(0, 1, nu)**.8; u = u*.55+(1-(1-np.linspace(0, 1, nu))**1.7)*.45; v = np.linspace(-1, 1, nv)
    w = W*u**.55*np.sqrt(np.clip(1-u**tip, 0, 1))*.5+W*.10*(1-u); w[-1] = W*.09
    th = pitch+curl*u
    du = np.diff(u)*L
    x = r0+np.r_[0, np.cumsum(np.cos(th[:-1])*du)]; z = z0+np.r_[0, np.cumsum(np.sin(th[:-1])*du)]
    U, V = np.meshgrid(u, v, indexing='ij')
    off = cup*w[:, None]*V**2 - groove*L*np.cos(V*math.pi*2)*np.sin(U*math.pi)*.25
    tw = twist*U
    y = w[:, None]*V*np.cos(tw); off = off+w[:, None]*V*np.sin(tw)
    notch = blunt*L*np.cos(V*math.pi*1.5)*smooth(U, .8, 1)
    X = x[:, None]-np.sin(th)[:, None]*off+np.cos(th)[:, None]*notch
    Z = z[:, None]+np.cos(th)[:, None]*off+np.sin(th)[:, None]*notch
    return np.stack([X, y, Z], -1), U, V

def lin(h): return np.array(hexc(h)[:3])

def aster_mesh(mb, bloom=1., R=1., petals=(30, 26, 20), base='#8d6cc4', tip='#c3aee6', deep='#5d3f96',
               disc=('#7d5a10', '#e2a31c', '#f6cf52'), seed=1, open_pitch=(.05, .22, .42), droop=0., florets=170,
               mat=(0, 0), cup=.25, nu=11, nv=7):
    """One aster head facing +Z. Same topology for every bloom value, so it can drive shape keys."""
    rng = np.random.default_rng(seed); cb, ct, cd = lin(base), lin(tip), lin(deep)
    nr = len(petals); dr = .27*R
    for k, n in enumerate(petals):
        b = float(smooth(bloom, .10*k, .72+.14*k))
        for i in range(n):
            j = rng.normal(size=6)
            a = 2*math.pi*(i+.5*(k % 2))/n+j[0]*.045
            L = R*(.76-.07*k)*(1+.06*j[1])*(.62+.38*b); W = R*.150*(1+.10*j[2])*(.75+.25*b)
            pitch = (1-b)*1.50+b*(open_pitch[k]+j[3]*.07-droop); curl = (1-b)*.55+b*(-.30+j[4]*.14)
            P, U, V = petal(L, W, dr*(.62+.38*b)*(1-.13*k), pitch, curl, twist=j[5]*.16*b, z0=.02*R*k, cup=cup, nu=nu, nv=nv)
            sh = rng.uniform(.86, 1.10)
            t = smooth(U, .05, .95)[..., None]
            C = (cd*(1-t)+cb*t)*(1-t)+(cb*(1-t)+ct*t)*t
            C = C*(1-.16*np.cos(V*math.pi*2)[..., None]*(1-U[..., None]*.6))*sh
            mb.grid(rotz(P, a), np.clip(C, 0, 1), np.stack([U, V*.5+.5], -1), mat[0], kind=1.)
    b = float(smooth(bloom, .15, .95)); c0, c1, c2 = map(lin, disc)
    ang = np.linspace(0, 2*math.pi, 6, endpoint=False)
    for i in range(florets):
        f = math.sqrt((i+.5)/florets); a = i*2.39996
        rr = dr*1.06*f*(.35+.65*b); z = .17*R*(1-f**2.2)*(.5+.5*b)+.03*R
        h = R*(.030+.085*f**3*b)*(1+.25*rng.normal()*.6); w = R*.0155*(1+.2*f)
        lean = .55*f
        prof = np.array([[1, 0], [.95, .6], [1.45, .85], [.45, 1.0]])
        P = np.zeros((4, 6, 3))
        for q, (pr, ph) in enumerate(prof):
            P[q, :, 0] = rr+np.cos(ang)*w*pr+math.sin(lean)*h*ph; P[q, :, 1] = np.sin(ang)*w*pr
            P[q, :, 2] = z+math.cos(lean)*h*ph
        col = c0*(1-f)+c1*f if f < .55 else c1*(1-(f-.55)/.45)+c2*(f-.55)/.45
        C = np.stack([col*.45, col*.8, col*1.1, col*.9])[:, None, :]*rng.uniform(.85, 1.12)
        mb.grid(rotz(P, a), np.clip(C, 0, 1), None, mat[1], closed=True, kind=.5)
    th = np.linspace(0, 2*math.pi, 20, endpoint=False); s_ = np.linspace(0, 1, 7)   # dome beneath florets
    P = np.stack([np.outer(dr*s_*(.6+.4*b), np.cos(th)), np.outer(dr*s_*(.6+.4*b), np.sin(th)),
                  np.repeat((.16*R*(1-s_**2.2)*(.5+.5*b)+.03*R)[:, None], 20, 1)], -1)
    mb.grid(P, c0*.6, None, mat[1], closed=True)
    green, dg = lin('#5f7d43'), lin('#33502c')                                       # calyx
    s_ = np.linspace(0, 1, 6)
    P = np.stack([np.outer(R*(.05+.23*s_**.6*(.7+.3*b)), np.cos(th)), np.outer(R*(.05+.23*s_**.6*(.7+.3*b)), np.sin(th)),
                  np.repeat((-.17*R*(1-s_))[:, None], 20, 1)], -1)
    mb.grid(P, dg, None, mat[1], closed=True)
    for i in range(22):
        P, U, V = petal(R*.24, R*.07, R*.17, (1-b)*1.45+b*.55, -.5*b, z0=-.09*R, nu=5, nv=3)
        mb.grid(rotz(P, 2*math.pi*i/22), green*(.7+.3*(i % 2)), np.stack([U, V*.5+.5], -1), mat[1])

def bloomer(name, mats, stages=(0, .25, .5, .75, 1.), parent=None, **kw):
    """An aster whose opening is keyed through shape keys; returns (object, set_bloom(keys))."""
    sets = []
    for b in stages:
        mb = MB(); aster_mesh(mb, bloom=b, **kw); sets.append(mb)
    o = sets[0].object(name, mats, parent)
    o.shape_key_add(name='Basis', from_mix=False)
    for b, m in zip(stages[1:], sets[1:]):
        k = o.shape_key_add(name=f'open_{int(b*100)}', from_mix=False)
        k.data.foreach_set('co', m.verts().astype('f').ravel()); k.value = 0
    ks = o.data.shape_keys.key_blocks
    def drive(keys):
        f0, f1 = int(1+keys[0][0]*FPS), int(math.ceil(1+keys[-1][0]*FPS))
        T = [k[0] for k in keys]; Vv = [k[1] for k in keys]
        for f in range(f0, f1+1):
            t = (f-1)/FPS; i = max(0, min(len(T)-2, int(np.searchsorted(T, t))-1))
            b = Vv[i]+(Vv[i+1]-Vv[i])*float(smooth(t, T[i], T[i+1]))
            for q in range(1, len(stages)):
                lo, mid = stages[q-1], stages[q]; hi = stages[q+1] if q+1 < len(stages) else 9
                w = (b-lo)/(mid-lo) if b <= mid else (1-(b-mid)/(hi-mid) if hi != 9 else 1.)
                ks[q].value = min(1, max(0, w)); ks[q].keyframe_insert('value', frame=f)
    return o, drive

def tube(mb, pts, rad, col, sides=8, mat=0, n=None):
    """Smooth tube through control points (Catmull-Rom)."""
    p = np.array(pts, float); n = n or 8*(len(p)-1)+1
    q = np.vstack([2*p[0]-p[1], p, 2*p[-1]-p[-2]]); out = []
    for t in np.linspace(0, len(p)-1, n):
        i = min(int(t), len(p)-2); f = t-i; a, b, c, d = q[i:i+4]
        out.append(.5*(2*b+(c-a)*f+(2*a-5*b+4*c-d)*f*f+(3*b-a-3*c+d)*f**3))
    c = np.array(out); T = np.gradient(c, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    ref = np.array([.31, .95, .05]); N = np.cross(T, ref); N /= np.linalg.norm(N, axis=1)[:, None]; B = np.cross(T, N)
    a = np.linspace(0, 2*math.pi, sides, endpoint=False); r = np.broadcast_to(np.interp(np.linspace(0, 1, n), np.linspace(0, 1, np.size(rad)), np.atleast_1d(rad)), n)
    P = c[:, None]+r[:, None, None]*(np.cos(a)[None, :, None]*N[:, None]+np.sin(a)[None, :, None]*B[:, None])
    mb.grid(P, lin(col) if isinstance(col, str) else col, None, mat, closed=True)
    return c, T

def leaf(mb, at, az, L, W, pitch=.7, curl=-.9, col='#4f7040', mat=0, seed=0):
    P, U, V = petal(L, W, 0, pitch, curl, cup=.5, groove=.02, tip=1.6, nu=10, nv=5)
    c = lin(col)*(1+.18*np.cos(V*math.pi)[..., None])*(.8+.35*U[..., None])
    mb.grid(rotz(P, az)+np.array(at), np.clip(c, 0, 1), np.stack([U, V*.5+.5], -1), mat, kind=.75)

# ---------------------------------------------------------------- materials
def _mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    return m, nt, nt.nodes.new('ShaderNodeOutputMaterial')

def mat_attr(name='M_Petal', rough=.6, translucent=0, gain=1.):
    """Diffuse petal/leaf that reads the mesh colour attribute and lets some light through."""
    m, nt, o = _mat(name); N = nt.nodes.new; L = nt.links.new
    a = N('ShaderNodeAttribute'); a.attribute_name = 'Col'
    p = N('ShaderNodeBsdfPrincipled'); p.inputs['Roughness'].default_value = rough
    p.inputs['Specular IOR Level'].default_value = .25
    L(a.outputs['Color'], p.inputs['Base Color'])
    if translucent:
        t = N('ShaderNodeBsdfTranslucent'); x = N('ShaderNodeMixShader'); x.inputs[0].default_value = translucent
        L(a.outputs['Color'], t.inputs[0]); L(p.outputs[0], x.inputs[1]); L(t.outputs[0], x.inputs[2]); L(x.outputs[0], o.inputs[0])
    else: L(p.outputs[0], o.inputs[0])
    return m

def mat_flat(name, col, rough=.7, noise=.0, nscale=6., bump=0., bscale=40., emit=0., col2=None, spec=.2, coords='Object', ink=None, iscale=1.):
    """Solid material with optional blotchy variation towards col2 and a fine bump."""
    m, nt, o = _mat(name); N = nt.nodes.new; L = nt.links.new
    p = N('ShaderNodeBsdfPrincipled'); p.inputs['Roughness'].default_value = rough; p.inputs['Specular IOR Level'].default_value = spec
    p.inputs['Base Color'].default_value = hexc(col); L(p.outputs[0], o.inputs[0])
    tc = N('ShaderNodeTexCoord')
    if col2:
        n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = nscale; n.inputs['Detail'].default_value = 5
        L(tc.outputs[coords], n.inputs['Vector'])
        r = N('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .5-noise; r.color_ramp.elements[1].position = .5+noise
        r.color_ramp.elements[0].color = hexc(col); r.color_ramp.elements[1].color = hexc(col2)
        L(n.outputs[0], r.inputs[0]); L(r.outputs[0], p.inputs['Base Color'])
    if bump:
        n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = bscale; n.inputs['Detail'].default_value = 6
        L(tc.outputs[coords], n.inputs['Vector'])
        b = N('ShaderNodeBump'); b.inputs['Strength'].default_value = bump; b.inputs['Distance'].default_value = .02
        L(n.outputs[0], b.inputs['Height']); L(b.outputs[0], p.inputs['Normal'])
    if ink: m['ink'] = ink; m['iscale'] = iscale
    if emit: p.inputs['Emission Color'].default_value = hexc(col); p.inputs['Emission Strength'].default_value = emit
    return m

def mat_image(name, path, rough=.6):
    m, nt, o = _mat(name); N = nt.nodes.new; L = nt.links.new
    i = N('ShaderNodeTexImage'); i.image = bpy.data.images.load(path)
    p = N('ShaderNodeBsdfPrincipled'); p.inputs['Roughness'].default_value = rough; p.inputs['Specular IOR Level'].default_value = .25
    L(i.outputs[0], p.inputs['Base Color']); L(p.outputs[0], o.inputs[0]); return m

def emission(name, col, strength=1.):
    m, nt, o = _mat(name); e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = hexc(col); e.inputs[1].default_value = strength
    nt.links.new(e.outputs[0], o.inputs[0]); return m

def box(name, size, loc, mat, parent=None, bevel=0., rot=(0, 0, 0)):
    x, y, z = [s/2 for s in size]; me = bpy.data.meshes.new(name)
    v = [(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
    me.from_pydata(v, [], [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    me.materials.append(mat); o = link(bpy.data.objects.new(name, me), parent); o.location = loc; o.rotation_euler = rot
    if bevel: b = o.modifiers.new('Bevel', 'BEVEL'); b.width = bevel; b.segments = 2
    return o

# ---------------------------------------------------------------- drawing layers
def _ink(nt, kind, sc):
    """Hand-ruled surface marks (0..1) written to the Ink layer: brick, tile, cobble, crack, wood."""
    N = nt.nodes.new; L = nt.links.new; g = N('ShaderNodeNewGeometry'); sp = N('ShaderNodeSeparateXYZ'); L(g.outputs['Position'], sp.inputs[0])
    cb = N('ShaderNodeCombineXYZ'); L(sp.outputs[0], cb.inputs[0]); L(sp.outputs[1 if kind == 'cobble' else 2], cb.inputs[1])
    wob = N('ShaderNodeTexNoise'); wob.inputs['Scale'].default_value = 2.5; L(cb.outputs[0], wob.inputs['Vector'])
    ad = N('ShaderNodeVectorMath'); ad.operation = 'MULTIPLY_ADD'; ad.inputs[1].default_value = (.12,)*3; L(wob.outputs[1], ad.inputs[0]); L(cb.outputs[0], ad.inputs[2])
    def patch(lo, hi, s_):
        n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = s_; n.inputs['Detail'].default_value = 3; L(cb.outputs[0], n.inputs['Vector'])
        mr = N('ShaderNodeMapRange'); mr.inputs[1].default_value = lo; mr.inputs[2].default_value = hi; L(n.outputs[0], mr.inputs[0]); return mr.outputs[0]
    if kind in ('brick', 'tile', 'wood'):
        b = N('ShaderNodeTexBrick'); b.inputs['Scale'].default_value = sc; b.inputs['Mortar Size'].default_value = .012 if kind != 'tile' else .02; b.inputs['Color1'].default_value = b.inputs['Color2'].default_value = (0, 0, 0, 1); b.inputs['Mortar'].default_value = (1, 1, 1, 1)
        b.inputs['Brick Width'].default_value = {'brick': .5, 'tile': .3, 'wood': 6.}[kind]; b.inputs['Row Height'].default_value = {'brick': .2, 'tile': .28, 'wood': .25}[kind]; L(ad.outputs[0], b.inputs['Vector']); o = b.outputs[0]; p = patch(.52, .62, .9) if kind == 'brick' else patch(.30, .45, 1.3)
    elif kind == 'cobble':
        v = N('ShaderNodeTexVoronoi'); v.feature = 'DISTANCE_TO_EDGE'; v.inputs['Scale'].default_value = sc; L(ad.outputs[0], v.inputs['Vector']); c = N('ShaderNodeMath'); c.operation = 'LESS_THAN'; c.inputs[1].default_value = .05; L(v.outputs[0], c.inputs[0]); o = c.outputs[0]; p = patch(.3, .4, .5)
    else:
        n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = sc; n.inputs['Detail'].default_value = 5; L(cb.outputs[0], n.inputs['Vector']); a = N('ShaderNodeMath'); a.operation = 'COMPARE'; a.inputs[1].default_value = .5; a.inputs[2].default_value = .006; L(n.outputs[0], a.inputs[0]); o = a.outputs[0]; p = patch(.5, .58, 1.1)
    m = N('ShaderNodeMath'); m.operation = 'MULTIPLY'; L(o, m.inputs[0]); L(p, m.inputs[1]); return m.outputs[0]

def layers(spp=8, step_on_twos=True):
    """Switch the scene from finished renders to drawing layers: colour, light, outline ids, petal direction, ink marks."""
    s = bpy.context.scene; vl = s.view_layers[0]; c = s.cycles
    c.samples = int(os.environ.get('SPP', spp)); c.use_adaptive_sampling = False; c.use_denoising = False; c.max_bounces = c.diffuse_bounces = c.glossy_bounces = 0; c.pixel_filter_type = 'BLACKMAN_HARRIS'; c.filter_width = 1.3
    s.render.film_transparent = True; vl.use_pass_diffuse_color = vl.use_pass_diffuse_direct = vl.use_pass_emit = vl.use_pass_z = vl.use_pass_normal = True
    for n, t in (('Lid', 'COLOR'), ('Uvk', 'COLOR'), ('Ink', 'VALUE')): a = vl.aovs.add(); a.name = n; a.type = t
    for m in bpy.data.materials:
        nt = m.node_tree
        if not nt: continue
        N = nt.nodes.new; L = nt.links.new; at = N('ShaderNodeAttribute'); at.attribute_name = 'Lid'; oi = N('ShaderNodeObjectInfo'); wn = N('ShaderNodeTexWhiteNoise'); wn.noise_dimensions = '1D'; L(oi.outputs['Random'], wn.inputs['W'])
        ad = N('ShaderNodeVectorMath'); ad.operation = 'ADD'; L(at.outputs['Vector'], ad.inputs[0]); L(wn.outputs['Color'], ad.inputs[1]); fr = N('ShaderNodeVectorMath'); fr.operation = 'FRACTION'; L(ad.outputs[0], fr.inputs[0])
        o = N('ShaderNodeOutputAOV'); o.aov_name = 'Lid'; L(fr.outputs[0], o.inputs['Color'])
        au = N('ShaderNodeAttribute'); au.attribute_name = 'Uvk'; o = N('ShaderNodeOutputAOV'); o.aov_name = 'Uvk'; L(au.outputs['Vector'], o.inputs['Color'])
        o = N('ShaderNodeOutputAOV'); o.aov_name = 'Ink'; o.inputs['Value'].default_value = 0
        if m.get('ink') == 'flat': o.inputs['Value'].default_value = 2
        elif m.get('ink'): L(_ink(nt, m['ink'], m['iscale']), o.inputs['Value'])
    s.world.use_nodes = True
    for n in s.world.node_tree.nodes:
        if n.type == 'BACKGROUND':
            for l in list(n.inputs[1].links): s.world.node_tree.links.remove(l)
            n.inputs[1].default_value = 0
    for l in bpy.data.lights:
        if l.type != 'SUN': l.energy = 0
        else: l.angle = 0
    if step_on_twos:                                    # drawings hold for two frames, the camera does not
        cams = {o.animation_data.action for o in s.objects if o.animation_data and (o.type == 'CAMERA' or o.name.startswith('EMPTY_CamTarget'))}
        for a in bpy.data.actions:
            if a in cams: continue
            for lay in a.layers:
                for st in lay.strips:
                    for cb in st.channelbags:
                        for fc in cb.fcurves: q = fc.modifiers.new('STEPPED'); q.frame_step = 2; q.frame_offset = 1
    i = s.render.image_settings
    try: i.media_type = 'MULTI_LAYER_IMAGE'
    except (AttributeError, TypeError): pass
    i.file_format = 'OPEN_EXR_MULTILAYER'; i.color_depth = '16'; i.exr_codec = 'ZIP'

def ink_line(mb, pts, w=.004, n=None): tube(mb, pts, [w*.35, w, w*.8, w*.3], np.array([.012, .014, .02]), 5, n=n)

def person(name, mat, hair='long', hcol='#3a2622', top='#efe6d4', skin='#d9a383', arms='lean', trousers='#54607a', face=False, seed=0, stripe=None, collar=None):
    """A seated friend drawn like a manga background character. Back faces -Y (towards the camera), or the front if face=True.
       Returns (root, head pivot, hair pivot). One unit is one metre, hips at the origin."""
    r = np.random.default_rng(seed); root = empty(name); mb = MB(); BODY = r.uniform(0, 1, 3); a = np.linspace(0, 2*math.pi, 28, endpoint=False); F_ = -1 if face else 1
    def ring(rows, col, e=2.5, kind=0., lid=None, target=None, off=(0, 0, 0), sh=None):
        P = np.zeros((len(rows), 28, 3)); ca, sa = np.cos(a), np.sin(a); k = (np.abs(ca)**e+np.abs(sa)**e)**(-1/e)
        for i, (z, hw, hd, dy) in enumerate(rows): P[i, :, 0] = ca*k*hw; P[i, :, 1] = sa*k*hd+dy; P[i, :, 2] = z
        C = lin(col) if sh is None else np.stack([lin(col) if not sh(q[0]) else lin(stripe) for q in rows])[:, None, :]
        (target or mb).grid(P+np.array(off), C, None, closed=True, kind=kind, lid=lid)
    # torso: relaxed slouch, sloping shoulders, loose hem
    zs = np.array([-.03, .02, .07, .14, .22, .30, .38, .45, .505, .545, .575, .60]); hw = np.interp(zs, [-.03, .04, .14, .30, .45, .52, .56, .60], [.178, .192, .176, .168, .186, .172, .128, .058]); hd = np.interp(zs, [-.03, .1, .3, .45, .56, .60], [.13, .135, .115, .115, .085, .055])
    zz = np.linspace(-.03, .60, 34); W_ = np.interp(zz, zs, hw); D_ = np.interp(zz, zs, hd); lean = np.interp(zz, [-.03, .25, .5, .6], [0, -.02, .015, .045])*F_
    ring([(z, w*(1+.012*math.sin(z*60)), d, l) for z, w, d, l in zip(zz, W_, D_, lean)], top, sh=(lambda z: stripe and int((z+.03)/.045) % 2 == 1) if stripe else None, lid=BODY)
    ring([(.575, .070, .062, .04*F_), (.605, .062, .056, .047*F_), (.612, .056, .050, .048*F_)], collar or top)                               # neckline
    ring([(.56, .046, .046, .042*F_), (.61, .042, .043, .048*F_), (.68, .044, .046, .055*F_)], skin, e=2.)
    if not face:
        ring([(-.045, .235, .20, .10), (.02, .245, .21, .11), (.08, .20, .17, .15), (.10, .05, .05, .16)], trousers)
        for sx in (-1, 1): tube(mb, [(sx*.10, .10, .04), (sx*.21, .34, .10), (sx*.13, .50, .06)], [.085, .075, .05], trousers, 12)
    # arms
    for sx in (-1, 1):
        pose = arms if isinstance(arms, str) else arms[(sx+1)//2]
        pts = {'lean': [(.10, .012, .525), (.150, .01, .500), (.225, -.02, .42), (.262, -.075, .26), (.268, -.13, .09), (.275, -.16, .03)], 'knees': [(.10, .012, .525), (.150, .01, .500), (.232, .05, .41), (.238, .14, .27), (.17, .28, .22), (.09, .34, .21)],
               'point': [(.10, .015, .52), (.165, .02, .525), (.25, .05, .57), (.335, .10, .69), (.39, .15, .83), (.415, .17, .93)], 'chin': [(.10, 0, .525), (.150, 0, .500), (.225, -.06, .40), (.205, -.17, .25), (.13, -.18, .40), (.075, -.13, .565)], 'sill': [(.10, 0, .525), (.150, 0, .500), (.225, -.06, .38), (.21, -.16, .22), (.13, -.21, .20), (.05, -.225, .188)]}[pose]
        P3 = [(sx*x, y, z) for x, y, z in pts]; cut = P3[:-1]+[tuple(np.array(P3[-2])*.15+np.array(P3[-1])*.85)]
        tube(mb, cut, [.030, .056, .056, .052, .046, .049], top, 14, n=32); mb.l[-1] = np.tile(BODY, (len(mb.l[-1]), 1)); d = np.array(P3[-1])-np.array(P3[-2]); d /= np.linalg.norm(d); h = np.array(P3[-1])
        tube(mb, [h-d*.03, h+d*.015, h+d*.05, h+d*.085], [.024, .034, .032, .014], skin, 10)
        for k in range(3 if pose == 'point' else 0): tube(mb, [h+d*.06, h+d*(.12+.02*(k == 0))+np.array([(k-1)*.012, 0, 0])], [.010, .006], skin, 6)
        e0, e1 = np.array(P3[2]), np.array(P3[3]); yb = -.058*(1 if not face else 1)                                                         # sleeve creases
        for q in (.25, .6, .9): c = e0*(1-q)+e1*q; ink_line(mb, [c+np.array([-sx*.040, yb*.8, .012]), c+np.array([-sx*.010, yb*1.04, -.004]), c+np.array([sx*.018, yb*1.0, -.016*(1+q)])], .0032, 7)
    yb = lambda z, x: float(np.interp(z, zz, lean))-float(np.interp(z, zz, D_))*(1-min(.97, abs(x)/float(np.interp(z, zz, W_)))**2.5)**.4-.004
    for sx in (-1, 1):                                                                                                                         # shirt creases
        for (x0, z0), (x1, z1), (x2, z2) in (((.172, .435), (.150, .418), (.128, .425)), ((.165, .10), (.11, .13), (.06, .125)), ((.17, .045), (.12, .06), (.07, .05))):
            j = r.normal(0, .012, 6); ink_line(mb, [(sx*(x0+j[0]*.4), yb(z0, x0), z0+j[1]), (sx*(x1+j[2]), yb(z1, x1), z1+j[3]), (sx*(x2+j[4]), yb(z2, x2), z2+j[5])], .0034, 9)
    if not face: ink_line(mb, [(.004, yb(.36, 0), .36), (-.004, yb(.28, 0), .28), (.006, yb(.2, 0), .21)], .0022, 9)
    ink_line(mb, [(-.19, yb(.0, .185), .0), (-.1, yb(.0, .1), -.004), (.05, yb(.0, .05), .0), (.19, yb(.0, .185), -.003)], .003, 12)
    mb.object(name+'_Body', [mat], root)
    # head
    hd_ = empty(name+'_Head', (0, .05*F_, .605), root); hd_.scale = (1.24,)*3; mb = MB(); zc = .125
    ring([(zc+z, w, d, dy*F_) for z, w, d, dy in ((-.118, .012, .016, .045), (-.110, .034, .040, .038), (-.085, .058, .066, .022), (-.05, .075, .085, .008), (-.005, .083, .096, 0), (.045, .083, .098, -.004), (.09, .064, .078, -.006), (.115, .030, .040, -.006), (.121, .004, .006, -.006))], skin, e=2.15)
    if not (hair in ('long', 'bob')): [ring([(zc+z, w, .012, 0) for z, w in ((-.040, .004), (-.028, .012), (-.004, .017), (.016, .014), (.022, .003))], skin, off=(sx*.088, .01, 0)) for sx in (-1, 1)]
    if face:
        dep = lambda x, z: -.0965*math.sqrt(max(0, 1-(x/.090)**2-((z-.01)/.150)**2))-.0045-float(np.interp(-z, [.045, .062, .08], [0, .010, .022]))
        fl = lambda pts, w: ink_line(mb, [(x, dep(x, z), zc+z) for x, z in pts], w, 11)
        for sx in (-1, 1):
            fl([(sx*.056, -.030), (sx*.048, -.018), (sx*.036, -.013), (sx*.024, -.017), (sx*.016, -.028)], .0042)                              # smiling closed eye
            fl([(sx*.054, -.028), (sx*.062, -.024)], .0030)
            for k in range(3): P_ = [(sx*(.043+.008*k)-.003*j, dep(sx*(.043+.008*k)-.003*j, -.046-.011*j)-.001, zc-.046-.011*j) for j in (0, 1)]; tube(mb, P_, [.0014, .0010], '#c65f4c', 5)                                              # blush strokes
        fl([(-.016, -.071), (-.007, -.078), (.006, -.079), (.016, -.071)], .0030); fl([(.002, -.050), (.004, -.054)], .0020)
    hp = empty(name+'_Hair', (0, 0, zc+.05), hd_); hb = MB(); base = lin(hcol)
    B = -F_ if False else (-1 if not face else 1)                                                                                             # direction of the back of the head (y)
    def lock(az, length, w, flick=0., lift=1.02, start=.12, wave=0., arc=1.45, shade=1.):
        """A tapered clump of hair: over the skull from the crown, then hanging free."""
        t = np.linspace(0, 1, 15); S = .150*arc; tot = S+length; d = np.array([math.cos(az), math.sin(az)]); P = []
        for q in t*tot:
            if q < S: th = start+(arc-start)*q/S; rr, zz_ = math.sin(th), math.cos(th); g = 0
            else: g = q-S; rr, zz_ = math.sin(arc), math.cos(arc)
            k = lift*(1+.02*math.sin(q*40+az*3)); P.append((d[0]*(.092*rr*k+flick*g)+wave*math.sin(g*30+az)*.010, d[1]*(.106*rr*k+flick*g*.8), .098*zz_*k-g*(.97 if flick < .5 else .55)-.02))
        P = np.array(P); T = np.gradient(P, axis=0); nrm = np.stack([np.full(15, d[0]), np.full(15, d[1]), np.full(15, .25)], -1); sd = np.cross(T, nrm); sd /= np.linalg.norm(sd, axis=1)[:, None]+1e-9
        ww = w*np.clip(np.sin(np.pi*np.clip(t*.80+.12, 0, 1)), 0, 1)**.7*(1-t**7)+.0008; v = np.linspace(-1, 1, 5); G = P[:, None]+sd[:, None]*(ww[:, None]*v[None])[..., None]+nrm[:, None]*((1-v**2)*.006)[None, :, None]
        gl = np.exp(-((t*tot-S*.42)/.018)**2)*(1.2 if shade > .9 else .5); C = base[None, None]*shade*(1+1.9*gl[:, None, None]*(np.abs(v)[None, :, None] < .8))+gl[:, None, None]*.10
        hb.grid(G, np.clip(C, 0, 1), np.stack(np.meshgrid(t, v*.5+.5, indexing='ij'), -1), kind=.9)
    cap = [(z*.098-.02, .090*math.sqrt(max(0, 1-z*z))+.001, .104*math.sqrt(max(0, 1-z*z))+.001, 0) for z in np.linspace(-.75, 1, 14)]
    cap = [(z, w*(1 if z > -.0 else .97), d*.80, B*.020) for z, w, d, _ in cap]
    ring(cap, hcol, e=2., target=hb); hb.c[-1] = hb.c[-1]*.55
    back = lambda f: B*math.pi/2+f                                                                                                              # azimuth measured from the back of the head
    if hair == 'long':
        for lay, (n, L0, w, sh) in enumerate(((13, .25, .030, .72), (12, .23, .026, .95), (9, .19, .021, 1.1))):
            for f in np.linspace(-1.75, 1.75, n)+r.normal(0, .05, n): lock(back(f), L0*r.uniform(.86, 1.1)*(1-.10*abs(f)), w, .02+.03*abs(f), 1.03+.03*lay, wave=.6, shade=sh*r.uniform(.9, 1.1))
    elif hair == 'bob':
        for lay, (n, L0, w, sh) in enumerate(((14, .125, .030, .75), (12, .112, .024, 1.))):
            for f in np.linspace(-1.95, 1.95, n)+r.normal(0, .05, n): lock(back(f), L0*r.uniform(.85, 1.12), w, -.10, 1.05+.04*lay, shade=sh*r.uniform(.9, 1.1))
    elif hair == 'short':
        for lay, (n, L0, w, ar, sh) in enumerate(((13, .085, .025, 1.95, .7), (13, .050, .023, 1.7, .88), (13, .022, .021, 1.25, 1.), (10, .018, .018, .9, 1.12))):
            for f in np.linspace(-1.9-.15*lay, 1.9+.15*lay, n)+r.normal(0, .10, n): lock(back(f), L0*r.uniform(.6, 1.7), w, r.uniform(.0, .30)+.18*lay, 1.03+.035*lay, arc=ar*r.uniform(.92, 1.08), shade=sh*r.uniform(.88, 1.12))
    elif hair == 'bun':
        for f in np.linspace(-math.pi, math.pi, 26): lock(back(f), .062*(1-.22*abs(f)) if abs(f) < 1.7 else 0, .022, -.42, 1.04, start=.05, arc=2.05 if abs(f) < 1.7 else 1.35, shade=r.uniform(.8, 1.05))
        for lay in range(2):
            for f in np.linspace(-math.pi, math.pi, 11, endpoint=False):
                q = MB(); P, U, V = petal(.085, .034, .004, .25+.5*lay, 1.9, cup=.3, nu=9, nv=5); hb.grid(rotz(P, f+lay*.3)+np.array([0, -.03*F_, .070]), base*(.85+.3*lay+.5*np.exp(-((U-.5)/.1)**2)[..., None]), np.stack([U, V*.5+.5], -1), kind=.9)
        for sx in (-1, 1): lock(back(sx*.5), .035, .006, .1, 1.02, arc=1.75)
    elif hair == 'curly':
        for i in range(120):
            f = 1-2*(i+.5)/120; th = math.acos(f); ph = i*2.39996; p = np.array([math.sin(th)*math.cos(ph)*.108, math.sin(th)*math.sin(ph)*.118, f*.112])
            if p[1]*B < -.030 and p[2] < .040 or p[2] < -.088: continue
            t = np.linspace(0, 5.6, 12); rr = .024*r.uniform(.8, 1.2)*(1-t/9); n_ = p/np.linalg.norm(p); u_ = np.cross(n_, [.2, .3, .9]); u_ /= np.linalg.norm(u_); w_ = np.cross(n_, u_)
            tube(hb, [p+u_*rr_*math.cos(q)+w_*rr_*math.sin(q)+n_*.004*q for q, rr_ in zip(t, rr)], [.0085, .010, .005], base*r.uniform(.8, 1.45), 6, n=16)
    if face:                                                                                                                                     # fringe
        n = {'short': 12, 'bun': 9, 'curly': 0}.get(hair, 11)
        for f in np.linspace(-1.15, 1.15, n)+r.normal(0, .06, n): lock(back(math.pi+f), (.030 if abs(f) < .55 else .055)*r.uniform(.75, 1.25), .024, .02, 1.10, arc=1.25+.22*abs(f), shade=r.uniform(.85, 1.1))
    mb.object(name+'_Face', [mat], hd_); hb.object(name+'_Locks', [mat], hp); return root, hd_, hp

# ---------------------------------------------------------------- output
def track(points, path, step=1):
    """Write the on-screen position (x, y in 0..1, y down) of named points for every frame."""
    s = bpy.context.scene; out = {}
    for f in range(s.frame_start, s.frame_end+1, step):
        s.frame_set(f); d = {}
        for n, (ob, off) in points.items():
            c = world_to_camera_view(s, s.camera, ob.matrix_world @ Vector(off)); d[n] = [c.x, 1-c.y, c.z]
        out[f] = d
    json.dump(out, open(path, 'w'))

EXT = 'exr'
def cli(out):
    """Usage: reel.py still 40 120 | anim [first last step] | blend file"""
    import time
    layers(); a = sys.argv[1:]; s = bpy.context.scene; os.makedirs(out, exist_ok=True)
    def one(f):
        s.frame_set(f); s.render.filepath = f'{out}/f{f:04d}.{EXT}'; t = time.time()
        bpy.ops.render.render(write_still=True); print(f'FRAME {f} {time.time()-t:.1f}s', flush=True)
    if a[0] == 'still':
        s.render.resolution_percentage = int(os.environ.get('PCT', 35)); s.cycles.samples = int(os.environ.get('SPP', 6))
        for f in a[1:]: one(int(f))
    elif a[0] == 'anim':
        s.render.resolution_percentage = int(os.environ.get('PCT', 100)); s.cycles.samples = int(os.environ.get('SPP', s.cycles.samples))
        first, last, step = (int(x) for x in (a[1:] or [1, s.frame_end, 1]))
        for f in range(first, min(last, s.frame_end)+1, step):
            if not os.path.exists(f'{out}/f{f:04d}.{EXT}'): one(f)
    elif a[0] == 'blend': bpy.ops.wm.save_as_mainfile(filepath=a[1], compress=True)
