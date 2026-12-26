"""Layered cylinders beside false and real resonances: how accurate are the results of GHOST's potentials?

    python studies/bounded_regions/campaign.py CHECKOUT [--count 200] [--seed 5] [--kinds false real random] [--results new.jsonl]

false: a lossy layer whose material lies at a relative distance of 1e-6 to 1e-1.5 from a false resonance of GHOST's usual
potential, J_m(ka) + i J_m'(ka) = 0 (a: radius of the hole or metal inside the layer).
real: lossless or nearly lossless layers at a relative distance of 1e-6 to 1e-1 from a real resonance of the body.
random: one to three layers with any loss, also magnetic, with metal, air or nothing inside.

Each body is solved as the app does (two meshes compared, limit 1e6, its own choice of the potential), and without a limit with the usual
and with the reversed potential. The truth is the same polygon with cubic elements on a finer mesh. It is itself compared with the exact
series, from which it differs by the shape of the polygon. Errors are relative to the largest return of the body over the angles
or that of metal of this size, whichever is larger. Four processes, about 40 bodies per minute.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(name, '1')
import numpy as np
from scipy.special import h2vp, hankel2, jv, jvp

import series

C0, RADIUS, SIDES, ANGLES = series.C0, .05, 120, [0., 40., 95., 200.]
FLAG = 'GHOST_2D_COATING_POTENTIAL'


def false_zeros():
    """[(m, ka)] with J_m + i J_m' = 0, for m = 0 to 6 and Re(ka) from 1 to 21."""
    found = []
    for m in range(7):
        for x in np.arange(1., 21., .5):
            for y in (-.5, -1.2, -2.2):
                z = complex(x, y)
                for _ in range(40):
                    z -= (jv(m, z)+1j*jvp(m, z))/(jvp(m, z)+1j*jvp(m, z, 2))
                    if not np.isfinite(z) or abs(z) > 60:
                        break
                if (np.isfinite(z) and abs(jv(m, z)+1j*jvp(m, z)) < 1e-10*max(1, abs(jv(m, z))) and 1 < z.real < 21
                        and z.imag < -1e-6 and not any(m == a and abs(z-b) < 1e-6 for a, b in found)):
                    found.append((m, z))
    return found


def resonances(layers, core, low, high, n, hard):
    """[(frequency, relative width)] of order n between low and high: poles of the reflection, by the secant method."""
    def pole(f):
        k0 = 2*np.pi*f/C0
        b = k0*layers[0][0]
        return (k0*h2vp(n, b)-series.ratios(layers, core, f, n, hard)*hankel2(n, b))/(k0*h2vp(n, b))
    found = []
    with np.errstate(all='ignore'):
        for start in np.linspace(low, high, 40):
            x, y = complex(start), start*(1+1e-3+1e-4j)
            u, v = pole(x), pole(y)
            for _ in range(40):
                if v == u or not np.isfinite(v):
                    break
                x, y, u = y, y-v*(y-x)/(v-u), v
                v = pole(y)
                if abs(y-x) < 1e-14*abs(y):
                    break
            if (np.isfinite(v) and abs(y-x) < 1e-11*abs(y) and low < y.real < high and 0 <= y.imag < .02*y.real
                    and not any(abs(y.real-f) < 1e-9*f for f, _ in found)):
                found.append((float(y.real), float(2*y.imag/y.real)))
    return found


def body(rng, kind, zeros):
    """One description, or None where the draw does not fit the kind."""
    pair = lambda v: [complex(v).real, complex(v).imag]
    if kind == 'false':
        m, z = zeros[rng.integers(len(zeros))]
        k0a = float(rng.choice([1.5, 2.5]))
        distance = 10**rng.uniform(-6, -1.5)*np.exp(2j*np.pi*rng.random())
        n = z/k0a*(1+distance)
        eps, mu = [(n*n, 1), (n, n), (1, n*n)][rng.integers(3)]
        if not 1.3 <= n.real <= 9 or max(complex(eps).imag, complex(mu).imag) > 0 or min(complex(eps).real, complex(mu).real) <= 0:
            return None
        layers, core = [[RADIUS*(1+rng.choice([.02, .08, .3])), eps, mu]], RADIUS
        inside = rng.integers(3)
        if inside:              # an air hole, or foam around smaller metal, instead of metal
            layers.append([RADIUS, *((1, 1) if inside == 1 else (1.3-.01j, 1))]); core = RADIUS*float(rng.choice([.2, .5]))
        f = k0a*C0/(2*np.pi*RADIUS)
        extra = dict(order=int(m), distance=abs(distance))
    elif kind == 'real':
        eps, thick = float(rng.choice([4., 6., 9., 12.])), float(rng.choice([.1, .2, .4]))
        loss = float(rng.choice([0, 0, 1e-6, 1e-4]))
        layers, core = [[RADIUS, eps*(1-1j*loss), 1]], RADIUS*(1-thick)
        if rng.integers(2):
            layers.append([core, 1, 1]); core *= float(rng.choice([.2, .5]))
        n, hard = int(rng.integers(3, 16)), bool(rng.integers(2))
        wave = n*C0/(2*np.pi*RADIUS)
        found = resonances(layers, core, wave/np.sqrt(eps), .95*wave, n, hard)
        if not found:
            return None
        found = found[rng.integers(len(found))]
        if found[1] > 1e-3 and rng.random() < .8:       # mostly narrow ones
            return None
        distance = float(10**rng.uniform(-6, -1)*rng.choice([-1, 1]))
        f = found[0]*(1+distance)
        extra = dict(order=n, hard=hard, distance=abs(distance), width=found[1])
    else:
        layers, r = [], RADIUS
        for _ in range(rng.integers(1, 4)):
            loss = lambda: 0. if rng.random() < .3 else 10**rng.uniform(-4, 0)
            mu = 1 if rng.random() < .6 else rng.uniform(1, 5)*(1-1j*loss())
            layers.append([r, rng.uniform(1.05, 10)*(1-1j*loss()), mu])
            r *= 1-float(rng.choice([.03, .1, .25]))
        if rng.random() < .6 and len(layers) < 3:
            layers.append([r, 1, 1]); r *= .7
        core = float(rng.choice([0, r]))
        if not core and len([1 for _, e, m in layers if (e, m) != (1, 1)]) < 2:
            return None         # one dielectric body alone has a formulation without these potentials
        f = 10**rng.uniform(-.3, .9)*C0/(2*np.pi*RADIUS)
        fastest = max(abs(np.sqrt(complex(e))*np.sqrt(complex(m))) for _, e, m in layers)
        if 2*np.pi*f/C0*RADIUS*fastest > 25:
            return None
        extra = {}
    return dict(kind=kind, f=float(f), core=float(core), layers=[[float(r), pair(e), pair(m)] for r, e, m in layers], **extra)


def bodies(seed, count, kinds):
    rng, zeros, found = np.random.default_rng(seed), false_zeros(), []
    while len(found) < count:
        one = body(rng, kinds[len(found) % len(kinds)], zeros)
        if one is not None:
            found.append(dict(id=len(found), **one))
    return found


def drawing(layers, core, sides=SIDES, density=20):
    """Polygons of the circles' area. Layers of eps = mu = 1 are air; metal lies in the innermost layer."""
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry

    def ring(radius, turn):
        t = -turn*2*np.pi*np.arange(sides+1)/sides
        radius = radius*np.sqrt(np.pi/(.5*sides*np.sin(2*np.pi/sides)))
        points = np.stack([radius*np.cos(t), radius*np.sin(t)], 1); points[-1] = points[0]
        return points
    solid = [i for i, (_, e, m) in enumerate(layers) if (e, m) != (1, 1)]
    number, parts = {i: c+1 for c, i in enumerate(solid)}, []
    for i, (r, _, _) in enumerate(layers):
        outside, inside = number.get(i-1), number.get(i)
        if outside or inside:
            parts.append(('5', outside, inside, ring(r, 1)) if outside and inside else ('3', inside or outside, 0, ring(r, 1 if inside else -1)))
    if core:
        inside = number.get(len(layers)-1)
        parts.append(('4' if inside else '2', inside or 0, 0, ring(core, 1)))
    lines = ['Title: layered cylinder']
    for i, (kind, a, b, points) in enumerate(parts):
        lines += ['Segment: s{}'.format(i), 'properties: {} -{} 0 {} {}'.format(kind, density, a, b)]
        lines += [' '.join('{:.17g}'.format(v) for v in (*p, *q)) for p, q in zip(points, points[1:])]
    lines += ['IBCS_Resistances:', 'Dielectrics:']
    lines += ['{} '.format(number[i])+' '.join('{:.17g}'.format(v) for u in layers[i][1:] for v in (complex(u).real, complex(u).imag)) for i in solid]
    return build_geometry_snapshot(*parse_geometry('\n'.join(lines+[''])))


def amplitudes(result):
    return np.array([[complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in result['co_solved_samples'][p]] for p in ('VV', 'HH')])


def worker():
    from ghost_backend.execution.options import execution_scope
    from ghost_backend.runs.setup import DEFAULT_QUALITY
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d, solve_monostatic_rcs_2d_certified
    options = dict(factorization='dense', assembly_threads=1, blas_threads=1, rhs_compression='off', mesh_strategy='global')
    common = dict(geometry_units='meters', material_base_dir='.')
    for one in json.loads(sys.stdin.read()):
        layers, f, started = [(r, complex(*e), complex(*m)) for r, e, m in one['layers']], one['f'], time.perf_counter()
        os.environ[FLAG] = 'reversed'
        try:
            with execution_scope(dict(options, basis_order=3), limit_blas=True):
                true = amplitudes(solve_monostatic_rcs_2d(drawing(layers, one['core'], density=4), [f], ANGLES, **common, strict_quality_gate=False))
        except ValueError as failed:
            one['no_truth'] = str(failed)[:200]
            print('ONE '+json.dumps(one), flush=True)
            continue
        size = np.maximum(abs(true).max(1), 2*np.sqrt(2*np.pi*f/C0*RADIUS*np.pi))
        one['truth_to_series'] = float(series.error(true, layers, one['core'], f).max())
        snapshot = drawing(layers, one['core'])
        for name, mode, limit in (('app', '', 1e6), ('usual', 'standard', 1e15), ('reversed', 'reversed', 1e15)):
            if name != 'app' and one['app'].get('potential') == name:
                one[name] = one['app']      # the same solve
                continue
            os.environ[FLAG] = mode
            try:
                with execution_scope(options, limit_blas=True):
                    result = solve_monostatic_rcs_2d_certified(snapshot, [f], ANGLES, **common,
                                                               quality_thresholds=dict(DEFAULT_QUALITY, condition_est_max=limit))
            except ValueError as refused:
                one[name] = dict(refused=str(refused)[:240])
                continue
            meta = result['metadata']
            one[name] = dict(error=float((abs(amplitudes(result)-true).max(1)/size).max()), condition=meta['condition_est_max'],
                             gate=meta.get('condition_est_gate_value', meta['condition_est_max']),
                             potential='core' if 'core_coating_retry' in meta else 'reversed' if meta.get('reversed_potential_used') else 'usual')
        one['seconds'] = time.perf_counter()-started
        print('ONE '+json.dumps(one), flush=True)


def summary(rows):
    print('{} bodies, {} without a truth'.format(len(rows), sum('no_truth' in r for r in rows)))
    rows = [r for r in rows if 'no_truth' not in r]
    for kind in dict.fromkeys(r['kind'] for r in rows):
        some = [r for r in rows if r['kind'] == kind]
        results = [r['app'] for r in some if 'error' in r['app']]
        print('{}: {} bodies, truth within {:.0e} of the series for the median body'.format(kind, len(some), np.median([r['truth_to_series'] for r in some])))
        for name, group in (('reversed potential', [a for a in results if a['potential'] == 'reversed']),
                            ('lossy coating on metal, usual potential', [a for a in results if a['potential'] == 'usual']),
                            ('lossy coating on metal, core potential', [a for a in results if a['potential'] == 'core']),
                            *(('for comparison: {} for all, below 1e6'.format(p), [r[p] for r in some if 'error' in r[p] and r[p]['gate'] <= 1e6])
                              for p in ('usual', 'reversed'))):
            errors = sorted(a['error'] for a in group)
            if errors:
                print('   {:45s} {:4d}  error: median {:.1e}, 95 % {:.1e}, largest {:.1e}; above 1e-3: {}, above 1e-2: {}'.format(
                    name, len(errors), errors[len(errors)//2], errors[int(.95*(len(errors)-1))], errors[-1],
                    sum(e > 1e-3 for e in errors), sum(e > 1e-2 for e in errors)))
        refused = [r['app']['refused'] for r in some if 'refused' in r['app']]
        print('   refused: {}, of them for the condition number {}'.format(len(refused), sum('condition_est' in t for t in refused)))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('checkout'); p.add_argument('--count', type=int, default=200); p.add_argument('--seed', type=int, default=5)
    p.add_argument('--kinds', nargs='+', default=['false', 'real', 'random']); p.add_argument('--results')
    a = p.parse_args()
    tree, jobs, running, rows = os.path.abspath(a.checkout), bodies(a.seed, a.count, a.kinds), [], []
    env = dict(os.environ, PYTHONPATH=os.pathsep.join((os.path.join(tree, 'tools', 'GHOST'), tree, str(Path(__file__).parent))))
    for part in range(4):
        w = subprocess.Popen([sys.executable, '-W', 'ignore', os.path.abspath(__file__), '--worker'], env=env, text=True,
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        w.stdin.write(json.dumps(jobs[part::4])), w.stdin.close()
        running.append(w)
    for w in running:
        rows += [json.loads(line[4:]) for line in w.stdout if line.startswith('ONE ')]
    rows.sort(key=lambda r: r['id'])
    if a.results:
        with open(a.results, 'w', newline='\n') as out:
            out.writelines(json.dumps(r)+'\n' for r in rows)
    summary(rows)


if __name__ == '__main__':
    worker() if sys.argv[1:] == ['--worker'] else main()
