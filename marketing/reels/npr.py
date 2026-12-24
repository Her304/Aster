"""Inks, tones and paints the drawing layers from Blender so a frame reads as a hand-drawn manga page in colour."""
import numpy as np, cv2, OpenEXR
H, W = 1920, 1080
INK = np.array([.085, .100, .135], np.float32); PAPER = np.array([.972, .945, .893], np.float32)
def srgb(x): x = np.clip(x, 0, None); return np.where(x <= .0031308, x*12.92, 1.055*np.power(np.maximum(x, 1e-6), 1/2.4)-.055).astype(np.float32)
def hexs(h): h = h.lstrip('#'); return np.array([int(h[i:i+2], 16)/255 for i in (0, 2, 4)], np.float32)
def ss(x, a, b): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def G(x, s): return cv2.GaussianBlur(x, (0, 0), s)

def read(path):
    """Layer name -> array, joining the separate X, Y, Z channels."""
    out = {}
    for p in OpenEXR.File(path).parts:
        n = (p.header.get('name') or 'ViewLayer.Combined').split('.')[-1]; ch = p.channels
        a = [np.asarray(v.pixels, np.float32) for _, v in sorted(ch.items())]; out[n] = a[0] if len(a) == 1 else np.stack(a, -1)
    return {'DiffCol': out.pop('Diffuse Color'), 'DiffDir': out.pop('Diffuse Direct'), 'Emit': out.pop('Emission'), **out}

_nc = {}
def noise(seed, sx, sy=None, octaves=1, size=(H, W)):
    """Smooth unit-variance noise; sx, sy are the feature sizes in pixels."""
    sy = sy or sx; k = (seed, sx, sy, octaves, size)
    if k not in _nc:
        if len(_nc) > 70: _nc.pop(next(iter(_nc)))
        r = np.random.default_rng(abs(hash((seed, sx, sy))) % 2**32); o = np.zeros(size, np.float32)
        for q in range(octaves): f = 2**q; o += cv2.resize(r.normal(size=(max(3, int(size[0]/sy*f)+2), max(3, int(size[1]/sx*f)+2))).astype(np.float32), size[::-1], interpolation=cv2.INTER_CUBIC)/f**.8
        _nc[k] = o/o.std()
    return _nc[k]
_yy, _xx = np.mgrid[0:H, 0:W].astype(np.float32)
def warp(x, dx, dy, interp=cv2.INTER_LINEAR): return cv2.remap(x, _xx+dx, _yy+dy, interp, borderMode=cv2.BORDER_REPLICATE)
def dots(amount, pitch=9., ang=45., soft=.9):
    """Screentone: round dots whose area follows amount (0..1)."""
    a = np.deg2rad(ang); u = (_xx*np.cos(a)+_yy*np.sin(a))/pitch; v = (-_xx*np.sin(a)+_yy*np.cos(a))/pitch; d = np.sqrt((u-np.round(u))**2+(v-np.round(v))**2)*pitch
    return np.clip((np.sqrt(np.clip(amount, 0, 1)/np.pi)*pitch*1.12-d)/soft+.5, 0, 1)*(amount > .015)
def hatch(amount, pitch=8., ang=-52., seed=0):
    """Pen hatching: ruled strokes that thin out and break as the tone lightens."""
    a = np.deg2rad(ang); v = -_xx*np.sin(a)+_yy*np.cos(a)+noise(seed, 130)*2.2; k = np.round(v/pitch); d = np.abs(v/pitch-k)*pitch
    br = np.sin(k*12.9898)*.5+noise(seed+5, 60)*.28; return np.clip((amount*(1.55+.5*br)-d)/.9+.5, 0, 1)*(amount > .02)

def paper(img, seed=0, amt=1.):
    """Cold-pressed paper tooth, pigment settling into it, and dry specks where the brush skipped."""
    r = noise(900, 2.2)*.55+noise(901, 5)*.45+noise(902, 13)*.3; e = r-np.roll(np.roll(r, 1, 0), 1, 1); e /= e.std(); l = img.mean(2, keepdims=True)
    x = img*(1+amt*.026*e[..., None])+amt*.018*(noise(903, 60, octaves=3)[..., None])*(1-l); sp = ss(r, 2.35, 2.7)[..., None]*amt*.55*(l < .8); return x*(1-sp)+PAPER*sp

def draw(p, f, *, sun=1., key=.62, tone=(.30, .62), shadow='#5b5488', shadow_mix=.62, line=1., lines_far=(1e9, 1e9), tone_col=None, use_hatch=True, brush=1., twos=3, rim=0., petal_hatch=1., edge=.13, emax=1., fog=False, stain=1.):
    """Returns (rgb, alpha) for one frame. f picks the line boil, which changes every `twos` frames."""
    b = f//twos % 4; A = np.clip(p['Combined'][..., 3], 0, 1) if p['Combined'].shape[-1] > 3 else np.ones((H, W), np.float32)
    lid, uvk, nrm, z = p['Lid'][..., :3], p['Uvk'][..., :3], p['Normal'][..., :3], np.minimum(p['Depth'] if p['Depth'].ndim == 2 else p['Depth'][..., 0], 1e4)
    alb, emi = p['DiffCol'][..., :3], p['Emit'][..., :3]; S = p['DiffDir'][..., :3].mean(2)/(sun/np.pi)*1.0
    K = uvk[..., 2]; petal = ss(np.abs(K-1.), .06, .02); floret = ss(np.abs(K-.5), .06, .02); leaf = ss(np.abs(K-.75), .05, .02); hair = ss(np.abs(K-.9), .04, .02); grass = ss(np.abs(K-.25), .06, .02)
    # ---- outlines
    def jump(x, s=1):
        m = 0
        for dy, dx in ((0, s), (s, 0), (s, s), (s, -s)): d = np.abs(x-np.roll(x, (dy, dx), (0, 1))); m = np.maximum(m, d.max(2) if d.ndim == 3 else d)
        return m
    IK = p['Ink'] if p['Ink'].ndim == 2 else p['Ink'][..., 0]; flat = np.clip(G(ss(IK, 1.2, 1.8), 1.6)*4, 0, 1)            # lettering and photos are printed, not outlined
    far = np.exp(-np.maximum(z-lines_far[0], 0)/lines_far[1]); e_id = ss(jump(lid), .05, .22); e_n = ss(jump(nrm, 1), .35, .8)*(1-petal)*(1-hair)*(1-floret)*(1-grass)
    e_z = ss(jump(np.log(z+.01), 1), .025, .07); e_a = ss(jump(A), .2, .6); w_in = np.clip(.62-.20*floret-.06*hair-.36*grass, .12, 1)
    inner = np.maximum(e_id*w_in, e_n*.45)*far; outer = np.maximum(e_z, e_a)*far
    inner = inner*(1-flat); outer = outer*(1-flat); IK = IK*(IK < 1.2)
    nw = noise(20+b, 46)*.5+noise(24+b, 150)*.5; ln = G(inner, .8)*1.5; lo = G(outer*(1-.6*grass)*(1-.55*floret), 1.35*line)*2.3
    lw = ss(ln, .34-.10*nw, .74-.10*nw)*(.80+.10*nw)*line; lw = np.maximum(lw, ss(lo, .33-.12*nw, .62-.12*nw))
    # pen striations running along each petal, and grain lines on leaves
    if petal_hatch:
        v = uvk[..., 1]; u = uvk[..., 0]; gv = np.maximum(np.abs(v-np.roll(v, 1, 1)), np.abs(v-np.roll(v, 1, 0))); gv = np.minimum(gv, .2); wpx = 1/np.maximum(G(gv, 2.), 1e-3)
        for mask, n, reach, wt in ((petal, 7, .62, .85), (leaf, 3, .8, .6), (hair, 4, .9, .5)):
            c = np.floor(v*n); q = np.abs(v*n-c-.5)*wpx/n; h = np.modf(np.abs(np.sin(c*127.1+np.round(lid[..., 0]*40)*311.7)*43758.5))[0]; ln_ = np.clip((reach*(.25+.75*h)-u)*6, 0, 1) if mask is not hair else np.clip((np.abs(u-.5)-.08-.3*h)*8, 0, 1)
            lw = np.maximum(lw, np.clip(1.05*np.clip(ln_*1.4, 0, 1)-q+.35, 0, 1)*mask*np.clip((wpx/n-3.2)/3, 0, 1)*wt*petal_hatch*(e_id < .3)*far)
    lw = np.maximum(lw, np.clip(G(IK, .6)*1.3, 0, 1)*.62*far*(.75+.25*np.clip(nw, -1, 1)))
    lw *= 1-.55*ss(noise(40+b, 7, 5)+.6*noise(44, 90), 1.5, 2.4)                                                        # dry nib
    dens = G(lw.astype(np.float32), 7); lw = lw*(1-.80*ss(dens, .30, .62)*(1-petal)*(1-hair*.6))                      # leave air where lines would clog
    dx, dy = noise(50+b, 42)*.75, noise(54+b, 42)*.75; lw = warp(lw.astype(np.float32), dx, dy)
    # ---- paint
    ek = np.clip(emi.max(2, keepdims=True)/emax, 0, 1); c = srgb(alb/np.maximum(1-ek, .06) if fog else alb); l = c.mean(2, keepdims=True); st = noise(60, 60, 12)*.34+noise(61, 16, 50)*.30+noise(62, 200, octaves=2)*.6
    lv = 7.; ql = l*lv+st[..., None]*.16*brush*stain; ql = (np.floor(ql)+ss(ql-np.floor(ql), .30, .70))/lv; c = c*(1+(np.clip(ql/np.maximum(l, .02), .75, 1.3)-1)*(1-flat[..., None]))                    # painted steps, not smooth gradients
    c = c*(1+.036*brush*stain*st[..., None])+brush*.012*np.stack([noise(63, 160, octaves=2), noise(64, 190, octaves=2), noise(65, 170, octaves=2)], -1)
    pool = G(np.maximum(e_id*(1-.7*floret), outer), 3.2); c = c*(1-edge*np.clip(pool*2, 0, 1)[..., None])                 # pigment gathers at the edges
    # ---- shadow shape, screentone, hatching
    d = 1-S/key; d = G(d.astype(np.float32), .9)+.050*(noise(70, 34)+.6*noise(71, 9)); sh = ss(d, tone[1]-.03, tone[1]+.03); mid = np.clip((d-tone[0])/(tone[1]-tone[0]), 0, 1)*(1-sh)
    sc = hexs(shadow); c_sh = c*(sc*1.15)*(1-.0)+.02; c = c*(1-sh[..., None]*shadow_mix)+c_sh*sh[..., None]*shadow_mix
    tc = INK if tone_col is None else hexs(tone_col); t = dots(mid*.42)*.42*np.clip(1-floret-grass*.8, 0, 1)*(1-.6*flat); c = c*(1-t[..., None])+(c*tc*1.2)*t[..., None]
    if use_hatch: hh = hatch(np.clip((d-tone[1])*1.3+.25, 0, 1)*sh*(1-floret)*(1-grass)*(1-petal*.6), seed=80+b)*.42; c = c*(1-hh[..., None])+INK*hh[..., None]
    if rim: c = np.clip(c+rim*np.clip(ss(S/key, 1.15, 1.35), 0, 1)[..., None]*(1-c)*.5, 0, 1)
    c = c*(1-ek)+srgb(emi/np.maximum(ek, 1e-3))*ek
    c = np.roll(c, (-1, 2), (0, 1))                                                                                          # colour plate a hair out of register
    lw = np.clip(lw, 0, 1)[..., None]*.94; x = c*(1-lw)+INK*lw; return x, np.clip(np.maximum(A, lw[..., 0]*(G(A, 2) > .02)), 0, 1), lw[..., 0]

def cloud_sky(f, top, low, seed=3, white='#fbf6ec', shade='#c9c3dc', rows=((.80, 1.0), (.55, .75), (.30, .5)), shift=(0., 0.), tone=.5, puff=1., ink=.85):
    """Billowing drawn clouds: stacked circles, a hard shaded underside, a broken pen contour and a toned sky."""
    y = np.clip((_yy/H-.0), 0, 1)[..., None]; g = np.clip(y*1.45+noise(120, 330, 90)[..., None]*.030, 0, 1); g = np.floor(g*7+.5+noise(121, 90, 14)[..., None]*.18)/7
    x = hexs(top)*(1-g)+hexs(low)*g; x = x*(1+.014*noise(122, 240, 30)[..., None]+.012*noise(123, 26, 14)[..., None]); t = dots(np.clip(.34-.75*_yy/H, 0, 1)*tone, 11)*.30; x = x*(1-t[..., None])+x*np.array([.55, .55, .75], np.float32)*t[..., None]
    r = np.random.default_rng(seed)
    for yy, op in rows:
        m = np.zeros((H//2, W//2), np.uint8); s = np.zeros_like(m); dr = f*.10*(1.3-yy)
        for q in range(r.integers(2, 4)):
            cx, cy, wd = r.uniform(-.1, 1.1)*W+dr+shift[0]*(1-yy*.3), yy*H*.62+r.uniform(-60, 40)+shift[1], r.uniform(230, 430)*(.6+.6*yy)
            for i in range(46):
                a = r.uniform(-1, 1); hgt = (1-a*a)**.8*wd*.62*puff; rr = wd*r.uniform(.10, .24)*(1.15-.6*abs(a)); px, py = cx+a*wd, cy-r.uniform(0, 1)**.7*hgt
                cv2.circle(m, (int(px/2), int(py/2)), int(rr/2), 255, -1, cv2.LINE_AA); cv2.circle(s, (int((px-rr*.22)/2), int((py-rr*.30)/2)), int(rr*.86/2), 255, -1, cv2.LINE_AA)
            cv2.rectangle(m, (int((cx-wd*1.0)/2), int(cy/2)), (int((cx+wd*1.0)/2), int((cy+16)/2)), 255, -1)
        ck = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n)); m = cv2.morphologyEx(cv2.copyMakeBorder(m, 60, 60, 60, 60, cv2.BORDER_REPLICATE), cv2.MORPH_CLOSE, ck(71))[60:-60, 60:-60]; s = cv2.morphologyEx(cv2.morphologyEx(s, cv2.MORPH_CLOSE, ck(41)), cv2.MORPH_OPEN, ck(27))
        b = f//4 % 3; up = lambda q: cv2.resize(q, (W, H), interpolation=cv2.INTER_LINEAR).astype(np.float32)/255; nx, ny = noise(130+b, 38)*1.6+noise(134, 120)*5, noise(137+b, 38)*1.6
        m, s = ss(warp(up(m), nx, ny), .35, .65), ss(warp(up(s), nx, ny), .35, .65); lit = s*m; fade = np.clip((yy*H*.62+shift[1]+10-_yy)/70, 0, 1)*m
        c = hexs(shade)*(1-lit[..., None])+hexs(white)*lit[..., None]; c = c*(1+.02*noise(140, 50, 12)[..., None]); dt = dots((m-lit)*.24, 9)*.32; c = c*(1-dt[..., None]*.35); x = x*(1-fade[..., None]*op)+c*fade[..., None]*op
        ed = np.clip(np.abs(G(m, 1.1)-np.roll(G(m, 1.1), 1, 0))*5+np.abs(G(m, 1.1)-np.roll(G(m, 1.1), 1, 1))*4, 0, 1)*ss(noise(150+b, 80), -.75, -.1)*fade; x = x*(1-ed[..., None]*ink*op)+(INK*.7+.25*hexs(shade))*ed[..., None]*ink*op
    return x.astype(np.float32)

# ---------------------------------------------------------------- manga effects
def focus_lines(f, cx, cy, inner=560, amount=1., n=130, col=None):
    """Concentration lines: tapered pen strokes racing in from the page edge, redrawn every two frames."""
    r = np.random.default_rng(1000+f//2); m = np.zeros((H, W), np.uint8); R = 2300
    for i in range(int(n*amount)):
        a = r.uniform(0, 2*np.pi); w = r.uniform(.0025, .013); q = inner*r.uniform(.9, 1.55)+(1-amount)*500; ca, sa = np.cos, np.sin
        cv2.fillPoly(m, [np.array([[cx+ca(a)*q, cy+sa(a)*q*1.25], [cx+ca(a-w)*R, cy+sa(a-w)*R], [cx+ca(a+w)*R, cy+sa(a+w)*R]]).astype(np.int32)], 255, cv2.LINE_AA)
    return m.astype(np.float32)/255
def pops(f, cx, cy, rx, ry, k, n=11, seed=0, wt=1.):
    """Little emphasis strokes flying off something that has just snapped into place; k runs 0..1."""
    r = np.random.default_rng(seed); m = np.zeros((H, W), np.uint8)
    for i in range(n):
        a = 2*np.pi*(i+r.uniform(-.2, .2))/n; ca, sa = np.cos(a), np.sin(a); q0 = 1.05+.30*k+r.uniform(0, .1); q1 = q0+(.34+r.uniform(0, .22))*(1-k)**.7; p0 = np.array([cx+ca*rx*q0, cy+sa*ry*q0]); p1 = np.array([cx+ca*rx*q1, cy+sa*ry*q1]); d = np.array([-sa, ca])*5.5*wt*(1-k*.6)
        cv2.fillPoly(m, [np.array([p0, (p0+p1)/2+d, p1, (p0+p1)/2-d]).astype(np.int32)], 255, cv2.LINE_AA)
    return m.astype(np.float32)/255
def balloon(cx, cy, rx, ry, tail, f, seed=0):
    """A wobbly hand-drawn speech balloon; returns (fill, outline) masks. tail is the point it speaks from."""
    r = np.random.default_rng(seed*7+f//4 % 3); a = np.linspace(0, 2*np.pi, 60, endpoint=False); w = 1+.022*np.sin(a*3+r.uniform(0, 6))+.016*np.sin(a*5+r.uniform(0, 6)); se = (np.abs(np.cos(a))**2.5+np.abs(np.sin(a))**2.5)**(-1/2.5)
    P = np.stack([cx+np.cos(a)*rx*se*w, cy+np.sin(a)*ry*se*w], -1); t = np.array(tail, float); d = np.array([cx, cy])-t; d /= np.linalg.norm(d)+1e-6; s = np.array([-d[1], d[0]])*ry*.30; T = np.array([t, np.array([cx, cy])-d*ry*.3+s, np.array([cx, cy])-d*ry*.3-s])
    x0, y0, x1, y1 = int(cx-rx*1.6-20), int(min(cy-ry*1.7, t[1])-20), int(cx+rx*1.6+20), int(max(cy+ry*1.7, t[1])+20); m = np.zeros((H, W), np.uint8); k = 8
    for poly in (P, T): cv2.fillPoly(m, [(poly*k).astype(np.int32)], 255, cv2.LINE_AA, 3)
    g = np.ones((3, 3), np.uint8); lw = max(2, int(round(ry*.085))); o = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*lw+1, 2*lw+1))); return m.astype(np.float32)/255, G(o.astype(np.float32)/255, .7)
