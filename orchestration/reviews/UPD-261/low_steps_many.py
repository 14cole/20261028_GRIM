"""low_steps_many.py CHECKOUT_WITH_THE_TRIAL SEED SECONDS [step|back] [pointed] [OUT.npz]: random slim rockets with one low sharp step, bare metal, the whole return against GHOST's exact solution for round bodies.
The trial (small_roundings.WHOLE_STEP = 0.08, see step_in_proportion.diff): the edge of a step counts in proportion to its height, and in full from 0.08 wavelengths on. Beside it: today's rule, and whole edges at every step (no rule for low steps at all).
Lengths 30 to 60 in, 3 to 8 in wide, 1.5 to 6 GHz, all bounces. pointed: the tail narrows to a point over 3.5 radii, so that no rear rim outshines the step. low_steps_many.py show OUT.npz ...: by height and by angle off the nose."""
import sys, os, math, time
from pathlib import Path
for n in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'): os.environ.setdefault(n, '1')
import numpy as np
here = Path(__file__).resolve(); INCH = .0254; names = 'today', 'whole', 'trial'; dB = lambda a: 20 * np.log10(np.maximum(np.abs(a), 1e-12)) + 10 * np.log10(4 * np.pi)
angle = np.concatenate([np.arange(0, 31, 2.), np.arange(35, 151, 5.), np.arange(152, 181, 2.)]); groups = (0, 30), (30, 80), (100, 150), (150, 180)
def show(paths):
    rows = [np.load(p) for p in paths]; h = np.concatenate([r['h'] for r in rows]); kind = np.concatenate([r['kind'] for r in rows]); X = np.concatenate([r['X'] for r in rows]); P = np.concatenate([r['P'] for r in rows], axis=0)
    print(f'{len(h)} rockets; share of the levels within 3 dB of the exact ones, and in brackets the mean error of the average over these angles in dB (in size); VV and HH as in the PO Solver tab')
    for k, word in ((0, 'narrower behind the step'), (1, 'wider')):
        for lo, hi in ((.01, .03), (.03, .05), (.05, .07), (.07, .1)):
            use = (kind == k) & (h >= lo) & (h < hi)
            if not use.any(): continue
            for p, pol in ((1, 'VV'), (0, 'HH')):
                cells = []
                for a, b in groups:
                    q = (angle >= a) & (angle <= b); x = X[use][:, q, p]; one = []
                    for i in range(3):
                        y = P[use][:, i][:, q, p]; mean = lambda v: 10 * np.log10((10 ** (v / 10)).mean(axis=1)); one.append(f'{np.mean(np.abs(y - x) <= 3):4.0%} ({np.abs(mean(y) - mean(x)).mean():3.1f})')
                    cells.append(f'{a}-{b}: ' + ' '.join(one))
                print(f'  {word}, {lo}-{hi} wavelengths, {use.sum():3d} rockets, {pol}, today / whole / trial | ' + ' | '.join(cells))
    for word, use in (('steps of .03 to .1 wavelengths, narrower behind', (kind == 0) & (h >= .03)), ('the same, wider behind', (kind == 1) & (h >= .03)), ('all', h > 0)):
        cells = []
        for a, b in (*groups, (0, 180)):
            q = (angle >= a) & (angle <= b); one = []
            for i in range(3):
                off = np.abs(P[use][:, i][:, q] - X[use][:, q]); mean = lambda v: 10 * np.log10((10 ** (v / 10)).mean(axis=1)); one.append(f'{np.mean(off <= 3):5.1%} ({np.abs(mean(P[use][:, i][:, q]) - mean(X[use][:, q])).mean():3.1f})')
            cells.append(f'{a}-{b}: ' + ' '.join(one))
        print(f'  VV and HH together, {word}, {use.sum()} rockets, today / whole / trial | ' + ' | '.join(cells))
if sys.argv[1] == 'show': show(sys.argv[2:]); sys.exit()
T = Path(sys.argv[1]).resolve(); sys.path[:0] = [str(T / 'tools/GHOST'), str(T)]; seed, seconds = int(sys.argv[2]), float(sys.argv[3]); out = next((a for a in sys.argv[4:] if a.endswith('.npz')), None)
from GRIM_Backend.po.calculation import round_body as rb, small_roundings as SR, mesh_estimate as ME
source = (here.parent / 'step_alone.py').read_text(); exec(compile('def turned' + source.split('\ndef turned')[1].split('\ndef exact')[0], 'turned', 'exec'))
a = np.radians(angle); looks = np.stack([np.sin(a), 0 * a, np.cos(a)], 1); rng = np.random.default_rng(seed); kept = dict(h=[], kind=[], X=[], P=[]); begun = time.time(); pointed = 'pointed' in sys.argv
while time.time() - begun < seconds:
    ghz = float(rng.uniform(1.5, 6)); wave = .299792458 / ghz; R = rng.uniform(1.5, 4) * INCH; L = rng.uniform(30, 60) * INCH; nose = rng.uniform(3, 6) * R; h = float(rng.uniform(.01, .1)) ; kind = int(rng.integers(2)) if not {'step', 'back'} & set(sys.argv) else int('step' in sys.argv)
    if R < .35 * wave: continue
    at = -rng.uniform(nose + .5 * wave, L - (4 * R if pointed else 0) - .5 * wave); rho = (R * R + nose * nose) / (2 * R); z = np.linspace(0, nose, 25); behind = R + h * wave if kind else R - h * wave
    line = np.array([(0., 0.)] + [(math.sqrt(rho * rho - (nose - v) ** 2) - (rho - R), -v) for v in z[1:]] + [(R, at), (behind, at)] + ([(behind, -L + 3.5 * R), (0., -L)] if pointed else [(behind, -L), (0., -L)]))
    exact = rb.solved_fields(rb.RoundBody(np.array([0., 0, 1]), np.zeros(3), line, np.zeros(len(line) - 1, int), 1., 0., 36), looks, [ghz])[:, 0, :2]; mesh = turned(line, int(max(36, 12 * round(6 * R / wave)))); got = []
    for joined, whole in ((.2, None), (.4 * h, None), (.2, .08)):
        SR.JOINED, SR.WHOLE_STEP = joined, whole; got.append(ME.MeshBody(ME.MeshShape(mesh)).fields(looks, [ghz], workers=1)[:, 0, :2])
    SR.JOINED, SR.WHOLE_STEP = .2, None; kept['h'].append(h); kept['kind'].append(kind); kept['X'].append(dB(exact)); kept['P'].append(dB(np.array(got)))
    if out: np.savez(out, **{k: np.array(v) for k, v in kept.items()})
print(f'{len(kept["h"])} rockets in {time.time() - begun:.0f} s')
if out: show([out])
