"""Verify fields before and after averaging exact isometries on a remeshed sphere."""
import csv
import numpy as np

from fullwave.refinement import MAIN,WEAK,compare_samples
from .cycle_sweeps import TRIALS,GROUPS,group
from .krylov_report import ROOT,read,field
from .sheet_charges import LOADS,CASES,truth
from .tensor_cases import compare


def audit():
    runs = read(ROOT/'cycle_pilot.jsonl')
    old = read(ROOT/'sheet_fields.jsonl')
    assert [r['index'] for r in runs]==TRIALS
    rotations = np.array(list(group()))
    for n in GROUPS:
        members = set(tuple(m.ravel()) for m in rotations[:n])
        assert len(members)==n
        assert all(tuple((m@p).ravel()) in members for m in rotations[:n] for p in rotations[:n])
    diff = []
    for r in runs:
        name,x,m = CASES[r['index']]
        assert r['name']==name and r['ka']==x and r['minimum']==m
        assert r['cpu']==runs[0]['cpu'] and r['threads']==1 and r['system']=='linux'
        assert r['case']=='axis_cycle'
        base = old[r['index']]
        assert base['detail']['dof']==r['detail']['dof']
        ref = truth(x,LOADS[name])
        np.testing.assert_allclose(ref,field(r,'truth'),atol=1.e-13*abs(ref).max(),rtol=1.e-12)
        assert [q['order'] for q in r['records']]==list(GROUPS)
        f = field(r['records'][0])
        g = field(base)
        assert f.shape==g.shape==ref.shape
        r['repeat'] = abs(f-g).max()/abs(ref).max()
        assert r['repeat']<1.e-10
        finite = abs(ref)>abs(ref).max()*1.e-12
        miss = finite & (abs(compare_samples(f,ref,reference=True).db)>3.)
        r['bad'] = miss.sum()
        for q in r['records']:
            v = field(q)
            s = compare(v,ref,False)
            for k,b in s.items():
                if k!='misses':
                    np.testing.assert_allclose(b,q['score'][k],rtol=1.e-10,atol=1.e-10)
            a = compare_samples(v,f)
            flag = a.relative>np.where(a.main,MAIN,WEAK)
            q['quiet'] = (miss&~flag).sum()
            q['other'] = (finite&~miss&flag).sum()
            diff.extend(dict(index=r['index'],order=q['order'],**w) for w in s['misses'])
    with (ROOT/'cycle_misses.csv').open('w',newline='') as f:
        w = csv.DictWriter(f,['index','order','az','el','channel','weak','dB','delta_m'],lineterminator='\n')
        w.writeheader()
        w.writerows(diff)
    return runs


def report():
    runs = audit()
    head = runs[0]
    lines = ['# Retaining an input symmetry in weak returns','',
             'At an azimuth offset of 90°, the leading electric dipole of an',
             'isotropic sphere makes no HH return. The smaller magnetic and',
             'higher moments can still produce measurable fields. A slight',
             'directional bias in a new mesh can mask them. The',
             '[dissipative sheet trials](SHEET_CHARGES.md) include this failure.',
             'These are selected cases from that experiment, with the same',
             'material, geometry, mesher and bistatic sampling.','',
             'Each isometry belongs to the original labeled geometry. Rotate both',
             'look and polarization on transmission and reception around the center,',
             'restore the origin phase and average the complex reaction matrices.',
             'Keep the same discretized operator and factors. Order 1 is unchanged.',
             'Order 3 cycles the coordinate axes. Order 12 also includes even sign',
             'changes, and order 24 includes all signs. The set at each order is',
             'closed under composition. The maximum change at order 1 compared',
             f'with the archived solve is {max(r["repeat"] for r in runs):.4g} of peak.','',
             '## Entire pilot runs','',
             f'Linux x64, {head["cpu"]}, one core, NumPy {head["numpy"]}, SciPy {head["scipy"]}.',
             'Each row is a separate, low-priority process on a shared host. All rows',
             'include meshing, assembly and solves for both incident polarizations',
             'in all 24 frames. The last columns show the cumulative time to test',
             'receive directions through each order. These timings exclude optical',
             'checks. See the group comparison below for errors at every order.','',
             '| index | load | k₀a | currents | wall s | CPU s | peak MiB | before receive s | receive wall s | receive CPU s |',
             '|---:|---|---:|---:|---:|---:|---:|---:|---|---|']
    for r in runs:
        wall = ' / '.join(f'{q["test_s"]:.3f}' for q in r['records'])
        cpu = ' / '.join(f'{q["test_cpu_s"]:.3f}' for q in r['records'])
        lines.append(f'| {r["index"]} | {r["name"]} | {r["ka"]} | {r["detail"]["dof"]} | '
                     f'{r["wall"]:.3f} | {r["cpu_s"]:.3f} | {r["peak_MiB"]:.1f} | '
                     f'{r["solve_s"]:.3f} | {wall} | {cpu} |')
    lines += [
        '','## Errors against the sheet series','',
        'Split the nonzero analytic samples at −40 dB relative to peak. Exclude',
        'numerical zeros below 1e−12 of peak, reporting the largest absolute',
        'leakage there instead. The field column is max |ΔF| divided by peak.',
        'Miss counts are above 3 dB. Use [the per-look list](cycle_misses.csv)',
        'for all signed differences above 1 dB in absolute value. A dash means',
        'there were no nonzero weak returns.','',
        'For a possible warning, compare the complex averages with the original',
        'directions at the same 1 and 3 dB relative thresholds as the grid test.',
        'Quiet counts original misses left unflagged. Other counts flags on the',
        'remaining nonzero samples, including changes in phase. A large change',
        'here indicates numerical sensitivity, even if the average is better.','',
        '| index | order | % within 1 dB above floor | worst dB | weak dB | misses | field | leakage m | quiet | other |',
        '|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in runs:
        for q in r['records']:
            s = q['score']
            weak = f'{s["weak_worst_dB"]:.5g}' if s['looks']>s['above_floor'] else '–'
            lines.append(f'| {r["index"]} | {q["order"]} | {s["pct_1dB"]:.3f} | {s["worst_dB"]:.5g} | '
                         f'{weak} | {s["over_3dB"]}/{s["weak_over_3dB"]} | {s["all_complex_peak"]:.4g} | '
                         f'{s["max_leakage_m"]:.4g} | {q["quiet"]} | {q["other"]} |')
    lines += ['','## Repeat from tools/FULL_WAVE','',
              '```sh','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
              'for i in '+' '.join(map(str,TRIALS))+'; do',
              '  nice -n 19 python -m checks.cycle_sweeps "$i" || exit',
              'done >results/cycle_pilot.jsonl','python -m checks.cycle_sweeps_report','```','']
    (ROOT/'AXIS_CYCLE.md').write_text('\n'.join(lines),encoding='utf-8')


if __name__=='__main__':
    report()
