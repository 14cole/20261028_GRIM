"""Reconstruct all field comparisons with exact phase and the public both-channel convention."""
import json
from pathlib import Path

import numpy as np
from common import ANG, HERE, exact, error

POLS=('TE','TM')

def load(path):
    with np.load(path,allow_pickle=False) as z:
        d={k:z[k] for k in z.files}
    assert np.array_equal(d['angles'],ANG)
    assert all(np.isfinite(x).all() for x in d.values())
    return d

def score():
    rows={}; confirmations={}; oracles={}
    for folder in ['results','supplement','bracket','full_h','independent-p3']:
        for fp in sorted((HERE/folder).glob('*.json')):
            d=json.loads(fp.read_text());z=load(fp.with_suffix('.npz'));sh=d['shape'];n=d['facets'];t=d['policy']['complex_max_limit']
            paths=sorted((HERE/'references').glob(f'n{n}_*.npz'))
            rs={p.stem:load(p) for p in paths}; primary=max(paths,key=lambda p:(int(p.stem.split('_d')[1].split('_')[0]),int(p.stem.split('_q')[1])))
            truth=rs[primary.stem]; secondary=rs[f'n{n}_p5_d1_q36'] if 'd2_' in primary.stem else rs[f'n{n}_p6_d0_q30']
            g=d.get('gate') or {};ok=d.get('success'); history=d['history']; last= '' if ok else f'level{len(history)-1}_'
            result=dict(status='returned' if ok else 'refused',certified=d.get('certified',False),target=t,panels=[h['panels'] for h in history],orders=[h.get('order') for h in history],p1_pair_delta=g.get('complex_max_normalized'),reported_estimate=g.get('estimated_published_complex_max_normalized'),reason=d.get('exception'),wall=d['wall'],peak_mib=d['peak_mib'],oracle=primary.stem,scope='published' if ok else 'refused final candidate',channels={})
            for pol in POLS:
                q=sh+'_'+pol; f=z[last+pol]; series=exact(sh,pol,36); field=truth[q];ref_drift=error(secondary[q],field)
                np.testing.assert_allclose(truth[q+'_circle'],series,rtol=1e-13,atol=1e-13)
                ch=dict(versus_polygon=error(f,field),versus_smooth_circle=error(f,series),polygon_versus_smooth_circle=error(field,series),last_oracle_change=ref_drift,versus_all_oracles={key:error(f,arr[q]) for key,arr in rs.items()})
                if len(history)>1:ch['last_pair_delta_over_fine_peak']=error(z['level0_'+pol],f)
                result['channels'][pol]=ch
            result['outside_with_reference_margin']=bool(ok and result['certified'] and any(ch['versus_polygon']>t+ch['last_oracle_change'] for ch in result['channels'].values()))
            rows[f'{folder}/{fp.stem}']=result
            cf=HERE/'confirmation'/(fp.stem+'.json')
            if cf.exists():
                w=load(cf.with_suffix('.npz')); s=json.loads(cf.read_text());c={}
                for pol in POLS:
                    assert np.array_equal(w['p1_'+pol],z[pol]);ref=truth[sh+'_'+pol]
                    c[pol]={f'p{k}_true':error(w[f'p{k}_{pol}'],ref) for k in [1,2,3]}
                    for p,k in [(1,2),(1,3),(2,3)]:c[pol][f'change_p{p}_p{k}']=error(w[f'p{p}_{pol}'],w[f'p{k}_{pol}'])
                confirmations[fp.stem]=dict(channels=c,timing={k:s[k] for k in ('base_replay_s','p2_seconds','p3_seconds','whole_s','peak_mib')},panel_lengths_and_counts=[x.tolist() for x in np.unique(np.linalg.norm(w['panel_endpoints'][:,1]-w['panel_endpoints'][:,0],axis=1).round(11),return_counts=True)])
            for pol in POLS:
                q=sh+'_'+pol
                oracles[f'{q}_{n}']={path.stem:dict(versus_finest=error(arr[q],truth[q]),versus_exact_circle=error(arr[q],truth[q+'_circle']),residual=json.loads(path.with_suffix('.json').read_text())[q]['resid']) for path in paths for arr in [rs[path.stem]]}
    return dict(rows=rows,confirmations=confirmations,oracles=oracles)

if __name__=='__main__':
    summary=score();print(json.dumps(summary,indent=2))
