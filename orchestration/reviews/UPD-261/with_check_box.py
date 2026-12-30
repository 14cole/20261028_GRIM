"""with_check_box.py CHECKOUT SEED SECONDS OUT.npz [pointed]: the random slim rockets of low_steps_laws.py with one low sharp step, .03 to .1 wavelengths high, through the PO Solver's own entry:
PO alone and with "Solve the round body with GHOST", each against GHOST's exact solution of the same outline. with_check_box.py show OUT.npz ...: looks within 3 dB and the error of the average, by sector off the nose."""
import sys, os, math, time
from pathlib import Path
for n in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'): os.environ.setdefault(n, '1')
import numpy as np
INCH = .0254; dB = lambda a: 20 * np.log10(np.maximum(np.abs(a), 1e-12)) + 10 * np.log10(4 * np.pi); angle = np.concatenate([np.arange(0, 31, 2.), np.arange(35, 151, 5.), np.arange(152, 181, 2.)]); groups = (0, 30), (30, 80), (100, 150), (150, 180), (0, 180)
def show(paths):
    rows = [np.load(p) for p in paths]; get = lambda k: np.concatenate([r[k] for r in rows]); X = get('X'); mean = lambda v, q: 10 * np.log10((np.abs(v[:, q]) ** 2).mean(axis=1)); print(f'{len(X)} rockets with a step of .03 to .1 wavelengths: looks within 3 dB (mean error of the average over the sector in dB, in size), VV and HH together')
    for name, k in (('PO alone', 'P'), ('with the check box', 'G')):
        v = get(k); print(f'  {name:20s}' + ' | '.join(f'{a}-{b}: {np.mean(np.abs(dB(v[:, q]) - dB(X[:, q])) <= 3):6.1%} ({np.abs(mean(v, q) - mean(X, q)).mean():3.1f})' for a, b in groups for q in [(angle >= a) & (angle <= b)]))
if sys.argv[1] == 'show': show(sys.argv[2:]); sys.exit()
here = Path(__file__).resolve(); T = str(Path(sys.argv[1]).resolve()); seed, seconds, out = int(sys.argv[2]), float(sys.argv[3]), sys.argv[4]; pointed = 'pointed' in sys.argv
helpers = here.parents[2] / 'cross_review/results/fifth_round/scripts/po_solids'; sys.path[:0] = [T + '/tools/GHOST', T, str(helpers)]; sys.argv[1:] = [T]
from lvl import fields, exact                                                                   # noqa: E402
source = (here.parent / 'step_alone.py').read_text(); exec(compile('def turned' + source.split('\ndef turned')[1].split('\ndef exact')[0], 'turned', 'exec'))
rng = np.random.default_rng(seed); kept = {k: [] for k in ('h', 'kind', 'X', 'P', 'G')}; begun = time.time()
while time.time() - begun < seconds:
    ghz = float(rng.uniform(1.5, 6)); wave = .299792458 / ghz; R = rng.uniform(1.5, 4) * INCH; L = rng.uniform(30, 60) * INCH; nose = rng.uniform(3, 6) * R; h = float(rng.uniform(.03, .1)); kind = int(rng.integers(2))
    if R < .35 * wave or L - (4 * R if pointed else 0) - nose < 2 * wave: continue
    at = -rng.uniform(nose + .5 * wave, L - (4 * R if pointed else 0) - .5 * wave); rho = (R * R + nose * nose) / (2 * R); z = np.linspace(0, nose, 25); sides = int(max(36, 12 * round(6 * R / wave))); behind = R + h * wave if kind else R - h * wave
    line = np.array([(0., 0.)] + [(math.sqrt(rho * rho - (nose - v) ** 2) - (rho - R), -v) for v in z[1:]] + [(R, at), (behind, at)] + ([(behind, -L + 3.5 * R), (0., -L)] if pointed else [(behind, -L), (0., -L)]))
    body = turned(line, sides)
    for k, v in zip(kept, (h, kind, exact(line, ghz, angle), fields(body, ghz, angle, round_=False), fields(body, ghz, angle))): kept[k].append(v)
    np.savez(out, **{k: np.array(v) for k, v in kept.items()})
print(f'{len(kept["h"])} rockets in {time.time() - begun:.0f} s'); show([out])
