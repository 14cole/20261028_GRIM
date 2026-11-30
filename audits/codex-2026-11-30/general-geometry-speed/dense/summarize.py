"""Rescore all fields, diagnostics, exact raw tile checks and compare process timings."""
from pathlib import Path
import json, statistics, numpy as np
ROOT=Path(__file__).resolve().parent
cases=['held','near','uniq3','smoothpec','smoothdiel']
variants=['shipping','unrollv3']
def peakdiff(x,y): return float(np.max(np.abs(x-y))/np.max(np.abs(y)))
summ={}
for case in cases:
    values={name:[] for name in variants}
    with np.load(ROOT/'results'/f'{case}-shipping-1.npz') as f:
        angles=f['angles'];ref={p:f[p] for p in ('TE','TM')}
    np.testing.assert_array_equal(angles,np.arange(0,360,2))
    for name in variants:
        for n in (1,2,3):
            base=ROOT/'results'/f'{case}-{name}-{n}'
            doc=json.loads(base.with_suffix('.json').read_text())
            assert doc['quality_gate']['passed']
            with np.load(base.with_suffix('.npz')) as f:
                np.testing.assert_array_equal(angles,f['angles'])
                err={p:peakdiff(f[p],ref[p]) for p in ('TE','TM')}
                exact=all(np.array_equal(f[p],ref[p]) for p in ('TE','TM'))
            stages=doc['runtime_profile']['stage_seconds']
            values[name].append({'wall_s':doc['wall'],'cpu_s':doc['cpu'],'peak_MiB':doc['rss_mib'],
                                'far_kernel_cpu_s':sum(v['cpu'] for v in doc['far'].values()),
                                'operators_s':stages['operators'],'factorization_s':stages['factorization'],
                                'rhs_stage_s':stages.get('rhs_solve',0.),'condition_s':stages['condition_estimation'],
                                'condition_est_max':doc['condition_est_max'],'residual_norm_max':doc['residual_norm_max'],
                                'TE_error':err['TE'],'TM_error':err['TM'],'bit_identical':exact})
    for key in ['condition_est_max','residual_norm_max']:
        assert all(v[key]==values['shipping'][0][key] for group in values.values() for v in group)
    assert all(v['bit_identical'] for group in values.values() for v in group)
    median={key:{k:statistics.median(v[k] for v in group) for k in ('wall_s','cpu_s','far_kernel_cpu_s','operators_s','factorization_s','rhs_stage_s','condition_s','peak_MiB')} for key,group in values.items()}
    bounds={key:[min(a['wall_s'] for a in group),max(a['wall_s'] for a in group)] for key,group in values.items()}
    summ[case]={'panels':doc['panel_count'],'N':doc['dense_largest_system'],'values':values,'wall_range':bounds,'median':median}
micro=json.loads((ROOT/'results/micro.json').read_text())
assert len(micro)==405 and all(r['exact'] for r in micro)
micromedian={}
for q in sorted({row['q'] for row in micro}):
    micromedian[q]={v:statistics.median(row['cpu'] for row in micro if row['variant']==v and row['q']==q) for v in sorted({row['variant'] for row in micro})}
standard={}
for case in cases:
    rows={}
    allfields={}
    for name in variants:
        base=ROOT/'results'/f'standard-{case}-{name}-1'
        rec=json.loads(base.with_suffix('.json').read_text())
        with np.load(base.with_suffix('.npz')) as d:
            np.testing.assert_array_equal(d['angles'],np.arange(0,360,2))
            allfields[name]={p:d[p] for p in ('TE','TM')}
        assert rec['mesh_convergence_certified'] and rec['quality_gate']['passed']
        rows[name]={k:rec[k] for k in ['wall','cpu','panel_count','polynomial_degree','dense_largest_system','condition_est_max','residual_norm_max']}
        rows[name]['stages']=rec['runtime_profile']['stage_seconds']
    assert all(np.array_equal(allfields[variants[0]][p],allfields[variants[1]][p]) for p in ('TE','TM'))
    assert all(rows[variants[0]][k]==rows[variants[1]][k] for k in ['panel_count','polynomial_degree','dense_largest_system','condition_est_max','residual_norm_max'])
    standard[case]=rows
(ROOT/'summary.json').write_text(json.dumps({'cases':summ,'Standard_Automatic':standard,'raw_tile_medians_s':micromedian,'bit_identical_tile_comparisons':len(micro)},indent=2)+'\n')
for c,rec in summ.items():
    print(c,rec['N'],[(k, round(rec['median'][k]['wall_s'],3),round(rec['median'][k]['far_kernel_cpu_s'],3)) for k in variants],rec['wall_range'])
