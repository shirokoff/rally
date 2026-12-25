#!/usr/bin/env python3
"""Writes Saved/Trailer/highlight_music.wav : an original 150 BPM electronic rock track for Tools/highlight.py, made only from maths (no samples).
Bars of 1.6 s: 0-3 build, 4-10 drop, 11-13 half-time slow motion, 14-18 second drop, 19-20 last hit."""
import numpy as np, os
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.io import wavfile
SR = 48000; B = .4; BAR = 1.6; LEN = 35.2; N = int(LEN * SR); rng = np.random.default_rng(27); tt = lambda d: np.arange(int(d * SR)) / SR
def filt(x, f, kind, o=2): return sosfilt(butter(o, np.array(f) / (SR / 2), kind, output='sos'), x)
bus = {k: np.zeros((2, N)) for k in ('drum', 'bass', 'gtr', 'syn', 'fx')}
def put(b, x, t, g=1., pan=0.):
    x = np.atleast_2d(x); x = np.vstack([x, x]) if len(x) == 1 else x; i = int(round(t * SR)); n = min(x.shape[1], N - i)
    if n > 0: bus[b][0, i:i + n] += x[0, :n] * g * min(1, 1 - pan); bus[b][1, i:i + n] += x[1, :n] * g * min(1, 1 + pan)
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
def saw(f, d, ph=0.):      # band-limited enough: 2x polyblep-free saw, softened later by filters
    p = (f * tt(d) + ph) % 1; dt = f / SR; y = 2 * p - 1; a = p < dt; y[a] -= -(1 - p[a] / dt) ** 2; b = p > 1 - dt; y[b] -= ((p[b] - 1) / dt + 1) ** 2; return y
# ---- drums
def kick():
    t = tt(.42); f = 47 + 165 * np.exp(-t * 42) + 60 * np.exp(-t * 12); x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 8.5); x[:240] += rng.normal(0, .5, 240) * np.linspace(1, 0, 240); return np.tanh(x * 2.2) * .9
def snare():
    t = tt(.34); body = (np.sin(2 * np.pi * 196 * t) + .6 * np.sin(2 * np.pi * 288 * t)) * np.exp(-t * 26); nz = filt(rng.normal(0, 1, len(t)), [1100, 9500], 'band') * np.exp(-t * 15); return np.tanh((body * .9 + nz * 1.1) * 1.8) * .75
def hat(d=.05): t = tt(d * 4); return filt(rng.normal(0, 1, len(t)), 8200, 'high') * np.exp(-t / d) * .5
def tom(f): t = tt(.5); return np.tanh(np.sin(2 * np.pi * np.cumsum(f * (1 + .7 * np.exp(-t * 22))) / SR) * np.exp(-t * 7) * 1.8)
def crash(d=2.4): t = tt(d); return np.vstack([filt(rng.normal(0, 1, len(t)), 4200, 'high') * np.exp(-t * 2.1) * .5 for _ in 'lr'])
def boom(d=3.): t = tt(d); x = np.sin(2 * np.pi * np.cumsum(30 + 60 * np.exp(-t * 5)) / SR) * np.exp(-t * 1.5); return np.tanh(2.0 * x + filt(rng.normal(0, 1, len(t)), 500, 'low') * np.exp(-t * 6) * 2)
def riser(d, f0=300, f1=9000):
    n = int(d * SR); u = np.linspace(0, 1, n); x = np.zeros((2, n)); nz = rng.normal(0, 1, (2, n)); k = 40
    for i in range(k):
        a, b = i * n // k, (i + 1) * n // k; f = f0 * (f1 / f0) ** (i / k); s = max(0, a - 2000); x[:, a:b] = np.vstack([filt(c[s:b], [f, min(f * 2.2, 20000)], 'band')[a - s:] for c in nz])
    tone = np.sin(2 * np.pi * np.cumsum(110 * 2 ** (u * 3)) / SR) * .35; return (x + tone) * u ** 2.2
K, SN = kick(), snare(); step = B / 4
# ---- riffs: E minor. power-chord guitar on sixteenths, x = muted chug, number = accented chord root
def chord(root, d, mute):
    x = [np.zeros(int(d * SR)), np.zeros(int(d * SR))]
    for ch in (0, 1):
        for iv, g in ((0, 1), (7, .8), (12, .55)):
            for det in (-.05, .06): x[ch] += saw(hz(root + iv + det * (1 + ch * .6)), d, rng.random()) * g
    x = np.array(x); t = tt(d); env = np.exp(-t * (26 if mute else 3.2)) * np.minimum(1, t / .002) * np.minimum(1, (d - t) / .006); y = np.tanh(filt(x, 95, 'high') * env * 2.6)
    y = np.tanh(y * 1.7 + .12) - np.tanh(.12); y = filt(filt(y, 6000 if not mute else 4600, 'low', 4), 150, 'high'); return .55 * y + 1.5 * filt(y, [900, 4200], 'band')
RIFF = ['E...x.G.x.E.x.xx', 'A...x.G.x.E.D.xx', 'E...x.G.x.E.x.xx', 'C..C..D.D..B.BBB']; NOTE = dict(E=40, G=43, A=45, D=38, C=36, B=35)
def riff(bar, g=1., pat=None):
    p = pat or RIFF[bar % 4]; root = 40
    for i, c in enumerate(p):
        if c == '.': continue
        t = bar0 * BAR + i * step; 
        if c == 'x': put('gtr', chord(40, step * .95, True), t, .8 * g); bn = 40; d = step
        else:
            k = i + 1
            while k < 16 and p[k] == '.': k += 1
            d = (k - i) * step; bn = NOTE[c]; put('gtr', chord(bn, d * .97, False), t, g)
        tb = tt(d * .96); f = hz(bn - 12); b = np.tanh((np.sin(2 * np.pi * f * tb) * 1.3 + .5 * filt(saw(f, d), 700, 'low')[:len(tb)]) * 1.6) * np.minimum(1, (tb[-1] - tb) / .01) * np.minimum(1, tb / .003); put('bass', b, t, .62 * g)
def lead(bar, notes, g=.3):
    for i, m in notes:
        d = step * 3; t = tt(d); x = np.zeros((2, len(t)))
        for k in range(5): x[k % 2] += saw(hz(m + (k - 2) * .09), d, rng.random())
        put('syn', filt(x, 5200, 'low') * np.exp(-t * 5) * np.minimum(1, t / .003), bar * BAR + i * step, g)
def arp(bar, seq, cut, g):
    for i in range(16):
        m = seq[i % len(seq)]; t = tt(step * 1.6); put('syn', filt(saw(hz(m), step * 1.6) + saw(hz(m + .08), step * 1.6), cut, 'low') * np.exp(-t * 14), bar * BAR + i * step, g, .55 * (-1) ** i)
def pad(t0, d, notes, cut, g):
    t = tt(d); x = np.zeros((2, len(t)))
    for m in notes:
        for k in range(4): x[k % 2] += saw(hz(m + (k - 1.5) * .07), d, rng.random())
    put('syn', filt(x, cut, 'low') * np.minimum(1, t / .5) * np.minimum(1, (d - t) / .4), t0, g)
def beat(bar, full=True, fill=False):
    T = bar * BAR
    for i in (0, 6, 10) if bar % 2 == 0 else (0, 3, 6, 10): put('drum', K, T + i * step, 1); kicks.append(T + i * step)
    for i in (4, 12): put('drum', SN, T + i * step, .95)
    if bar % 2: put('drum', SN, T + 15 * step, .35)
    for i in range(16): put('drum', hat(.11 if i % 4 == 2 else .035), T + i * step, .42 if i % 2 == 0 else .26, .25)
    if fill:
        for i, f in zip((8, 9, 10, 11, 13, 14, 15), (190, 190, 150, 150, 115, 90, 90)): put('drum', tom(f), T + i * step, .7, (150 - f) / 200)
        for i in range(12, 16): put('drum', SN, T + i * step, .5 + .1 * (i - 12))
kicks = []
# 0-3 : build under menu and start line
pad(0, 6.4, (40, 52, 55, 59), 650, .055); put('fx', boom(), 0, .55)
for b in range(4): arp(b, (64, 59, 67, 64, 71, 67, 59, 64), 700 + 900 * b, .085 + .035 * b)
for b in (1, 2): [put('drum', K, b * BAR + k * B, .5 + .2 * b) or kicks.append(b * BAR + k * B) for k in (0, 2)]
for k in range(4): put('drum', K, 3 * BAR + k * B, .9)
for i in range(12): put('drum', SN, 3 * BAR + i * step, .12 + .05 * i)
put('fx', riser(3.0), 3.4 - .2, .33); put('fx', crash(1.6)[:, ::-1], 6.4 - 1.6 - .02, .5)
for bar0 in range(2, 3): riff(0, .28, 'E...............')
# 4-10 : first drop
for bar0 in range(4, 11): riff(bar0 - 4); beat(bar0, fill=bar0 == 10)
for b, ns in ((6, ((0, 76), (3, 79), (6, 78), (8, 76), (11, 74), (14, 71))), (7, ((0, 72), (3, 74), (6, 74), (9, 71), (12, 75))), (8, ((0, 76), (3, 79), (6, 83), (8, 81), (11, 79), (14, 78))), (9, ((0, 81), (3, 79), (6, 78), (9, 74), (12, 76)))): lead(b, ns)
for T in (4, 8): put('fx', boom(), T * BAR, .8); put('drum', crash(), T * BAR, .6)
# 11-13 : half time, for slow motion
T = 11 * BAR; put('fx', boom(4.2), T, 1.0); put('drum', crash(3), T, .45); pad(T, 3.2, (36, 48, 55, 64, 67), 1500, .075); pad(T + 3.2, 1.6, (38, 50, 57, 66, 69), 2400, .08)
for k in (2, 6, 10): put('drum', SN, T + k * B, .7); put('fx', boom(1.2), T + (k - 2) * B, .35)
lead(11, ((0, 83), (6, 79), (12, 78)), .26); lead(12, ((0, 76), (6, 79), (12, 83)), .26)
for i in range(16): put('drum', SN, 13 * BAR + i * step, .06 + .04 * i)
put('fx', riser(3.2, 250, 12000), 14 * BAR - 3.2, .5)
# 14-18 : second drop, busier
for bar0 in range(14, 19): riff(bar0 - 14 if bar0 < 18 else 3); beat(bar0, fill=bar0 in (15, 18))
for b, ns in ((14, ((0, 88), (3, 86), (6, 83), (8, 81), (11, 83), (14, 79))), (15, ((0, 81), (3, 83), (6, 79), (9, 78), (12, 76))), (16, ((0, 88), (3, 91), (6, 90), (8, 88), (11, 86), (14, 83))), (17, ((0, 84), (3, 86), (6, 86), (9, 83), (12, 87)))): lead(b, ns, .33)
for b in range(14, 19): arp(b, (64, 71, 76, 67, 71, 64, 79, 76), 5200, .07)
put('fx', boom(), 14 * BAR, .9); put('drum', crash(), 14 * BAR, .65); put('drum', crash(), 16 * BAR, .45)
# 19 : last chord on the title
T = 19 * BAR; put('drum', K, T, 1.1); put('drum', SN, T, .8); put('drum', crash(3.6), T, .8); put('fx', boom(4.5), T, 1.1); t = tt(4.4); put('gtr', chord(28, 4.4, False) * np.exp(-t * .5), T, .9); put('gtr', chord(40, 4.4, False) * np.exp(-t * .4), T, .8); pad(T, 4.6, (52, 59, 64, 71), 2600, .06)
# ---- mix: everything but the drums ducks under the kick
duck = np.ones(N); t = tt(.2); shape = 1 - .55 * np.exp(-t * 16)
for k in kicks: i = int(k * SR); n = min(len(shape), N - i); duck[i:i + n] = np.minimum(duck[i:i + n], shape[:n])
ir = np.vstack([rng.normal(0, 1, int(1.9 * SR)) * np.exp(-tt(1.9) * 3.6) for _ in 'lr']); ir = filt(ir, [300, 6500], 'band'); ir /= np.sqrt((ir ** 2).sum(1, keepdims=True)); wet = lambda x: np.vstack([fftconvolve(x[c], ir[c])[:N] for c in (0, 1)])
mix = bus['drum'] * .80 + (bus['bass'] * .36 + bus['gtr'] * .62 + bus['syn'] * 1.25) * duck + bus['fx'] * .5
mix += wet(bus['drum'] * .10 + bus['syn'] * .38 + bus['fx'] * .12 + bus['gtr'] * .05); mix = filt(mix, 28, 'high')
mix = np.tanh(mix / np.percentile(np.abs(mix), 99.7) * 1.25); end = np.minimum(1, (LEN - np.arange(N) / SR) / 1.6); mix *= end; mix *= .93 / np.abs(mix).max()
O = os.path.abspath(os.path.dirname(__file__) + '/../Saved/Trailer'); os.makedirs(O, exist_ok=True); wavfile.write(O + '/highlight_music.wav', SR, (mix.T * 32767).astype(np.int16))
for n, x in bus.items(): print(n, 'rms', np.sqrt((x ** 2).mean()).round(3))
r = mix.mean(0)
for b in range(22):
    s = r[int(b * BAR * SR):int((b + 1) * BAR * SR)]; f = np.abs(np.fft.rfft(s)) ** 2; q = np.fft.rfftfreq(len(s), 1 / SR); e = [f[(q >= a) & (q < c)].sum() for a, c in ((20, 120), (120, 500), (500, 2500), (2500, 16000))]; print(b, f'{20 * np.log10(np.sqrt((s ** 2).mean()) + 1e-9):6.1f} dB  low/lowmid/mid/high %', (np.array(e) / sum(e) * 100).round().astype(int))
