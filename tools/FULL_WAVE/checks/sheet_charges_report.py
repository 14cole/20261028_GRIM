"""Rescore low-frequency free sheets with an independent spherical solution."""
import csv
import numpy as np

from .krylov_report import ROOT,read,field
from .sheet_charges import LOADS,CASES,truth
from .tensor_cases import compare


def load():
    raw = read(ROOT/'sheet_controls.jsonl')
    runs = read(ROOT/'sheet_fields.jsonl')
    direct = [0,1,4,5,8,9]
    key = lambda r:(r['name'],r['ka'],r['minimum'])
    assert [key(r) for r in raw]==[CASES[j] for j in direct]
    assert [key(r) for r in runs]==CASES
    controls = {key(r):r for r in raw}
    misses = []
    for group,rows in [('direct',raw),('stabilized',runs)]:
        for r in rows:
            assert r['threads']==1 and r['system']=='linux' and r['cpu']==raw[0]['cpu']
            assert r['case']=='sheet_loop',r.get('reason')
            r['basis'] = group
            name,x,m = key(r)
            assert complex(*r['ohms'])==LOADS[name]
            ref = truth(x,LOADS[name])
            np.testing.assert_allclose(ref,field(r,'truth'),rtol=1.e-12,atol=abs(ref).max()*1.e-13)
            control = truth(x,LOADS[name],degree=12)
            r['series_change'] = abs(ref-control).max()/abs(ref).max()
            assert r['series_change']<1.e-11
            assert ref.shape==field(r).shape==(168,4)
            s = compare(field(r),ref,False)
            for k,v in s.items():
                if k!='misses':
                    np.testing.assert_allclose(v,r['score'][k],rtol=1.e-10,atol=1.e-12)
            misses.extend(dict(basis=group,name=name,ka=x,minimum=m,**row) for row in s['misses'])
            d = r['detail']
            assert (d['algorithm']=='loop_tree')==(group=='stabilized')
            if group=='stabilized' and key(r) in controls:
                q = controls[key(r)]
                assert d['dof']==q['detail']['dof']
                r['difference'] = abs(field(r)-field(q)).max()/abs(ref).max()
    with (ROOT/'sheet_charge_misses.csv').open('w',newline='') as f:
        writer = csv.DictWriter(f,['basis','name','ka','minimum','az','el','channel','weak','dB','delta_m'],
                                lineterminator='\n')
        writer.writeheader()
        writer.writerows(misses)
    return raw,runs


def dec(v):
    return f'{v:.4g}' if v is not None else '–'


def report():
    raw,runs = load()
    rows = raw+runs
    fixed = [r for r in runs if r['minimum']!=0]
    regular = [r for r in runs if r['minimum']==0]
    changes = max(r.get('difference',0.) for r in runs)
    hd = rows[0]
    lines = ['# Dissipative free sheets at low frequency','',
             'A resistive spherical sheet in air allows transmission. Use the',
             '[sheet jump series](SHEET_LIMIT.md) with the origin phase of the',
             'translated mesh. Four polarizations and 168 receive directions for',
             'a fixed transmitter at 23° azimuth and 17° elevation. Increasing',
             'the series from degree 8 to 12 changes the field by at most',
             f'{max(r["series_change"] for r in rows):.4g} of its peak.','',
             'Loads are in Ω per square. The direct controls use the ordinary',
             'electric equation where the solver permits it. The stabilized',
             'runs force `loop_tree` in that overlap and use `auto` below it.',
             'All runs request a passive energy check. For the repeated cases,',
             'the largest direct versus stabilized difference, normalized by',
             f'the analytic peak, is {changes:.4g}. Both share the same mesh.','',
             '| load | R | X |','|---|---:|---:|']
    for name,z in LOADS.items():
        lines.append(f'| {name} | {z.real:g} | {z.imag:g} |')
    lines += ['','## Accuracy and cost','',
              f'Linux x64, {hd["cpu"]}, one core, NumPy {hd["numpy"]}, SciPy {hd["scipy"]}.',
              'Run each case in a new process at low priority alongside a large sweep.',
              'Use elapsed and CPU seconds for the public solve including meshing,',
              'and peak process RSS. Coarse asks for a minimum of 300. Default',
              'uses the standard area minimum. Split nonzero samples at 40 dB below',
              'the analytic peak. The percentage applies to the first group.',
              'A dash denotes an empty group. Nulls below 1e−12 of peak are',
              'reported separately. [All signed misses over 1 dB](sheet_charge_misses.csv).','',
              '| basis | grid | load | k₀a | currents | samples | % within 1 dB | worst dB | over 3 dB | wall s | CPU s | MiB |',
              '|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in rows:
        d,s = r['detail'],r['score']
        n = s['above_floor']
        w = s['looks']-n
        table = 'coarse' if r['minimum'] else 'default'
        weak = dec(s['weak_worst_dB']) if w else '–'
        lines.append(f'| {r["basis"]} | {table} | {r["name"]} | {r["ka"]} | {d["dof"]} | {n}/{w} | '
                     f'{s["pct_1dB"]:.2f} | {dec(s["worst_dB"])}/{weak} | '
                     f'{s["over_3dB"]}/{s["weak_over_3dB"]} | {r["wall"]:.3f} | {r["cpu_s"]:.3f} | '
                     f'{r["peak_MiB"]:.1f} |')
    lines.extend(['','## Power and conditioning','',
                  'Field is the largest absolute complex error divided by the peak.',
                  'Residual uses each system’s own units. Power is the largest',
                  'passivity violation divided by the total power scale. Loss is',
                  'the disagreement between current heating and extinction minus',
                  'radiation. Dipole measures the relative difference between leading',
                  'electric and magnetic radiation moments and integrated power.',
                  'These tests cannot establish accuracy of weak looks. Check optical',
                  'cancellation warnings in the JSON lines even when passivity holds.','',
                  '| basis | load | k₀a | currents | field | residual | power | loss | dipole | nulls | leakage m | alerts |',
                  '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|'])
    for r in rows:
        d,s = r['detail'],r['score']
        p = d['power_check']
        lines.append(f'| {r["basis"]} | {r["name"]} | {r["ka"]} | {d["dof"]} | '
                     f'{dec(s["all_complex_peak"])} | {dec(d["relative_residual"])} | '
                     f'{dec(p["relative_violation"])} | {dec(p.get("relative_sheet_mismatch"))} | '
                     f'{dec(d.get("dipole_check",{}).get("relative_change"))} | {s["zeros"]} | '
                     f'{dec(s["max_leakage_m"])} | {len(d["alerts"])} |')
    for name,subset in [('coarse',fixed),('default',regular)]:
        cards = [r['score'] for r in subset]
        lines += ['',f'The {name} stabilized subset has {sum(s["over_3dB"] for s in cards)} misses',
                  f'over 3 dB through the floor and {sum(s["weak_over_3dB"] for s in cards)} below it.',
                  f'Worst errors are {dec(max(s["worst_dB"] for s in cards))} and '
                  f'{dec(max(s["weak_worst_dB"] for s in cards))} dB, respectively.']
    lines += ['','## Repeat with Bash in tools/FULL_WAVE','',
              '```bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
              'for i in 0 1 4 5 8 9; do',
              '  nice -n 19 python -m checks.sheet_charges "$i" --ordinary || exit',
              'done >results/sheet_controls.jsonl','for i in {0..15}; do',
              '  nice -n 19 python -m checks.sheet_charges "$i" || exit',
              'done >results/sheet_fields.jsonl','python -m checks.sheet_charges_report','```','']
    (ROOT/'SHEET_CHARGES.md').write_text('\n'.join(lines),encoding='utf-8')


if __name__=='__main__':
    report()
