"""merge_random.py CHECKOUT SEED SECONDS: the coherent mean of two to four files with random time signs (named in any of the three fields, in several spellings, or not at all), looks and channels.
Expected: refused exactly when two of them declare opposite signs; else the same numbers as the mean by hand."""
import sys, time; sys.dont_write_bytecode = True; tree = sys.argv[1]; sys.path[:0] = [tree, tree+'/tools/GHOST']
import numpy as np
from GRIM_Backend.datasets.grid import RcsGrid
rng = np.random.default_rng(int(sys.argv[2])); end = time.time()+float(sys.argv[3]); count = dict(refused=0, combined=0, WRONG=0, other=0); shown = 0
spell = {1: ['exp(+jwt)', 'e^{+i*omega*t}', 'exp(jωt)', 'exp(+j2πft)', 'exp(+iwt)'], -1: ['exp(-jwt)', 'e^{-iωt}', 'exp(-j2πft)', 'exp(-iwt)']}
def grid(az, f, values, sign, key):
    extra = {} if not sign else {key: (str(rng.choice(spell[sign])) if key == 'time_convention' else 'body origin; '+str(rng.choice(spell[sign])))}
    return RcsGrid(az, [0.], f, ['VV'], values, units=dict(azimuth='deg', elevation='deg', frequency='GHz', rcs_linear_quantity='sigma_3d', rcs_log_unit='dBsm'), extra=extra)
while time.time() < end:
    n = int(rng.integers(2, 5)); az, f = np.arange(0., 6.), np.arange(8., 8.+int(rng.integers(1, 5))); signs = [int(rng.choice([0, 1, -1], p=[.3, .4, .3])) for _ in range(n)]
    if rng.random() < .4: signs = [abs(s) for s in signs]
    keys = [str(rng.choice(['time_convention', 'phase_reference', 'amplitude_convention'])) for _ in range(n)]; values = [(rng.normal(size=(6, 1, len(f), 1))+1j*rng.normal(size=(6, 1, len(f), 1))) for _ in range(n)]
    want = {1, -1} <= set(signs)
    try: out = RcsGrid.stitch_many(*[grid(az, f, v, s, k) for v, s, k in zip(values, signs, keys)], policy='coherent-mean'); out = out[0] if isinstance(out, tuple) else out; got = 'combined'
    except ValueError as e: got, text = 'refused', str(e)
    except Exception as e: got, text = 'other', repr(e)
    if got == 'combined' and not want:
        off = np.abs(np.asarray(out.rcs)-np.mean(values, axis=0)).max(); got = 'combined' if off < 1e-5 else 'WRONG'
    elif got == 'combined' or (got == 'refused' and not (want and 'time convention' in text)): got = 'WRONG'
    count[got] += 1
    if got in ('WRONG', 'other') and shown < 6: shown += 1; print(got, signs, keys, locals().get('text', '')[:200])
print(tree.rsplit('/', 1)[-1], 'seed', sys.argv[2], count)
