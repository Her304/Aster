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
    def __init__(s): s.v=[]; s.c=[]; s.uv=[]; s.f=[]; s.m=[]; s.n=0
    def grid(s, P, C, UV=None, mat=0, closed=False):
        nu, nv = P.shape[:2]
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
            mb.grid(rotz(P, a), np.clip(C, 0, 1), np.stack([U, V*.5+.5], -1), mat[0])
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
        mb.grid(rotz(P, a), np.clip(C, 0, 1), None, mat[1], closed=True)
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
    mb.grid(rotz(P, az)+np.array(at), np.clip(c, 0, 1), np.stack([U, V*.5+.5], -1), mat)

# ---------------------------------------------------------------- materials
def _mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    return m, nt, nt.nodes.new('ShaderNodeOutputMaterial')

def mat_attr(name='M_Petal', rough=.6, translucent=.3, gain=1.):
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

def mat_flat(name, col, rough=.7, noise=.0, nscale=6., bump=0., bscale=40., emit=0., col2=None, spec=.2, coords='Object'):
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

def cli(out):
    """Usage: reel.py still 40 120 | anim [first last step] | blend file"""
    import time
    a = sys.argv[1:]; s = bpy.context.scene; os.makedirs(out, exist_ok=True)
    def one(f):
        s.frame_set(f); s.render.filepath = f'{out}/f{f:04d}.png'; t = time.time()
        bpy.ops.render.render(write_still=True); print(f'FRAME {f} {time.time()-t:.1f}s', flush=True)
    if a[0] == 'still':
        s.render.resolution_percentage = int(os.environ.get('PCT', 35)); s.cycles.samples = int(os.environ.get('SPP', 16))
        for f in a[1:]: one(int(f))
    elif a[0] == 'anim':
        s.render.resolution_percentage = int(os.environ.get('PCT', 100)); s.cycles.samples = int(os.environ.get('SPP', s.cycles.samples))
        first, last, step = (int(x) for x in (a[1:] or [1, s.frame_end, 1]))
        for f in range(first, min(last, s.frame_end)+1, step):
            if not os.path.exists(f'{out}/f{f:04d}.png'): one(f)
    elif a[0] == 'blend': bpy.ops.wm.save_as_mainfile(filepath=a[1], compress=True)
