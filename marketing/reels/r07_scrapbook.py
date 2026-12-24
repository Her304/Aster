"""Reel 7: scrapbook stop-motion. 'I said INFJ' -> 'My friends said ENFP'. Render every 2nd frame (12 fps)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from bl import *
OUT = os.environ['OUT']; FONTS = os.environ['FONTS']
IMG = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../src/images')
rng = random.Random(4)
s = reset(9.5, samples=40)
world('#fbf6f0', strength=.47)

# --- camera straight down; the frame is 9 x 16 units
cam, tgt = camera((0, 0, 40), (0, 0, 0), lens=90)
cam.constraints.clear(); cam.rotation_euler = (0, 0, 0)
key(cam, 'location', [(0, 39.0), (9.5, 36.5)], 'SINE', 'EASE_IN_OUT', index=2)
sun = light('SUN', (-7, 6, 11), (0, 0, 0), 2.15, '#fff1de', .06, 'LGT_Window')
light('AREA', (6, -7, 12), (0, 0, 0), 330, '#dfe8ff', 9, 'LGT_Fill')
for f in range(1, s.frame_end+1, 2):       # hand-shot flicker
    sun.data.energy = 2.15*(1+rng.uniform(-.025, .025)); sun.data.keyframe_insert('energy', frame=f)

# --- cloth and page
n = 150; g = np.linspace(-1, 1, n); X, Y = np.meshgrid(g*8, g*12, indexing='ij')
Z = .22*np.sin(X*.9+Y*.35+1.2*np.sin(Y*.5))+.16*np.sin(Y*1.1-X*.6)+.07*np.sin(X*2.3+Y*1.7+np.sin(X))
mb = MB(); mb.grid(np.stack([X, Y, Z-.75], -1), lin('#35513f')); mb.object('Cloth', [mat_flat('M_Cloth', '#2d4a39', .95, .25, 9, .5, 160, col2='#3b5a47', spec=.05)])
paper = mat_flat('M_Page', '#eee4d0', .92, .3, 1.6, .6, 38, col2='#f5eddd', spec=.08)
page = box('Page', (8.5, 14.3, .16), (-.05, .1, -.10), paper, bevel=.03, rot=(0, 0, .008))
box('Page_Under', (8.5, 14.3, .14), (.10, -.03, -.26), mat_flat('M_Page2', '#dccfb6', .9), bevel=.03, rot=(0, 0, -.012))

PAPERS = {k: mat_flat('M_Paper_'+k, a, .9, .2, 3, .3, 45, col2=b, spec=.08) for k, a, b in [
    ('cream', '#fbf5e6', '#f3ead6'), ('lilac', '#b9a3dc', '#c9b8e6'), ('plum', '#5f4394', '#6c4fa3'), ('mustard', '#e0aa2e', '#e9b93a'),
    ('green', '#24513d', '#2e5e48'), ('rose', '#d98f86', '#e3a197'), ('sky', '#9cbcd2', '#aecadd'), ('white', '#fdfaf2', '#f6f1e6')]}
INK = {k: mat_flat('M_Ink_'+k, c, .8, spec=.05) for k, c in [('ink', '#153d2f'), ('cream', '#fbf5e6'), ('plum', '#4c3480'), ('stamp', '#bf5b45')]}

def rough_card(name, w, h, mat, parent=None, wob=.05, th=.03, seed=0):
    """Scissor-cut paper: a slightly uneven outline with a little curl."""
    r = np.random.default_rng(seed); nx, ny = 14, 10
    gx, gy = np.linspace(-1, 1, nx), np.linspace(-1, 1, ny); X, Y = np.meshgrid(gx, gy, indexing='ij')
    ex, ey = r.normal(0, wob, (2, ny)), r.normal(0, wob, (2, nx))
    ex = np.array([np.interp(gy, [-1, 0, 1], e[[0, ny//2, -1]]) for e in ex]); ey = np.array([np.interp(gx, [-1, 0, 1], e[[0, nx//2, -1]]) for e in ey])
    PX = X*w/2+np.where(X < 0, ex[0], ex[1])*abs(X); PY = Y*h/2+np.where(Y < 0, ey[0][:, None], ey[1][:, None])*abs(Y)
    Z = .014*(X**2*r.uniform(.2, 1)+Y**2*r.uniform(0, .6))
    mb = MB(); mb.grid(np.stack([PX, PY, Z], -1), lin('#ffffff')); o = mb.object(name, [mat], parent)
    m = o.modifiers.new('Thick', 'SOLIDIFY'); m.thickness = th; m.offset = -1; return o

def text(body, font, size, mat, loc=(0, 0, .02), parent=None, rot=0., align='CENTER', extrude=.004):
    c = bpy.data.curves.new('TXT_'+body[:12], 'FONT'); c.body = body; c.font = bpy.data.fonts.load(f'{FONTS}/{font}.ttf', check_existing=True)
    c.size = size; c.align_x = align; c.align_y = 'CENTER'; c.extrude = extrude; c.materials.append(mat)
    o = link(bpy.data.objects.new('TXT_'+body[:12], c), parent); o.location = loc; o.rotation_euler = (0, 0, rot); o.visible_shadow = False; return o

def everything(o): return [o]+list(o.children_recursive)

def show(o, t0, t1=None):
    for q in everything(o):
        key(q, 'hide_render', [(0, True), (t0, False)] if t0 > 0 else [(0, False)], 'CONSTANT')
        if t1: key(q, 'hide_render', [(t1, True)], 'CONSTANT')

Zc = [0.02]
def place(o, x, y, rot, t, style='drop', dur=.34, frm=None):
    """Put a piece down by hand: drop it from above or slide it in, then nudge it once."""
    Zc[0] += .035; z = Zc[0]; show(o, t)
    if style == 'drop':
        key(o, 'location', [(t, 6.5), (t+dur, z)], 'QUAD', 'EASE_IN', 2)
        key(o, 'rotation_euler', [(t, rot+rng.uniform(-.5, .5)), (t+dur, rot+.05), (t+dur+.17, rot)], 'QUAD', 'EASE_OUT', 2)
        o.location[0], o.location[1] = x, y
    else:
        fx, fy = frm
        for i, (a, b) in enumerate(((fx, x), (fy, y))): key(o, 'location', [(t, a), (t+dur, b)], 'QUAD', 'EASE_OUT', i)
        o.location[2] = z; key(o, 'rotation_euler', [(t, rot+.35), (t+dur, rot-.04), (t+dur+.17, rot)], 'QUAD', 'EASE_OUT', 2)
    return z

# --- what is already on the page
text('how do you see me?', 'caveat', .82, mat_flat('M_Pencil', '#8a8f7c', .9), (.75, -5.78, .02), rot=.05)
c = bpy.data.curves.new('Underline', 'CURVE'); c.dimensions = '3D'; sp = c.splines.new('NURBS'); pts = [(-1.7, -5.92), (-.4, -5.84), (1., -5.80), (2.2, -5.66), (3.1, -5.66)]
sp.points.add(4); sp.use_endpoint_u = True
for p, q in zip(sp.points, pts): p.co = (q[0], q[1]-.43, .02, 1)
c.bevel_depth = .022; c.materials.append(mat_flat('M_Marker', '#e9b93a', .9)); link(bpy.data.objects.new('Underline', c)).visible_shadow = False

# --- the four letters: each tile carries the friends' letter on its back
FACES = [('I', 'E', 'rozha', 'plum', 'cream', 'mustard', 'ink'), ('N', 'N', 'league', 'cream', 'ink', 'cream', 'ink'),
         ('F', 'F', 'playfair', 'lilac', 'plum', 'lilac', 'plum'), ('J', 'P', 'inter-b', 'green', 'cream', 'rose', 'ink')]
tiles = []
for i, (a, b, font, ca, ta, cb, tb) in enumerate(FACES):
    root = empty(f'Tile_{a}{b}')
    w, h = 1.72, 2.25
    top = rough_card(f'Tile_{a}', w, h, PAPERS[ca], root, seed=i+1); top.location.z = .03
    under = rough_card(f'Tile_{b}_back', w, h, PAPERS[cb], root, seed=i+1); under.rotation_euler = (math.pi, 0, 0); under.location.z = -.03
    sz = {'league': 2.5, 'inter-b': 2.0, 'rozha': 2.25, 'playfair': 2.1}[font]
    text(a, font, sz, INK[ta], (0, -.02, .085), root)
    text(b, font, sz, INK[tb], (0, .02, -.085), root).rotation_euler = (math.pi, 0, 0)
    tiles.append(root)
xs = [-2.95, -1.02, .94, 2.88]; rots = [.06, -.045, .03, -.07]; ys = [2.95, 3.12, 2.92, 3.08]
tz = [place(tiles[i], xs[i], ys[i], rots[i], .17+.21*i, dur=.21) for i in range(4)]
for i, t in ((0, 4.35), (3, 4.95)):                 # the two letters the friends disagree on
    z = tz[i]
    key(tiles[i], 'rotation_euler', [(t-.01, 0), (t+.5, math.pi)], 'SINE', 'EASE_IN_OUT', 0)
    key(tiles[i], 'location', [(t-.01, z), (t+.25, z+2.3), (t+.5, z+.12)], 'SINE', 'EASE_IN_OUT', 2)

# --- labels
lab1 = rough_card('Label_I_said', 2.9, 1.15, PAPERS['white'], wob=.07, seed=21); text('I said', 'caveat', 1.25, INK['ink'], (0, .02, .03), lab1)
place(lab1, -2.25, 5.0, .05, 0)
key(lab1, 'location', [(0, -2.25)], 'CONSTANT', index=0)
for d in ('location', 'rotation_euler'): pass
lab1.animation_data_clear(); lab1.location = (-2.25, 5.0, .06); lab1.rotation_euler = (0, 0, .05)
lab2 = rough_card('Label_Friends', 6.15, 1.3, PAPERS['mustard'], wob=.07, seed=22); text('My friends said', 'caveat', 1.24, INK['ink'], (0, .02, .03), lab2)
place(lab2, -.85, 4.95, -.035, 3.55, 'slide', .42, (-9.5, 5.6)); lab2.location[2] = .22

# --- pressed asters
petal_m = mat_attr('M_Pressed', .85, .12)
def pressed(name, R, stem, leaves, base, tip, deep, seed, size=1.):
    root = empty(name); mb = MB()
    aster_mesh(mb, R=R, seed=seed, base=base, tip=tip, deep=deep, petals=(26, 22, 14), florets=130)
    h = mb.object(name+'_Head', [petal_m], root); h.scale = (1, 1, .16); h.location = (0, 0, .10); h.rotation_euler = (0, 0, seed)
    mb = MB(); tube(mb, stem, [.055, .035], '#5b7040', 6)
    for (k, az, L) in leaves: leaf(mb, stem[k], az, L, L*.30, .12, -.2, '#56703d')
    st = mb.object(name+'_Stem', [petal_m], root); st.scale = (1, 1, .35); st.location.z = .05
    return root
f1 = pressed('Pressed_A', 1.30, [(0, 0, 0), (.15, -1.5, 0), (-.1, -3.0, 0), (.25, -4.5, 0)], [(1, -.5, 1.1), (2, 3.5, 1.3), (2, -.3, .9)], '#6f4fb0', '#a68ad6', '#44297e', 3)
f1.location = (-2.75, -1.05, .05); f1.rotation_euler = (0, 0, -.12)
tapem = mat_flat('M_Tape', '#d9a02c', .5, .3, 5, .15, 30, col2='#e3b248', spec=.35)
def tape(x, y, rot, t, parent=None, L=1.25):
    o = rough_card('Tape', L, .42, tapem, parent, wob=.015, th=.006, seed=int(abs(x*10))+3); o.location = (x, y, .09); o.rotation_euler = (0, 0, rot)
    if parent is None and t > 0: place(o, x, y, rot, t, dur=.17)
    return o
tape(-2.66, -3.35, .22, 0)
f2 = pressed('Pressed_B', .82, [(0, 0, 0), (-.1, -1.0, 0), (.2, -2.2, 0)], [(1, .3, .8), (1, 2.7, .8)], '#c06f9a', '#e6a9c6', '#8a3f69', 6)
place(f2, 3.05, -2.75, .30, 5.75, dur=.25)

# --- three snapshots, one from each friend
def snap(i, img, box_uv, w=2.75, h=3.25):
    c = rough_card(f'Snap_{i}', w, h, PAPERS['white'], wob=.008, th=.04, seed=40+i)
    me = bpy.data.meshes.new('Photo'); a, b = w*.44, h*.385; x0, y0, x1, y1 = box_uv
    me.from_pydata([(-a, -b+.2, .075), (a, -b+.2, .075), (a, b+.2, .075), (-a, b+.2, .075)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(); 
    for l, q in zip(uv.data, ((x0, y0), (x1, y0), (x1, y1), (x0, y1))): l.uv = q
    me.materials.append(mat_image(f'M_Photo{i}', os.path.abspath(f'{IMG}/{img}'), .45)); link(bpy.data.objects.new(f'Photo_{i}', me), c)
    t = tape(0, h*.5, rng.uniform(-.12, .12), 0, c); t.location.z = .10; return c
sn = [snap(0, 'park-picnic.jpg', (.05, .15, .95, .75)), snap(1, 'friends-circle.jpg', (.18, .40, .98, 1.)), snap(2, 'friends-circle.jpg', (.0, .0, .8, .6))]
WHO = ['your sister', 'your flatmate', 'your oldest friend']
for c, w in zip(sn, WHO): text(w, 'caveat', .46, INK['ink'], (0, -1.32, .045), c)
place(sn[0], -.22, -.25, .07, 1.55, dur=.26); place(sn[1], 2.72, -.02, -.06, 2.1, dur=.26); place(sn[2], 1.45, -3.32, .035, 2.65, dur=.26)

# --- petals knocked loose by the flip
mb0 = []
for i in range(9):
    mb = MB(); P, U, V = petal(.62, .22, 0, .12, .25, cup=.3); t_ = U[..., None]
    mb.grid(P, lin('#5d3f96')*(1-t_)+lin('#b79be2')*t_, np.stack([U, V*.5+.5], -1)); o = mb.object(f'Loose_{i}', [petal_m])
    x, y = rng.uniform(-3.6, 3.3), rng.choice([rng.uniform(5.95, 6.5), rng.uniform(-6.6, -6.35)])
    t = 5.05+i*.085; Zc[0] += .01; show(o, t)
    key(o, 'location', [(t, x-.8), (t+.6, x)], 'SINE', 'EASE_OUT', 0); key(o, 'location', [(t, y+.9), (t+.6, y)], 'SINE', 'EASE_OUT', 1)
    key(o, 'location', [(t, 3.), (t+.6, .07)], 'SINE', 'EASE_IN', 2); key(o, 'rotation_euler', [(t, rng.uniform(0, 6)), (t+.6, rng.uniform(0, 6))], 'SINE', 'EASE_OUT', 2)

# --- closing card
card = rough_card('Card_End', 6.7, 3.5, PAPERS['white'], wob=.05, th=.05, seed=77)
text('What would yours say?', 'newsreader', .64, INK['ink'], (0, .98, .045), card)
text('Send one link. Friends answer in\ntwo minutes, no account.', 'nunito', .345, INK['ink'], (0, .08, .045), card)
logo_me = bpy.data.meshes.new('Logo'); logo_me.from_pydata([(-.4, -.4, 0), (.4, -.4, 0), (.4, .4, 0), (-.4, .4, 0)], [], [(0, 1, 2, 3)]); luv = logo_me.uv_layers.new()
for l, q in zip(luv.data, ((0, 0), (1, 0), (1, 1), (0, 1))): l.uv = q
m = mat_image('M_Logo', os.path.abspath(f'{IMG}/aster-mark.png'), .8); nt = m.node_tree
tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader'); im = next(n for n in nt.nodes if n.type == 'TEX_IMAGE'); pr = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); ou = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
nt.links.new(im.outputs[1], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(pr.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], ou.inputs[0])
logo_me.materials.append(m); lg = link(bpy.data.objects.new('Logo', logo_me), card); lg.location = (-2.25, -1.05, .045)
text('Aster', 'newsreader', .66, INK['ink'], (-1.70, -1.05, .045), card, align='LEFT')
text('astereve.net', 'nunito-b', .46, INK['plum'], (.25, -1.05, .045), card, align='LEFT')
tape(-2.9, 1.65, .7, 0, card, 1.3).location.z = .10; tape(2.9, 1.65, -.7, 0, card, 1.3).location.z = .10
place(card, -.2, -2.45, -.025, 6.45, 'slide', .5, (1.0, -13.5))

for o in tiles+sn+[lab1, lab2]:                 # paper "boil": pieces never sit perfectly still in stop-motion
    pass
cli(OUT)
