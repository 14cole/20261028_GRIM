"""Compare measured numerical work and fields before pricing the research wrappers."""
from itertools import product
from pathlib import Path
from statistics import median
import argparse,json
import numpy as np

root=Path(__file__).resolve().parent
ap=argparse.ArgumentParser()
ap.add_argument('--results',type=Path,default=root/'results')
ap.add_argument('--claude',type=Path,default=root.parent/'claude/audits/claude-2026-12-01/sparse-assembly')
ap.add_argument('--output',type=Path,default=root/'summary.json')
args=ap.parse_args()
def read(path):return json.loads(path.read_text())
def fields(path):
    with np.load(path) as x:
        a=np.asarray([x[p] for p in ('TE','TM')])
        assert a.shape==(2,180) and np.isfinite(a).all() and np.iscomplexobj(a)
        return a

def delta(a,b):
    return (np.max(abs(a-b),axis=1)/np.max(abs(b),axis=1)).tolist()

table={}; group={}; allfields={}
for f in sorted(args.results.glob('*.tree.json')):
    stem=f.name.removesuffix('.tree.json')
    i,m,c=stem.split('-')
    r=read(args.results/(stem+'.json')); t=read(f)
    assert r['ok'] and r['backend']=='cpu_hmatrix' and r['degree']==1 and r['unknowns']==7014 and t['exit']==0
    assert len(r['compressed'])==2
    a=fields(args.results/(stem+'.npz'))
    rec=dict(cost=t,unknowns=r['unknowns'],panels=r['panels'],degree=r['degree'],backend=r['backend'],gate=[x['scaled_sampled_row_error'] for x in r['compressed']],
        sampled_unscaled=[x['sampled_row_error'] for x in r['compressed']],residual=r['residual'],
        sample_rows=[x['sampled_rows'] for x in r['compressed']],
        logical_entries=[x['geometry_coefficients'] for x in r['compressed']],native_queries=[x['geometry_queries'] for x in r['compressed']],
        dense_lists=[x['dense_interaction_lists'] for x in r['compressed']],low_rank_lists=[x['interaction_lists'] for x in r['compressed']],
        retained_bytes=[x['retained_bytes'] for x in r['compressed']], has_hmatrix_fallback=any('hmatrix_fallback' in x for x in r['compressed']),
        rebuilt=([len(y.get('fallback_lists',[])) for y in r['assemblies']] if m=='nested' else None),
        stage_seconds=r['stage_seconds'], delta_vs_four_threads=delta(a,fields(args.claude/'results'/('time_mixed12_'+m+'_1.npz'))))
    if c=='on':
        rec['timed_helpers']=read(args.results/(stem+'.helpers.json'))
    assert not rec['has_hmatrix_fallback']
    table[stem]=rec;allfields[stem]=a;group.setdefault((m,c),[]).append(stem)
assert len(table)==6
summary={}
for m in ('shipping','nested'):
    raw=group[m,'off']; counted=group[m,'on']; comparator=raw[0]
    diffs=[]
    for key in raw+counted:
        for attr in ('logical_entries','native_queries','dense_lists','low_rank_lists','sample_rows','retained_bytes','rebuilt'):
            assert table[comparator][attr]==table[key][attr], (key,attr)
        diffs.append(delta(allfields[key],allfields[comparator]))
    summary[m]=dict(max_field_difference_within_trials=np.max(diffs,axis=0).tolist(),same_logical_work_and_fallbacks=True,
        max_field_difference_vs_archived_4t=np.max([table[k]['delta_vs_four_threads'] for k in raw+counted],axis=0).tolist())
    for c in ('off','on'):
        seq=group[m,c]
        summary[m][c]={metric:dict(median=median([table[i]['cost'][metric] for i in seq]),all=[table[i]['cost'][metric] for i in seq])
            for metric in ('wall_s','cpu_s','rss_mib')}
    summary[m]['observed_counted_to_raw']={metric:summary[m]['on'][metric]['median']/summary[m]['off'][metric]['median']
        for metric in ('wall_s','cpu_s','rss_mib')}
summary['fraction_shorter_nested_by_mode']={c:{metric:1-summary['nested'][c][metric]['median']/summary['shipping'][c][metric]['median']
    for metric in ('wall_s','cpu_s')} for c in ('off','on')}
summary['max_builder_diff']=np.max([delta(allfields[n],allfields[s]) for s,n in product(group['shipping','off'],group['nested','off'])],axis=0).tolist()
args.output.write_text(json.dumps(dict(table=table,summary=summary),indent=2,allow_nan=False)+'\n')
print(json.dumps(summary,indent=2))
