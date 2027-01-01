"""Retain every sweep field and recompute the error against both inverse controls."""
from argparse import ArgumentParser
from pathlib import Path
import csv

import numpy as np

from .inverse_report import command,FIELDS as CONTROL
from .large_pec import load,collect
from .rocket_report import read
from .rocket_suite import detail
from .metrics import score

ROOT = Path('results')
FIELDS = 'defect_fields.csv'
REACTIONS = ROOT/'defect_reactions.csv'
TREES = ROOT/'defect_trees.jsonl'
SWEEPS = ROOT/'defect_full.jsonl'


def name(r):
    return Path(r['save']).stem.replace('-rocket-','-')


def control(r):
    opt = r['options']
    tag = 'stress' if 'memory_gb' in opt else 'packed' if opt.get('pack_scratch') else 'low'
    return f"control-{tag}-{r['ghz']:g}"


def sector_rows(trees,store):
    keep = [r for r in trees if r['case']=='tree']
    assert keep[0]['label']=='control'
    if store:
        with REACTIONS.open('w',newline='',encoding='ascii') as fp:
            w = csv.writer(fp,lineterminator='\n')
            w.writerow(['sector_run','column','real','imag'])
            for r in keep:
                with np.load(r['field_file'],allow_pickle=False) as f:
                    for j,z in enumerate(f['z']):
                        w.writerow([r['label'],j,z.real,z.imag])
    with REACTIONS.open(encoding='ascii') as f:
        data = list(csv.reader(f))[1:]
    lines = []
    for r in keep:
        raw = np.array([a[1:] for a in data if a[0]==r['label']],float)
        np.testing.assert_array_equal(raw[:,0],np.arange(r['columns']))
        z = raw[:,1]+1j*raw[:,2]
        if r['label']=='control':
            ref = z
        err = score(z,ref)
        t = r.get('defect')
        cols = (f"{t['retained_width']:,}/{t['original_width']:,}" if t else 'All')
        step = t['max_corrections'] if t else 0
        lines.append(f"| {r['label']} | {cols} | {step} | {r['factor_s']:.3f} | "
                     f"{r['solve_s']:.3f} | {r['method_s']:.3f} | {r['factor_peak_MiB']:.1f} | "
                     f"{r['factor_bytes']/1.e6:.1f} | {r['projected']:.4g} | "
                     f"{r['full_residual']:.4g} | {err['worst_dB']:.4g} | {err['weak_worst_dB']:.4g} |")
    return lines


def driver(r):
    cmd = command(r)
    if r.get('inverse_tolerance'):
        assert r['old']
        cmd = cmd.replace('checks.legacy_measure',f"checks.defect_trial {r['inverse_tolerance']:g} --old")
    return cmd


def write(store):
    trees = read(TREES)
    rows = read(SWEEPS)
    base = trees[0]
    assert all(r['cpu']==base['cpu'] and r['threads']==4 and r['system']=='linux'
               for r in rows+trees)
    assert all(r['columns']==base['columns'] and r['n']==base['n'] for r in trees)
    cases = {name(r):r for r in rows if r['case']=='production'}
    assert len(cases)==sum(r['case']=='production' for r in rows)
    if store:
        collect(cases,FIELDS)
    lines = ['# A coarse inverse with current correction','',
        f"Linux x64 on {base['cpu']}, four-core quota, four native and BLAS threads. "
        'A fresh process for every row. MiB reports peak resident memory. Factor MB and '
        'scratch GB are decimal. The host also ran low-priority checks, including a one-thread '
        'tetrahedral test during part of the packed and stress runs. Treat small time differences cautiously. '
        'Errors refer to identical meshes and frequency, with a joint reference peak and '
        'a −40 dB floor. The weak column is the maximum below this floor. '
        'These tests isolate linear algebra. They do not measure physical error.','',
        '## Frozen sector','',
        f"Replay the {base['n']:,}-current 4 GHz sector with {base['columns']} columns "
        'from [TREES](TREES.md). The control factors the original strips, using symmetric '
        'diagonal blocks when stable. A trial shortens only a private copy of each strip '
        'for the inverse. Choose the retained width by trailing row energy as in '
        '[STATIONARY](STATIONARY.md). Check b − Ax using the full original strips after '
        'every substitution. Solve for a correction if needed. Independently reload the '
        'unshortened operator for a double-precision check of every row. The projection '
        'uses a separate sketch of the directly integrated sample rows. '
        'Compare the [individual complex reactions](defect_reactions.csv) with the fresh '
        'control. These are contributions from one sector. Time covers preparation, factor '
        'and substitution including the refinement and projection, ending before the '
        'independent reload. Peak is measured through substitution.','',
        '| Trial | Width kept | Corrections | Factor s | Solve s | Total s | MiB | Factor MB | Projection | Reload | Worst dB | Weak dB |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    lines += sector_rows(trees,store)
    lines += ['','## Complete monostatic sweeps','',
        'Use the 100 inch rocket with 100 + 15j Ω wall impedance and 360 equatorial '
        'azimuths from [INVERSE](INVERSE.md). Keep the original edge order, survey '
        'settings, 2,048 leaf limit and local assembly tolerance 3e−5. The two inverse '
        'thresholds are low (0.002) and high (0.03). Packed and stress use temporary '
        '24-bit component storage and cached illuminations. Stress limits overall memory '
        'to 3.5 GB. The control for each comparison uses the same resources and keeps '
        'all widths. The experimental driver allows the original preflight and checks '
        'the additional memory at run time. Times include remeshing and all diagnostics. '
        'Scratch reports peak space used by the operator and displaced factors, excluding '
        'the wave cache. Speed is the control time divided by the run time.','',
        '| Sweep | Currents | Factor s | Solve s | Wall s | MiB | Scratch GB | Speed | ΔF / peak | Worst dB | Weak dB |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    errors,work = [],[]
    for key,r in cases.items():
        same = cases[control(r)]
        d = r['details']
        h = d['hierarchy']
        assert r['options']==same['options'] and r['model']==same['model']
        assert d['dof']==same['details']['dof']
        x = load(key,FIELDS)
        e = detail(x,load(control(r),FIELDS))
        dense = 'loaded-dense-3' if r['ghz']==3. else 'disk-4'
        ref = detail(x,load(dense,CONTROL))
        for k in ('relative_complex_peak','worst_dB','weak_worst_dB'):
            np.testing.assert_allclose(ref[k],r[k],atol=1.e-10)
        times = d['times']
        gb = h.get('scratch_io',{}).get('peak_bytes',0)/1.e9
        lines.append(f"| {key} | {d['dof']:,} | {times['factor']:.2f} | {times['solve']:.2f} | "
                     f"{r['seconds']:.2f} | {r['peak_MiB']:.1f} | {gb:.3f} | {same['seconds']/r['seconds']:.3f}× | "
                     f"{e['relative_complex_peak']:.4g} | {e['worst_dB']:.5g} | {e['weak_worst_dB']:.5g} |")
        t = r.get('defect')
        residual = f"{t['final_maximum']:.4g}" if t else '–'
        errors.append(f"| {key} | {d['relative_residual']:.4g} | {residual} | "
                      f"{ref['relative_complex_peak']:.4g} | {ref['worst_dB']:.5g} | "
                      f"{ref['worst_az']}° {ref['channel']} | {ref['weak_worst_dB']:.5g} | "
                      f"{ref['over_3dB']} | {ref['weak_over_3dB']} | {abs(x[:,2:]).max():.3g} |")
        if t:
            assert t['final_maximum']<=t['residual_target'] and t['columns']>0
            work.append(f"| {key} | {t['retained_width']:,}/{t['original_width']:,} | "
                        f"{t['columns']:,} | {t['initial_maximum']:.5g} | "
                        f"{t['max_corrections']} | {t['corrected_columns']/t['columns']:.3f} | "
                        f"{t['setup_s']:.3f} | {t['inverse_s']:.3f} | {t['action_s']:.3f} |")
    lines += ['','## Error relative to double-precision dense LU','',
        'Compare the [complete fields](defect_fields.csv) with the [direct controls](inverse_fields.csv) '
        'at each frequency. Score VV and HH individually and give maximum symmetry-plane '
        'cross leakage in meters. All rows means the largest relative two-norm defect on '
        'the full assembled strip tree, including compressed interactions, at the final '
        'iteration for each column. This product is in single precision. Its tolerance '
        'is the larger of 2e−6 and 8% of the assembly tolerance. The separate projection '
        'can detect errors in compression.','',
        '| Sweep | Projection | All rows | ΔF / peak | Worst dB | Look | Weak dB | >3 | Weak >3 | Cross m |',
        '|:---|---:|---:|---:|---:|:---|---:|---:|---:|---:|',*errors,'',
        '## Refinement work','',
        'Count the columns that reach substitution across every sector. Maximum and '
        'mean corrections exclude the initial substitution. Times for private strip '
        'setup, inverse applications and operator products are included in the totals above.','',
        '| Sweep | Width kept | Columns | First defect | Max | Mean | Setup s | Inverse s | Products s |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|---:|',*work,'',
        '## Decision','',
        'On the in-memory sweeps the looser inverse reduced total time at both frequencies. '
        'It took additional products, increased peak memory and lost time with a packed '
        'operator on disk. Shortening the factors alone cannot predict the cost of '
        'solving many directions. Keep the full factor as the default. Test grouping '
        'the projected plane waves before deciding whether to expose this option. '
        'Do not increase the original assembly tolerance on the strength of this test.','',
        '## Warnings and refusals','']
    remarks = []
    for r in trees+rows:
        key = r.get('label') or name(r)
        if r['case']=='refused':
            remarks.append(f"* {key} stopped at {r['seconds']:.2f} s and {r['peak_MiB']:.1f} MiB "
                           f"without fields. {r['reason']}")
        else:
            remarks += [f"* {key}. {a}" for a in r.get('details',{}).get('alerts',[])]
    lines += remarks or ['No alerts recorded.']
    lines += ['','## Repeat','',
        'Generate the sector and control currents from [TREES](TREES.md) and the two '
        'dense controls from [INVERSE](INVERSE.md). To rescore the committed fields, '
        'use only the last command.','',
        '~~~bash','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4','(']
    for r in trees:
        path,tag = r['path'],r['label']
        if 'inverse_tolerance' in r:
            cmd = f"checks.defect_trial {r['inverse_tolerance']:g} --sector {path} --tag {tag}"
        else:
            cmd = f"checks.tree_replay {path} ldl --label {tag}"
        lines.append('  python -m '+cmd+' || exit')
    lines += [') >'+str(TREES),'(',*['  '+driver(r)+' || exit' for r in rows],
              ') >'+str(SWEEPS),'python -m checks.defect_report --collect',
              'python -m checks.defect_report','~~~','']
    (ROOT/'DEFECT.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    parser = ArgumentParser()
    parser.add_argument('--collect',action='store_true')
    write(parser.parse_args().collect)
