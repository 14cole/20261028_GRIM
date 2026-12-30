"""low_steps_laws.py CHECKOUT_WITH_THE_TRIAL SEED SECONDS OUT.npz [pointed]: random slim rockets with one low sharp step as in low_steps_many.py, but the fields are kept, so that any law for the step's edge can be judged afterward:
the exact field (X), the PO Solver's without the step's edge (N), with all of it (E), and with the formula of step_trial.py for both sides of a low step (B); and the same rocket without a step, exact (X0) and PO (N0),
which tells how many looks a perfect formula for the step could bring. PO with a share w of the edge is N + w (E - N), and a low step hides no other edge, as in GRIM: checked against today's rule as it runs (row "as run"; it differs a little where today's share lies between 0 and 1).
low_steps_laws.py show OUT.npz ...: looks within 3 dB of the exact level by law, sector off the nose and polarization."""
import sys, os, math, time
from pathlib import Path
for n in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'): os.environ.setdefault(n, '1')
import numpy as np
here = Path(__file__).resolve(); INCH = .0254; dB = lambda a: 20 * np.log10(np.maximum(np.abs(a), 1e-12)) + 10 * np.log10(4 * np.pi)
angle = np.concatenate([np.arange(0, 31, 2.), np.arange(35, 151, 5.), np.arange(152, 181, 2.)]); groups = (0, 30), (30, 80), (100, 150), (150, 180), (0, 180)
fade = lambda lo, hi: (lambda h, wave: np.clip((h - lo) / (hi - lo), 0, 1))
def today(h, wave):
    """the share that GRIM gives a sharp step of this height in wavelengths: none on a rung (wavelengths of sqrt(2)**n m) where it is lower than a tenth, and between two rungs in proportion"""
    step = np.log(wave) / np.log(np.sqrt(2)); low = np.floor(step + 1e-9); part = np.clip(step - low, 0, 1); high = lambda n: (h * wave > .1 * np.sqrt(2) ** n).astype(float)
    return (1 - part) * high(low) + part * high(low + 1)
laws = {'no edge': lambda h, w: 0 * h, 'today': today, 'fade .03-.07': fade(.03, .07), 'fade .05-.1': fade(.05, .1), 'in proportion, whole from .08': fade(0, .08), 'whole': lambda h, w: 0 * h + 1}
def show(paths):
    rows = [np.load(p) for p in paths]; get = lambda k: np.concatenate([r[k] for r in rows]); h, kind, wave = get('h'), get('kind'), get('wave'); X, N, E, B, X0, N0, A = (get(k) for k in ('X', 'N', 'E', 'B', 'X0', 'N0', 'A')); one = lambda w: w[:, None, None]
    made = {name: N + one(law(h, wave)) * (E - N) for name, law in laws.items()}; soft = one(fade(.05, .1)(h, wave)); made['formula, whole from .05-.1 on'] = (1 - soft) * B + soft * E; soft = one(fade(.02, .08)(h, wave)); made['formula, whole from .02-.08 on'] = (1 - soft) * B + soft * E; made['as run'] = A
    worst = np.abs(A - made['today']).max(axis=(1, 2)) / np.abs(X).max(axis=(1, 2)); plain = today(h, wave) == 0; print(f'{len(h)} rockets; today by this script against today as run: at most {worst[plain].max(initial=0):.1e} of the peak apart in {plain.sum()} rockets where the step is no edge, {worst[~plain].max(initial=0):.1e} in the others')
    mean = lambda v, q: 10 * np.log10((np.abs(v[:, q]) ** 2).mean(axis=1)); cell = lambda y, x, q: f'{np.mean(np.abs(dB(y[:, q]) - dB(x[:, q])) <= 3):5.1%} ({np.abs(mean(y, q) - mean(x, q)).mean():3.1f})'
    for word, use in (('all', h > 0), ('steps of .03 to .1 wavelengths, narrower behind', (kind == 0) & (h >= .03)), ('the same, wider behind', (kind == 1) & (h >= .03)), ('steps of .01 to .03', h < .03)):
        if not use.any(): continue
        print(f'{word}, {use.sum()} rockets: looks within 3 dB (mean error of the average over the sector in dB, in size), VV and HH together')
        for name, P in made.items(): print(f'  {name:32s}' + ' | '.join(f'{a}-{b}: ' + cell(P[use], X[use], (angle >= a) & (angle <= b)) for a, b in groups))
        print(f'  {"the same rockets without a step":32s}' + ' | '.join(f'{a}-{b}: ' + cell(N0[use], X0[use], (angle >= a) & (angle <= b)) for a, b in groups))
    print('all, one polarization at a time (as in the PO Solver tab)')
    for p, pol in ((1, 'VV'), (0, 'HH')):
        for name, P in made.items(): print(f'  {pol} {name:32s}' + ' | '.join(f'{a}-{b}: ' + cell(P[..., p:p + 1], X[..., p:p + 1], (angle >= a) & (angle <= b)) for a, b in groups))
if sys.argv[1] == 'show': show(sys.argv[2:]); sys.exit()
T = Path(sys.argv[1]).resolve(); sys.path[:0] = [str(T / 'tools/GHOST'), str(T)]; seed, seconds, out = int(sys.argv[2]), float(sys.argv[3]), sys.argv[4]; pointed = 'pointed' in sys.argv
from GRIM_Backend.po.calculation import round_body as rb, small_roundings as SR, mesh_estimate as ME
source = (here.parent / 'step_alone.py').read_text(); exec(compile('def turned' + source.split('\ndef turned')[1].split('\ndef exact')[0], 'turned', 'exec'))
a = np.radians(angle); looks = np.stack([np.sin(a), 0 * a, np.cos(a)], 1); rng = np.random.default_rng(seed); names = 'h', 'kind', 'wave', 'X', 'N', 'E', 'B', 'X0', 'N0', 'A'; kept = {k: [] for k in names}; begun = time.time()
FLAG = 1.5 * np.pi + 1e-7; fringe = ME._fringe; now = [0.]
def formula(turn, look):
    one, two = fringe(turn, look); low = np.abs(turn - FLAG) < 1e-12; both = -1j * now[0] * np.abs(np.cos(look)); return np.where(low, both, one), np.where(low, both, two)
exact = lambda line, ghz: rb.solved_fields(rb.RoundBody(np.array([0., 0, 1]), np.zeros(3), line, np.zeros(len(line) - 1, int), 1., 0., 36), looks, [ghz])[:, 0, :2]
def fields(line, ghz, sides, x=None):
    """the PO Solver's fields with the step's edges at x left out, in full, and with the formula in their place; without x as GRIM runs"""
    mesh = ME.MeshBody(ME.MeshShape(turned(line, sides)))
    if x is None: return mesh.fields(looks, [ghz], workers=1)[:, 0, :2]
    e = mesh.edges_at(np.array([ghz])); step = (np.abs(e.middle[:, 2] - x) < 1e-6) & (np.abs(e.faces[:, :, 2]).max(axis=1) > .99) & (np.abs(e.angle - 1.5 * np.pi) < .2); around = 2 * sides * math.sin(math.pi / sides) * line[np.abs(line[:, 1] - x) < 1e-9, 0].max(); assert abs(e.length[step].sum() / around - 1) < 1e-6, (step.sum(), sides, e.length[step].sum() / around); got = []
    for way in range(3):
        f = {n: getattr(e, n).copy() for n in ('along', 'faces', 'doubt', 'skins', 'clear', 'face', 'angle', 'share')}; f['share'][step] = float(way > 0)
        f['low'] = SR.LowSteps.of(np.full(len(e.rungs), now[0] / (2 * np.pi) * .299792458 / ghz))       # whatever its edge counts, a low step hides no other edge
        if way == 2:                                    # the outer face first, as the formula counts the angle from it
            wall = step & (np.abs(e.faces[:, 0, 2]) > .99); f['along'][wall] *= -1.; f['angle'][step] = FLAG
            for n in ('faces', 'doubt', 'skins', 'clear', 'face'): f[n][wall] = f[n][wall][:, ::-1]
        ME._fringe = formula if way == 2 else fringe
        try: got.append(mesh.fields(looks, [ghz], workers=1, edges=e._replace(**f))[:, 0, :2])
        finally: ME._fringe = fringe
    return got
while time.time() - begun < seconds:
    ghz = float(rng.uniform(1.5, 6)); wave = .299792458 / ghz; R = rng.uniform(1.5, 4) * INCH; L = rng.uniform(30, 60) * INCH; nose = rng.uniform(3, 6) * R; h = float(rng.uniform(.01, .1)); kind = int(rng.integers(2))
    if R < .35 * wave or L - (4 * R if pointed else 0) - nose < 2 * wave: continue
    at = -rng.uniform(nose + .5 * wave, L - (4 * R if pointed else 0) - .5 * wave); rho = (R * R + nose * nose) / (2 * R); z = np.linspace(0, nose, 25); sides = int(max(36, 12 * round(6 * R / wave)))
    front = [(0., 0.)] + [(math.sqrt(rho * rho - (nose - v) ** 2) - (rho - R), -v) for v in z[1:]]; tail = lambda r: [(r, -L + 3.5 * R), (0., -L)] if pointed else [(r, -L), (0., -L)]; behind = R + h * wave if kind else R - h * wave
    line, smooth = np.array(front + [(R, at), (behind, at)] + tail(behind)), np.array(front + tail(R)); now[0] = 2 * np.pi * h
    SR.WHOLE_STEP = None; A = fields(line, ghz, sides); SR.WHOLE_STEP = 1e-9; N, E, B = fields(line, ghz, sides, at); SR.WHOLE_STEP = None
    for k, v in zip(names, (h, kind, wave, exact(line, ghz), N, E, B, exact(smooth, ghz), fields(smooth, ghz, sides), A)): kept[k].append(v)
    np.savez(out, **{k: np.array(v) for k, v in kept.items()})
print(f'{len(kept["h"])} rockets in {time.time() - begun:.0f} s'); show([out])
