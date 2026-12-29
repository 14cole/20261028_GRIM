"""bounds.py OLD NEW SEED COUNT: Off Angle and Impedance with tolerances, old version against new, random stacks (sheets, layers with a direction, lossless, thick ones).

The nominal values must be the same, the new bounds must hold the old ones, and no run may be refused that went before. Says how far the upper bounds of the reflection rise.
"""
import sys, os, subprocess, tempfile, pathlib, pickle
OLD, NEW, SEED, COUNT = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
if len(sys.argv) == 5:
    import numpy as np
    folder = pathlib.Path(tempfile.mkdtemp()); jobs = [subprocess.Popen([sys.executable, '-W', 'ignore', __file__, *sys.argv[1:5], t, str(folder/n)]) for n, t in (('old', OLD), ('new', NEW))]
    if any(j.wait() for j in jobs): raise SystemExit('a part failed')
    old, new = (pickle.loads((folder/n).read_bytes()) for n in ('old', 'new')); bad, rise, refused, more = [], {}, [0, 0], []
    for i, (a, b) in enumerate(zip(old, new)):
        for page in a:
            x, y = a[page], b[page]
            if isinstance(x, str) or isinstance(y, str):
                refused[0] += isinstance(x, str); refused[1] += isinstance(y, str)
                if x != y: more.append(f'{i} {page}: before {x if isinstance(x, str) else "ran"} | now {y if isinstance(y, str) else "runs"}')
                continue
            for key in x[0]:
                o, lo, hi = (np.asarray(v[key], float) for v in x); O, Lo, Hi = (np.asarray(v[key], float) for v in y)
                if not np.allclose(o, O, rtol=0, atol=1e-9, equal_nan=True): bad.append(f'{i} {page} {key}: nominal differs by {np.nanmax(abs(o-O)):.3g}')
                if (Lo > lo+1e-9).any() or (Hi < hi-1e-9).any(): bad.append(f'{i} {page} {key}: narrower by {max(np.nanmax(Lo-lo), np.nanmax(hi-Hi)):.3g}')
                if not (np.isfinite(Lo) == np.isfinite(lo)).all(): bad.append(f'{i} {page} {key}: other values not finite')
                r = rise.setdefault((page, key), [0., 0.]); r[0] = max(r[0], float(np.nanmax(Hi-hi))); r[1] = max(r[1], float(np.nanmax(lo-Lo)))
    for t in more[:12]: print('  ', t[:400])
    for t in bad[:12]: print('  ', t)
    for (page, key), (up, down) in sorted(rise.items()): print(f'   {page:10s} {key:22s} upper bound rises by up to {up:7.3f}, lower one falls by up to {down:7.3f}')
    print(f'=== seed {SEED}: {len(old)} stacks, {len(bad)} faults, refused {refused[0]} before and {refused[1]} now, {len(more)} differ'); raise SystemExit
tree, out = sys.argv[5:7]; os.environ['QT_QPA_PLATFORM'] = 'offscreen'; sys.path.insert(0, tree+'/tools/FREDDY')
import numpy as np
from unittest.mock import patch
from ibc.compute import ConstantMaterial, LoadedLayer, UncertaintyConfig
from ibc.ui import ImpedanceGui
from ibc.uncertainty import impedance_envelope
gui = ImpedanceGui.__new__(ImpedanceGui); rng = np.random.default_rng(SEED); kept = []
for i in range(COUNT):
    stack, turned = [], rng.random() < .25; kind = rng.choice(['usual', 'usual', 'lossless', 'thick'])
    for _ in range(rng.integers(1, 5)):
        if rng.random() < .3: stack.append(LoadedLayer(0., False, 0., None, None, True, float(10**rng.uniform(1, 3.3)))); continue
        eps = lambda: ConstantMaterial(complex(rng.uniform(1, 12), 0 if kind == 'lossless' else -10**rng.uniform(-3, 1)), complex(1 if turned else rng.choice([1, rng.uniform(1, 3)]), 0 if kind == 'lossless' or turned else -rng.choice([0, rng.uniform(0, 1.5)])))
        one = eps(); stack.append(LoadedLayer(float(rng.uniform(.0002, .1 if kind == 'thick' else .008)), bool(turned), float(rng.uniform(0, 90)) if turned else 0., one, eps() if turned else None))
    config = UncertaintyConfig(True, *(float(rng.choice([0, 1, 5, 10, 25])) for _ in range(3))); F = np.sort(rng.uniform(1, 20, 5)).tolist(); A = [0., *np.sort(rng.uniform(1, 88, 3))]; pol = 'te' if turned else str(rng.choice(['te', 'tm'])); done = {}
    try:
        with patch.object(ImpedanceGui, '_summarize_angle_run', return_value=''): got = gui._compute_angle_mode(stack, config, A, F, pol)[:3]
        if got[1] is not None: done['off angle'] = [{k: np.asarray(v[k], float) for k in got[1]} for v in got]
    except Exception as e: done['off angle'] = f'{type(e).__name__}: {e}'
    for backing in ('pec', 'air'):
        try:
            r = impedance_envelope(F, stack, backing, config); z, g = r['impedance_bounds'], r['reflection_bounds']
            low, high = [z['real_min'], z['imag_min'], g[0]], [z['real_max'], z['imag_max'], g[1]]; names = ('R', 'X', 'reflection')
            done[backing] = [dict(zip(names, [np.zeros(5)]*3)), *(dict(zip(names, (np.asarray(v, float) for v in side))) for side in (low, high))]
        except Exception as e: done[backing] = f'{type(e).__name__}: {e}'
    kept.append(done)
pathlib.Path(out).write_bytes(pickle.dumps(kept)); sys.stdout.flush(); os._exit(0)
