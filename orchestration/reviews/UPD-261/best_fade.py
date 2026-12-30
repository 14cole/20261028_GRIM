"""best_fade.py OUT.npz ... [trial]: which share w of its edge should a low step get? Reads what step_alone.py and step_on_plate.py wrote.
For each height the return of the step is N + w (E - N): N without its edge, E with it. Over all angles off the nose (or front) but the 10 degrees around the broadside, where the edge doesn't matter,
and both polarizations it prints: the share w that comes closest to the exact return in the sense of the least |field| error, that with the least mean |dB| error (each at most 20 dB),
and for some rules the mean |dB| error and the share of the values within 3 dB: no edge, today's rule (0 up to about 0.085 wavelengths and 1 from 0.12 on, the middle of what its rungs give), fades between two heights, full edge; with 'trial' also the two trials of step_trial.py."""
import sys
from pathlib import Path
import numpy as np
dB = lambda a: 20 * np.log10(np.maximum(np.abs(a), 1e-12)); files = [a for a in sys.argv[1:] if a.endswith('.npz')]
fade = lambda lo, hi: (lambda h: float(np.clip((h - lo) / (hi - lo), 0, 1)))
def today(h):
    # The rule is worked out for wavelengths a factor sqrt(2) apart and shared between them: the mean over where the wavelength lies between two of them.
    part = (np.arange(200) + .5) / 200; low, high = 2 ** (-part / 2), 2 ** ((1 - part) / 2); return float(np.mean((1 - part) * (h > .1 * low) + part * (h > .1 * high)))
rules = {'none': lambda h: 0., 'today': today, '.05-.1': fade(.05, .1), '.03-.07': fade(.03, .07), '.02-.06': fade(.02, .06), '.01-.07': fade(.01, .07), '0-.08': fade(0., .08), 'full': lambda h: 1.}
more = 'T' if 'trial' in sys.argv[1:] else ''        # the trials of step_trial.py, where the file holds them
total = {}
for f in files:
    d = np.load(f); a = d['angle']; q = np.abs(a - 90) > 10; print(f'{Path(f).name}: radius {float(d["radius"]):g}, {"thinner" if d["down"] else "wider"} behind the step, bounces {d["bounces"]}')
    print('  height | best w, VV and HH: least field error; least mean |dB| | mean |dB| error (share within 3 dB), both polarizations: ' + '   '.join(rules))
    for h, X, N, E, left in zip(d['height'], d['X'], d['N'], d['E'], d['left']):
        best = []
        for p in (0, 1):
            use = q & (left[0][:, p] < .3); x, n, e = X[use, p], N[use, p], E[use, p]; edge = e - n; w = np.linspace(0, 1.5, 61)
            field = float(np.real((x - n) * np.conj(edge)).sum() / (np.abs(edge) ** 2).sum()); away = [np.minimum(np.abs(dB(n + v * edge) - dB(x)), 20).mean() for v in w]; best.append((field, w[int(np.argmin(away))]))
        cells = []
        for name, rule in rules.items():
            away = np.concatenate([np.abs(dB(N[u, p] + rule(h) * (E[u, p] - N[u, p])) - dB(X[u, p])) for p in (0, 1) for u in [q & (left[0][:, p] < .3)]]); total.setdefault((name, round(float(h), 3)), []).append(away)
            cells.append(f'{np.minimum(away, 20).mean():4.1f} ({np.mean(away <= 3):4.0%})')
        for name in ('T', 'S') if more else ():
            i = int(np.argmin(np.abs(d['height'] - h))); away = np.concatenate([np.abs(dB(d[name][i][u, p]) - dB(X[u, p])) for p in (0, 1) for u in [q & (left[0][:, p] < .3)]]); total.setdefault((name, round(float(h), 3)), []).append(away); cells.append(f'{name} {np.minimum(away, 20).mean():4.1f} ({np.mean(away <= 3):4.0%})')
        print(f'  {h:5.3f}  | {best[0][0]:5.2f} {best[1][0]:5.2f}; {best[0][1]:5.2f} {best[1][1]:5.2f} | ' + '  '.join(cells))
print('all files together'); print('  height | w of today\'s rule | ' + '   '.join(rules))
for h in sorted({k[1] for k in total}): print(f'  {h:5.3f}  | {today(h):4.2f} | ' + '  '.join(f'{np.minimum(v, 20).mean():4.1f} ({np.mean(v <= 3):4.0%})' for v in (np.concatenate(total[n, h]) for n in [*rules, *(('T', 'S') if more else ())])))
