"""Re-evaluate the complete incident and receive grids in the Krylov profiles."""
from argparse import ArgumentParser
from pathlib import Path
from statistics import median

import numpy as np

from .krylov_profile import SAMPLES
from .rocket_report import read
from .tensor_cases import compare

ROOT = Path('results')
METHODS = ['cocg','cocr','bicgstab','gm12','gm20']


def field(r,key='values'):
    return np.ascontiguousarray(r[key],float).view(complex)


def samples(label):
    rows = read(ROOT/f'krylov_{label}.jsonl')
    assert [(r['name'],r['n']) for r in rows]==[(name,n) for n in [16,24] for name in SAMPLES]
    assert all(r['threads']==1 and r['method']==('gmres' if label=='base' else label) for r in rows)
    return rows


def changes(r,base):
    x,y = field(r),field(base)
    ref = field(r,'truth')
    np.testing.assert_allclose(ref,field(base,'truth'),atol=1.e-13)
    assert x.shape==y.shape==ref.shape==(168,4)
    assert r['detail']['dof']==base['detail']['dof']
    stats = compare(x,ref,False)
    for key in ('pct_1dB','over_3dB','weak_over_3dB','max_leakage_m','worst_dB','weak_worst_dB'):
        np.testing.assert_allclose(stats[key],r['score'][key],atol=1.e-12)
    change = abs(x-y).max()/abs(y).max()
    mask = abs(ref)>abs(ref).max()*1.e-12
    floor = abs(y).max()*1.e-15
    delta = np.max(abs(20*np.log10(np.maximum(abs(x[mask]),floor)/np.maximum(abs(y[mask]),floor))))
    return stats,float(change),float(delta)


def timing(r):
    history = r['history']
    t = sum(h['cpu_s'] for h in history)
    mult = sum(h['system']['cpu_s'] for h in history)
    pc = sum(h['pre']['cpu_s'] for h in history)
    calls = sum(h['system']['calls'] for h in history)
    return t,mult,pc,calls


def report(labels):
    groups = {'base':samples('base')}
    for label in labels:
        groups[label] = samples(label)
    first = groups['base'][0]
    text = ['# Volume polarization iteration','',
            f"Linux x64, {first['cpu']}. One BLAS and native worker per process, "
            'running at low priority with other CPU workloads on a four-core quota. '
            'Time from the solve request to the returned field. No power check. '
            'Use process CPU times to interpret these shared-host measurements. '
            'Both wall and CPU times can change with the host load. RSS includes '
            'the independent reference and interpreter. Each invocation uses a fresh process.','',
            'Compare [four constant media](ELECTRICAL.md) with [two nonuniform spherical '
            'media](PULSE.md) at k₀a = 2.2 for the latter. The mapped medium is anisotropic. '
            'Use both incident polarizations of the same fixed transmitter and score '
            'all four transmit and receive pairs at 168 directions. Use 16 and 24 cells '
            'across the diameter, with exact fractions and no extrapolation. The design '
            'isolates iteration error on fixed grids, which can be too coarse for '
            'physical interpretation.','',
            '## Baseline profile','',
            'GMRES uses a left block diagonal preconditioner and restarts at 30. '
            'Sum over both right-hand sides, excluding the final independent '
            'residual check. The system timer covers the polarization interaction '
            'through the Fourier convolution. Other includes orthogonalization, '
            'residual accounting and workspace. All times in this table are CPU seconds.','',
            '| Medium | Grid | Unknowns | Public solve | Iteration | System | Precondition | Other | System % | Products |',
            '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in groups['base']:
        t,m,p,calls = timing(r)
        text.append(f"| {r['name']} | {r['n']} | {r['detail']['dof']:,} | {r['cpu_s']:.4g} | "
                    f"{t:.4g} | {m:.4g} | {p:.4g} | {t-m-p:.4g} | {100*m/t:.2f} | {calls} |")
    text += ['','## Alternatives','',
             'GM12 and GM20 shorten the Arnoldi basis at a similar maximum product '
             'count. BiCGSTAB uses the same diagonal preconditioner. COCG and COCR '
             'use three-term recurrences with a transpose bilinear form. Split the '
             'volume Green tensor as K = s I + K′, with s the self interaction. '
             'Let H = (I − sχ)⁻¹χ. In field variables the equation is '
             '(I − K′ H) u = uᵢ and the polarization is H u. The form with weight '
             'diag(I, −I) H makes that equation transpose symmetric. The minus sign '
             'applies to magnetic components. Neither the inverse of χ nor a '
             'conjugation is required. A vanishing bilinear form can cause breakdown. '
             'For every method recompute the full Euclidean residual of the original '
             'linear system before accepting the field.','',
             'CPU and memory ratios use corresponding GMRES runs on each grid. '
             'Report medians and extremes across completed pairs and count refusals. '
             'Product counts cover successful jobs only. Ratios are descriptive on a '
             'shared machine. ΔF compares all complex samples with GMRES, normalized '
             'to its peak. The dB comparison excludes exact polarization zeros.','',
             '| Method | Runs | Refused | System products | CPU ratio | CPU range | RSS ratio | RSS range | Max ΔF | Max change dB |',
             '|:---|---:|---:|---:|---:|:---|---:|:---|---:|---:|']
    records = []
    refused = []
    for label,rows in groups.items():
        cpu,rss,change,diff = [],[],[],[]
        calls = 0
        for r,base in zip(rows,groups['base']):
            assert r['cpu']==first['cpu'] and r['system']=='linux'
            name = f"{r['name']}-{r['n']}"
            t,m,p,count = timing(r)
            if r['case']!='krylov':
                assert r['case']=='krylov_refused'
                refused.append(f"* {name} {label} after {count} products, {r['seconds']:.3f} wall s, "
                               f"{r['cpu_s']:.3f} CPU s and {r['peak_MiB']:.1f} MiB. {r['reason']}")
                continue
            assert len(r['history'])==2
            a,c,b = changes(r,base)
            calls += count
            cpu.append(r['cpu_s']/base['cpu_s'])
            rss.append(r['peak_MiB']/base['peak_MiB'])
            change.append(c)
            diff.append(b)
            records.append(f"| {name} | {r['method']} | {r['wall']:.3f} | {r['cpu_s']:.3f} | "
                           f"{r['peak_MiB']:.1f} | {count} | {t:.3f} | {r['detail']['relative_residual']:.4g} | "
                           f"{c:.3g} | {a['worst_dB']:.5g} | {a['weak_worst_dB']:.5g} | {a['max_leakage_m']:.4g} |")
        if not cpu:
            text.append(f"| {label} | 0 | {len(rows)} | — | — | — | — | — | — | — |")
            continue
        text.append(f"| {rows[0]['method']} | {len(cpu)} | {len(rows)-len(cpu)} | {calls} | "
                    f"{median(cpu):.3f} | {min(cpu):.3f}–{max(cpu):.3f} | "
                    f"{median(rss):.3f} | {min(rss):.3f}–{max(rss):.3f} | {max(change):.4g} | {max(diff):.4g} |")
    text += ['','## Individual runs','',
             'Give the largest absolute error against the smooth-sphere series '
             'through −40 dB from its peak, and separately for weaker nonzero '
             'channels. Show zero if no weak finite amplitudes are present. '
             'Report leakage in meters where the exact response is zero. Iteration '
             'is CPU seconds. The series comparison also reflects faceting.','',
             '| Medium and grid | Method | Wall s | CPU s | MiB | Products | Iteration | Residual | ΔF | Worst dB | Weak dB | Null m |',
             '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|',*records]
    if refused:
        text += ['','## Refusals','',*refused]
    text += ['','## Repeat from tools/FULL_WAVE','','~~~bash',
             'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1']
    for label,rows in groups.items():
        text += ['for n in 16 24; do','  for name in '+' '.join(SAMPLES)+'; do',
                 '    nice -n 19 python -m checks.krylov_profile "$name" "$n" '+rows[0]['method']+' || exit',
                 '  done',f'done >results/krylov_{label}.jsonl']
    text += [('python -m checks.krylov_report '+' '.join(labels)).rstrip(),'~~~','']
    (ROOT/'KRYLOV.md').write_text('\n'.join(text),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('labels',nargs='*')
    report(p.parse_args().labels)
