"""Audit a grouped-wave trial against a dense factor and direct substitutions."""
from argparse import ArgumentParser
from pathlib import Path

import numpy as np

from .large_pec import collect,load
from .inverse_report import FIELDS as DENSE,command
from .rocket_report import read
from .rocket_suite import detail


ROOT = Path('results')
FIELDS = 'project_fields.csv'
RESULTS = ROOT/'project_trials.jsonl'


def label(r):
    return Path(r['save']).stem.removeprefix('project-').split('-rocket-')[0]


def reproduce(r):
    trial = r['trial']
    argv = ['python -m checks.sector_trial',str(trial['maximum'])]
    if trial['old']:
        argv.append('--old')
    if trial['panels']:
        argv += ['--panels',str(trial['panels'])]
    if trial['factor']:
        argv += ['--factor',str(trial['factor'])]
    if trial['no_merge']:
        argv.append('--no-merge')
    return ' '.join(argv)+' '+command(r).split('checks.legacy_measure ')[1]


def write(store):
    data = read(RESULTS)
    assert len(data)==8 and len({label(r) for r in data})==len(data)
    first = data[0]
    assert all(r['threads']==4 and r['system']=='linux' and r['cpu']==first['cpu'] and
               r['ghz']==4 and r['options']==first['options'] and r['model']==first['model']
               and r['trial']['old'] and r['trial']['panels']==12 for r in data)
    cases = {label(r):r for r in data if r['case']=='production'}
    if store:
        collect(cases,FIELDS)
    control = load('disk-4',DENSE)
    base = load('control',FIELDS)
    n = first['details']['dof']
    looks = first['details']['independent_looks']
    lines = ['# Combining projected wave panels before substitution','',
        f"Linux x64 on {first['cpu']}, four native and BLAS workers on a four-core quota. "
        f"Each process solves the same {n:,}-current 4 GHz, 360-azimuth loaded rocket. "
        'Use the historical edge ordering and 100 + 15j ohm local skin from '
        '[INVERSE](INVERSE.md). Wall time includes the 3-D mesh, compressed assembly, '
        'factor and field checks. MiB is process peak RSS. Scratch and I/O are decimal '
        'GB of temporary storage, including the wave cache in this version. '
        'Short lower-priority solver tests shared the host during part of the late-merge trials. '
        'All runs cap one full incident wave panel at twelve independent directions. '
        f'The cut has {looks} independent directions after symmetry.','',
        'Compare ungrouped substitutions (cap 0) with collections of projected '
        'waves reused for both incidence and reception. This requires reciprocity '
        'and a monostatic reaction. Group sizes can be smaller than the cap to '
        'stay within the runtime memory budget. The last group can be partial. '
        'Rank selection and current reconstruction occur once per group. Retain the '
        'ordinary projected residual test. When using [a looser inverse](DEFECT.md) '
        'also correct against every row of the unshortened operator. Late delays '
        'strip merges to factor time. Every case uses packed scratch files.','',
        '| Job | Inverse tolerance | Cap | Late | Group sizes | Columns | Early s | Factor s | Solve s | Wall s | MiB | Peak GB | Read GB | Write GB |',
        '|:---|---:|---:|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    refusals,compared,alerts,projection = [],[],[],[]
    for r in data:
        name = label(r)
        trial = r['trial']
        tol = trial['factor'] or 'full'
        if name not in cases:
            refusals.append(f"* {name} — {r['seconds']:.2f} s, {r['peak_MiB']:.1f} MiB. {r['reason']}")
            continue
        d = r['details']
        assert d['dof']==n and d['independent_looks']==looks
        h,t = d['hierarchy'],d['times']
        io = h['scratch_io']
        assert io['live_bytes']==0
        groups = r['projection_groups']
        assert len(groups)==(len(d['sizes']) if trial['maximum'] else 0)
        lengths = ', '.join(map(str,sorted({g['length'] for g in groups}))) or '–'
        if groups:
            assert sum(g['uses'] for g in groups)==d['columns']
            assert sum(g['incident'] for g in groups)==d['nonzero_columns']
        projection.append(f"| {name} | {t.get('excitation',0.):.2f} | {t.get('wave_read',0.):.2f} | "
            f"{t.get('selection',0.):.2f} | {t.get('far_field',0.):.2f} | "
            f"{d['nonzero_columns']} | {sum(g['groups'] for g in groups) or '–'} | "
            f"{h['wave_cache']['hits']} | {h['wave_cache']['computed']} | {h['factor_bytes']/1.e6:.1f} |")
        lines.append(f"| {name} | {tol} | {trial['maximum']} | {'yes' if trial['no_merge'] else 'no'} | "
            f"{lengths} | {d['columns']} | {t.get('early_merge',0.):.2f} | {t['factor']:.2f} | "
            f"{t.get('solve',0.):.2f} | {r['seconds']:.2f} | {r['peak_MiB']:.1f} | "
            f"{io['peak_bytes']/1.e9:.3f} | {io['read_bytes']/1.e9:.3f} | {io['written_bytes']/1.e9:.3f} |")
        x = load(name,FIELDS)
        dense = detail(x,control)
        delta = detail(x,base)
        for k in ('worst_dB','weak_worst_dB','relative_complex_peak'):
            np.testing.assert_allclose(dense[k],r[k],atol=1.e-10,rtol=1.e-10)
        c = r['defect']
        all_rows = f"{c['final_maximum']:.4g}" if c else '–'
        if c:
            assert c['final_maximum']<=c['residual_target']
        compared.append(f"| {name} | {d['relative_residual']:.4g} | {all_rows} | "
            f"{c.get('products','–')} | {c.get('max_corrections','–')} | {delta['worst_dB']:.4g} | "
            f"{delta['weak_worst_dB']:.4g} | {dense['worst_dB']:.4g} | {dense['weak_worst_dB']:.4g} | "
            f"{dense['relative_complex_peak']:.4g} | {abs(x[:,2:]).max():.4g} |")
        alerts.extend([f"* {name} — {v}" for v in d['alerts']])
    lines += ['','## Error at every look','',
        'Check every VV and HH independently through the −40 dB floor and below it. '
        'Control is the ordinary compressed operator with 12-look panels. Dense is '
        'the external-memory full matrix at the identical resolution. ΔF uses the '
        'dense complex amplitudes and joint peak. The cross channels vanish by '
        'symmetry. [All four channels](project_fields.csv) are retained. The results '
        'isolate the algebra and cannot establish absolute physical accuracy.','',
        '| Job | Projection | All rows | Products | Corrections | Control dB | Control weak | Dense dB | Dense weak | ΔF / peak | Cross m |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|',*compared,
        '','## Profile details','',
        'Group totals run over the symmetry sectors. The ordinary substitutions '
        'use one panel at a time. Factor MB sums factors across sectors and '
        'includes released storage. The far-field timer includes the probe '
        'callback. Timers may overlap.','',
        '| Job | Excite s | Read waves s | Select s | Field s | Active columns | Groups | Hits | New panels | Factor MB |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|',*projection,
        '','## Alerts and refusals','',*(alerts+refusals or ['None.']),
        '','## Repeat in tools/FULL_WAVE','',
        'The first command restores the dense control. Omit `--collect` to '
        'rebuild from the committed CSV alone.','',
        '~~~bash','mkdir -p scratch','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4',
        'python -c "import numpy as np; from checks.large_pec import load; '
        "np.save('scratch/inverse-disk-rocket-4.npy',load('disk-4','inverse_fields.csv'))\"",
        '(',*['  '+reproduce(r)+' || exit' for r in data],') >'+str(RESULTS),
        'python -m checks.sector_report --collect','~~~','']
    (ROOT/'SECTORS.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--collect',action='store_true')
    write(p.parse_args().collect)
