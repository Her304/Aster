"""Reel 1: old townhouses at dusk. Each window opens on a different version of you."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from bl import *
OUT = os.environ['OUT']; rng = np.random.default_rng(7); R_ = random.Random(3)
s = reset(9.25, samples=36)

# --- dusk sky
world('#7d95bd', '#f0c3a0', .85)
nt = s.world.node_tree; ra = next(n for n in nt.nodes if n.type == 'VALTORGB').color_ramp
ra.elements[0].position = 0; ra.elements[0].color = hexc('#f3c39a'); ra.elements[1].position = .62; ra.elements[1].color = hexc('#4f6a9c')
e = ra.elements.new(.16); e.color = hexc('#e3a9a4'); e = ra.elements.new(.34); e.color = hexc('#93a0c4')
N = nt.nodes.new; L = nt.links.new; rn = next(n for n in nt.nodes if n.type == 'VALTORGB'); bg = next(n for n in nt.nodes if n.type == 'BACKGROUND')
tc = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (2, 2, 9); n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1.7; n.inputs['Detail'].default_value = 6; n.inputs['Distortion'].default_value = .6
r2 = N('ShaderNodeValToRGB'); r2.color_ramp.elements[0].position = .52; r2.color_ramp.elements[1].position = .72; r2.color_ramp.elements[0].color = (0, 0, 0, 1); r2.color_ramp.elements[1].color = (.75, .75, .75, 1)
mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[7].default_value = hexc('#f6c9b0')
L(tc.outputs['Generated'], mp.inputs[0]); L(mp.outputs[0], n.inputs['Vector']); L(n.outputs[0], r2.inputs[0]); L(r2.outputs[0], mx.inputs[0]); L(rn.outputs[0], mx.inputs[6]); L(mx.outputs[2], bg.inputs[0])

def boxes(name, items, mats, parent=None):
    """items: (centre xyz, size xyz, material index) merged into one mesh"""
    V, F, M = [], [], []
    for (c, d, m) in items:
        k = len(V); x, y, z = [q/2 for q in d]
        V += [(c[0]+a*x, c[1]+b*y, c[2]+e*z) for a, b, e in ((-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1))]
        F += [tuple(k+i for i in f) for f in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7))]; M += [m]*6
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.polygons.foreach_set('material_index', M)
    for m in mats: me.materials.append(m)
    return link(bpy.data.objects.new(name, me), parent)

def prism(name, outline, y0, y1, mat):
    n = len(outline); V = [(x, y0, z) for x, z in outline]+[(x, y1, z) for x, z in outline]
    F = [tuple(range(n)), tuple(range(2*n-1, n-1, -1))]+[(i, i+n, (i+1) % n+n, (i+1) % n) for i in range(n)]
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.materials.append(mat); me.validate(); return link(bpy.data.objects.new(name, me))

M = lambda n, a, b, sc=.9, bump=.5, bs=14, rough=.95: mat_flat('M_'+n, a, rough, .16, sc, bump, bs, col2=b, spec=.06, coords='Object')
trim = M('Trim', '#e9dcc2', '#d9c7a6', 2); roof = M('Roof', '#8c4a3a', '#6d3a35', 2.5, .8, 9); roof2 = M('Slate', '#56607a', '#434d66', 2.5, .8, 9); dark = mat_flat('M_Dark', '#2a2630', .9)
iron = mat_flat('M_Iron', '#23302c', .6); stone = M('Stone', '#b9ab95', '#94897c', 1.6, .8, 20)
petal_m = mat_attr('M_Petal', .7, .25); leafm = petal_m

# --- windows
WORDS = {}; POINTS = {}
def friend(style, x, y, z, k, mat, parent):
    mb = MB()
    def blob(rings):
        a = np.linspace(0, 2*math.pi, 16, endpoint=False); P = np.zeros((len(rings), 16, 3))
        for i, (h, rx, ry) in enumerate(rings): P[i, :, 0] = np.cos(a)*rx; P[i, :, 1] = np.sin(a)*ry; P[i, :, 2] = h
        mb.grid(P, lin('#3a1f14'), None, closed=True)
    blob([(-.5, .30, .1), (-.1, .335, .1), (.08, .345, .1), (.17, .31, .09), (.22, .19, .08), (.25, .09, .06), (.29, .062, .05), (.40, .06, .05)])
    q = np.linspace(-1, 1, 13); c = lambda w: np.sqrt(np.clip(1-q*q, 0, 1))*w+.002; H = .475
    blob([(H+.150*a, b, b*.6) for a, b in zip(q, c(.112))])
    if style == 0: blob([(H-.115, .085, .05), (H-.10, .150, .06), (H, .152, .07), (H+.09, .135, .07), (H+.155, .08, .05), (H+.175, .01, .01)])   # bob
    if style == 1: blob([(H+.03+.145*a, b, b*.6) for a, b in zip(q, c(.122))]); blob([(H+.215+.062*a, b, b*.7) for a, b in zip(q, c(.066))])       # bun
    if style == 2: blob([(H+.01, .122, .07), (H+.09, .130, .07), (H+.15, .10, .06), (H+.185, .05, .04), (H+.19, .01, .01)])                         # short
    o = mb.object('Friend', [mat], parent); o.location = (x, y, z); o.scale = (k, k, k); return o

def you(kind, base, tip, deep, parent, w):
    """The same aster, as each friend sees it, in a pot on the sill."""
    root = empty('You_'+kind, (0, -.10, .02), parent); mb = MB(); rr = np.random.default_rng(abs(hash(kind)) % 999 if False else len(kind)*7)
    spec = {'one': [(0, .52, .21, 1.)], 'bud': [(0, .42, .20, .12)], 'three': [(-.24, .46, .15, 1.), (0, .46, .15, 1.), (.24, .46, .15, 1.)], 'big': [(0, .60, .33, 1.)],
            'mess': [(-.05, .62, .16, 1.), (.17, .43, .15, .7), (-.22, .38, .17, 1.), (.05, .30, .13, .5), (.27, .62, .12, 1.)], 'spiky': [(0, .58, .25, .55)], 'droop': [(.12, .33, .2, .85)]}[kind]
    for x, h, R, b in spec:
        lean = .55 if kind == 'droop' else rr.normal(0, .06); c, _ = tube(mb, [(x*.35, 0, .2), (x*.6-lean*.1, 0, .2+h*.45), (x, 0, .2+h)], [.016, .011], '#4f6a40', 5)
        f = MB(); aster_mesh(f, bloom=b, R=R, petals=(20, 16, 11), florets=60, nu=7, nv=5, base=base, tip=tip, deep=deep, seed=int(h*100))
        T = np.array(Matrix.Rotation(rr.normal(0, .25)+(lean if kind == 'droop' else 0), 3, 'Y') @ Matrix.Rotation(1.12 if b > .5 and kind != 'spiky' else .35, 3, 'X')); 
        V = [p@T.T+np.array([x, 0, .2+h]) for p in f.v]; mb.f += [q+mb.n for q in f.f]; mb.v += V; mb.c += f.c; mb.uv += f.uv; mb.m += f.m; mb.n += f.n
        leaf(mb, c[4], rr.uniform(2.5, 4), .22, .07, .5, -.8, '#56733f'); leaf(mb, c[3], rr.uniform(-.8, .6), .2, .06, .5, -.8, '#56733f')
    a = np.linspace(0, 2*math.pi, 18, endpoint=False); prof = [(0, .10), (.02, .11), (.17, .145), (.175, .165), (.215, .165), (.215, .13), (.19, .12)]; kx = 2.0 if kind == 'three' else 1.
    mb.grid(np.stack([np.stack([np.cos(a)*r*kx, np.sin(a)*r, np.full(18, z)], -1) for z, r in prof]), lin('#b4694a'), None, closed=True)
    mb.object('You_'+kind+'_Mesh', [petal_m], root); return root

KINDS = [('one', '#8f6fcb', '#c3aee6', '#5d3f96'), ('mess', '#dd6f8f', '#f2adbf', '#a83f63'), ('bud', '#a9b8ea', '#d5def7', '#7081c4'), ('big', '#ee8f4a', '#fbc48a', '#c25f22'),
         ('three', '#f0eadb', '#fffdf4', '#cfc3a4'), ('droop', '#e3bd4a', '#f7e08f', '#b58a1f'), ('spiky', '#6b2f7d', '#9a57ad', '#3e1650'), ('one', '#f0b3c5', '#fbdde5', '#d07f9b')]
wn = [0]
def window(x, z, w, h, t, shut, word=None, kind=None, y=0.):
    i = wn[0]; wn[0] += 1; root = empty(f'Window_{i}', (x, y, z)); d = .62
    kind = kind or KINDS[R_.randrange(8)]
    glow = mat_flat(f'M_Glow_{i}', ['#ffc56e', '#ffb85c', '#ffd08a', '#f9b06a'][i % 4], .9); p = next(q for q in glow.node_tree.nodes if q.type == 'BSDF_PRINCIPLED')
    p.inputs['Emission Color'].default_value = hexc(['#ffb552', '#ffa648', '#ffc26a', '#f79f47'][i % 4]); es = p.inputs['Emission Strength']; pk = 1.0 if word else .82
    for a, v in ((max(0, t-.03), .02), (t+.10, .4), (t+.35, pk)): es.default_value = v; es.keyframe_insert('default_value', frame=1+a*FPS)
    box('Room', (w, .02, h), (0, d, h/2), glow, root)
    boxes('Reveal', [((-w/2-.012, d/2-.012, h/2), (.04, d, h), 0), ((w/2+.012, d/2-.012, h/2), (.04, d, h), 0), ((0, d/2-.012, h+.012), (w, d, .04), 0)], [trim], root)
    items = [((0, -.10, -.06), (w+.34, .34, .11), 0), ((0, -.04, h+.13), (w+.36, .16, .16), 0), ((0, -.07, h+.24), (w+.52, .24, .06), 0)]     # sill and lintel
    f = .05; items += [((sx*(w/2-f/2), .34, h/2), (f, .05, h), 0) for sx in (-1, 1)]+[((0, .34, h-f/2), (w, .05, f), 0), ((0, .34, f/2), (w, .05, f), 0), ((0, .34, h*.70), (w, .04, .035), 0)]
    items += [((0, .34, h*.85), (.035, .04, h*.3), 0)]
    boxes('Frame', items, [trim], root)
    fm = friend_m; friend(i % 3, w*(.17 if i % 2 else -.17), .50, .30, 1.0, fm, root)
    if word or R_.random() < .75: q = you(*kind, root, w); q.location.x = w*(-.10 if i % 2 else .12); q.location.y = .235; key(q, 'scale', [(0, (.001,)*3), (t+.10, (.001,)*3), (t+.62, (.95,)*3)], 'BACK', 'EASE_OUT')
    # curtains
    mb = MB()
    for sx in (-1, 1):
        u = np.linspace(0, 1, 13); zz = np.linspace(0, h, 7); U, Zz = np.meshgrid(u, zz, indexing='ij'); ww = .24*w*(.55+.45*np.abs(Zz/h-.35)**.7)
        mb.grid(np.stack([sx*(w/2-U*ww), .41+.02*np.sin(U*18), Zz], -1), lin('#f3dfbb'))
    mb.object('Curtain', [petal_m], root)
    for sx in (-1, 1):                                     # shutters, hinged at the jambs
        hinge = empty(f'Hinge_{i}_{sx}', (sx*w/2, -.05, 0), root); sw = w/2
        it = [((-sx*sw/2, 0, .04), (sw, .05, .08), 0), ((-sx*sw/2, 0, h-.04), (sw, .05, .08), 0), ((-sx*sw/2, 0, h*.5), (sw, .05, .07), 0), ((-sx*.034, 0, h/2), (.07, .058, h+.006), 0), ((-sx*(sw-.036), 0, h/2), (.07, .058, h+.006), 0)]
        ns = 15; it += [((-sx*sw/2, .0, .1+(h-.2)*(q+.5)/ns), (sw-.1, .03, (h-.2)/ns*.62), 0) for q in range(ns)]
        boxes('Shutter', it, [shut], hinge); full = -sx*2.72 if sx > 0 else 2.72
        full = -2.72 if sx < 0 else 2.72
        key(hinge, 'rotation_euler', [(0, 0), (max(t-.10, .01), 0), (t, -full*.02), (t+.55, full*(1+R_.uniform(-.05, .03)))] if t > .15 else [(0, full*.12), (t+.6, full)], 'BACK', 'EASE_OUT', 2)
    if word: POINTS[word] = (root, (0, -.3, -.42)); WORDS[word] = t+.18
    return root
friend_m = mat_flat('M_Silhouette', '#7a3d1c', .95)

# --- houses: x centre, width, floors, wall colours, gable, shutters
TH = {'green': M('Sh_Green', '#3f6350', '#35523f', 3), 'plum': M('Sh_Plum', '#6d5390', '#584276', 3), 'blue': M('Sh_Blue', '#4a6c8c', '#3c5872', 3)}
W0, H0 = 1.0, 1.55; GF = 3.3; FH = 2.62
houses = [(-4.95, 4.9, 3, ('#d9b061', '#c59a4c'), 'step', TH['green'], roof2, .0), (0, 5.0, 3, ('#cf9183', '#b97a70'), 'bell', TH['blue'], roof, .28), (4.95, 4.9, 3, ('#8fa6a0', '#768e8a'), 'pitch', TH['plum'], roof, -.12)]
ORDER = {}   # (house, floor, col) -> (time, word, kind)
ORDER[(1, 2, 1)] = (.28, 'calm', KINDS[0]); ORDER[(1, 2, 0)] = (1.25, 'chaotic', KINDS[1]); ORDER[(2, 2, 0)] = (1.75, 'loud', KINDS[3]); ORDER[(0, 2, 1)] = (2.2, 'shy', KINDS[2])
ORDER[(2, 1, 1)] = (2.65, 'scary', KINDS[6]); ORDER[(0, 1, 1)] = (3.05, 'always late', KINDS[5]); ORDER[(2, 0, 0)] = (3.4, 'organised', KINDS[4]); ORDER[(0, 0, 0)] = (3.75, 'so soft', KINDS[7])
rest = [(a, b, c) for a in range(3) for b in range(3) for c in range(2) if (a, b, c) not in ORDER]; R_.shuffle(rest)
for i, k in enumerate(rest): ORDER[k] = (4.0+i*.145, None, None)
for hi, (cx, hw, nf, (ca, cb), gab, shut, rf, dz) in enumerate(houses):
    wall = M(f'Wall{hi}', ca, cb, .8, .7, 7); top = GF+FH*nf+dz; it = []
    cols = [cx-1.17, cx+1.17]; zb = GF+dz
    it.append(((cx, .25, zb/2+.30), (hw, .5, zb+.6), 0))
    for f in range(nf):
        z0 = zb+f*FH+.62; edges = [cx-hw/2]+sum([[c-W0/2, c+W0/2] for c in cols], [])+[cx+hw/2]
        for a, b in zip(edges[::2], edges[1::2]): it.append((((a+b)/2, .25, z0+H0/2), (b-a, .5, H0), 0))
        zt = z0+H0; zn = zb+(f+1)*FH+.62 if f < nf-1 else top+.5; it.append(((cx, .25, (zt+zn)/2), (hw, .5, zn-zt), 0))
        for ci, c in enumerate(cols):
            t, wd, kd = ORDER[(hi, f, ci)]; window(c, z0, W0, H0, t, shut, wd, kd)
    boxes(f'House{hi}', it, [wall]); boxes(f'Bands{hi}', [((cx, -.06, zb+.12), (hw, .16, .16), 0), ((cx, -.10, top+.42), (hw+.1, .3, .2), 0)]+[((cx+sx*(hw/2-.12), -.02, top/2+.3), (.22, .1, top), 0) for sx in (-1, 1)], [trim])
    e = top+.5
    if gab == 'step':
        st = 5; ol = [(cx-hw/2, e)]
        for q in range(st): x = hw/2*(1-q/st); ol += [(cx-x, e+.55*(q+1)), (cx-hw/2*(1-(q+1)/st), e+.55*(q+1))]
        ol = ol[:-1]+[(cx+(cx-a), b) for a, b in ol[::-1][1:]]; prism('Gable', ol, 0, .5, wall)
        boxes('Caps', [((cx+sx*hw/2*(1-(q+.5)/st), .2, e+.55*(q+1)+.04), (hw/2/st+.12, .62, .09), 0) for q in range(st) for sx in (-1, 1)], [trim])
    elif gab == 'bell':
        q = np.linspace(0, 1, 16); xs = hw/2*(1-.60*smooth(q, .0, .55)-.12*q); zs = e+2.35*q; ol = [(cx-a, b) for a, b in zip(xs, zs)]+[(cx-math.cos(a)*.7*1.0, e+2.35+math.sin(a)*.55) for a in np.linspace(0, math.pi, 12)[1:-1]]+[(cx+a, b) for a, b in zip(xs[::-1], zs[::-1])]
        prism('Gable', ol, 0, .5, wall)
        mb = MB(); tube(mb, [(a, -.02, b) for a, b in ol], .075, '#e9dcc2', 8, n=120); mb.object('GableTrim', [trim_attr := mat_attr('M_TrimA', .9, 0)])
    else:
        prism('Gable', [(cx-hw/2, e), (cx+hw/2, e), (cx, e+2.6)], 0, .5, wall)
        for sx in (-1, 1):
            o = box('Eave', (3.75, 1.1, .16), (cx+sx*hw/4*1.03, .1, e+1.36), roof2, rot=(0, sx*math.atan2(2.6, hw/2), 0))
    mb = MB(); a = np.linspace(0, 2*math.pi, 20, endpoint=False)      # round attic window
    boxes('Attic', [((cx, -.02, e+.95), (.62, .1, .62), 0), ((cx, -.06, e+.95), (.44, .1, .44), 1), ((cx, -.10, e+.95), (.04, .1, .44), 0), ((cx, -.10, e+.95), (.44, .1, .04), 0)], [trim, dark]).rotation_euler = (0, 0, 0)
    prism('RoofBack', [(cx-hw/2, e), (cx+hw/2, e), (cx, e+2.5)], .5, 7, rf)
    boxes('Chimney', [((cx+1.45, 2.2, e+1.9), (.6, .6, 1.9), 0), ((cx+1.45, 2.2, e+2.9), (.75, .75, .16), 1)], [roof, trim])
    # ground floor
    boxes('Shop', [((cx-.95, -.04, 1.55), (2.2, .12, 1.9), 0), ((cx-.95, -.08, 1.55), (2.0, .12, 1.7), 1), ((cx-.95, -.12, 1.55), (.06, .1, 1.7), 0), ((cx+1.35, -.04, 1.35), (1.25, .12, 2.7), 0), ((cx+1.35, -.08, 1.25), (1.0, .12, 2.4), 2)], [trim, mat_flat(f'M_Shop{hi}', '#ffbf6b', .9, emit=.85), shut])
    aw = box('Awning', (2.5, 1.0, .06), (cx-.95, -.5, 2.80), [M('Aw1', '#e6d7b8', '#d2bf99'), M('Aw2', '#8f6fb0', '#79599b'), M('Aw3', '#d08a5a', '#b87446')][hi], rot=(.45, 0, 0))

# --- street, distance, lamps
box('Street', (60, 60, .1), (0, -20, -.05), M('Cobble', '#8d8794', '#6f6a7c', 3, 1., 5))
for x, z, w in ((-13, 9, 8), (13.5, 8, 9), (-10, 12.5, 4), (11, 12, 5)): box('Far', (w, 4, z*2), (x, 12, 0), M(f'Far{x}', '#8b86a6', '#7a7698'))
for x, w in ((-9.8, 4.6), (9.8, 4.6)):
    box('Side', (w, .5, 26), (x, .35, 0), M(f'Side{x}', '#b59a86', '#9b8378'))
prism('Spire', [(-8.6, 12), (-6.8, 12), (-7.7, 21.5)], 16, 17, roof2)
for sx in (-1, 1):
    mb = MB(); tube(mb, [(sx*4.6, -5, 0), (sx*4.6, -5, 1.6), (sx*4.6, -5, 3.0)], [.09, .06, .05], '#23302c', 8); mb.object('Post', [petal_m])
    box('Lamp', (.36, .36, .5), (sx*4.6, -5, 3.25), emission('M_Lamp', '#ffc56e', 1.0)); box('LampCap', (.5, .5, .1), (sx*4.6, -5, 3.55), iron); box('LampCap2', (.22, .22, .12), (sx*4.6, -5, 3.64), iron); light('POINT', (sx*4.6, -5.5, 3.3), (0, 0, 0), 160, '#ffbe73', .3)

# --- you, on the ledge opposite
LZ = 6.42; LY = -27.
box('Ledge', (12, 1.5, .34), (0, LY-.1, LZ-.17), stone, bevel=.04); box('Ledge_Face', (12, .9, 8), (0, LY+.05, LZ-4.3), stone)
hero = empty('Hero', (0, LY, LZ)); hero.scale = (1.22,)*3; mb = MB(); a = np.linspace(0, 2*math.pi, 36, endpoint=False)
prof = [(0, .15), (.01, .165), (.27, .215), (.275, .245), (.345, .245), (.345, .205), (.30, .19), (.30, .0)]
mb.grid(np.stack([np.stack([np.cos(a)*r, np.sin(a)*r, np.full(36, z)], -1) for z, r in prof]), lin('#b9694a'), None, closed=True); mb.object('Hero_Pot', [petal_m], hero)
sway = empty('Hero_Sway', (0, 0, .30), hero); mb = MB(); c, _ = tube(mb, [(0, 0, 0), (.035, 0, .3), (-.01, -.02, .62)], [.022, .016], '#557245', 8)
for k, az, l in ((4, .2, .34), (6, 3.3, .32), (9, -.4, .26), (11, 2.8, .22)): leaf(mb, c[k], az, l, l*.3, .6, -1.0, '#5c7c46')
mb.object('Hero_Stem', [petal_m], sway)
hh = MB(); aster_mesh(hh, R=.34, seed=5, base='#8f6fcb', tip='#ccb8ee', deep='#5d3f96', florets=150); hd = hh.object('Hero_Head', [petal_m], sway); hd.location = (-.01, -.03, .63)
key(hd, 'rotation_euler', [(0, .55), (5.2, .62), (6.8, 1.12)], 'SINE', 'EASE_IN_OUT', 0); key(sway, 'rotation_euler', [(0, -.03), (3, .03), (6, -.03), (9.25, .03)], 'SINE', 'EASE_IN_OUT', 1)

mb = MB(); rr = np.random.default_rng(31)                                 # ivy over the edge of the ledge
for x0, ln in ((1.35, 1.5), (1.62, 2.2), (1.95, 1.7), (-1.75, 1.3), (-2.0, 1.9)):
    pts = [(x0, LY-.1, LZ+.03), (x0+.03, LY-.70, LZ+.06), (x0+.05, LY-.90, LZ-.15)]+[(x0+.05+rr.normal(0, .06), LY-.93, LZ-.15-ln*q) for q in (.35, .7, 1.)]
    c, _ = tube(mb, pts, [.014, .006], '#56663f', 5, n=46)
    for p_ in c[4:]:
        L_ = rr.uniform(.10, .17); leaf(mb, p_+np.array([0, -.02, .02]), rr.choice([rr.uniform(-2.9, -2.), rr.uniform(-1.2, -.2)]), L_, L_*.75, .2, -1.3, ['#4d6b45', '#5f7d4d', '#6f8a5a'][rr.integers(3)])
mb.object('Ivy', [petal_m])
light('SUN', (-14, -16, 12), (0, 0, 6), 1.7, '#ffc4a4', .12, 'LGT_Afterglow')
light('AREA', (2.5, -31, 8.5), (0, -27, 6), 80, '#ffe0c0', 2.5, 'LGT_Hero')

# --- camera: from one window back to the whole street
wx, wz = houses[1][0]+1.17, GF+.28+2*FH+.62+H0/2
cam, tgt = camera((wx, -4.6, wz), (wx, 0, wz-.12), 50)
T = 5.3
key(cam, 'location', [(0, -4.35), (1.05, -4.75), (T, -36), (9.25, -36.5)], 'SINE', 'EASE_IN_OUT', 1)
key(cam, 'location', [(0, wx-.25), (1.05, wx-.1), (T, 0)], 'SINE', 'EASE_IN_OUT', 0); key(cam, 'location', [(0, wz), (1.05, wz), (T, 8.1)], 'SINE', 'EASE_IN_OUT', 2)
key(tgt, 'location', [(0, wx), (1.05, wx), (T, 0)], 'SINE', 'EASE_IN_OUT', 0); key(tgt, 'location', [(0, wz-.12), (1.05, wz-.12), (T, 8.1)], 'SINE', 'EASE_IN_OUT', 2)
s.cycles.max_bounces = 3
track(POINTS, os.path.join(os.path.dirname(OUT), 'r01_points.json')); json.dump(WORDS, open(os.path.join(os.path.dirname(OUT), 'r01_words.json'), 'w'))
cli(OUT)
