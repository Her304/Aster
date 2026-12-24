"""Turns rendered frames into a finished reel: paint filter, type, logo ending, grain, sound, H.264.
   finish.py r01|r05|r07 [preview frame ...]     (WORK holds frames/, fonts/ and out/)"""
import os, sys, json, glob, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
W, H, FPS = 1080, 1920, 24
WORK = os.environ['WORK']; HERE = os.path.dirname(os.path.abspath(__file__)); IMG = f'{HERE}/../../src/images'
F = lambda n, s: ImageFont.truetype(f'{WORK}/fonts/{n}.ttf', int(s))
INK, CREAM, PAPER, PLUM = (21, 61, 47), (255, 253, 248), (246, 241, 231), (76, 52, 128)
ease = lambda t, a, d: float(np.clip((t-a)/d, 0, 1))**2*(3-2*float(np.clip((t-a)/d, 0, 1)))

# ---------------------------------------------------------------- paint
def kuwahara(img, r=5, q=7.):
    """Eight-sector Kuwahara: flattens detail into dabs while keeping edges."""
    x = img.astype(np.float32)/255; g = np.linspace(-1, 1, 2*r+1); X, Y = np.meshgrid(g, g); A = np.arctan2(Y, X); D = X*X+Y*Y
    num = np.zeros_like(x); den = np.zeros(x.shape[:2]+(1,), np.float32); x2 = x*x
    for k in range(8):
        d = np.abs((A-k*np.pi/4+np.pi) % (2*np.pi)-np.pi); K = (np.exp(-2.2*D)*np.clip(1-(d/(np.pi/4)), 0, 1)*(D <= 1.05)).astype(np.float32); K[r, r] = .02; K /= K.sum()
        m = cv2.filter2D(x, -1, K, borderType=cv2.BORDER_REFLECT); v = np.clip(cv2.filter2D(x2, -1, K, borderType=cv2.BORDER_REFLECT)-m*m, 0, None).sum(2, keepdims=True)
        w = 1/(1+(v*900)**(q/2)); num += m*w; den += w
    return num/den
_rng = np.random.default_rng(2)
def _noise(sx, sy, amp=1.):
    n = cv2.resize(_rng.normal(size=(max(2, int(H/sy)), max(2, int(W/sx)))).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC); return n/n.std()*amp
def canvas_relief():
    """Woven canvas plus bristle marks, lit from the upper left."""
    y, x = np.mgrid[0:H, 0:W].astype(np.float32); weave = np.sin(x*2*np.pi/5.2)*np.sin(y*2*np.pi/5.2)
    br = _noise(34, 3.2, .8)+_noise(4, 40, .45); h = cv2.GaussianBlur(weave*.55+br, (0, 0), .9)
    e = h-np.roll(np.roll(h, 1, 0), 1, 1); return (e/e.std())[..., None].astype(np.float32)

# ---------------------------------------------------------------- type
def layer(): return Image.new('RGBA', (W, H), (0, 0, 0, 0))
def put(base, lay, a=1.):
    A = np.asarray(lay, np.float32); al = A[..., 3:]/255*a; return base*(1-al)+A[..., :3]/255*al
def lines(rows, x, y, col, align='l', gap=1.12):
    """rows: [(text, font)]; drawn once and reused every frame"""
    L = layer(); d = ImageDraw.Draw(L)
    for t, f in rows:
        w = d.textlength(t, font=f); d.text((x if align == 'l' else x-w/2, y), t, font=f, fill=col+(255,)); y += f.size*gap
    return L
def rise(base, L, t, t0, t1=None, d=.45, dy=26):
    a = ease(t, t0, d)*(1-ease(t, t1, .3) if t1 else 1)
    if a <= 0: return base
    s = int(round((1-ease(t, t0, d))*dy))
    if s: L = Image.fromarray(np.roll(np.asarray(L), s, 0))
    return put(base, L, a)
LOGO = Image.open(f'{IMG}/aster-mark.png').convert('RGBA')
def lockup(y, col, sub='Send one link. Friends answer in two minutes, no account.', cx=W/2, size=62, subcol=None):
    L = layer(); d = ImageDraw.Draw(L); f, g, h = F('newsreader', size), F('nunito-b', size*.60), F('nunito', 34)
    a, b = 'Aster', 'astereve.net'; m = int(size*1.2); w = m+14+d.textlength(a, font=f)+34+d.textlength(b, font=g); x = cx-w/2
    k = LOGO.resize((m, m), Image.LANCZOS); L.alpha_composite(k, (int(x), int(y-m*.10))); x += m+14
    d.text((x, y+size*.86), a, font=f, fill=col+(255,), anchor='ls'); x += d.textlength(a, font=f)+34; d.text((x, y+size*.86), b, font=g, fill=col+(255,), anchor='ls')
    if sub: d.text((cx, y+size*1.12+42), sub, font=h, fill=(subcol or col)+(255,), anchor='ms')
    return L

# ---------------------------------------------------------------- reels
class R01:
    dir, name, dur, step = 'r01_windows', '01-different-window', 9.25, 1
    def __init__(s):
        s.pts = json.load(open(f'{WORK}/frames/r01_points.json')); s.words = json.load(open(f'{WORK}/frames/r01_words.json')); s.rel = canvas_relief()
        s.hook = layer(); d = ImageDraw.Draw(s.hook); ft = F('newsreader', 88)
        for i, q in enumerate(('How do your', 'friends see you?')):
            w = d.textlength(q, font=ft)/2+34; y = 300+i*112; d.rectangle((W/2-w, y-56, W/2+w, y+56), fill=PAPER+(255,)); d.text((W/2, y-4), q, font=ft, fill=INK+(255,), anchor='mm')
        s.title = lines([('Everyone sees you', F('newsreader', 86)), ('from a different window.', F('newsreader', 86))], W/2, 232, CREAM, 'c', 1.04)
        s.lock = lockup(1462, CREAM)
    def frame(s, img, t, f):
        x = kuwahara(img, 5); lum = x.mean(2, keepdims=True); x = np.clip(x*(1+.030*s.rel*(1.15-lum)), 0, 1); x = np.clip(x+(x-lum)*.10, 0, 1)
        p = s.pts[str(max(1, min(f, 222)))]; L = layer(); d = ImageDraw.Draw(L)
        for w, t0 in s.words.items():
            a = ease(t, t0, .22)
            if a <= 0: continue
            px, py, z = p[w]; size = float(np.clip(330/max(z, 1), 33, 66)); ft = F('caveat', size*1.18); tw = d.textlength(w, font=ft); bx, by = tw/2+size*.42, size*.62
            cx, cy = px*W, py*H+(1-a)*14
            if -200 < cx < W+200:
                q = layer(); e = ImageDraw.Draw(q); al = int(255*a); e.rectangle((cx-bx, cy-by, cx+bx, cy+by), fill=PAPER+(al,), outline=INK+(int(al*.55),), width=2); e.text((cx, cy-size*.02), w, font=ft, fill=INK+(al,), anchor='mm'); L.alpha_composite(q)
        x = put(x, L); x = rise(x, s.hook, t, -.4, 1.55); x = rise(x, s.title, t, 5.5, d=.6); return rise(x, s.lock, t, 6.6, d=.6)
class R05:
    name, dur, step = '05-bigger-in-their-eyes', 10., 1; CUT = 66
    def __init__(s):
        f = F('newsreader', 84); g = F('newsreader-i', 84)
        s.a = lines([('You,', F('newsreader', 104)), ('according to you.', F('newsreader-i', 84))], W/2, 250, INK, 'c', 1.0); s.b = lines([('You,', F('newsreader', 104)), ('according to them.', F('newsreader-i', 84))], W/2, 215, INK, 'c', .96)
        s.c = lines([('You’re bigger', F('newsreader', 100)), ('in their eyes.', F('newsreader-i', 100))], W/2, 205, INK, 'c', .98); s.lock = lockup(1462, CREAM); s.dir = None
        y, x = np.mgrid[0:H, 0:W].astype(np.float32); s.grass = (np.clip((y-1340)/130, 0, 1)**1.2*.66)[..., None]; s.grain = [_rng.normal(0, .011, (H, W, 1)).astype(np.float32) for _ in range(5)]
    def path(s, f): return ('r05_bigger_A', f) if f <= s.CUT else ('r05_bigger_B', f-s.CUT)
    def frame(s, img, t, f):
        x = img.astype(np.float32)/255; small = cv2.resize(x, (W//4, H//4), interpolation=cv2.INTER_AREA); bl = cv2.resize(cv2.GaussianBlur(small, (0, 0), 9), (W, H)); x = 1-(1-x)*(1-bl*.16)          # soft bloom
        x = x*.955+np.array([.040, .034, .036], np.float32); x = np.clip(x+(x-x.mean(2, keepdims=True))*.10, 0, 1); T = s.CUT/FPS
        k = ease(t, 7.0, .8); x = x*(1-s.grass*k)+np.array([.12, .22, .17], np.float32)*s.grass*k
        x = rise(x, s.a, t, .10, T-.12 if False else None) if t < T else x
        if t >= T: x = rise(x, s.b, t, T+.12, 6.1); x = rise(x, s.c, t, 6.45, d=.6); x = rise(x, s.lock, t, 7.3, d=.6)
        return x+s.grain[f % 5]
class R07:
    dir, name, dur, step = 'r07_scrapbook', '07-my-friends-said', 9.5, 2
    def __init__(s): s.grain = [_rng.normal(0, .012, (H, W, 1)).astype(np.float32) for _ in range(4)]
    def frame(s, img, t, f):
        x = img.astype(np.float32)/255; x = np.clip(x*1.03, 0, 1); return x+s.grain[(f//2) % 4]
REELS = {'r01': R01, 'r05': R05, 'r07': R07}

def load(r, f):
    d, k = r.path(f) if getattr(r, 'path', None) else (r.dir, f); k = (k-1)//r.step*r.step+1
    p = f'{WORK}/frames/{d}/f{k:04d}.png'; i = cv2.imread(p); assert i is not None, p
    i = cv2.cvtColor(i, cv2.COLOR_BGR2RGB); return i if i.shape[1] == W else cv2.resize(i, (W, H), interpolation=cv2.INTER_LANCZOS4)

if __name__ == '__main__':
    r = REELS[sys.argv[1]](); os.makedirs(f'{WORK}/out', exist_ok=True); n = int(round(r.dur*FPS)); to8 = lambda x: (np.clip(x, 0, 1)*255+.5).astype(np.uint8)
    if len(sys.argv) > 2:
        for f in map(int, sys.argv[2:]): Image.fromarray(to8(r.frame(load(r, f), (f-1)/FPS, f))).save(f'{WORK}/out/prev_{sys.argv[1]}_{f:04d}.jpg', quality=90)
        sys.exit()
    wav = f'{WORK}/out/{r.name}.wav'; out = f'{WORK}/out/aster-reel-{r.name}.mp4'
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', wav,
        '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-maxrate', '14M', '-bufsize', '20M', '-profile:v', 'high',
        '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-t', str(r.dur), '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for f in range(1, n+1): p.stdin.write(to8(r.frame(load(r, f), (f-1)/FPS, f)).tobytes())
    p.stdin.close(); assert p.wait() == 0; print(out, os.path.getsize(out)//1024, 'KB')
