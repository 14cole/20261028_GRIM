"""Verify the saved field and diagnostics tables, and summarize matched comparisons."""
import json
from pathlib import Path
from statistics import median
import numpy as np
here=Path(__file__).resolve().parent
refs={s:np.load(here/'results'/f'{s}_ref{n}_p3_l0_r0.35_dense_q0.npz') for s,n in [('notch',192),('sheet',1024),('circle',8)]}
def error(v,ref):return float(np.max(abs(v-ref))/np.max(abs(ref)))
summary={}
for family in ('matched','compressed'):
    group={}
    for p in (here/(family+'-a')).glob('*.json'):
        runs=[]
        for rep in ('a','b'):
            f=here/(family+'-'+rep)/p.name
            record=json.loads(f.read_text()); x=np.load(f.with_suffix('.npz'))
            assert record['quality']['passed']
            assert np.array_equal(x['angles'],np.arange(0.,360.,2.))
            fields={}
            for pol in ('TE','TM'):
                assert np.isfinite(x[pol]).all()
                np.testing.assert_array_equal(np.load(p.with_suffix('.npz'))[pol],x[pol])
                fields[pol]=error(x[pol],refs[record['case']][pol])
            info=dict(seconds=record['outer_s'],rss_mib=record['peak_mib'],panels=record['panels'],errors=fields)
            if family=='compressed':
                stats=[]
                for c in record['numeric_metadata']['compressed_factors']:
                    m=c['compressed']
                    stats.append({k:m[k] for k in ('unknowns','interaction_lists','dense_interaction_lists','max_rank','mean_rank','retained_bytes','coefficient_fraction')})
                    stats[-1]['preconditioner_rank']=c['preconditioners'][0]['max_rank']
                info['operators']=stats
            runs.append(info)
        group[p.stem]=dict(runs=runs,median_seconds=median(r['seconds'] for r in runs),median_peak_mib=median(r['rss_mib'] for r in runs))
    summary[family]=group
with open(here/'paired.json','w') as fp:json.dump(summary,fp,indent=2)
for k,v in summary.items():
    print(k)
    for name,row in v.items():print(name,round(row['median_seconds'],3),round(row['median_peak_mib'],1),row['runs'][0]['errors'])
for p in (here/'results').glob('*.npz'):
    with np.load(p) as x:
        assert all(np.isfinite(x[k]).all() for k in x.files)
        assert np.array_equal(x['angles'],np.arange(0.,360.,2.))
print('All successful arrays have 180 finite directions; repeated arrays matched exactly.')
