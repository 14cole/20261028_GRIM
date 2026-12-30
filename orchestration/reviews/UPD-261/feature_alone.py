"""feature_alone.py CHECKOUT OUT.npz gap|rib [radius=1] [heights=0.02,0.05,0.1] [widths=0.02,0.05,0.1,0.2]: step_alone.py's measurement for a gap or a rib around the body, two steps close together.
All lengths in wavelengths. The file holds one case for each depth and width. feature_alone.py show OUT.npz ...: for each depth and width the share w of its two edges that comes closest to
the exact return (least |field| error and least mean |dB| error, VV and HH), and the mean |dB| error (share within 3 dB) for some shares w that both edges could get:
none; min(1, height / 0.08); the same with the smaller of height and width; full."""
import sys
from pathlib import Path
import numpy as np
here = Path(__file__).resolve(); source = (here.parent / 'step_alone.py').read_text(); dB = lambda a: 20 * np.log10(np.maximum(np.abs(a), 1e-12))
def table(paths):
    pooled = {}
    for f in paths:
        d = np.load(f); a = d['angle']; q = np.abs(a - 90) > 10; print(f'{Path(f).name}: {d["kind"]}, radius {float(d["radius"]):g}'); print('  height width | best w VV HH: least field error; least mean |dB| | level of the exact return, mean | mean |dB| error (within 3 dB): none; w = height/.08; w = smaller of height and width/.08; full')
        for h, b, X, N, E, left in zip(d['height'], d['width'], d['X'], d['N'], d['E'], d['left']):
            best = []; use = [q & (left[0][:, p] < .3) for p in (0, 1)]
            for p in (0, 1):
                x, n, e = X[use[p], p], N[use[p], p], E[use[p], p]; edge = e - n; w = np.linspace(0, 1.5, 61); best.append((float(np.real((x - n) * np.conj(edge)).sum() / (np.abs(edge) ** 2).sum()), w[int(np.argmin([np.minimum(np.abs(dB(n + v * edge) - dB(x)), 20).mean() for v in w]))]))
            cells = []
            for name, w in (('none', 0.), ('height', min(1., h / .08)), ('smaller', min(1., min(h, b) / .08)), ('full', 1.)):
                away = np.concatenate([np.abs(dB(N[u, p] + w * (E[u, p] - N[u, p])) - dB(X[u, p])) for p, u in enumerate(use)]); pooled.setdefault(name, []).append(away); cells.append(f'{np.minimum(away, 20).mean():4.1f} ({np.mean(away <= 3):4.0%})')
            print(f'  {h:5.3f} {b:5.3f}  | {best[0][0]:5.2f} {best[1][0]:5.2f}; {best[0][1]:5.2f} {best[1][1]:5.2f} | {10 * np.log10(np.mean(np.abs(X[q]) ** 2)):5.1f} | ' + '  '.join(cells))
    print('all together: ' + '  '.join(f'{n} {np.minimum(v, 20).mean():.1f} ({np.mean(v <= 3):.0%})' for n, v in ((n, np.concatenate(v)) for n, v in pooled.items())))
if sys.argv[1] == 'show': table(sys.argv[2:]); sys.exit()
kind = sys.argv[3]; exec(compile(source.split('\nbegun = time.time()')[0], 'step_alone', 'exec')); widths = [float(x) for x in options.get('widths', '0.02,0.05,0.1,0.2').split(',')]
if 'heights' not in options: heights = [.02, .05, .1]
smooth = line
def line(x, h, b):
    l = smooth(x, 0.); at = len(l) - 6                       # the outline with a step of no height: its corners at the step are (radius, x) twice
    assert np.allclose(l[at], l[at + 1]) and np.allclose(l[at], (radius * WAVE, x * WAVE)); r = radius - h if kind == 'gap' else radius + h
    return np.concatenate([l[:at], np.array([(radius, x), (r, x), (r, x - b), (radius, x - b)]) * WAVE, l[-2:]])
begun = time.time(); kept = {k: [] for k in ('X', 'N', 'E', 'left', 'height', 'width')}
for h in heights:
    for b in widths:
        lines = [line(x, h, b) for x in places]; got = [fit(np.array(s), places, angle) for s in ([exact(l) for l in lines], [po(l, 3. * h) for l in lines], [po(l, .4 * min(h, b)) for l in lines])]
        for k, one in zip('XNE', got): kept[k].append(one[0])
        kept['left'].append([one[1] for one in got]); kept['height'].append(h); kept['width'].append(b); print(f'h {h} b {b}: {time.time() - begun:.0f} s', flush=True)
        np.savez(sys.argv[2], angle=angle, radius=radius, kind=kind, **{k: np.array(v) for k, v in kept.items()})
table([sys.argv[2]])
