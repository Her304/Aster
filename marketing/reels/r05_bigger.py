"""Reel 5: dreamlike giant flower. SHOT=A (you, according to you) or SHOT=B (according to them)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from bl import *
SHOT = os.environ.get('SHOT', 'B'); OUT = os.environ['OUT']+'_'+SHOT
LEN = {'A': 2.75, 'B': 7.25}[SHOT]
s = reset(LEN, samples=40); rng = np.random.default_rng(12)
FOG = '#eadfda'
world('#c3ccd3', '#e9e4da', 1.0)
def cloudy():
    nt = bpy.context.scene.world.node_tree; N = nt.nodes.new; L = nt.links.new; bg = next(n for n in nt.nodes if n.type == 'BACKGROUND')
    tc = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.3, 1.3, 3.4); mp.inputs['Location'].default_value = (.35, 0, .2)
    n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 2.1; n.inputs['Detail'].default_value = 9; n.inputs['Roughness'].default_value = .56; n.inputs['Distortion'].default_value = .35
    key(mp, 'rotation', [], ) if False else None
    ra = N('ShaderNodeValToRGB'); e = ra.color_ramp.elements; e[0].position = .40; e[1].position = .66; e[0].color = hexc('#b9c6d6'); e[1].color = hexc('#fbf1ea'); m = ra.color_ramp.elements.new(.52); m.color = hexc('#e6d3da')
    sp = N('ShaderNodeSeparateXYZ'); h = N('ShaderNodeMapRange'); h.inputs['From Min'].default_value = 0; h.inputs['From Max'].default_value = .42; h.interpolation_type = 'SMOOTHSTEP'
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[6].default_value = hexc('#f1e3da')
    L(tc.outputs['Generated'], mp.inputs[0]); L(mp.outputs[0], n.inputs['Vector']); L(n.outputs[0], ra.inputs[0]); L(tc.outputs['Generated'], sp.inputs[0]); L(sp.outputs[2], h.inputs[0])
    L(h.outputs[0], mx.inputs[0]); L(ra.outputs[0], mx.inputs[7]); L(mx.outputs[2], bg.inputs[0]); bg.inputs[1].default_value = 1.05
    mp.inputs['Location'].keyframe_insert('default_value', frame=1); mp.inputs['Location'].default_value = (.47, 0, .2); mp.inputs['Location'].keyframe_insert('default_value', frame=s.frame_end)
cloudy()

def fog(m, k, start=0., col=FOG):
    """Aerial perspective: blend a material towards the mist by its distance from the camera."""
    nt = m.node_tree; out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); src = out.inputs[0].links[0].from_socket
    N = nt.nodes.new; L = nt.links.new
    cd = N('ShaderNodeCameraData'); a = N('ShaderNodeMath'); a.operation = 'SUBTRACT'; a.inputs[1].default_value = start
    b = N('ShaderNodeMath'); b.operation = 'MULTIPLY'; b.inputs[1].default_value = -k; b.use_clamp = False
    mx = N('ShaderNodeMath'); mx.operation = 'MAXIMUM'; mx.inputs[1].default_value = 0
    e = N('ShaderNodeMath'); e.operation = 'EXPONENT'; em = N('ShaderNodeEmission'); em.inputs[0].default_value = hexc(col); em.inputs[1].default_value = .92
    x = N('ShaderNodeMixShader')
    L(cd.outputs['View Distance'], a.inputs[0]); L(a.outputs[0], mx.inputs[0]); L(mx.outputs[0], b.inputs[0]); L(b.outputs[0], e.inputs[0])
    L(e.outputs[0], x.inputs[0]); L(em.outputs[0], x.inputs[1]); L(src, x.inputs[2]); L(x.outputs[0], out.inputs[0]); return m

def scatter(name, protos, P, scale, seed=0, tilt=.15):
    """Linked duplicates of a few small plants."""
    r = np.random.default_rng(seed)
    for i, p in enumerate(P):
        o = link(bpy.data.objects.new(f'{name}_{i}', protos[r.integers(len(protos))])); o.location = p
        o.rotation_euler = (r.normal(0, tilt), r.normal(0, tilt), r.uniform(0, 6.28)); k = scale*r.uniform(.7, 1.35); o.scale = (k, k, k)

def tuft(seed, n=30, h=.36, cols=('#8ba57c', '#adbf90', '#6f8d68', '#c2c49b'), spread=.24, w=.022):
    r = np.random.default_rng(seed); mb = MB()
    for i in range(n):
        P, U, V = petal(h*r.uniform(.5, 1.2), w*r.uniform(.8, 1.5), 0, 1.45-abs(r.normal(0, .22)), -r.uniform(.1, .9), cup=.2, groove=0, tip=2., nu=5, nv=2)
        c = lin(cols[r.integers(len(cols))]); mb.grid(rotz(P, r.uniform(0, 6.28))+np.r_[r.normal(0, spread, 2), 0], c*(.62+.6*U[..., None]), None)
    return mb

def small_flower(seed, h, R, base, tip, deep, petals=(14, 10)):
    r = np.random.default_rng(seed); a, b = MB(), MB()
    c, T = tube(b, [(0, 0, 0), (r.normal(0, .06)*h, r.normal(0, .06)*h, h*.5), (r.normal(0, .12)*h, r.normal(0, .12)*h, h)], [.02*h+.006, .012*h+.004], '#5e7350', 5)
    for k in range(3): leaf(b, c[3+3*k], r.uniform(0, 6), h*.32, h*.07, .5, -.8, '#64795a')
    aster_mesh(a, R=R, petals=petals, florets=26, nu=5, nv=3, base=base, tip=tip, deep=deep, seed=seed)
    P = np.concatenate(a.v); ax, az = r.normal(.5, .25), r.uniform(0, 6.28); M = np.array(Matrix.Rotation(az, 3, 'Z') @ Matrix.Rotation(ax, 3, 'X'))
    a.v = [P@M.T+c[-1]]
    k = a.n; b.v += a.v; b.c += a.c; b.uv += a.uv; b.f += [f+b.n for f in a.f]; b.m += a.m; b.n += k
    return b

plant = fog(mat_attr('M_Plant', .75, .25), .012, 6.)
lilacs = [('#9d86c4', '#cbbbe0', '#6f5a9c'), ('#b79ac8', '#dccbe6', '#8567a0'), ('#e9e3ea', '#faf7f3', '#c9bcd4')]
def proto(mb, n): 
    o = mb.object(n, [plant]); me = o.data; bpy.data.objects.remove(o); return me
grass = [proto(tuft(i), f'Tuft{i}') for i in range(5)]
blooms = [proto(small_flower(20+i, .55, .15, *lilacs[i % 3]), f'Bloom{i}') for i in range(6)]

if SHOT == 'A':
    # one small aster, alone and half lost in the grass
    def gz(x, y): return .12*np.sin(x*.9)+.10*np.sin(y*.5+1)
    g = np.linspace(-1, 1, 60); X, Y = np.meshgrid(g*14, g*30+20, indexing='ij'); mb = MB(); mb.grid(np.stack([X, Y, gz(X, Y)], -1), lin('#93a07c')); mb.object('Ground', [plant])
    pts = []
    while len(pts) < 3000:
        y = rng.uniform(-3.2, 20); x = rng.uniform(-1, 1)*(2.2+.42*(y+4))
        if math.hypot(x, y) > .33 and not (-1.6 < y < 0 and abs(x) < .22): pts.append((x, y, gz(x, y)))
    scatter('Grass', grass, pts, .95, 3)
    you, bl = bloomer('You', [plant], R=.115, seed=5, petals=(22, 17, 12), florets=70, base='#8f6fcb', tip='#c8b2ec', deep='#5d3f96', nu=7, nv=5)
    root = empty('You_Root', (0, 0, float(gz(0, 0)))); you.parent = root; mb = MB(); tube(mb, [(0, 0, 0), (.02, .01, .17), (0, 0, .34)], [.009, .006], '#5e7350', 6); leaf(mb, (.015, .01, .12), .3, .13, .03, .5, -.8); leaf(mb, (.015, .01, .18), 3.4, .11, .028, .5, -.8)
    mb.object('You_Stem', [plant], root); you.location = (0, 0, .345); you.rotation_euler = (.95, 0, .1); bl([(0, .80), (2.7, .86)])
    key(root, 'rotation_euler', [(0, -.03), (1.3, .05), (2.75, -.02)], 'SINE', 'EASE_IN_OUT', 1)
    for i in range(3):
        g = np.linspace(-1, 1, 60); X, Y = np.meshgrid(g*90, np.linspace(0, 40, 12), indexing='ij'); y0 = 48+34*i
        Z = (5+4.*i)*np.exp(-((X-(18-32*i))/42)**2)+2.*np.sin(X*.07+i*2)-3+(Y*.1); Z[:, 0] = -30; mb = MB(); mb.grid(np.stack([X, Y+y0, Z], -1), lin('#8797 88'.replace(' ', ''))); mb.object(f'Hill{i}', [plant])
    cam, tgt = camera((0, -3.6, .62), (0, 0, .66), 48, fstop=3.2); cam.data.dof.focus_object = you
    key(cam, 'location', [(0, -3.6), (2.75, -3.05)], 'SINE', 'EASE_IN_OUT', 1)
    light('SUN', (-6, -5, 7), (0, 0, 0), 2.2, '#ffeedd', .35)
else:
    def gz(x, y): return 1.5*np.exp(-(x/13)**2-((y-1)/7.5)**2)+.10*np.sin(x*.8+y*.4)-.02*np.maximum(y-6, 0)**1.25
    g = np.linspace(-1, 1, 90); X, Y = np.meshgrid(g*40, g*50+38, indexing='ij'); mb = MB(); mb.grid(np.stack([X, Y, gz(X, Y)], -1), lin('#93a07c')); mb.object('Ground', [plant])
    # the flower
    root = empty('Giant', (0, 23, -3)); R = 8.6
    giant = fog(mat_attr('M_Giant', .6, .34), .0052, 18.)
    top = (0, -1.4, 17.4)
    head, bl = bloomer('Giant_Head', [giant], R=R, seed=8, petals=(34, 30, 25), florets=420, base='#9a7acb', tip='#d2bfea', deep='#6b4aa6', nu=13, nv=7, stages=(0, .2, .4, .6, .8, 1.), droop=.02)
    neck = empty('Giant_Neck', top, root); head.parent = neck; head.location = (0, 0, 0)
    mb = MB(); c, T = tube(mb, [(0, 1.5, -3), (.9, 1.6, 3.5), (-.6, 1.3, 9), (-.2, .2, 14.3), (0, -1.0, 17.1)], [.72, .55, .42, .5], '#66794f', 16, n=40)
    leaf(mb, c[13], -.5, 7.0, 2.1, .75, -1.0, '#66794f'); leaf(mb, c[17], 3.5, 6.2, 1.9, .8, -1.1, '#6d8056'); leaf(mb, c[22], .2, 4., 1.2, .8, -1.1, '#6d8056')
    mb.object('Giant_Stem', [giant], root)
    bl([(0, .04), (3.9, 1.0)])
    key(neck, 'rotation_euler', [(0, .15), (3.9, 1.12), (7.25, 1.22)], 'SINE', 'EASE_IN_OUT', 0)
    key(root, 'rotation_euler', [(0, -.012), (2.4, .016), (4.9, -.012), (7.25, .012)], 'SINE', 'EASE_IN_OUT', 1)
    key(neck, 'rotation_euler', [(0, -.25), (3.9, .0), (7.25, .06)], 'SINE', 'EASE_IN_OUT', 2)
    # hills
    for i in range(4):
        g = np.linspace(-1, 1, 80); X, Y = np.meshgrid(g*150, np.linspace(0, 40, 10), indexing='ij'); y0 = 62+38*i
        Z = (9+4*i)*np.exp(-((X-[-30, 34, -14, 40][i])/38)**2)+2.2*np.sin(X*.06+i*2.1)+1.2*np.sin(X*.15+i)-6+Y*.1; Z[:, 0] = -40
        mb = MB(); mb.grid(np.stack([X, Y+y0, Z], -1), lin('#8696 88'.replace(' ', ''))); mb.object(f'Hill{i}', [plant])
    # meadow
    pts = [(x, y, gz(x, y)) for x, y in zip(rng.uniform(-1, 1, 3400)*9, rng.uniform(-6, 11, 3400)) if not (abs(x) < 3.4 and -.55 < y < .75)]
    scatter('Grass', grass, pts, 1.0, 3)
    pts = [(x, y, gz(x, y)) for x, y in zip(rng.uniform(-1, 1, 1000)*8, rng.uniform(-6.4, 9, 1000)) if not (abs(x) < 3.2 and -2.6 < y < 1.)]
    scatter('Bloom', blooms, pts, 1.35, 4)
    # lilac drifts framing the lower corners
    def drift(seed, base, tip):
        r = np.random.default_rng(seed); mb = MB()
        for q in range(9):
            a = r.uniform(0, 6.28); l = r.uniform(.2, .8); h0 = r.uniform(.7, 1.5); p0 = np.array([math.cos(a)*l*.5, math.sin(a)*l*.5, 0]); p1 = np.array([math.cos(a)*l, math.sin(a)*l, h0])
            tube(mb, [p0*.3, (p0+p1)/2, p1], [.018, .012], '#5c6d50', 5)
            for k in range(2): leaf(mb, (p0+p1)/2, r.uniform(0, 6), .34, .16, .5, -.7, '#667b5c')
            for zq in (0,):
                a_ = np.linspace(0, 2*math.pi, 8, endpoint=False); t_ = np.linspace(0, 1, 9); rr_ = .15*np.sin(np.pi*np.minimum(1, t_*.85+.15))**.8
                mb.grid(np.stack([rr_[:, None]*np.cos(a_), rr_[:, None]*np.sin(a_), np.repeat((t_*.60-.1)[:, None], 8, 1)], -1)+p1, (lin(base)+lin(tip))*.5, None, closed=True)
            for i in range(110):
                t = i/110; rr = .19*math.sin(math.pi*min(1, t*.85+.15))**.8; b = i*2.4; ctr = p1+np.array([math.cos(b)*rr, math.sin(b)*rr, t*.62-.1]); col = lin(base)*(1-t)+lin(tip)*t
                for w in range(4):
                    P, U, V = petal(.062, .07, 0, .5, 0, nu=3, nv=2, groove=0); mb.grid(rotz(P, w*math.pi/2+b)@np.array(Matrix.Rotation(.9*(1-t), 3, 'Y').to_3x3()).T@np.array(Matrix.Rotation(-b, 3, 'Z')).T.T+ctr if False else rotz(P, w*math.pi/2+b)+ctr, col*r.uniform(.82, 1.1), None)
        return proto(mb, f'Drift{seed}')
    dr = [drift(1, '#a58ccb', '#d6c6ea'), drift(2, '#b9a0d3', '#e8dcf1'), drift(3, '#957dc0', '#cbb9e4')]
    pts = [(sx*(2.75+abs(rng.normal(0, 1.1))+max(0, y+2.6)*.5), y, 0) for sx, y in zip([-1, 1]*26, rng.uniform(-5.6, -1.6, 52))]
    scatter('Drift', dr, [(x, y, gz(x, y)-.1) for x, y, _ in pts], 1.0, 9, .1)

    # the friends, seen from behind, sitting on the crest
    def blob(rings, col, mb, n=20, off=(0, 0, 0)):
        a = np.linspace(0, 2*math.pi, n, endpoint=False); P = np.zeros((len(rings), n, 3))
        for i, (z, rx, ry, dy) in enumerate(rings): P[i, :, 0] = np.cos(a)*rx; P[i, :, 1] = np.sin(a)*ry+dy; P[i, :, 2] = z
        mb.grid(P+np.array(off), lin(col), None, closed=True)
    skin = ['#c99a78', '#8a5c42', '#e0b897', '#a87552', '#d8aa88']; tops = ['#efe6d4', '#8fa08c', '#c98f7c', '#cfc0df', '#d9b05a']; hair = ['#6b4630', '#221a18', '#2b2320', '#8a5b34', '#3a2a24']
    styles = ['long', 'short', 'bun', 'short', 'long']; X0 = [-2.0, -1.03, -.02, .98, 1.98]; cloth = fog(mat_attr('M_Friend', .9, 0), .012, 6.)
    for i in range(5):
        r_ = empty(f'Friend_{i}', (X0[i], .05+.12*(i % 2), float(gz(X0[i], .1))-.05)); r_.scale = [(.98,)*3, (1.08,)*3, (.95,)*3, (1.1,)*3, (.97,)*3][i]
        mb = MB()
        blob([(-.05, .27, .2, 0), (.03, .33, .24, 0), (.2, .30, .21, .01), (.42, .27, .17, .03), (.6, .30, .165, .05), (.72, .285, .15, .06), (.8, .20, .12, .07), (.85, .09, .09, .07), (.95, .07, .075, .08)], tops[i], mb)
        for sx in (-1, 1): tube(mb, [(sx*.27, .06, .71), (sx*.40, .0, .45), (sx*.42, -.10, .20), (sx*.40, -.16, .02)], [.085, .07, .06, .05], tops[i], 10, n=14)
        blob([(-.02, .42, .30, .35), (.10, .43, .34, .36), (.2, .36, .26, .36), (.24, .1, .1, .36)], ['#5b6b86', '#4d4a4a', '#7a8795', '#56616e', '#8a7466'][i], mb)
        mb.object(f'Friend_{i}_Body', [cloth], r_)
        hd = empty(f'Friend_{i}_Neck', (0, .08, .92), r_); mb = MB(); t = np.linspace(-1, 1, 13)
        blob([(.17+.17*q, .138*math.sqrt(max(0, 1-q*q))+.002, .155*math.sqrt(max(0, 1-q*q))+.002, .015) for q in t], skin[i], mb)
        blob([(-.06, .06, .06, .0), (.08, .065, .065, .01)], skin[i], mb)
        k = 1.13; zlo = {'long': -1, 'short': -.55, 'bun': -.35}[styles[i]]
        blob([(.18+.18*q*1.05, .152*math.sqrt(max(0, 1-(q*.985)**2))*k+.002, .16*math.sqrt(max(0, 1-(q*.985)**2))*k+.002, -.02) for q in np.linspace(zlo, 1, 12)], hair[i], mb)
        if styles[i] == 'long': blob([(-.42, .10, .05, -.10), (-.36, .155, .075, -.10), (-.1, .175, .10, -.08), (.12, .172, .13, -.05), (.25, .15, .13, -.03)], hair[i], mb)
        if styles[i] == 'bun': blob([(.36+.09*(q+1), .085*math.sqrt(max(0, 1-q*q))+.002, .085*math.sqrt(max(0, 1-q*q))+.002, -.06) for q in np.linspace(-1, 1, 8)], hair[i], mb)
        mb.object(f'Friend_{i}_Head', [cloth], hd)
        d = .12*i
        key(hd, 'rotation_euler', [(0, -.05), (.7+d, -.02), (2.2+d, .42), (7.25, .50)], 'SINE', 'EASE_IN_OUT', 0)       # heads tip back as it opens
        key(hd, 'rotation_euler', [(0, [.35, -.3, .3, .35, -.35][i]), (1.0+d, 0), (4.8+d*.5, 0), (5.5+d*.5, [-.45, .4, -.3, -.5, .4][i])], 'SINE', 'EASE_IN_OUT', 2)
    cam, tgt = camera((0, -8.6, 2.0), (0, 6, 2.2), 30)
    key(cam, 'location', [(0, -7.4), (4.4, -11.4), (7.25, -11.9)], 'SINE', 'EASE_IN_OUT', 1); key(cam, 'location', [(0, 2.35), (4.4, 2.75), (7.25, 2.8)], 'SINE', 'EASE_IN_OUT', 2)
    key(tgt, 'location', [(0, 6.6), (.5, 6.8), (4.3, 9.4), (7.25, 9.6)], 'SINE', 'EASE_IN_OUT', 2); key(tgt, 'location', [(0, 23), (7.25, 23)], 'LINEAR', index=1)
    light('SUN', (-9, -8, 14), (0, 0, 0), 2.3, '#ffeedd', .3); 
cli(OUT)
