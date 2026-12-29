"""stopped.py CHECKOUT SEED COUNT: Inverse Design with tolerances, stopped at random places and resumed, must end with the list of a run that was never stopped. How long does Cancel take?"""
import sys, time, pathlib, dataclasses
tree, seed, count = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); path = pathlib.Path(__file__).with_name('pages_random.py'); text = path.read_text(); argv = sys.argv; sys.argv = [str(path), tree, str(seed), '0', 'design']
space = {'__file__': str(path), '__name__': 'x'}; exec(compile(text[:text.index('rows, bad = [], []')], str(path), 'exec'), space); sys.argv = argv; globals().update({k: v for k, v in space.items() if not k.startswith('__')})
rng = np.random.default_rng(seed); same = wrong = 0; waits = []
for i in range(count):
    layers = rng.random() < .5; T = dict(thickness=5., eps_real=5., eps_imag=10.) if layers else {}; S = dict(sheet_resistance=10.) if layers else {}; parts = []
    for _ in range(int(rng.integers(1, 3))):
        r = float(rng.uniform(100, 700)); t = float(rng.uniform(.05, .2)); parts += [spec(('sheet', r, r, r+300, 100.), **S), spec(('slab', complex(rng.uniform(1.1, 6), -rng.uniform(.01, 1)), t, t, t+.04, .01), **T)]
    grid = DesignGrid(parts); F = np.linspace(4, 18, 9).tolist(); req = InverseSearchRequest(parts, F, [0., 40.], 'te', OFF if layers else UncertaintyConfig(True, 5, 5, 0), INVERSE_SCORE_ROBUST if layers else INVERSE_SCORE_WHOLE_BAND, None, grid, 5, 'band', 0., 40., -10., None)
    key = lambda out: [(c.score_db, tuple(c.thickness_in), tuple(c.sheet_resistance_ohm)) for c in out[0][0]]
    whole = run_inverse_search(req, stop_requested=lambda: False, progress=lambda *_: None); done, rounds = None, 0
    while rounds < 200:
        left = [int(rng.integers(1, 25))*2**min(rounds, 14)]; asked = []
        def stop():
            left[0] -= 1
            if left[0] <= 0 and not asked: asked.append(time.time())
            return left[0] <= 0
        out = run_inverse_search(dataclasses.replace(req, checkpoint=done), stop_requested=stop, progress=lambda *_: None)
        if asked: waits.append(time.time()-asked[0])
        done = out[1]; rounds += 1
        if not asked: break
    ok = key(out) == key(whole); same += ok; wrong += not ok
    if not ok: print('  ', i, grid.total, 'designs, layers', layers, 'rounds', rounds, '\n    ', key(whole)[:2], '\n    ', key(out)[:2])
print(f'=== seed {seed}: {same} the same after stops, {wrong} not; from the wish to stop to the end {max(waits):.2f} s at most, {np.mean(waits):.3f} on average')
