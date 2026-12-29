"""even_steps_trial.py: a trial outside GRIM for sweeps whose frequencies lie irregularly around even steps (201 frequencies, 10 MHz).
"summed": each sample at its own frequency with its share of the band, as in UPD-233. "evened": the samples at even frequencies follow exactly from the measured ones
(inverse of the sinc matrix, as long as no sample lies more than a quarter of a step off), then the ordinary even sum. Strongest false return and level of one target, mean of 12 sweeps, with noise at -60 dB."""
import time
import numpy as np
C = 299_792_458.0; n, step, f0 = 201, 1e7, 9e9; rng = np.random.default_rng(3); k = np.arange(n); even = f0+step*k
axis = np.linspace(-C/4/step, C/4/step, 1609); win = .5-.5*np.cos(2*np.pi*(k+1)/(n+1)); E = np.exp(4j*np.pi*np.multiply.outer(axis, even)/C)
print('off by up to | target at 10, 50, 75, 95% of the range that the steps support: strongest false return, summed -> evened (level)')
for size in (.01, .03, .1, .2, .25, .3, .4):
    row = []
    for share in (.1, .5, .75, .95):
        got = []
        for _ in range(12):
            f = f0+step*(k+rng.uniform(-1, 1, n)*size); x = share*C/4/step; s = np.exp(-4j*np.pi*f*x/C)+1e-3*(rng.normal(size=n)+1j*rng.normal(size=n))/2**.5
            w = np.gradient(f)*np.interp(f, even, win); a = abs(np.exp(4j*np.pi*np.multiply.outer(axis, f)/C)@(w*s))/w.sum()
            c = np.linalg.solve(np.sinc((f[:, None]-even)/step), s); b = abs(E@(win*c))/win.sum(); near = abs(axis-x) < .3
            far = (abs(axis-x) > .4) & (abs(axis) < .9*axis.max()); got.append((a[far].max(), b[far].max(), a[near].max(), b[near].max()))
        g = 20*np.log10(np.mean(got, 0)); row.append(f'{g[0]:6.1f} -> {g[1]:6.1f} ({g[2]:5.2f} -> {g[3]:5.2f})')
    print(f'{100*size:4.0f}% of a step |', ' | '.join(row))
for n in (201, 1001):
    k = np.arange(n); win = .5-.5*np.cos(2*np.pi*(k+1)/(n+1)); row = []
    for size in (.1, .2, .25, .4):
        gain = []
        for _ in range(4 if n < 500 else 2):
            f = k+rng.uniform(-1, 1, n)*size; t = time.time(); inverse = np.linalg.inv(np.sinc(f[:, None]-k)); t = time.time()-t
            weights = np.exp(2j*np.pi*np.multiply.outer(np.linspace(-.5, .5, 65), k))*win@inverse; gain.append(np.sqrt((abs(weights)**2).sum(1)).max()/np.sqrt((win**2).sum()))
        row.append(f'{100*size:.0f}%: {20*np.log10(max(gain)):+.1f} dB')
    print(f'{n} frequencies, noise after evening against an even sweep: {", ".join(row)}; inverse {t:.2f} s')
