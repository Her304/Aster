"""Original music and sound effects for the reels, synthesised from scratch (no samples, nothing to license)."""
import numpy as np, os, sys, wave
from scipy.signal import butter, sosfilt, fftconvolve
SR = 48000; rng = np.random.default_rng(1)
hz = lambda m: 440*2**((m-69)/12)
def env(n, a, d): t = np.arange(n)/SR; return np.minimum(t/a, 1)*np.exp(-t/d)
def filt(x, f, kind='low', o=2): return sosfilt(butter(o, f, kind, fs=SR, output='sos'), x)
def felt(m, v=1., d=1.1):                       # soft felt piano
    n = int(SR*d*3); t = np.arange(n)/SR; f = hz(m); x = sum(a*np.sin(2*np.pi*f*k*(1+.0004*k*k)*t+p)*np.exp(-t/(d/(1+.55*(k-1)))) for k, a, p in ((1, 1, 0), (2, .42, .3), (3, .16, 1), (4, .07, 2), (5, .03, 1)))
    k = filt(rng.normal(size=n), 900)*np.exp(-t/.012)*.35; return (x*np.minimum(t/.004, 1)+k)*v*.22
def pluck(m, v=1., d=.5):                       # kalimba / music box
    n = int(SR*d*3); t = np.arange(n)/SR; f = hz(m); return v*.2*np.minimum(t/.002, 1)*(np.sin(2*np.pi*f*t)*np.exp(-t/d)+.30*np.sin(2*np.pi*f*5.42*t)*np.exp(-t/.06)+.12*np.sin(2*np.pi*f*2*t)*np.exp(-t/(d*.5)))
def pad(ms, dur, v=1., a=1.):
    n = int(SR*dur); t = np.arange(n)/SR; x = np.zeros(n)
    for m in ms:
        for c in (-.06, .05, .11): f = hz(m+c); x += np.sin(2*np.pi*f*t+rng.uniform(0, 6))+.25*np.sin(4*np.pi*f*t+rng.uniform(0, 6))
    e = np.minimum(t/a, 1)*np.minimum((dur-t)/min(1.2, dur*.4), 1); return x*e*v*.018*(1+.12*np.sin(2*np.pi*.35*t))
def bass(m, d=.6, v=1.): n = int(SR*d*2.5); t = np.arange(n)/SR; f = hz(m); return v*.30*np.minimum(t/.008, 1)*np.exp(-t/d)*(np.sin(2*np.pi*f*t)+.18*np.sin(4*np.pi*f*t))
def noise(d, lo, hi, dec, v=1., a=.001): n = int(SR*d); return v*filt(filt(rng.normal(size=n), hi), lo, 'high')*env(n, a, dec)
def swell(d, lo, hi, v): n = int(SR*d); e = np.sin(np.linspace(0, np.pi, n))**2; return v*filt(filt(rng.normal(size=n), hi), lo, 'high')*e
def paper(v=1.): x = noise(.16, 700, 6500, .028, .55*v); y = noise(.12, 90, 320, .03, 1.6*v); x[:len(y)] += y; return x
def clack(v=1.): n = int(SR*.18); t = np.arange(n)/SR; return v*(.5*np.sin(2*np.pi*310*t)*np.exp(-t/.022)+.35*np.sin(2*np.pi*545*t)*np.exp(-t/.014)+noise(.18, 500, 3800, .012, .5))
def creak(v=1.): n = int(SR*.35); t = np.arange(n)/SR; f = 240+160*t/.35+18*np.sin(2*np.pi*23*t); return v*.05*np.sin(np.cumsum(f)*2*np.pi/SR)*np.sin(np.pi*t/.35)**2*(1+.6*np.sign(np.sin(2*np.pi*46*t)))
class Mix:
    def __init__(s, dur): s.dur = dur; s.dry = np.zeros((int(SR*(dur+3)), 2)); s.wet = np.zeros_like(s.dry)
    def add(s, x, t, pan=0., wet=.3, g=1.):
        i = int(t*SR); j = min(len(s.dry), i+len(x)); x = x[:j-i, None]*np.array([np.cos((pan+1)*np.pi/4), np.sin((pan+1)*np.pi/4)])*1.3*g; s.dry[i:j] += x; s.wet[i:j] += x*wet
    def save(s, path, size=1.6, fade=.7):
        n = int(SR*size*1.6); t = np.arange(n)/SR; ir = np.stack([filt(rng.normal(size=n), 5200)*np.exp(-t/(size*.36)) for _ in '12'], 1); ir /= np.sqrt((ir**2).sum(0))
        r = np.stack([fftconvolve(s.wet[:, c], ir[:, c])[:len(s.wet)] for c in (0, 1)], 1); x = (s.dry+r)[:int(SR*s.dur)]; x = np.stack([filt(x[:, c], 32, 'high') for c in (0, 1)], 1)
        k = int(fade*SR); x[-k:] *= np.linspace(1, 0, k)[:, None]**1.5; x = np.tanh(x/np.sqrt((x**2).mean())*.13*1.0); x *= min(1, .89/np.abs(x).max())
        with wave.open(path, 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x*32767).astype('<i2').tobytes())
        print(path, 'peak %.2f rms %.1f dB' % (np.abs(x).max(), 20*np.log10(np.sqrt((x**2).mean()))))

def r07(p):     # playful kalimba at 120 bpm, paper sounds on the cuts
    m = Mix(9.5); b = .5; ch = [(48, 64, 67, 71), (45, 64, 67, 72), (41, 65, 69, 72), (43, 65, 67, 71)]
    mel = [76, None, 79, 76, 74, None, 72, None, 71, 72, 74, None, 76, None, 79, None, 81, None, 79, 76, 77, None, 74, None, 76, 79, 83, None, 84, None, None, None]
    for i in range(5):
        c = ch[i % 4] if i < 4 else (48, 64, 67, 72); t = i*2; m.add(bass(c[0]-12 if c[0] > 47 else c[0]), t, 0, .1); 
        if t+1 < 8.6: m.add(bass(c[0]-5 if c[0] > 47 else c[0]+7, .4, .6), t+1, 0, .1)
        for k in range(8):
            if t+k*b/2 < 8.4: m.add(pluck(c[1+(k*2) % 3], .34, .3), t+k*b/2, .35*(-1)**k, .3)
    for i, n in enumerate(mel):
        if n and i*.25*1.0 < 8.6: m.add(pluck(n, .85, .55), i*.25, -.1, .4)
    for i in range(18):
        if i % 2: m.add(noise(.06, 5000, 12000, .012, .10), i*b, .25, .1)
    for i in range(4): m.add(paper(.95), .17+.21*i+.20, -.4+.27*i, .12)
    for t in (1.55, 2.10, 2.65): m.add(paper(.8), t+.25, .2, .12)
    m.add(swell(.42, 900, 7000, .35), 3.55, -.4, .15); m.add(paper(.7), 3.95, -.2, .1)
    for t, q in ((4.35, -.5), (4.95, .5)): m.add(swell(.5, 1200, 8000, .28), t, q, .2); m.add(paper(1.05), t+.48, q, .15); m.add(pluck(88, .5, .7), t+.5, q, .6)
    m.add(paper(.5), 5.98, .5, .1); m.add(swell(.5, 500, 5000, .4), 6.45, 0, .15); m.add(paper(1.), 6.93, 0, .15); m.save(p, 1.1)
def r05(p):     # one shy note, then the sky opens
    m = Mix(10.); m.add(swell(3.2, 300, 1800, .10), 0, 0, .3)
    for t, n in ((.15, 74), (.95, 71), (1.75, 69)): m.add(felt(n, .55, .9), t, .1, .8)
    T = 66/24; m.add(swell(.9, 300, 6000, .22), T-.55, 0, .5); prog = [(38, 57, 62, 66, 69), (35, 54, 59, 62, 66), (43, 55, 59, 62, 67), (38, 57, 62, 66, 69)]
    for i, c in enumerate(prog):
        t = T+i*1.85; m.add(pad([q for q in c[1:]]+[c[0]+12], 2.7 if i < 3 else 3., 1.55, .35), t, 0, .8); m.add(bass(c[0], 1.3, 1.), t, 0, .3); m.add(bass(c[0]+12, .9, .4), t, 0, .3)
        for k, n in enumerate((c[1]+12, c[2]+12, c[3]+12, c[4]+12, c[3]+12, c[2]+12)):
            if t+k*.308 < 9: m.add(felt(n, .42+.12*(k == 0), 1.0), t+k*.308, .3*(-1)**k, .7)
    for t, n in ((T, 81), (T+.62, 78), (T+1.24, 81), (T+1.85, 86), (T+3.08, 83), (T+3.7, 81), (T+4.31, 79), (T+5.55, 78), (T+6.17, 81)): m.add(felt(n, .8, 1.3), t, -.1, .8)
    m.save(p, 2.8, 1.1)
def r01(p):     # dusk waltz-ish felt piano; every window adds a note of the chord
    m = Mix(9.25); m.add(swell(9.2, 200, 900, .07), 0, 0, .2); op = [.28, 1.25, 1.75, 2.2, 2.65, 3.05, 3.4, 3.75]; notes = [64, 67, 71, 74, 76, 79, 78, 83]; pans = [.1, -.15, .4, -.4, .5, -.5, .3, -.6]
    for t, n, q in zip(op, notes, pans): m.add(creak(.5), max(0, t-.12), q, .3); m.add(clack(.40), t+.24, q, .3); m.add(felt(n, .95, 1.3), t+.12, q*.5, .7); m.add(pluck(n+12, .28, .8), t+.12, q, .8)
    for i in range(10): t = 4.0+i*.145; m.add(clack(.20), t+.2, -.6+.13*i, .4); m.add(pluck([76, 79, 83, 86, 88][i % 5], .20, .5), t+.12, -.6+.13*i, .8)
    for t, c in ((0, (40, 59, 64)), (1.85, (36, 55, 64)), (3.7, (43, 59, 62)), (5.5, (36, 60, 64, 67, 71)), (7.35, (40, 59, 64, 67, 71))): m.add(bass(c[0]-(12 if c[0] > 40 else 0)+(12 if c[0] < 38 else 0), 1.3, .8), t, 0, .2); m.add(pad(c[1:], 2.5, 1.1, .6), t, 0, .7)
    for t, n in ((5.5, 83), (5.96, 79), (6.42, 76), (6.88, 78), (7.35, 79), (7.8, 76), (8.25, 71)): m.add(felt(n, .85, 1.4), t, 0, .8)
    m.save(p, 2.3, 1.)
if __name__ == '__main__':
    o = os.environ['WORK']+'/out/'; os.makedirs(o, exist_ok=True)
    r01(o+'01-different-window.wav'); r05(o+'05-bigger-in-their-eyes.wav'); r07(o+'07-my-friends-said.wav')
