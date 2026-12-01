"""Check complete-job outputs, numerical decisions and full before/after costs."""
import argparse,json
from pathlib import Path
from statistics import median
import numpy as np
p=argparse.ArgumentParser()
p.add_argument('survey',type=Path)
a=p.parse_args()
root=Path(__file__).resolve().parent; dest=root/'results'; pols=('TE','TM')
def fields(path):
    with np.load(path) as data:out={k:data[k] for k in data.files}
    assert all(np.iscomplexobj(x) and x.shape==(180,) and np.isfinite(x).all() for x in out.values())
    return out
def er(x,y):return {k:float(max(abs(x[k]-y[k]))/max(abs(y[k]))) for k in pols}
expected=fields(a.survey/'results/b/ref_tri_3_g8.npz')
orig=fields(a.survey/'results/b/ladder_tri_3_1e-3.npz')
rows={}; gold=None;meta0=None
for ff in sorted(dest.glob('*.host.json')):
    method=ff.name.split('-',1)[1].split('.')[0];s=ff.name.removesuffix('.host.json');base=dest/s
    rec=json.loads(base.with_suffix('.json').read_text());cost=json.loads(ff.read_text());m=json.loads(base.with_suffix('.meter.json').read_text())
    assert cost['returncode']==0 and rec['published']
    x=fields(base.with_suffix('.npz'))
    row={k:cost[k] for k in ['wall_s','peak_tree_mib']}
    row.update(discrepancy_vs_archived_native=er(x,expected),condition_seconds=sum(m['postsolve_cond_seconds']))
    if method in ('omit','exact'):
        meta=(rec['guard'],rec['published_level'],[(v['order'],v['depth'],v['panels'],v['unknowns'],v.get('change')) for v in rec['levels']])
        assert meta[1]==1 and list(m['dimensions'])==[1764,1764,3760,3760]
        if gold is None:gold=x;meta0=meta
        assert set(x)==set(orig)==set(gold) and meta==meta0
        assert all(np.array_equal(x[k],gold[k]) for k in x)
        row['vs_archived_prototype_peak']={k:float(max(abs(x[k]-orig[k]))/max(abs(orig[k]))) for k in x}
        assert max(row['vs_archived_prototype_peak'].values())<1e-7
    rows.setdefault(method,[]).append(row)
summary={}
for method,measured in rows.items():
    summary[method]={k:median(v[k] for v in measured) for k in ('wall_s','peak_tree_mib','condition_seconds')}
if 'omit' in rows:
    summary['sensitivity']={'seconds_saved':summary['exact']['wall_s']-summary['omit']['wall_s'],
        'fraction_saved':1-summary['omit']['wall_s']/summary['exact']['wall_s'],
        'omitted_over_shipping_auto':summary['omit']['wall_s']/summary['native_auto']['wall_s'],
        'omitted_over_matched_P3':summary['omit']['wall_s']/summary['native_reference']['wall_s']}
(root/'summary.json').write_text(json.dumps({'rows':rows,'summary':summary},indent=2)+'\n')
print(json.dumps(summary,indent=1))
