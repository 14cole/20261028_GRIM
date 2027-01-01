"""Inspect every cell fraction benchmark, including missing and partial cells."""
from pathlib import Path
from statistics import median

from .cell_measure import CASES,ORDERS,problem
from .rocket_report import read

ROOT = Path('results')


def write():
    rows = read(ROOT/'cell_samples.jsonl')+read(ROOT/'cell_exact.jsonl')
    assert [(r['name'],r['order']) for r in rows]==[(name,n) for n in ORDERS+[0] for name in CASES]
    cpu, = {r['cpu'] for r in rows}
    size, = {r['size'] for r in rows}
    repeat, = {r['repeat'] for r in rows}
    assert all(r['system']=='linux' and r['case']=='fill' and r['threads']==1 for r in rows)
    data = {(r['name'],r['order']):r for r in rows}
    lines = ['# Fractions of Cartesian cells occupied by each material','',
        'Compare the earlier transverse sampling with direct integration of clipped '
        'planar triangles. On shared faces the earlier routine could accept different '
        'transverse orders for neighboring materials. The sum could exceed one even '
        'for a valid interface. These tests measure the geometry integration before '
        'any material homogenization or field solve.','',
        f'Linux x64 on {cpu} with a four-core quota. Each row uses one worker in a fresh '
        'low-priority process with other simultaneous jobs. Time the complete geometry '
        'fraction kernel, including the Python to native interface. Give median wall '
        f'seconds over {repeat} calls, total CPU seconds for those calls and reproducibility '
        'checks, and peak process RSS. Contention changes the wall times.','',
        f'Use a cube of {size} cells per side. Block and partial have an analytic '
        'intersection volume in each cell, with partial extending past both ends of the '
        'grid. Post subtracts an interior opening. Simplex has three unequal intercepts. '
        'Tetra permutes its axes. Integrate the positive-part cubic by inclusion and exclusion '
        'at all cell corners after clamping to the lower simplex planes. For shell, '
        'check only the total signed volume of the closed sphere tessellation.','',
        'Order counts transverse midpoints along each axis. Exact integrates linear '
        'height over clipped polygons in double precision. Relative total is the signed '
        'volume discrepancy divided by the control volume. L1 divides the sum of absolute '
        'cell differences by that same volume. Maximum is the largest absolute fraction '
        'error. Missing counts cells occupied by more than 1e−8 of a cell but computed '
        'at or below 1e−10. A low total error alone can hide missing cells.','',
        '| Case | Faces | Order | Median s | CPU s | MiB | Relative total | L1 | Maximum | Missing |',
        '|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|']
    for name in CASES:
        t,_,_,vol = problem(name,size)
        for order in ORDERS+[0]:
            r = data[name,order]
            assert r['triangles']==len(t) and abs(r['volume']/vol-1.)<1.e-10
            if order==0:
                assert abs(r['relative'])<1.e-11 and r.get('maximum',0.)<1.e-10
                assert not r.get('missing',0)
            err = (f"{r['total_error']:.5g} | {r['maximum']:.5g} | {r['missing']}"
                   if 'maximum' in r else '— | — | —')
            lines.append(f"| {name} | {len(t)} | {order or 'Exact'} | {median(r['trials']):.6f} | "
                         f"{r['cpu_s']:.5f} | {r['peak_MiB']:.1f} | {r['relative']:.5g} | {err} |")
    lines += ['','## Repeat','',
        'Use [the original rule](../checks/cell_samples.py) for historical samples and '
        'the packaged library for exact rows. See the [unit tests](../checks/test_cells.py) '
        'for permutation and subdivision checks.','',
        '~~~sh','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1']
    for path,orders in [('samples',ORDERS),('exact',[0])]:
        lines += ['for sample in '+' '.join(map(str,orders))+'; do',
                  '  for case in '+' '.join(CASES)+'; do',
                  '    nice -n 19 python -m checks.cell_measure "$case" "$sample" || exit',
                  '  done',f'done >results/cell_{path}.jsonl']
    lines += ['python -m unittest checks.test_cells','python -m checks.clip_report','~~~','']
    (ROOT/'CELL_FLUX.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    write()
