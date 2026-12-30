"""sectors.py OUT.npz ...: the return of a step alone, as step_alone.py and step_on_plate.py wrote it (with the trials of step_trial.py, if the file holds them), by sector off the nose and polarization (across the edge, along it).
For each height: the share of the edge that fits best there (least error of the field), then the rms error of the field, relative to the rms of the exact one, for: no edge | a share h/0.08 | the whole edge | trials T, S, B | B going over to the whole edge from 0.02 to 0.08 and from 0.05 to 0.1 wavelengths."""
import sys
import numpy as np
soft = lambda h, lo, hi: float(np.clip((h - lo) / (hi - lo), 0, 1)); rms = lambda v: np.sqrt((np.abs(v) ** 2).mean())
for path in sys.argv[1:]:
    d = np.load(path); angle, H, X, N, E = (d[k] for k in ('angle', 'height', 'X', 'N', 'E')); trials = [k for k in ('T', 'S', 'B') if k in d.files]
    print(f'{path.split("/")[-1]}: {"thinner" if d["down"] else "wider"} behind the step, bounces {d["bounces"]}; best share | no edge, in proportion, whole' + ''.join(', ' + k for k in trials) + (', B to whole from .02 to .08, from .05 to .1' if 'B' in trials else ''))
    for low, high in ((0, 30), (30, 80), (100, 150), (150, 180)):
        q = (angle >= low) & (angle <= high)
        for p, name in ((0, 'across'), (1, 'along ')):
            print(f'  {low:3d}-{high:3d} {name}')
            for i, h in enumerate(H):
                x, n, e = (v[i][q][:, p] for v in (X, N, E)); f = e - n; best = float((np.conj(f) @ (x - n)).real / (np.conj(f) @ f).real)
                ways = [n, n + min(1, h / .08) * f, e] + [d[k][i][q][:, p] for k in trials]
                if 'B' in trials: b = d['B'][i][q][:, p]; ways += [(1 - soft(h, *r)) * b + soft(h, *r) * e for r in ((.02, .08), (.05, .1))]
                print(f'      {h:5.3f}: {best:5.2f} | ' + ' '.join(f'{rms(w - x) / rms(x):5.2f}' for w in ways))
