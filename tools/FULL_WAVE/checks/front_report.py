"""Compare a separator tree and sparse panel condensation for every FEM-BI acquisition."""
from argparse import ArgumentParser
from pathlib import Path
import numpy as np

from .fem_report import FEM, ROOT, label
from .rocket_report import read
from .tensor_cases import compare, directions


DATA = ROOT / 'front_trials.jsonl'
SAMPLES = ROOT / 'front_samples.npz'


def command(r):
    return (f"  python -m checks.front_trial {r['name']} --leaf {r['leaf']} "
            f"--order {r['order']} --level {r['level']}" + (' --mono' if r['mono'] else '') +
            (' --rescale' if r['rescale'] else '') + ' || exit')


def collect_samples(rows):
    samples = {}
    for r in rows:
        with np.load(r['path'], allow_pickle=False) as f:
            for k in f:
                samples[r['label']+'_'+k] = f[k]
    np.savez_compressed(SAMPLES, **samples)


def verify(r, archived):
    prefix = r['label']+'_'
    ref = archived[prefix+'reference']
    az, el, _ = directions(r['mono'])
    np.testing.assert_array_equal(archived[prefix+'az'], az)
    np.testing.assert_array_equal(archived[prefix+'el'], el)
    require = {'trace', 'volume', 'scattered', 'polarization'}
    assert require == r['errors'].keys() == r['difference_m'].keys()
    for key in require:
        x, y = archived[prefix+key], archived[prefix+key+'_original']
        assert x.shape == y.shape == ref.shape and np.isfinite(y).all()
        np.testing.assert_allclose(abs(x-y).max(), r['difference_m'][key], rtol=1e-9, atol=1e-18)
        np.testing.assert_allclose(x, y, atol=5e-10, rtol=1e-8)
        metrics = compare(x, ref, r['mono'])
        for k, value in r['errors'][key].items():
            np.testing.assert_allclose(metrics[k], value, atol=1e-10)


def render(rows, original):
    cpu, = {r['cpu'] for r in rows}
    lines = ['# Condensing tetrahedral edges by subdomain', '',
        f'Linux x64 on {cpu}, four-core quota with four native and BLAS workers. '
        'Each new run uses a fresh process. See [FEM-BI](FEM.md) for the original '
        'level sequence, exact tensor controls, tetrahedra and meaning of each solution. '
        'Low-priority round-body, geometry and test processes shared the four-core quota. '
        'The repeated solves were not interleaved with the original timings. '
        'Wall seconds include the mesh, interior and exterior '
        'matrices, factorization, solutions, full residuals and radiation. MiB is peak '
        'process RSS. Condense covers the interior elimination and its stored factors.', '',
        'Keep the same tetrahedra and the same sparse finite element matrix. Recursively '
        'split cells by centroid. Small selects the Cartesian direction with the fewest '
        'shared edges. Span uses the longest extent. Eliminate a private edge only when '
        'all its elements are inside the current subtree. Carry the common edges and all '
        'radiation boundary edges to the parent, passing a dense Schur correction. '
        'The final correction adds to the original boundary block. Check the full '
        'uncondensed equations after recovering the private edges.', '',
        'Suffix V identifies runs on the rescaled sphere. The original uses sparse LU '
        'with column panels. Leaf limits the number of private edges per terminal node. '
        'Maximum field change includes the two solutions, both far field representations, '
        'every direction and all four channels.', '',
        '| Case | Split | Leaf | Currents | Original s | Original MiB | Condense s before | After | Total s | MiB | Speed | Max change m | Residual |',
        '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    errors, costs = [], []
    with np.load(SAMPLES, allow_pickle=False) as saved:
        for r in rows:
            b = original[r['baseline']]
            assert b['cpu']==cpu and b['threads']==r['threads']==4 and b['system']==r['system']=='linux'
            assert all(r[k]==b[k] for k in ('name','mapping','mono','level','rescale','ka'))
            assert r['details']['dof'] == b['details']['dof']
            verify(r, saved)
            case = label(r) + ('V' if r['rescale'] else '')
            head = f"| {case} | {r['order']} | {r['leaf']} |"
            d, f = r['details'], r['fronts']
            lines.append(f"{head} {d['dof']:,} | {b['wall_s']:.3f} | {b['peak_MiB']:.1f} | "
                         f"{b['details']['condense_s']:.3f} | {d['condense_s']:.3f} | "
                         f"{r['wall_s']:.3f} | {r['peak_MiB']:.1f} | {b['wall_s']/r['wall_s']:.2f}× | "
                         f"{max(r['difference_m'].values()):.4g} | {d['residual']:.4g} |")
            costs.append(f"{head} {f['fronts']} | {f['width']:,} | {f['pivots']:,} | {f['nnz']:,} | "
                         f"{f['growth']:.3g} | {f['pivot']:.4g} |")
            for key, s in r['errors'].items():
                stats = ('– | – | – | – | –' if 'pct_1dB' not in s else
                    f"{s['pct_1dB']:.2f}% | {s['over_3dB']} | {s['worst_dB']:.4g} | "
                    f"{s['weak_over_3dB']} | {s['weak_worst_dB']:.4g}")
                errors.append(f"{head} {key} | {stats} | {s['max_leakage_m']:.4g} |")
    lines.extend(['', '## Separator sizes', '',
        'Width includes all remaining edges incident on a subdomain. Pivots counts the '
        'largest eliminated set. Stored entries include dense diagonal factors and '
        'couplings needed for interior recovery. Growth reports the largest packed LU '
        'coefficient relative to the local diagonal block maximum. Pivot gives the '
        'smallest similarly scaled absolute diagonal of U. Pivoting is local to a front. '
        'An ill-conditioned separator still calls for another order or a different solver.', '',
        '| Case | Split | Leaf | Fronts | Width | Pivots | Stored entries | Growth | Pivot |',
        '|:---|:---|---:|---:|---:|---:|---:|---:|---:|', *costs, '',
        '## Against the series', '',
        'The floor is −40 dB relative to the series peak. Use absolute leakage in meters '
        'at analytical zeros, including the complete air case. See [FEM](FEM.md) for '
        'sample counts. The [numeric archive](front_samples.npz) includes the exact '
        'fields, original fields and each new field. The prefix is the label in '
        '[the timing records](front_trials.jsonl).', '',
        '| Case | Split | Leaf | Field | Within 1 dB | >3 | Max dB | Weak >3 | Max weak dB | Leakage m |',
        '|:---|:---|---:|:---|---:|---:|---:|---:|---:|---:|', *errors, '',
        '## Repeat', '', 'Run the [FEM](FEM.md) sweeps first and keep the raw scratch fields. '
        'For a replay from the retained pairs use only the last command without `--collect`.', '',
        '~~~bash', 'export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4',
        '(', *map(command, rows), ') >'+str(DATA), 'python -m checks.front_report --collect', '~~~', ''])
    return '\n'.join(lines)


def write(collect):
    rows = read(DATA)
    assert len(rows)==len({r['label'] for r in rows})
    if collect:
        collect_samples(rows)
    base = {r['path']:r for r in read(FEM)}
    (ROOT/'FRONTS.md').write_text(render(rows, base), encoding='utf8')


if __name__ == '__main__':
    p = ArgumentParser()
    p.add_argument('--collect',action='store_true')
    write(p.parse_args().collect)
