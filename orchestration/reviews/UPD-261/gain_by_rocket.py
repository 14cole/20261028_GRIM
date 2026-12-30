"""gain_by_rocket.py OUT.npz ...: what other rules for the edge of a low step would bring on whole rockets, rocket by rocket. Reads what low_steps_laws.py wrote.
For each rule: looks within 3 dB of the exact level (and the gain over today's rule with its uncertainty, one standard error over the rockets), and the error of the average over the sector in dB (and its change).
Rules: fade .03-.07 (no edge up to a height of .03 wavelengths, a whole one from .07 on); whole; by look: on the side from which the step's wall is in shadow the share grows with x = height / sqrt(sin(angle between the look and the skin)) from .04 to .14,
and on the other side it is today's; near the axis: fade .03-.07 up to 30 degrees off the axis, today's rule from 45 degrees on."""
import sys
import numpy as np
from pathlib import Path
source = (Path(__file__).resolve().parent / 'low_steps_laws.py').read_text().split("\nif sys.argv[1] == 'show'")[0]; exec(compile(source.replace('here = Path(__file__).resolve(); ', ''), 'laws', 'exec'))
rows = [np.load(p) for p in sys.argv[1:]]; d = {k: np.concatenate([r[k] for r in rows]) for k in rows[0].files}; X, h, wave, kind = d['X'], d['h'], d['wave'], d['kind']
ramp = lambda v, lo, hi: np.clip((v - lo) / (hi - lo), 0, 1); off = np.minimum(angle, 180 - angle); x = h[:, None] / np.sqrt(np.maximum(np.sin(np.radians(off)), .03)); shadow = np.where(kind[:, None] == 0, angle < 90, angle > 90)
every = lambda law: np.repeat(law(h, wave)[:, None], len(angle), 1); soft, now = every(fade(.03, .07)), every(today); near = ramp(45 - off, 0, 15)[None]
shares = {'today': now, 'fade .03-.07': soft, 'whole': now * 0 + 1, 'by look': np.where(shadow, ramp(x, .04, .14), now), 'near the axis': near * soft + (1 - near) * now}
made = {n: d['N'] + w[:, :, None] * (d['E'] - d['N']) for n, w in shares.items()}; mean = lambda v, q: 10 * np.log10((np.abs(v[:, q]) ** 2).mean(axis=1))
for word, use in (('all', h > 0), ('narrower behind the step, .03 to .1 wavelengths high', (kind == 0) & (h >= .03)), ('wider, .03 to .1', (kind == 1) & (h >= .03))):
    print(f'{word}: {use.sum()} rockets')
    for lo, hi in groups:
        q = (angle >= lo) & (angle <= hi); cells = []; first = None
        for n, v in made.items():
            good = np.mean(np.abs(dB(v[use][:, q]) - dB(X[use][:, q])) <= 3, axis=(1, 2)); e = np.abs(mean(v[use], q) - mean(X[use], q)).mean(axis=1); first = first or (good, e); a, b = good - first[0], e - first[1]; k = np.sqrt(len(e))
            cells.append(f'{n} {good.mean():.1%}' + ('' if n == 'today' else f' ({100 * a.mean():+.1f} +- {100 * a.std() / k:.1f})') + f' {e.mean():.1f} dB' + ('' if n == 'today' else f' ({b.mean():+.1f} +- {b.std() / k:.1f})'))
        print(f'  {lo:3d}-{hi:3d}: ' + ' | '.join(cells))
