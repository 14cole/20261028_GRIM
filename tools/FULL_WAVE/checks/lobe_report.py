"""Compare full and repeated angular sectors on exactly the same fitted triangles."""
from argparse import ArgumentParser
from pathlib import Path

import numpy as np

from .metrics import score
from .rocket_report import read


ROOT = Path('results')


def values(row):
    return np.array(row['field'],float).view(complex)


def write(complete):
    series = {'lobes_mini':6}
    if complete:
        series['lobes_full'] = 21
    groups = {k:read(ROOT/(k+'.jsonl')) for k in series}
    assert all(len(v)==series[k] for k,v in groups.items())
    rows = sum(groups.values(),[])
    cpu, = {r['cpu'] for r in rows}
    assert all(r['system']=='linux' for r in rows)
    control = {r['label']:r for r in rows if r['method']=='dense'}
    assert len(rows)==3*len(control)
    lines = ['# Rotations on noncircular bodies','',
        f'Linux x64 on {cpu}, four-core quota. Each trial has a fresh process. '
        'The 36 mm cases ran on one lower-priority worker during a separate benchmark. '
        'The 17 mm tests use four native and BLAS workers and shared the quota with '
        'lower-priority inputs and checks. Time covers mesh discovery, '
        'replication, incident testing, matrix, factors, substitution, residuals and far fields. '
        'Peak process MiB also includes control I/O and any extra covariance test.','',
        'Tilt and displace a [polygon with repeated teeth](../checks/lobes.py). The '
        'coordinate transform recovers a principal axis. Opposite diagonals in planar '
        'CAD quads can break exact permutation of original triangles. Infer a candidate '
        'order from surface moments. Check each generating motion against labeled facets '
        'and remesh one wedge. Recover a complete verification mesh by reflecting the '
        'wedge and rotating the result.','',
        'The first number in each label gives the rotation order. PEC and loaded '
        'denote closed, tapered solids. The loaded wall has 81 + 44j Ω. '
        'The open sheet has 37 − 12j Ω. The last number is the edge target in meters. '
        'Use k = 24 rad/m. The sweep has 60 arbitrary directions in local coordinates '
        'and four complex amplitudes at each. These are changes relative to a dense solve '
        'of the same discrete equations. They do not establish absolute accuracy.','',
        '## Sensitivity to welding','',
        'The symmetry planes meet at an axis. With **raw** welding, merging near-equal '
        'vertices can leave a point just off that axis. On a pair of coplanar '
        'triangles a projected edge can then cross the threshold for splitting a near '
        'integral on one copy of the triangle only. Average each vertex over the inverse '
        'images of its entire orbit and check the action again. To test the impact, '
        'assemble the unreduced matrix separately and rotate all rows and columns one '
        'step. Count entry changes above 1e−11 and divide the Frobenius norm of the '
        'matrix change by the original norm.','',
        '| Job | Entries | Max entry | Relative norm | Shared field change m |',
        '|:---|---:|---:|---:|---:|']
    for r in groups['lobes_mini']:
        if r['method']=='paired':
            c = control[r['label']]
            lines.append(f"| {r['label']} | {c['over']} | {c['matrix_max']:.5g} | "
                         f"{c['relative']:.5g} | {r['field_max_m']:.5g} |")
    lines += ['','## All directions and channels','',
        'Dense solves the entire matrix. Cyclic factors a Fourier block per angular order. '
        'Paired uses a verified reflection to share factors between opposite orders. '
        'Timing includes the check of every pair of Fourier matrices. MB counts LU and pivot '
        'storage. Δx gives the maximum complex current change relative to the largest '
        'reference current. Split field scores at −40 dB relative to the joint peak. '
        'The modal residual is for the reduced equations before reconstructing physical '
        'currents. It can miss the full matrix defect above.','',
        '| Test | Mode | DOF | Workers | s | MiB | Assembly s | Factor s | Solve s | LU | MB | Residual | Δx | Band dB | Weak dB | Max ΔF m |',
        '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in rows:
        c = control[r['label']]
        x,y = values(r),values(c)
        assert x.shape==y.shape==(60,4)
        assert r['dof']==c['dof'] and r['threads']==c['threads']
        for k,v in score(x,y).items():
            np.testing.assert_allclose(v,r[k],atol=1.e-14)
        np.testing.assert_allclose(r['field_max_m'],abs(x-y).max())
        lines.append(f"| {r['label']} | {r['method']} | {r['dof']:,} | {r['threads']} | "
                     f"{r['wall_s']:.3f} | {r['peak_MiB']:.1f} | {r['assembly_s']:.3f} | "
                     f"{r['factor_s']:.4f} | {r['solve_s']:.4f} | {r['factors']} | "
                     f"{r['bytes']/1.e6:.3f} | {r['residual']:.3g} | {r['current_change']:.3g} | "
                     f"{r['worst_dB']:.3g} | {r['weak_worst_dB']:.3g} | {r['field_max_m']:.3g} |")
    lines += ['','## Reproduce','',
              'Retained fields in '+', '.join(f'[{k}]({k}.jsonl)' for k in series)+'.','',
              '~~~bash','mkdir -p scratch']
    for key,records in groups.items():
        n = records[0]['threads']
        lines += [f'export OPENBLAS_NUM_THREADS={n} OMP_NUM_THREADS={n} MKL_NUM_THREADS={n}','(']
        for r in records:
            cmd = ('nice -n 19 ' if n==1 else '')+'python -m checks.lobe_trial '
            lines.append('  '+cmd+f"{r['n']} {r['kind']} {r['method']} --threads {n} --h {r['h']:g}"+
                         ('' if r['restore'] else ' --raw')+' || exit')
        lines += [') >results/'+key+'.jsonl']
    lines += ['python -m checks.lobe_report'+(' --all' if complete else ''),'~~~','']
    (ROOT/'LOBES.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    parser = ArgumentParser()
    parser.add_argument('--all',action='store_true')
    write(parser.parse_args().all)
