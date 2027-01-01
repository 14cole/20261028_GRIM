"""Short recurrence diagnostics on contrasts and electrical sizes outside the first profile."""
from argparse import ArgumentParser
from statistics import median

import numpy as np

from .krylov_report import ROOT,changes,timing,read
from .krylov_profile import PROBES


def expected():
    methods = ['gmres','cocg','cocr']
    for i,(name,(n,*_)) in enumerate(PROBES.items()):
        j = i%len(methods)
        for method in methods[j:]+methods[:j]:
            yield name,n,method


def label(r):
    return (r['name'],r['n'],r['method'])


def report(release):
    pilot = read(ROOT/'krylov_stress.jsonl')
    assert list(map(label,pilot))==list(expected())
    records = {label(r):r for r in pilot}
    first = pilot[0]
    methods = ['gmres','cocg','cocr']
    if release:
        rows = read(ROOT/'krylov_compact.jsonl')
        assert list(map(label,rows))==[(name,n,'compact') for name,(n,*_) in PROBES.items()]
        methods.append('compact')
        records.update({label(r):r for r in rows})
    text = ['# Stress tests of volume recurrences','',
            f"Linux x64, {first['cpu']}. One native and one BLAS worker, fresh "
            'processes at low priority with competing tasks on a four-core quota. '
            'Interpret CPU time as well as wall time. Peak RSS includes the '
            'interpreter and the exact solution. The profile uses two incident '
            'columns, 168 receive directions and four channels. All media are '
            'homogeneous inside a faceted sphere. The exact pattern uses the '
            'smooth spherical interface. See [the volume solver study](KRYLOV.md) '
            'for operator and preconditioner details.','',
            'The first three cases bring electric and magnetic polarizations '
            'close to cancellation in the bilinear form. Discretization of '
            'the curved interface can lift a degeneracy. A successful solve '
            'here cannot exclude breakdown on a different grid. The small '
            'contrast case is close to vacuum. The higher contrasts test '
            'restarts and the largest grids test storage.','',
            '| Case | Grid | k₀a | εᵣ | μᵣ | Transmitter az/el in degrees |',
            '|:---|---:|---:|---:|---:|---:|']
    for name,(n,ka,eps,mu,tx) in PROBES.items():
        text.append(f'| {name} | {n} | {ka} | {eps} | {mu} | {tx[0]:g}/{tx[1]:g} |')
    text += ['','## Results','',
             'Products count the matrix actions in the iteration. Recompute '
             'the Euclidean residual of the original polarization system '
             'before accepting the field. ΔF is the peak absolute difference '
             'from GMRES divided by the GMRES peak. The next columns give '
             'the worst dB errors against the series through the −40 dB '
             'floor and below it, with zero if no finite weak values are '
             'present. Count errors over 3 dB on each side of the floor. '
             'Treat magnitudes at most 10⁻¹² of the series peak as nulls '
             'and report leakage there in meters.','',
             '| Case | Method | Unknowns | Wall s | CPU s | MiB | Products | Residual | ΔF | Worst dB | Weak dB | Above 3 dB | Null m |',
             '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    refused = []
    summary = {m:[] for m in methods}
    for name,(n,*_) in PROBES.items():
        base = records[name,n,'gmres']
        assert base['case']=='krylov'
        for method in methods:
            r = records[name,n,method]
            assert r['threads']==1 and r['cpu']==first['cpu'] and r['system']=='linux'
            count = timing(r)[-1]
            if r['case']!='krylov':
                assert r['case']=='krylov_refused'
                refused.append(f"* {name} {method}, {count} products, "
                               f"{r['seconds']:.3f} wall s, {r['cpu_s']:.3f} CPU s "
                               f"and {r['peak_MiB']:.1f} MiB. {r['reason']}")
                continue
            a,c,b = changes(r,base)
            d = r['detail']
            rr = d['relative_residual']
            assert rr<=2.1e-7
            if method=='compact':
                it = d['volume_iteration']
                count += it['recurrence_products']
            text.append(f"| {name} | {method} | {d['dof']:,} | {r['wall']:.3f} | {r['cpu_s']:.3f} | "
                        f"{r['peak_MiB']:.1f} | {count} | {rr:.4g} | {c:.4g} | {a['worst_dB']:.5g} | "
                        f"{a['weak_worst_dB']:.5g} | {a['over_3dB']}/{a['weak_over_3dB']} | {a['max_leakage_m']:.3g} |")
            summary[method].append((count,r['cpu_s']/base['cpu_s'],r['peak_MiB']/base['peak_MiB'],c,b))
    if refused:
        text += ['','## Refusals','',*refused]
    text += ['','## Comparison','',
             'Take totals over successful cases. Compute CPU and RSS ratios '
             'against GMRES separately in each case, then take the median. '
             'The dB change excludes series nulls.','',
             '| Method | Runs | Products | CPU ratio | RSS ratio | Max ΔF | Max change dB |',
             '|:---|---:|---:|---:|---:|---:|---:|']
    for method,rows in summary.items():
        if rows:
            counts,times,rss,delta,db = zip(*rows)
            text.append(f'| {method} | {len(rows)} | {sum(counts)} | {median(times):.3f} | '
                        f'{median(rss):.3f} | {max(delta):.4g} | {max(db):.4g} |')
    if release:
        text += ['','## Compact setting','',
                 'The compact solver uses the production breakdown checks '
                 'and the same independent residual test. The backup uses '
                 'restarted GMRES with a basis of twelve. Counts below are '
                 'per incident column. Planning covers all cells before '
                 'the solver locates the material. Peak memory covers the '
                 'occupied grid, spectral workspace and preparation.','',
                 '| Case | Accepted COCR | GMRES fallbacks | GMRES plan MiB | Compact plan MiB | Measured RSS saving MiB |',
                 '|:---|---:|---:|---:|---:|---:|']
        for name,(n,*_) in PROBES.items():
            r = records[name,n,'compact']
            if r['case']!='krylov':
                continue
            base = records[name,n,'gmres']
            it = r['detail']['volume_iteration']
            p,q = (a['detail']['estimated_bytes']/2**20 for a in (base,r))
            diff = base['peak_MiB']-r['peak_MiB']
            text.append(f"| {name} | {it['recurrence_solved']} | {it['gmres_fallbacks']} | {p:.1f} | {q:.1f} | {diff:.1f} |")
    text += ['','## Repeat from tools/FULL_WAVE','','~~~bash',
             'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1','(']
    for name,n,method in expected():
        text.append(f'  nice -n 19 python -m checks.krylov_profile {name} {n} {method} || exit')
    text += [') >results/krylov_stress.jsonl']
    if release:
        text += ['(']
        for name,(n,*_) in PROBES.items():
            text.append(f'  nice -n 19 python -m checks.krylov_profile {name} {n} compact || exit')
        text += [') >results/krylov_compact.jsonl']
    text += ['python -m checks.krylov_stress_report'+(' --release' if release else ''),'~~~','']
    (ROOT/'RECURRENCE.md').write_text('\n'.join(text),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--release',action='store_true')
    report(p.parse_args().release)
