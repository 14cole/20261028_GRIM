"""Compare full reciprocal sweeps and all-row sector checks with stored controls."""
from argparse import ArgumentParser
from pathlib import Path
import json

import numpy as np

from .large_pec import collect,load
from .rocket_report import read
from .rocket_suite import detail

ROOT = Path('results')
FIELDS = 'inverse_fields.csv'


def command(r):
    cmd = f"python -m checks.legacy_measure rocket {r['ghz']:g}"
    for k in ('options','model'):
        cmd += f" --{k} '"+json.dumps(r[k],separators=(',',':'))+"'"
    if r.get('save'):
        cmd += ' --save '+r['save']
    if r.get('comparison','unscored')!='unscored':
        cmd += ' --compare '+r['comparison']
    if r['case']=='plan':
        cmd += ' --plan'
    return cmd


def label(r):
    return Path(r['save']).stem.removeprefix('inverse-').replace('-rocket-','-')


def write(files,store):
    plan, = read(ROOT/'dense4plan.jsonl')
    tree, = read(ROOT/'join_production.jsonl')
    base3, = [r for r in read(ROOT/'loaded_dense.jsonl') if r['ghz']==3]
    rows = [base3]+[r for file in files for r in read(file)]
    cpu,threads,platform = tree['cpu'],tree['threads'],tree['system']
    assert all((r['cpu'],r['threads'],r['system'])==(cpu,threads,platform) for r in rows)
    assert all(r['model']['blocks']['*']['impedance']==[100.,15.] for r in rows)
    cases = {label(r):r for r in rows if r['case']=='production'}
    assert len({label(r) for r in rows})==len(rows)
    if store:
        collect(cases,FIELDS)
    h = plan['plans'][0]
    stats = tree['responses']
    out = ['# Testing compressed child solves on complete sweeps','',
           f"{platform.capitalize()} x64 on {cpu} under a four-core quota, {threads} native and BLAS "
           'threads per solve. Use the 100 inch GRIM rocket, the original edge ordering, survey '
           'resolution and 100 + 15j Ω exterior impedance. Use 360 equatorial azimuths. '
           'Each solve starts a new process. Wall time includes remeshing, diagnostics and field '
           'evaluation. MiB reports peak process RSS. Compare VV and HH individually against a '
           'joint reference peak, with weak returns below −40 dB. Report the maximum absolute VH '
           'or HV leakage at these symmetry-plane nulls. See [complex fields](inverse_fields.csv). '
           'These are algebraic comparisons on common meshes. Physical errors remain unknown. '
           'Brief lower-priority report and geometry checks shared the host during the two new '
           '3 GHz trials and the 4 GHz disk LU.','',
           '## Independent checks of the whole sector','',
           f"Replay the stored {tree['n']:,}-current sector with {tree['columns']} excitation columns "
           'from [RESPONSE](RESPONSE.md), now using the implementation with memory checks. '
           'Reapply the original uncompressed diagonals and low-rank strips in double precision, '
           'including every row outside the signed projection. The check cannot identify inaccuracies '
           'in the original strips. Time covers factor and substitution only. Peak is through substitution. '
           'Reaction is the contribution from this sector alone, compared with the earlier control.','',
           '| s | MiB | Projections | Accepted | Solved / offered | Local error | Projection residual | Full residual | Reaction dB | Weak dB |',
           '|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|',
           f"| {tree['method_s']:.2f} | {tree['factor_peak_MiB']:.1f} | {stats['attempts']} | "
           f"{stats['accepted']} | {stats['solved_columns']}/{stats['input_columns']} | "
           f"{stats['maximum_error']:.4g} | {tree['projected']:.4g} | {tree['full_residual']:.4g} | "
           f"{tree['worst_dB']:.5g} | {tree['weak_worst_dB']:.5g} |",'',
           '## Direct controls and sweeps','',
           'At 3 GHz use the [earlier in-memory dense control](RANKS.md), which shared the host. '
           f"At 4 GHz the dense plan estimated {h['estimated_bytes']/1.e9:.2f} GB and "
           f"{h['estimated_seconds']:.2f} s. Planning took {plan['seconds']:.2f} s and "
           f"{plan['peak_MiB']:.1f} MiB with one BLAS thread and four native workers on the same "
           'processor during a separate resin test. The plan produced no fields. To stay below '
           'the memory guard, use double-precision disk LU with direct angles and right sides '
           'for this control. The ordinary dense equation integrates close pairs in their original '
           'order. The symmetric version also averages reciprocal entries, so the differences '
           'can include a small change of quadrature.','',
           'Basic and reduced request a local block tolerance of 3e−5 and a maximum leaf of 2,048. '
           'Reduced enables `compress_joins`. Packed also places the strips in 24-bit component '
           'scratch storage and requests the wave cache. Stress adds a tighter RAM cap. '
           'Compare every run to the direct control at its frequency. The residual column is a '
           'sampled projection for compressed runs. Times and errors of any refused cases are '
           'listed separately.','',
           '| Run | Currents | Wall s | Factor s | MiB | Disk GB | Residual | Worst dB | Weak dB | ΔF / peak | Cross m |',
           '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    refs = {r['ghz']:k for k,r in cases.items() if r['options']['algorithm']=='dense'}
    changes = []
    for key,r in cases.items():
        d = r['details']
        ref = refs[r['ghz']]
        assert d['dof']==cases[ref]['details']['dof']
        x = load(key,FIELDS)
        err = detail(x,load(ref,FIELDS))
        if key!=ref:
            for m in ['worst_dB','weak_worst_dB','relative_complex_peak']:
                np.testing.assert_allclose(r[m],err[m],atol=1.e-11)
        hh = d['hierarchy'] or {}
        io = hh.get('scratch_io',{})
        space = io.get('peak_bytes',d.get('estimated_disk_bytes',0))
        out.append(f"| {key} | {d['dof']:,} | {r['seconds']:.2f} | {d['times'].get('factor',0.):.2f} | "
                   f"{r['peak_MiB']:.1f} | {space/1.e9:.3f} | {d['relative_residual']:.4g} | "
                   f"{err['worst_dB']:.5g} | {err['weak_worst_dB']:.5g} | {err['relative_complex_peak']:.4g} | "
                   f"{abs(x[:,2:]).max():.4g} |")
        if 'responses' in hh:
            base = 'basic-'+str(int(r['ghz']))
            y = load(base,FIELDS)
            changes.append((key,r,detail(x,y),cases[base]))
    out += ['','Disk GB is the planned allowance for disk LU and the actual peak temporary file '
            'for the hierarchical runs. The next table isolates the change from basic at the same '
            'frequency. Offered counts only columns in accepted approximations. Local error is on '
            'the incident panels before inversion. Speed ratio is basic wall divided by run wall.','',
            '| Run | Tried | Accepted | Memory skips | Solved / offered | Max local | Projection s | Lift s | Speed ratio | Worst dB | Weak dB |',
            '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for key,r,err,b in changes:
        z = r['details']['hierarchy']['responses']
        out.append(f"| {key} | {z['attempts']} | {z['accepted']} | {z['memory_skips']} | "
                   f"{z['solved_columns']}/{z['input_columns']} | {z['maximum_error']:.4g} | "
                   f"{z['projection_s']:.2f} | {z['lift_s']:.2f} | {b['seconds']/r['seconds']:.3f} | "
                   f"{err['worst_dB']:.5g} | {err['weak_worst_dB']:.5g} |")
    out += ['','## Warnings and refusals','']
    remarks = []
    for r in rows:
        if r['case']=='refused':
            remarks.append(f"* {label(r)} stopped after {r['seconds']:.2f} s and "
                           f"{r['peak_MiB']:.1f} MiB, without fields. {r['reason']}")
        else:
            remarks.extend(f"* {label(r)}. {a}" for a in r['details']['alerts'])
    out += remarks or ['No alerts recorded.']
    out += ['','## Reproduce','',
            'In tools/FULL_WAVE generate the frozen sector and its `current` control using '
            '[RESPONSE](RESPONSE.md). For a rescore from the stored data just run the final '
            'command omitting `--collect`.','',
            '~~~bash','mkdir -p scratch','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4',
            'python -m checks.tree_replay scratch/tree4.npz responses --label delivered >results/join_production.jsonl',
            'OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 '+command(plan)+' >results/dense4plan.jsonl',
            command(base3)+' >/dev/null']
    for file in files:
        out += ['(']+['  '+command(r)+' || exit' for r in read(file)]+[') >'+file]
    out += ['python -m checks.inverse_report --collect '+' '.join(files),'~~~','']
    (ROOT/'INVERSE.md').write_text('\n'.join(out),encoding='utf8')


if __name__=='__main__':
    parser = ArgumentParser()
    parser.add_argument('--collect',action='store_true',dest='store')
    parser.add_argument('files',nargs='+')
    write(**vars(parser.parse_args()))
