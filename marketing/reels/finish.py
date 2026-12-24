"""Turns drawing layers into a finished manga-style reel: ink, tone, paint, lettering, effects, sound, H.264.
   finish.py r01|r05|r07 [preview frame ...]     (WORK holds frames/, fonts/ and out/)"""
import os, sys, json, subprocess
from multiprocessing import Pool
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
import npr
from npr import W, H, draw, paper, cloud_sky, dots, hexs, ss, G, noise, focus_lines, pops, balloon
FPS = 24; WORK = os.environ['WORK']; HERE = os.path.dirname(os.path.abspath(__file__)); IMG = f'{HERE}/../../src/images'
F = lambda n, s: ImageFont.truetype(f'{WORK}/fonts/{n}.ttf', int(s))
INK, CREAM = (22, 40, 46), (255, 251, 240); INKf = npr.INK
ease = lambda t, a, d: float(ss(np.float64(t), a, a+d))
back = lambda k: 1+2.4*(k-1)**3+1.4*(k-1)**2                                     # overshoot, for things that pop

def layer(): return Image.new('RGBA', (W, H), (0, 0, 0, 0))
def put(base, lay, a=1.): A = np.asarray(lay, np.float32); al = A[..., 3:]/255*a; return base*(1-al)+A[..., :3]/255*al
def over(x, m, col, a=1.): m = m[..., None]*a; return x*(1-m)+np.asarray(col, np.float32)*m
def lines(rows, x, y, col, gap=1.12, stroke=0, scol=None):
    L = layer(); d = ImageDraw.Draw(L)
    for t, f in rows: w = d.textlength(t, font=f); d.text((x-w/2, y), t, font=f, fill=col+(255,), stroke_width=stroke, stroke_fill=(scol or col)+(255,)); y += f.size*gap
    return L
def step_in(x, L, t, t0, t1=None, dy=30):
    """Lettering lands in three held drawings rather than gliding."""
    if t < t0 or (t1 and t >= t1): return x
    k = min(3, int((t-t0)*12)); s = (dy, -8, 3, 0)[k]; return put(x, Image.fromarray(np.roll(np.asarray(L), s, 0)) if s else L, (.55, 1, 1, 1)[k])
LOGO = Image.open(f'{IMG}/aster-mark.png').convert('RGBA')
def lockup(y, col, stroke=0, scol=None, size=64, sub='Send one link. Friends answer in two minutes, no account.'):
    L = layer(); d = ImageDraw.Draw(L); f, g, h = F('newsreader', size), F('nunito-b', size*.60), F('nunito-b', 33); a, b = 'Aster', 'astereve.net'; m = int(size*1.2); k = dict(stroke_width=stroke, stroke_fill=(scol or col)+(255,))
    x = W/2-(m+14+d.textlength(a, font=f)+34+d.textlength(b, font=g))/2; L.alpha_composite(LOGO.resize((m, m), Image.LANCZOS), (int(x), int(y-m*.10))); x += m+14
    d.text((x, y+size*.86), a, font=f, fill=col+(255,), anchor='ls', **k); x += d.textlength(a, font=f)+34; d.text((x, y+size*.86), b, font=g, fill=col+(255,), anchor='ls', **k); d.text((W/2, y+size*1.12+42), sub, font=h, fill=col+(255,), anchor='ms', **k); return L

class R01:
    dir, name, dur, step = 'r01_windows', '01-different-window', 9.25, 1; clouds = None
    def __init__(s):
        s.pts = json.load(open(f'{WORK}/frames/r01_points.json')); s.words = json.load(open(f'{WORK}/frames/r01_words.json'))
        s.title = lines([('Everyone sees you', F('newsreader', 88)), ('from a different window.', F('newsreader', 88))], W/2, 222, CREAM, 1.04, 4, (52, 44, 92)); s.lock = lockup(1470, CREAM, 3, (58, 46, 66))
    def frame(s, p, t, f):
        x, a, _ = draw(p, f, sun=3., key=.60, tone=(.26, .60), shadow='#5a4f96', shadow_mix=.80, lines_far=(26, 60), stain=.55); em = np.clip(p['Emit'].max(2)*3, 0, 1)[..., None]
        x = x*(1-em)+x*em*np.array([1.05, 1.0, .92]); x = x*(1-.20*(1-em)*np.array([.75, .95, .35]))                                                     # dusk falls on everything but the windows
        sky = cloud_sky(f, '#6f7fc0', '#f7c3a8', seed=5, white='#ffe3cf', shade='#c79cc0', rows=((.86, 1.), (.55, .85)), shift=(0, 95), tone=1.); x = x*a[..., None]+sky*(1-a[..., None]); P = s.pts[str(min(f, 222))]
        for i, (w, t0) in enumerate(s.words.items()):
            u = t-t0+.05; cx, cy, z = P[w+'|c']; rx = abs(P[w+'|r'][0]-cx)*W
            if 0 <= u < .42: m = pops(f//2, cx*W, cy*H, rx*1.25, rx*1.35, u/.42, 14, i, min(1.7, max(.7, rx/110))); x = over(x, G(np.maximum(m, np.roll(m, 3, 0)), 1.2), INKf, .55); x = over(x, m, (1, .97, .86))
            if u < .06: continue
            k = back(min(1, (u-.06)/.25)); size = float(np.clip(330/max(z, 1), 35, 74)); ft = F('caveat', max(6, size*1.22*k)); L = layer(); d = ImageDraw.Draw(L); tw = d.textlength(w, font=ft)
            px, py = P[w][0]*W, P[w][1]*H; side = -1 if w in ('scary', 'always late', 'chaotic') and z > 12 else 1; side = -1 if w == 'calm' and z <= 12 else side; bx = tw/2+size*.52*k; by = size*.74*k
            qx = np.clip(px+side*size*.9 if z > 12 else px-size*.1, bx+22, W-bx-22) if -250 < px < W+250 else px; qy = py-size*1.25
            if -250 < px < W+250 and k > .1:
                m, o = balloon(qx, qy, bx, by, (px-side*size*.35, py+size*.42), f, i); x = over(x, o, INKf, .95); x = over(x, m, (.995, .98, .94)); d.text((qx, qy-size*.03), w, font=ft, fill=INK+(255,), anchor='mm'); x = put(x, L)
        if t < 1.5:
            ft = F('newsreader', 84); k = 1. if t > .3 else back(.55+min(.45, t*1.5)); m, o = balloon(W/2, 1440, 420*k, 146*k, (W/2+235, 1205), f, 40); x = over(x, o, INKf, .95); x = over(x, m, (.995, .98, .94)); x = put(x, lines([('How do your', ft), ('friends see you?', ft)], W/2, 1332, INK, 1.08))
        dk = ease(t, 6.3, .4)*np.clip((npr._yy-1415)/70, 0, 1)[..., None]; x = x*(1-dk*.50)+np.array([.16, .13, .27])*dk*.50
        x = step_in(x, s.title, t, 5.5); x = step_in(x, s.lock, t, 6.6); return paper(x)

class R05:
    name, dur, step = '05-bigger-in-their-eyes', 10., 1; CUT = 66; BOX = (96, 560, 984, 1470)
    def __init__(s):
        s.P = {k: json.load(open(f'{WORK}/frames/r05_bigger_{k}_points.json')) for k in 'AB'}; big, it = F('newsreader', 112), F('newsreader-i', 92)
        s.a = lines([('You,', big), ('according to you.', it)], W/2, 268, INK, .98); s.b = lines([('You,', big), ('according to them.', it)], W/2, 205, INK, .98, 7, (255, 250, 238)); s.c = lines([('You’re bigger', F('newsreader', 112)), ('in their eyes.', F('newsreader-i', 108))], W/2, 192, INK, .96, 7, (255, 250, 238)); s.lock = lockup(1470, CREAM, 4, (30, 52, 50))
    def path(s, f): return ('r05_bigger_A', f) if f <= s.CUT else ('r05_bigger_B', f-s.CUT)
    def frame(s, p, t, f):
        T = s.CUT/FPS; A = f <= s.CUT; g = f if A else f-s.CUT; hz = s.P['A' if A else 'B'][str(max(1, min(g, 66 if A else 174)))]
        x, a, _ = draw(p, f, sun=3., key=.62, tone=(.24, .56), shadow='#565a9a' if not A else '#4f6a8c', shadow_mix=.62, lines_far=(6, 9) if A else (15, 26), fog=True, emax=.80); y0 = (hz['horizon'][1]-.60)*H
        sky = cloud_sky(f, '#8fc0e6' if not A else '#b9cbd6', '#fbe6da' if not A else '#f1ead9', seed=11 if not A else 4, shade='#cdbfe2' if not A else '#c9cdd6', rows=((1.10, 1.), (.80, 1.), (.42, .75)) if not A else ((.95, .9),), shift=(0, y0+60)); x = x*a[..., None]+sky*(1-a[..., None])
        if not A:
            u = t-T; fl = s.P['B'][str(min(g, 174))]['flower']; k = ease(u, .75, .4)*(1-ease(u, 2.3, .6))
            if k > .02: m = focus_lines(f, fl[0]*W, fl[1]*H, 430, k, 170); m = m*(1-ss(np.clip(a, 0, 1), .3, .7)*.0)*(1-ss(npr._yy, 1100, 1300)*.85); fg = np.clip(p['Uvk'][..., 2]*3, 0, 1); x = over(x, m*(1-fg*ss(-npr._yy, -1050, -900)), INKf, .74)
            dk = ease(t, 7.0, .5)*np.clip((npr._yy-1400)/90, 0, 1)[..., None]; x = x*(1-dk*.50)+np.array([.10, .20, .20])*dk*.50
        # the panel: a small framed drawing that bursts to the full page
        k = 0. if A else min(1., (u*12//1)/3.); q = 1-(1-k)**2; B = s.BOX; M = 34; b = [B[0]*(1-q)-M*q, B[1]*(1-q)-M*q, B[2]*(1-q)+(W+M)*q, B[3]*(1-q)+(H+M)*q]
        if q < 1:
            if A: z = .94; c = cv2.warpAffine(x.astype(np.float32), np.float32([[z, 0, W/2*(1-z)], [0, z, 1010-960*z+18]]), (W, H), borderMode=cv2.BORDER_REPLICATE)
            else: c = x
            j = np.random.default_rng(f//4 % 3).normal(0, 1.6, 8); poly = np.array([[b[0]+j[0], b[1]+j[1]], [b[2]+j[2], b[1]+j[3]+6], [b[2]+j[4], b[3]+j[5]], [b[0]+j[6]-4, b[3]+j[7]+5]]); m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [(poly*8).astype(np.int32)], 255, cv2.LINE_AA, 3); o = cv2.dilate(m, np.ones((15, 15), np.uint8))
            pg = np.broadcast_to(npr.PAPER, (H, W, 3)).copy(); tn = dots(np.clip((npr._yy-1150)/H, 0, .4)*1.0, 13)*.20; pg = over(pg, tn, hexs('#7a6aa8')); pg = over(pg, o/255., INKf); m = (m/255.)[..., None]; x = pg*(1-m)+c*m
            if not A: x = over(x, focus_lines(f, W/2, 1000, 520, .8), INKf, .8)
        if A: x = step_in(x, s.a, t, .0 if t > .2 else -.3)
        else: x = step_in(x, s.b, t, T+.35, 6.2); x = step_in(x, s.c, t, 6.42); x = step_in(x, s.lock, t, 7.3)
        return paper(x)

class R07:
    dir, name, dur, step = 'r07_scrapbook', '07-my-friends-said', 9.5, 2
    def __init__(s): s.P = json.load(open(f'{WORK}/frames/r07_scrapbook_points.json'))
    def frame(s, p, t, f):
        x, a, _ = draw(p, f, sun=3., key=.62, stain=.55, tone=(.16, .42), shadow='#6a5f8c', shadow_mix=.62); x = np.clip(x*1.03, 0, 1)
        if t >= 6.45:
            c, e = (np.array(s.P[str(min(f, 228))][q][:2])*(W, H) for q in ('logo', 'logo2')); v = e-c; z = int(2*np.hypot(*v)); g = LOGO.resize((z, z), Image.LANCZOS).rotate(-np.degrees(np.arctan2(v[1], v[0])), Image.BICUBIC, expand=True); L = Image.new('RGBA', (W*3, H*3)); L.paste(g, (int(W+c[0]-g.width/2), int(H+c[1]-g.height/2))); x = put(x, L.crop((W, H, 2*W, 2*H)))
        for n, t0, sd in (('flipI', 4.35+.46, 1), ('flipJ', 4.95+.46, 2)):
            u = t-t0
            if 0 <= u < .42: q = s.P[str(min(f, 228))][n]; x = over(x, pops(f//2, q[0]*W, q[1]*H, 112, 150, u/.42, 13, sd, 1.5), INKf, .92)
        return paper(x)
REELS = {'r01': R01, 'r05': R05, 'r07': R07}; to8 = lambda x: (np.clip(x, 0, 1)*255+.5).astype(np.uint8); _r = {}
def one(job):
    n, f = job; r = _r.setdefault(n, None) or _r.__setitem__(n, REELS[n]()) or _r[n]; cv2.setNumThreads(1)
    d, k = r.path(f) if hasattr(r, 'path') else (r.dir, f); k = (k-1)//r.step*r.step+1; p = npr.read(f'{WORK}/frames/{d}/f{k:04d}.exr')
    if p['Lid'].shape[1] != W: p = {q: cv2.resize(v, (W, H), interpolation=cv2.INTER_LINEAR) for q, v in p.items()}
    return to8(r.frame(p, (f-1)/FPS, (f-1)//r.step*r.step+1))

if __name__ == '__main__':
    n = sys.argv[1]; r = REELS[n](); os.makedirs(f'{WORK}/out', exist_ok=True); N = int(round(r.dur*FPS))
    with Pool(4) as pool:
        if len(sys.argv) > 2:
            fs = [int(q) for q in sys.argv[2:]]
            for f, x in zip(fs, pool.imap(one, [(n, f) for f in fs])): Image.fromarray(x).save(f'{WORK}/out/prev_{n}_{f:04d}.jpg', quality=92)
            sys.exit()
        out = f'{WORK}/out/aster-reel-{r.name}.mp4'
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', f'{WORK}/out/{r.name}.wav',
            '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-maxrate', '22M', '-bufsize', '30M', '-profile:v', 'high',
            '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-t', str(r.dur), '-movflags', '+faststart', out], stdin=subprocess.PIPE)
        for x in pool.imap(one, [(n, f) for f in range(1, N+1, r.step)], chunksize=1):
            for _ in range(r.step): p.stdin.write(x.tobytes())
        p.stdin.close(); assert p.wait() == 0; print(out, os.path.getsize(out)//1024, 'KB')
