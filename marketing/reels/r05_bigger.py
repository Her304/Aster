"""Reel 5: dreamlike giant flower. SHOT=A (you, according to you) or SHOT=B (according to them)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from bl import *
SHOT = os.environ.get('SHOT', 'B'); OUT = os.environ['OUT']+'_'+SHOT
LEN = {'A': 2.75, 'B': 7.25}[SHOT]
s = reset(LEN, samples=40); rng = np.random.default_rng(12)
FOG = '#dfe0ea'
world('#c3ccd3', '#e9e4da', 1.0)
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

def tuft(seed, n=11, h=.40, cols=('#93b57f', '#b9cf93', '#7aa072', '#d2d3a0'), spread=.26, w=.062):
    r = np.random.default_rng(seed); mb = MB()
    for i in range(n):
        P, U, V = petal(h*r.uniform(.5, 1.2), w*r.uniform(.8, 1.5), 0, 1.45-abs(r.normal(0, .22)), -r.uniform(.1, .9), cup=.2, groove=0, tip=1.7, nu=7, nv=3)
        c = lin(cols[r.integers(len(cols))]); mb.grid(rotz(P, r.uniform(0, 6.28))+np.r_[r.normal(0, spread, 2), 0], c*(.70+.45*U[..., None]), np.stack([U, V*.5+.5], -1), kind=.25)
    return mb

def small_flower(seed, h, R, base, tip, deep, petals=(15, 11)):
    r = np.random.default_rng(seed); a, b = MB(), MB()
    c, T = tube(b, [(0, 0, 0), (r.normal(0, .06)*h, r.normal(0, .06)*h, h*.5), (r.normal(0, .12)*h, r.normal(0, .12)*h, h)], [.02*h+.006, .012*h+.004], '#5e7350', 5)
    for k in range(3): leaf(b, c[3+3*k], r.uniform(0, 6), h*.32, h*.07, .5, -.8, '#64795a')
    aster_mesh(a, R=R, petals=petals, florets=30, nu=8, nv=5, base=base, tip=tip, deep=deep, seed=seed)
    P = np.concatenate(a.v); ax, az = r.normal(.5, .25), r.uniform(0, 6.28); M = np.array(Matrix.Rotation(az, 3, 'Z') @ Matrix.Rotation(ax, 3, 'X'))
    b.join(a, [P@M.T+c[-1]])
    return b

plant = fog(mat_attr('M_Plant', .75, .25), .012, 6.)
lilacs = [('#9d86c4', '#cbbbe0', '#6f5a9c'), ('#b79ac8', '#dccbe6', '#8567a0'), ('#e9e3ea', '#faf7f3', '#c9bcd4')]
def proto(mb, n): 
    o = mb.object(n, [plant]); me = o.data; bpy.data.objects.remove(o); return me
grass = [proto(tuft(i), f'Tuft{i}') for i in range(6)]
blooms = [proto(small_flower(20+i, .55, .15, *lilacs[i % 3]), f'Bloom{i}') for i in range(6)]

if SHOT == 'A':
    # one small aster, alone and half lost in the grass
    def gz(x, y): return .12*np.sin(x*.9)+.10*np.sin(y*.5+1)
    g = np.linspace(-1, 1, 60); X, Y = np.meshgrid(g*14, g*30+20, indexing='ij'); mb = MB(); mb.grid(np.stack([X, Y, gz(X, Y)], -1), lin('#a3b982')); mb.object('Ground', [plant])
    pts = []
    while len(pts) < 1500:
        y = rng.uniform(-3.2, 20); x = rng.uniform(-1, 1)*(2.2+.42*(y+4))
        if math.hypot(x, y) > .33 and not (-1.9 < y < 0 and abs(x) < .30): pts.append((x, y, gz(x, y)))
    scatter('Grass', grass, pts, .95, 3)
    you, bl = bloomer('You', [plant], R=.150, seed=5, petals=(22, 17, 12), florets=70, base='#8f6fcb', tip='#c8b2ec', deep='#5d3f96', nu=7, nv=5)
    root = empty('You_Root', (0, 0, float(gz(0, 0)))); you.parent = root; mb = MB(); tube(mb, [(0, 0, 0), (.02, .01, .25), (0, 0, .50)], [.010, .007], '#5e7350', 6); leaf(mb, (.015, .01, .12), .3, .13, .03, .5, -.8); leaf(mb, (.015, .01, .18), 3.4, .11, .028, .5, -.8)
    mb.object('You_Stem', [plant], root); you.location = (0, 0, .505); you.rotation_euler = (.95, 0, .1); bl([(0, .80), (2.7, .86)])
    key(root, 'rotation_euler', [(0, -.03), (1.3, .05), (2.75, -.02)], 'SINE', 'EASE_IN_OUT', 1)
    for i in range(3):
        g = np.linspace(-1, 1, 60); X, Y = np.meshgrid(g*90, np.linspace(0, 40, 12), indexing='ij'); y0 = 48+34*i
        Z = (5+4.*i)*np.exp(-((X-(18-32*i))/42)**2)+2.*np.sin(X*.07+i*2)-3+(Y*.1); Z[:, 0] = -30; mb = MB(); mb.grid(np.stack([X, Y+y0, Z], -1), lin('#7fa08c')); mb.object(f'Hill{i}', [plant])
    cam, tgt = camera((0, -3.6, .74), (0, 0, .66), 48)
    key(cam, 'location', [(0, -3.6), (2.75, -3.05)], 'SINE', 'EASE_IN_OUT', 1)
    light('SUN', (-6, -6, 7), (0, 0, 0), 3., '#ffffff', 0)
else:
    def gz(x, y): return 1.5*np.exp(-(x/13)**2-((y-1)/7.5)**2)+.10*np.sin(x*.8+y*.4)-.02*np.maximum(y-6, 0)**1.25
    g = np.linspace(-1, 1, 90); X, Y = np.meshgrid(g*40, g*50+38, indexing='ij'); mb = MB(); mb.grid(np.stack([X, Y, gz(X, Y)], -1), lin('#a3b982')); mb.object('Ground', [plant])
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
        mb = MB(); mb.grid(np.stack([X, Y+y0, Z], -1), lin('#7fa08c')); mb.object(f'Hill{i}', [plant])
    # meadow
    pts = [(x, y, gz(x, y)) for x, y in zip(rng.uniform(-1, 1, 1900)*9, rng.uniform(-6.4, 11, 1900)) if not (abs(x) < 3.4 and -.55 < y < .75)]
    scatter('Grass', grass, pts, 1.0, 3)
    pts = [(x, y, gz(x, y)) for x, y in zip(rng.uniform(-1, 1, 620)*8, rng.uniform(-7.2, 9, 620)) if not (abs(x) < 3.0 and -2.6 < y < 1.) and not (abs(x) < 2.3 and -5.6 < y < -2.2)]
    scatter('Bloom', blooms, pts, 1.75, 4)
    # tall asters leaning in from the lower corners
    big = [proto(small_flower(60+i, 1.0, .30, *lilacs[i % 3], petals=(20, 15)), f'Corner{i}') for i in range(3)]
    for i, (x, y, k) in enumerate(((-2.75, -5.0, 1.35), (-2.35, -5.7, 1.0), (-3.2, -4.0, 1.6), (2.7, -5.1, 1.3), (2.3, -5.9, .95), (3.25, -4.1, 1.6), (-3.8, -3., 1.8), (3.9, -2.9, 1.7))):
        o = link(bpy.data.objects.new(f'Corner_{i}', big[i % 3])); o.location = (x, y, gz(x, y)); o.scale = (k,)*3; ph = i*.7
        key(o, 'rotation_euler', [(0, .05*math.sin(ph)), (2.4, .05*math.sin(ph+2)), (4.8, .05*math.sin(ph+4)), (7.25, .05*math.sin(ph+6))], 'SINE', 'EASE_IN_OUT', 1); o.rotation_euler[2] = 1.57+rng.uniform(-.5, .5)+math.pi
    # the friends, sitting on the crest with their backs to us
    cloth = mat_attr('M_Friend')
    CAST = [('long', '#7a5236', '#f3ead6', 'lean', '#d9a383', None), ('short', '#2b2738', '#7f9c84', 'knees', '#8a5c42', '#f1ead9'), ('bun', '#2f2628', '#d1806a', ('lean', 'point'), '#ecc4a4', None), ('curly', '#54342a', '#b7a3d6', 'lean', '#a87552', None), ('bob', '#a4683a', '#e2b445', 'knees', '#e2b592', None)]
    for i, (h, hc, tp_, pose, sk, st) in enumerate(CAST):
        x = [-2.02, -1.05, -.02, 1.03, 2.0][i]; r_, hd, hp = person(f'Friend{i}', cloth, h, hc, tp_, sk, pose, seed=i, stripe=st, trousers=['#56688c', '#4b4a5c', '#6f86a3', '#4f5f78', '#8a705f'][i]); r_.location = (x, .05+.10*(i % 2), float(gz(x, .1))+.03); k = [1.5, 1.6, 1.46, 1.6, 1.48][i]; r_.scale = (k,)*3; r_.rotation_euler = (0, 0, [-.12, .06, 0, -.05, .14][i]); d = .12*i
        key(hd, 'rotation_euler', [(0, -.04), (.7+d, -.02), (2.2+d, .34), (7.25, .38)], 'SINE', 'EASE_IN_OUT', 0)
        key(hd, 'rotation_euler', [(0, [.35, -.3, .3, .35, -.35][i]), (1.0+d, 0), (4.8+d*.5, 0), (5.5+d*.5, [-.5, .45, -.3, -.5, .45][i])], 'SINE', 'EASE_IN_OUT', 2)
        key(hp, 'rotation_euler', [(0, 0), (1.5, .05), (3.2, -.04), (4.7, .05), (6.2, -.03), (7.25, .03)], 'SINE', 'EASE_IN_OUT', 1)
    cam, tgt = camera((0, -8.6, 2.0), (0, 6, 2.2), 30)
    key(cam, 'location', [(0, -7.4), (4.4, -11.4), (7.25, -11.9)], 'SINE', 'EASE_IN_OUT', 1); key(cam, 'location', [(0, 2.35), (4.4, 2.75), (7.25, 2.8)], 'SINE', 'EASE_IN_OUT', 2)
    key(tgt, 'location', [(0, 9.6), (4.3, 9.75), (7.25, 9.75)], 'SINE', 'EASE_IN_OUT', 2); key(tgt, 'location', [(0, 23), (7.25, 23)], 'LINEAR', index=1)
    light('SUN', (-9, -9, 12), (0, 0, 0), 3., '#ffffff', 0)
far = empty('Far', (0, 900, 60)); cam_c = {'horizon': (far, (0, 0, 0))}
if SHOT == 'B': cam_c['flower'] = (neck, (0, 0, 0))
track(cam_c, OUT+'_points.json')
cli(OUT)
