"""Rescore all generated artifacts without importing either solver."""
import json
from pathlib import Path
import numpy as np
p = Path(__file__).resolve().parent/'results'
def read(name): return json.loads((p/(name+'.json')).read_text())
def fields(name): return np.load(p/(name+'.npz'))
def delta(x,y):
    return {pol:float(np.max(abs(x[pol]-y[pol]))/np.max(abs(y[pol]))) for pol in ('TE','TM')}
summary={}
for mode in ('main','v1','all'):
    pairs=read(mode+'-pair');batch=read(mode+'-batch')['seconds'][1:]
    row=dict(pairs_returned=sum(r['status']=='completed' for r in pairs),hard_control=read(mode+'-hard')['status'],batch_seconds=[min(batch),float(np.median(batch)),max(batch)])
    if row['pairs_returned']:
        row['max_error_over_allowance']=np.max([r['error_over_allowance'] for r in pairs],axis=0).tolist()
        row['max_reference_spread_over_allowance']=np.max([r['ref_spread_over_allowance'] for r in pairs],axis=0).tolist()
    summary[mode]=row
cost=read('cost');base=fields('0-main')
for mode in ('main','all'):
    recs=[r for r in cost if r['label'].endswith('-'+mode)]
    times=[r['seconds'] for r in recs];mem=[read(r['label'])['rss_MiB'] for r in recs]
    summary[mode]['held_seconds']=[min(times),float(np.median(times)),max(times)]
    summary[mode]['held_rss_MiB']=[min(mem),float(np.median(mem)),max(mem)]
    summary[mode]['max_delta_held_8']=max(max(delta(fields(r['label']),base).values()) for r in recs)
summary['coverage_8']=read('coverage')['pairs_per_call']
if (p/'5ppw-v1.wall').exists():
    ref=np.load(p.parent.parent/'guard'/'results'/'applied-patch-5-8.npz')
    for mode in ('all','v1'):
        label='5ppw-'+mode
        m=read(label);bank=fields(label)
        summary[mode]['held_5']=dict(pairs_per_call=m['pairs_per_call'],wall=float((p/(label+'.wall')).read_text()),rss=m['rss_MiB'],delta_vs_prior=delta(bank,ref),meta=m['metadata'])
    summary['held_5_all_vs_v1']=delta(fields('5ppw-all'),fields('5ppw-v1'))
(p/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=1))
