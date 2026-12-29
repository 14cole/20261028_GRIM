"""FREDDY's stack solver and its added frequency rows on random stacks. SEED SECONDS [solver|rows]
solver: reflection and transmission against freddy_tmm.py (matrix exponential with 40 digits, no square roots and no branches), also with negative and lossless materials and near grazing.
rows: exported rows of stacks with material files that hold resonances and narrow spikes, against the solver at 20,000 frequencies between them."""
import sys, time
import numpy as np
from ibc.compute import ConstantMaterial, LoadedLayer, MaterialTable, compute_angle_metrics_many, compute_stack_impedance_many
from ibc.impedance_rows import refine_stack_rows
import freddy_tmm as exact
import mpmath as mp
rng = np.random.default_rng(int(sys.argv[1])); end = time.time() + float(sys.argv[2]); what = sys.argv[3] if len(sys.argv) > 3 else 'solver'
ETA0 = 4e-7 * np.pi * 299792458.
bulk = lambda d, material: LoadedLayer(d, False, 0., material, None); sheet = lambda r: LoadedLayer(0., False, 0., None, None, True, r)


def value(kind):
    """A relative permittivity or permeability; imaginary part negative = loss."""
    if kind == 'usual': return complex(rng.uniform(1, 12), -rng.uniform(0, 4) * (rng.random() < .8))
    if kind == 'magnetic': return complex(rng.uniform(.5, 4), -rng.uniform(0, 3))
    if kind == 'below one': return complex(rng.uniform(.02, 1), -rng.uniform(0, .5) * (rng.random() < .5))
    return complex(-rng.uniform(.1, 8), -rng.choice([0., 1e-6, 1e-3, .05, 1.]))
if what == 'solver':
    worst = dict(metal=0., air=0., t=0.); count = refused = needless = 0; far = []
    while time.time() < end:
        n = int(rng.integers(1, 6)); f = float(rng.uniform(.5, 40)); th = float(rng.choice([0., rng.uniform(0, 89), 89.9, 89.999999])); layers, mine = [], []
        for _ in range(n):
            if rng.random() < .2: r = float(10 ** rng.uniform(1, 4)); layers.append(sheet(r)); mine.append(('sheet', r)); continue
            e, m = value(rng.choice(['usual', 'below one', 'negative'], p=[.7, .15, .15])), value(rng.choice(['magnetic', 'negative'], p=[.85, .15])) if rng.random() < .4 else 1 + 0j
            d = float(10 ** rng.uniform(-4.3, -1.5)); layers.append(bulk(d, ConstantMaterial(e, m))); mine.append(('bulk', e, m, d))
        for pol in ('te', 'tm'):
            truth = exact.stack(f, th, mine, pol); count += 1
            try: got = {k: v[0] for k, v in compute_angle_metrics_many([f], th, layers, pol).items()}
            except ValueError as problem:
                refused += 1; lossless_negative = any(l[0] == 'bulk' and (l[1].real < 0 and l[1].imag > -.02 * abs(l[1]) or l[2].real < 0 and l[2].imag > -.02 * abs(l[2]) or th and abs(l[1].imag) + abs(l[2].imag) < 1e-2) for l in mine)
                if not lossless_negative: needless += 1; print('refused without a lossless decaying layer:', f, th, pol, mine, str(problem)[:150], flush=True)
                continue
            for key, name in (('metal', 'g_pec'), ('air', 'g_air')):
                g = 10 ** (got[f'{key}_loss_db'] / 20) * np.exp(1j * np.radians(got[f'{key}_phase_deg'])); off = abs(g - complex(truth[name])); worst[key] = max(worst[key], off)
                if off > 1e-8: far.append((off, key, f, th, pol, mine))
            db = float(20 * mp.log10(abs(truth['t']))); off = abs(got['insertion_loss_db'] - db); worst['t'] = max(worst['t'], off)
            if off > 1e-6: far.append((off, 't', f, th, pol, mine))
    print(f'{count} stacks, {refused} refused ({needless} of them without a lossless decaying layer); largest error of the reflection {worst["metal"]:.1e} on metal, {worst["air"]:.1e} in air, of the transmission {worst["t"]:.1e} dB; {len(far)} beyond 1e-8 or 1e-6 dB')
    for entry in sorted(far, key=lambda e: -e[0])[:3]: print('   ', str(entry)[:400])
else:
    gamma = lambda z: (z - ETA0) / (z + ETA0); count = 0; off, said, extra, slow = [], [], [], 0.
    while time.time() < end:
        lo, hi = sorted(rng.uniform(1, 20, 2)); hi = max(hi, lo * 1.3); layers = []
        for _ in range(int(rng.integers(1, 5))):
            if rng.random() < .15: layers.append(sheet(float(10 ** rng.uniform(1.5, 3.5)))); continue
            f0 = np.unique(np.round(np.r_[lo * .9, hi * 1.1, rng.uniform(lo, hi, int(rng.integers(3, 80)))], 3)); base = rng.uniform(1.5, 9); w = rng.uniform(.03, 2); c = rng.uniform(lo, hi)
            e = base + rng.uniform(0, 3) * c ** 2 / (c ** 2 - f0 ** 2 + 1j * w * f0) - 1j * rng.choice([0., .02, .5]); m = 1 + rng.uniform(0, 1.5) * c ** 2 / (c ** 2 - f0 ** 2 + 2j * w * f0) if rng.random() < .4 else np.ones(len(f0), complex)
            layers.append(bulk(float(10 ** rng.uniform(-3.7, -2)), MaterialTable(f0.tolist(), [complex(v) for v in e], [complex(v) for v in m])))
        if all(l.is_sheet for l in layers): continue
        f = np.linspace(lo, hi, int(rng.integers(2, 40))); start = time.time()
        try: rows = refine_stack_rows(f.tolist(), layers)
        except ValueError as problem: print('refused:', str(problem)[:160]); continue
        slow = max(slow, time.time() - start); at = np.unique(np.r_[np.linspace(lo, hi, 20000), *[l.table_0deg.freq_ghz for l in layers if not l.is_sheet]]); at = at[(at >= lo) & (at <= hi)]
        z = np.asarray(rows.impedance); fr = np.asarray(rows.frequencies); line = np.interp(at, fr, z.real) + 1j * np.interp(at, fr, z.imag); true = np.asarray(compute_stack_impedance_many(at.tolist(), layers, 'pec'))
        miss = np.abs(gamma(line) - gamma(true)); off.append(float(miss.max())); said.append(rows.after); extra.append(rows.added); count += 1
        if not np.isin(f, fr).all(): print('a requested row is missing')
        if miss.max() > .0125: k = int(miss.argmax()); print(f'   miss {miss.max():.3f} at {at[k]:.5f} GHz, FREDDY says {rows.after:.4f}, {len(f)} requested, {rows.added} added, unresolved {getattr(rows, "unresolved", "?")}', flush=True)
    print(f'{count} stacks: largest difference between rows {max(off):.4f} (limit 0.01), above the limit {np.sum(np.array(off) > .0101)}, above what FREDDY says {np.sum(np.array(off) > np.array(said) + 1e-3)}; added rows: median {np.median(extra):.0f}, most {max(extra)}; slowest {slow:.2f} s')
