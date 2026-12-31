"""FILE.npz ... : files of poles.py on one mesh, their spans side by side: in what share of all frequencies does a false resonance move looks by more than 3 dB?"""
import sys, numpy as np; from looks import dB
step = 1e-6; x = np.arange(-5000, 5001) * step; band = 0; widths = []; share = {q: [0., 0.] for q in (0, .01, .02, .05, .1, .2)}; worst = 0
for f in sys.argv[1:]:
    z = np.load(f); band += 2 * float(z['span'])
    for p, R, S in zip(z['f'], z['R'], z['S']):
        widths.append(abs(p.imag) * 1e3); strong = np.abs(S) > np.abs(S).max() * 10 ** (-30 / 20); far = np.concatenate([x[::50], x[4500:5501]]); far.sort(); e = np.abs(dB(S[:, None] + R[:, None] / (far[None] - 1j * p.imag)) - dB(S)[:, None]) > 3; w = np.gradient(far)
        for k, m in enumerate((slice(None), strong)):
            y = e[m].mean(0); worst = max(worst, y.max() if k == 0 else 0)
            for q in share: share[q][k] += (w * (y > q)).sum()
print(f'{sys.argv[1][6:-4]} and on: {len(widths)} false resonances in {1e3 * band:.0f} MHz, half width median {np.median(widths):.3f}, largest {np.max(widths):.3f} MHz; share of all frequencies with looks more than 3 dB off, all looks / those within 30 dB of the peak: ' + ', '.join(f'over {100 * q:g}% of them {100 * a / band:.1f} / {100 * b / band:.1f}%' for q, (a, b) in share.items()) + f'; worst frequency {100 * worst:.0f}% of the looks')
