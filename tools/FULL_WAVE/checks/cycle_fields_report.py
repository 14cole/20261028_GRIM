"""Recheck all free-sheet trials through the automatic public interface."""
from .krylov_report import ROOT,read,field
from .sheet_charges import CASES,LOADS,truth
from .tensor_cases import compare
import csv
import numpy as np


def report():
    rows = read(ROOT/'cycle_fields.jsonl')
    base = read(ROOT/'sheet_fields.jsonl')
    assert len(rows)==len(base)==len(CASES)
    head = rows[0]
    records = []
    misses = []
    for i,((name,x,m),r,b) in enumerate(zip(CASES,rows,base)):
        assert r['case']=='sheet_loop',r.get('reason')
        assert (r['name'],r['ka'],r['minimum'])==(name,x,m)
        assert r['options']['algorithm']=='auto' and r['threads']==1
        assert r['cpu']==head['cpu'] and r['system']=='linux'
        ref = truth(x,LOADS[name],degree=12)
        f = field(r)
        np.testing.assert_allclose(ref,field(r,'truth'),rtol=1.e-11,atol=1.e-13*abs(ref).max())
        s = compare(f,ref,False)
        t = compare(field(b),ref,False)
        for k,v in s.items():
            if k!='misses':
                np.testing.assert_allclose(r['score'][k],v,rtol=1.e-9,atol=1.e-10)
        misses.extend(dict(index=i,**a) for a in s['misses'])
        d = r['detail']
        assert d['dof']==b['detail']['dof']
        cycle = d.get('axis_cycle',{})
        frames = cycle.get('frames',1)
        changed = cycle.get('main_changed',0)+cycle.get('weak_changed',0)
        if changed:
            assert any('rotations' in a for a in d['alerts'])
        if frames==3:
            assert d['algorithm']=='loop_tree' and d['columns']==6
        power = d['power_check']
        mismatch = power.get('relative_sheet_mismatch')
        records.append(dict(i=i,r=r,d=d,s=s,t=t,frames=frames,changed=changed,
                            loss='–' if mismatch is None else f'{mismatch:.4g}'))
    with (ROOT/'cycle_field_misses.csv').open('w',newline='') as f:
        w = csv.DictWriter(f,['index','az','el','channel','weak','dB','delta_m'],lineterminator='\n')
        w.writeheader()
        w.writerows(misses)
    def worst(key):
        return max(v['s'][key] for v in records)
    def failures(key):
        return sum(v[key]['over_3dB']+v[key]['weak_over_3dB'] for v in records)
    lines = [
        '# Automatic low-frequency solution with an axis symmetry check','',
        'Repeat the [resistive sheet comparison](SHEET_CHARGES.md) through',
        '`algorithm=auto`. Use the same standard or deliberately coarse area',
        'settings and compare with the independent sheet jump series. The input',
        'has the threefold symmetry. The production test compares the original',
        'labeled triangles with their cyclic image and also tests the new mesh.',
        'The [orbit trial](AXIS_CYCLE.md) explains the choice of three frames.',
        'A single frame means no extra projections were needed.','',
        f'Over all {len(rows)} trials there were {failures("s")} misses above 3 dB,',
        f'compared with {failures("t")} in the earlier stabilized trials.',
        f'Worst errors are {worst("worst_dB"):.5g} dB through the floor and',
        f'{worst("weak_worst_dB"):.5g} dB below it. These cases helped choose',
        'the correction. Do not count them as independent holdouts.','',
        '## Accuracy and cost','',
        f'Linux x64, {head["cpu"]}, one core, NumPy {head["numpy"]}, SciPy {head["scipy"]}.',
        'Use wall and CPU seconds for the solve including meshing and a passive',
        'power check, and process peak RSS. A four-core sweep was running on',
        'the same host. Small is 0.003 Ω, usual is 85 + 15i Ω and large is',
        '2,000,000 Ω. Score all four channels across 168 bistatic directions.',
        'The percentage counts nonzero samples through −40 dB relative to peak.',
        'The last error column uses weaker samples down to 1e−12 of peak.',
        'See the [signed list above 1 dB](cycle_field_misses.csv).','',
        '| index | load | k₀a | grid | currents | frames | % within 1 dB | worst dB | weak dB | wall s | CPU s | MiB |',
        '|---:|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for v in records:
        r,d,s = v['r'],v['d'],v['s']
        grid = 'coarse' if r['minimum'] else 'standard'
        weak = f'{s["weak_worst_dB"]:.5g}' if s['looks']>s['above_floor'] else '–'
        lines.append(f'| {v["i"]} | {r["name"]} | {r["ka"]} | {grid} | {d["dof"]} | {v["frames"]} | '
                     f'{s["pct_1dB"]:.3f} | {s["worst_dB"]:.5g} | {weak} | '
                     f'{r["wall"]:.2f} | {r["cpu_s"]:.2f} | {r["peak_MiB"]:.1f} |')
    lines += [
        '','## Warnings and checks','',
        'Changed counts sampled directions and channels where the averaged field',
        'differs from the first frame by more than the local complex threshold,',
        'including leakage at a zero. Field is maximum absolute complex error',
        'divided by peak. Loss compares mean current heating with absorption',
        'from the averaged field. Their difference includes the variance of the',
        'radiated fields across frames. At very low frequency optical absorption',
        'can itself lose precision. A dash indicates an unavailable diagnostic.','',
        '| index | algorithm | changed | alerts | residual | field | nulls | leakage m | loss |',
        '|---:|---|---:|---:|---:|---:|---:|---:|---:|']
    for v in records:
        d,s = v['d'],v['s']
        lines.append(f'| {v["i"]} | {d["algorithm"]} | {v["changed"]} | {len(d["alerts"])} | '
                     f'{d["relative_residual"]:.4g} | {s["all_complex_peak"]:.4g} | {s["zeros"]} | '
                     f'{s["max_leakage_m"]:.4g} | {v["loss"]} |')
    lines += ['','## Repeat in Bash from tools/FULL_WAVE','',
              '```bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
              'for i in {0..15}; do','  nice -n 19 python -m checks.sheet_charges "$i" --release --ordinary || exit',
              'done >results/cycle_fields.jsonl','python -m checks.cycle_fields_report','```','']
    (ROOT/'CYCLE_FIELDS.md').write_text('\n'.join(lines),encoding='utf-8')


if __name__=='__main__':
    report()
