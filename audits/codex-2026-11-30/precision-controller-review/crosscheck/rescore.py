"""Independently re-score all publication decisions and test an additional max-change guard."""
import json
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np

root=Path(__file__).resolve().parent/'input'
def read(name):return json.loads((root/name).read_text())
sweep=read('sweep_policy.json');jobs=read('scored.json');replay=read('replay_codex.json');graded=read('graded_wrong_routeB.json')
channel_ratios=defaultdict(list);counts=defaultdict(Counter); marginal=defaultdict(list); effects=defaultdict(list); outside=defaultdict(list); cost=[]; numerical=0
with np.load(root/'sweep_policy_fields.npz',allow_pickle=False) as arrays:
    for r in sweep:
        target=r['target'];name=r['fixture'];route=r['route'];key=f'{route} {target:g}';label=f'{name} ppw{r["ppw"]}'
        if not r['published']:
            counts[key]['refused']+=1;continue
        with np.load(root/'references'/f'{name}.npz',allow_pickle=False) as z:
            axis=z['angles_deg']; idx=[np.flatnonzero(np.abs(axis-angle)<1e-11).item() for angle in arrays['angles_deg']]; assert len(idx)==180
            err={}
            for pol in ('TE','TM'):
                field=arrays[f'{name}_w{r["ppw"]}_{target:g}_{route}_{pol}'];ref=z['ref_'+pol][idx];assert field.shape==ref.shape
                err[pol]=float(np.max(np.abs(field-ref))/np.max(np.abs(ref)))
                assert np.isclose(err[pol],r['error'][pol],rtol=1e-11,atol=1e-15),(r,err)
                numerical+=1
        u=r['reference_uncertainty']; verdict='wrong' if any(err[p]-u[p]>target for p in err) else ('correct' if all(err[p]+u[p]<=target for p in err) else 'undecided');assert verdict==r['outcome']
        counts[key][verdict]+=1
        if verdict=='wrong':outside[key].append([name,r['ppw'],max(err.values())/target]);
        change=r['last_change']; channel_ratios[route].extend(err[p]/change[p] for p in err); mc=max(change.values()); worst=max(err.values());marginal[route].append([worst/mc,worst/target,label,target]);
        if mc>0.8*target:effects[key].append(dict(label=label,original=verdict,error_fraction=worst/target,change_fraction=mc/target))
assert numerical+1==len(arrays.files)
for r in jobs:
    if r['study']=='policy' and r['route']=='B':
        s=next(x for x in jobs if x['study']=='policy' and x['route']=='S' and all(x[k]==r[k] for k in ['fixture','encoding','target']))
        cost.append([r['wall_s']/s['wall_s'],r['peak_rss_mib']/s['peak_rss_mib']])
sources=[('sweep',sweep),('fresh', [x for x in jobs if x['study']=='policy']),('wrong_graded',graded),('previous_codex',replay)]
route_b={}
for name,rows in sources:
    included=[x for x in rows if x.get('route','B')=='B'];route_b[name]=dict(attempts=len(included),published=sum(x['published'] for x in included))
print(json.dumps(dict(recomputed_angular_channel_fields=numerical,largest_channelwise_ratio={k:max(v) for k,v in channel_ratios.items()},counts=dict(counts),wrong=outside,additional_refusals_if_max_at_0_8=effects,maximum_error_to_measured_change={r:max(v,key=lambda x:x[0]) for r,v in marginal.items()},max_error_fraction_target={r:max(v,key=lambda x:x[1]) for r,v in marginal.items()},route_b=route_b,median_measured_wall_and_peak_ratios=np.median(cost,axis=0).tolist()),indent=2))
