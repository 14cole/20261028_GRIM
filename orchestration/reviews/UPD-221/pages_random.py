"""pages_random.py CHECKOUT SEED SECONDS design|layers|mix|verify: are the lists of the pages right, now that the tolerances are searched?

design: Inverse Design with one scale for the stack. layers: with separate tolerances for each layer. Random stacks with 12 to 60 designs, 2 to 5 frequencies, 1 or 2 angles.
        The five listed designs are compared with the five best of my own search of EVERY design (dense grid of the tolerances, then climbed; own field solver).
mix:    Material Mix, one recipe, for all five targets. verify: Verify candidates against my own search on its own finest grid of frequencies and angles.
"""
import sys, time, itertools, pathlib, math
tree, seed, seconds, what = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
sys.path.insert(0, tree + '/tools/FREDDY'); import numpy as np
source = pathlib.Path(__file__).parents[2]/'checks/probes/probe_freddy.py'; text = source.read_text()
exec(text[text.index('EPS0, MU0, INCH ='):text.index('BAND, ANGLES, POLS')]); POLS = ('te', 'tm')
exec(text[text.index('def fields('):text.index('def db(')]); db = lambda x: 20*np.log10(np.maximum(np.abs(x), 1e-15))
from ibc import design_search, robust_design
from ibc.compute import ConstantMaterial, LayerConfig, LoadedLayer, MaterialTable, UncertaintyConfig
from ibc.design_search import InverseSearchRequest, MixSearchRequest, run_inverse_search, run_mix_search
from ibc.inverse_grid import DesignGrid
from ibc.ui_options import INVERSE_SCORE_ROBUST, INVERSE_SCORE_WHOLE_BAND, MIX_PERFORMANCE_SPEC_BY_LABEL, MIX_SCORE_MODE_OPTIONS
rng = np.random.default_rng(seed); end = time.time()+seconds; OFF = UncertaintyConfig(False, 0, 0, 0)


def climbed(level, size, count=1500, best=6):
    """Highest value of level(positions of shape (n, size)) in the box from -1 to 1."""
    if size == 0: return float(level(np.zeros((1, 0)))[0])
    x = np.vstack([rng.uniform(-1, 1, (count, size)), rng.choice([-1., 1.], (count//2, size)), np.zeros((1, size))]) if size > 3 else np.array(list(itertools.product(np.linspace(-1, 1, {1: 81, 2: 25, 3: 11}[size]), repeat=size)))
    v = level(x); top = -np.inf; dirs = np.array(list(itertools.product((-1., 0., 1.), repeat=size))) if size <= 3 else np.vstack([np.eye(size), -np.eye(size)])
    for i in np.argsort(-v)[:best]:
        at, now, step = x[i], v[i], .2
        while step > 2e-3:
            near = np.clip(at+step*dirs, -1, 1); got = level(near); k = got.argmax()
            if got[k] > now+1e-9: at, now = near[k], got[k]
            else: step /= 2
        top = max(top, now)
    return float(top)


def spec(p, t=None, r=None, **tol):
    bounds = {k: {'bound': b} for k, b in tol.items()}
    if p[0] == 'sheet': return LayerConfig(0., False, '', '', 0., is_sheet=True, sheet_resistance=p[1], inv_rs_min=p[2], inv_rs_max=p[3], inv_rs_accuracy=p[4], tolerances=bounds)
    return LayerConfig(p[2], False, '', '', 0., material_source='constant', inv_t_min_in=p[3], inv_t_max_in=p[4], inv_t_accuracy_in=p[5], constant_eps_real=p[1].real, constant_eps_imag=p[1].imag, constant_mu_real=1., constant_mu_imag=0., tolerances=bounds)


def truth_of(parts, tols, half, f, a, pol):
    """Level at one point as a function of the position in the box. parts: ('sheet', ohms) | ('slab', eps, inches)."""
    if tols is None:
        active = [i for i in range(3) if half[i]]
        def level(x):
            s = np.ones((len(x), 3)); s[:, active] += x*np.array(half)[active]; n = np.ones(len(x))
            return db(fields(f*n, a, pol, [(p[1]*n,) if p[0] == 'sheet' else (p[1]*s[:, 1], s[:, 2], p[2]*INCH*s[:, 0]) for p in parts])[0])
        return level, len(active)
    names = [(i, k) for i, t in enumerate(tols) for k in t]
    def level(x):
        n = np.ones(len(x)); d = lambda i, k: x[:, names.index((i, k))]*tols[i][k]/100 if k in tols[i] else 0*n; out = []
        for i, p in enumerate(parts): out.append((p[1]*(1+d(i, 'sheet_resistance')),) if p[0] == 'sheet' else (p[1].real*(1+d(i, 'eps_real'))+1j*(p[1].imag+abs(p[1].imag)*d(i, 'eps_imag')), n, p[2]*INCH*(1+d(i, 'thickness'))))
        return db(fields(f*n, a, pol, out)[0])
    return level, len(names)


rows, bad = [], []
while time.time() < end:
    if what == 'mix':
        eps, mu, inches = complex(rng.uniform(1.5, 12), -10**rng.uniform(-2, .3)), complex(rng.uniform(1, 3), -rng.uniform(0, 1)), float(rng.uniform(.05, .6)); half = [.1, .05, .05]
        f, a, pol = float(rng.uniform(2, 18)), float(rng.choice([0., 30., 60.])), str(rng.choice(['te', 'tm'])); table = MaterialTable([f-1, f+1], [eps]*2, [mu]*2)
        for s in MIX_PERFORMANCE_SPEC_BY_LABEL.values():
            goal = float(s['default_target']); req = MixSearchRequest(uncertainty_cfg=UncertaintyConfig(True, 10, 5, 5), comp_snapshot=[dict(file=n, parts=1., density=0.) for n in 'ab'], target_freqs=[f], rule_norm='bruggeman', property_mode=False, performance_mode=True, target=None, thickness_in=inches, score_mode=MIX_SCORE_MODE_OPTIONS[0], search_seed=1, performance_config={**s, 'target': goal, 'angles': [a], 'wave_pol': pol}, lower=[.5, .5], upper=[.5, .5], max_evals=1, top_n=1, refine=False)
            [c], _plots, _message = run_mix_search(req, read_table=lambda _p: table); key = s['metric_key']
            def level(x):
                t, e, m = (1+x*half).T; n = np.ones(len(x)); st = [(eps*e, mu*m, inches*INCH*t)]
                R, T = fields(f*n, a, pol, st, 'pec' if key.startswith('metal') else 'air'); r2, t2 = abs(R)**2, abs(T)**2
                return {'metal_loss_db': db(R), 'air_loss_db': db(R), 'insertion_loss_db': db(T), 'metal_absorption_db': 100*r2, 'air_absorption_db': 100*(r2+t2)}[key]
            top = climbed(level, 3); true = top-goal if s['unit'] == 'dB' else goal-(100-top); rows.append((true-c.worst_mean_db, 0.))
            if not -1e-6 <= true-c.worst_mean_db < .15: bad.append((abs(rows[-1][0]), f'{key} {f:.2f} GHz {a:g} {pol} eps {eps:.3g} mu {mu:.3g} {inches:.3f} in: shown {c.worst_mean_db:.3f}, true {true:.3f}'))
        continue
    parts, tols = [], []
    for _ in range(rng.integers(1, 4)):
        if rng.random() < .5: r = float(rng.uniform(100, 900)); parts.append(('sheet', r, *((r, r+100, 100.) if rng.random() < .5 else (r, r, 10.)))); tols.append(dict(sheet_resistance=10.))
        t = float(rng.uniform(.04, .3)); k = int(rng.integers(1, 5)); step = float(round(rng.uniform(.005, .02), 3)); parts.append(('slab', complex(rng.uniform(1.1, 12), -10**rng.uniform(-2, .3)), t, t, t+(k-1)*step+1e-9, step)); tols.append(dict(thickness=5., eps_real=5., eps_imag=10.))
    shared = what == 'design' or (what == 'verify' and rng.random() < .5); half = [float(rng.choice([.03, .05, .1])), float(rng.choice([0, .03, .05])), float(rng.choice([0, .03]))]
    specs = [spec(p, **({} if shared else t)) for p, t in zip(parts, tols)]; config = UncertaintyConfig(True, *(100*h for h in half)) if shared else OFF; grid = DesignGrid(specs)
    if grid.total < 6 or grid.total > (60 if shared else 24): continue
    F = [float(x) for x in np.linspace(*sorted(rng.uniform(2, 18, 2)), rng.integers(2, 5))]; A = [[0.], [0., 40.]][rng.integers(2)]; pol = str(rng.choice(['te', 'tm', 'both'])); pols = POLS if pol == 'both' else (pol,)
    req = InverseSearchRequest(specs, F, A, pol, config, INVERSE_SCORE_WHOLE_BAND if shared else INVERSE_SCORE_ROBUST, None, grid, 5, 'band', A[0], A[-1], -10., None)
    (listed, message, _f, samples), done = run_inverse_search(req, stop_requested=lambda: False, progress=lambda *_: None)
    def gap(thick, ohms, points=None):
        now = [('sheet', o) if p[0] == 'sheet' else ('slab', p[1], t) for p, t, o in zip(parts, thick, ohms)]; got = []
        for q, a, f in points or itertools.product(pols, A, F): level, size = truth_of(now, None if shared else tols, half, f, a, q); got.append(climbed(level, size, 500, 4))
        return max(got)+10
    if what == 'verify':
        c = listed[0]; out = robust_design.verify_candidates(specs, [c], F, A, pol, config, -10., dict(samples=16, seed=1, repeats=2, levels=1), continuous=False)['candidates'][0]; true = gap(c.thickness_in, c.sheet_resistance_ohm); shown = -out['worst_margin_db']; rows.append((true-shown, true-c.score_db))
        if not -1e-6 <= true-shown < .15: bad.append((abs(true-shown), f'shown {shown:.3f}, true {true:.3f}, {grid.total} designs, {len(parts)} parts, shared {shared}'))
        continue
    every = [gap(*grid.design(i)) for i in range(grid.total)]; order = np.argsort(every); shown = [c.score_db for c in listed]; mine = [every[i] for i in order[:len(shown)]]
    own = [every[next(i for i in range(grid.total) if np.allclose([x or 0 for x in (*grid.design(i)[0], *grid.design(i)[1])], [x or 0 for x in (*c.thickness_in, *c.sheet_resistance_ohm)], atol=1e-9))] for c in listed]
    fixed = np.sort(np.array(done['score_rows']).reshape(-1, 5)[:, 0])[:len(shown)]
    rows.append((max(np.subtract(own, shown)), max(np.subtract(own, mine)))); low = min(np.subtract(own, shown))
    if low < -.02 or rows[-1][0] > .15 or rows[-1][1] > .15 or shown != sorted(shown): bad.append((max(rows[-1]), f'{grid.total} designs, {len(parts)} parts, {len(F)} f, {len(A)} angles, {pol}: listed {np.round(shown, 2)}, their true gaps {np.round(own, 2)}, true best {np.round(mine, 2)}, by fixed cases {np.round(fixed, 2)}'))
rows = np.array(rows)
for t in sorted(bad, reverse=True)[:6]: print('  ', t[1][:320])
print(f'=== {what}, seed {seed}: {len(rows)} runs; shown value below the truth by at most {rows[:, 0].max():.3f} (least {rows[:, 0].min():.1e}); ' + (f'candidate list below it by at most {rows[:, 1].max():.3f} dB' if what == 'verify' else f'listed designs worse than the true best by at most {rows[:, 1].max():.3f} dB' if what != 'mix' else 'all five targets'))
