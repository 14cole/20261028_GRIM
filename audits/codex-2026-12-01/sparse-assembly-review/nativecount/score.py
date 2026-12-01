"""Contrast the support proxy with measurements at native mask and near-dispatch boundaries."""
import argparse
import json
from pathlib import Path
import numpy as np

here=Path(__file__).resolve().parent
p=argparse.ArgumentParser()
p.add_argument('study', type=Path)
p.add_argument('--cases', nargs='+', default=['shells','mixed'])
args=p.parse_args()
root=here/'results'
def norm(a,b):
 return float(np.max(np.abs(a-b))/np.max(np.abs(b)))

def combine(rows):
 d={}
 for r in rows:
    for k,v in r.items():
        if k not in ('k','phase','assembly'): d[k]=d.get(k,0)+v
 d['pair_visits']=d.get('abi_active_far',0)+d.get('near_pairs',0)+d.get('extra_near_D',0)
 return d

def describe(path):
 x=json.loads(path.with_suffix('.counts.json').read_text())
 j=json.loads(path.with_suffix('.json').read_text())
 query={}
 for a in j['assemblies']:
    for phase,v in a['phases'].items():
        w=query.setdefault(phase,{})
        for k in ('panel_pairs','coefficients','queries'): w[k]=w.get(k,0)+v[k]
 rec=x['by_phase_wavenumber']
 phases={}
 for s in query:
    phases[s]=combine([v for v in rec if v['phase']==s]); phases[s].update(query[s])
 assert not {r['phase'] for r in rec}-set(phases)
 per_query=None
 query_path=path.with_suffix('.queries.npz')
 if query_path.exists():
    with np.load(query_path) as queries:
      q=queries['values']
      assert np.sum(q[:,4])==combine(rec)['pair_visits']
      assert np.sum(q[:,3])==sum(f['panel_pairs'] for f in query.values())
      good=q[:,3]>0
      ratio=q[good,4]/q[good,3]
      pos=np.where(good)[0]
      def witness(ordinal):
        phase_id,n,m,s,c=q[pos[ordinal]]
        return dict(phase=str(queries['phases'][phase_id]),rows=int(n),columns=int(m),support=int(s),actual=int(c))
      per_query=dict(count=int(good.sum()),median=float(np.median(ratio)),minimum=float(ratio.min()),maximum=float(ratio.max()),
                     zero_work_for_nonempty_support=int(np.sum(ratio==0)),minimum_example=witness(np.argmin(ratio)),maximum_example=witness(np.argmax(ratio)))
 return dict(per_query=per_query,panels=j['panels'],unknowns=j['unknowns'],rollup=combine(rec),by_phase=phases,
    by_k={k:combine([v for v in rec if v['k']==k]) for k in sorted({v['k'] for v in rec})},
    support=sum(q['panel_pairs'] for q in query.values()),coefficients=sum(q['coefficients'] for q in query.values()),
    distinct_oriented_pairs_over_k=sum(v['distinct_pair_count'] for v in x['distinct']),assemblies=len(j['assemblies']))

out={}
for case in args.cases:
 out[case]={}
 for mode in ['shipping','nested']:
    path=root/(case+'_'+mode)
    out[case][mode]=v=describe(path)
    archived=args.study/'results'/('time_'+('mixed12' if case=='mixed' else case)+'_'+mode+'_1.npz')
    with np.load(path.with_suffix('.npz')) as a, np.load(archived) as b:
        v['field_difference_vs_archived']={k:norm(a[k],b[k]) for k in ('TE','TM')}
    archivej=json.loads(archived.with_suffix('.json').read_text())
    v['archived_support']=sum(x['panel_pairs'] for x in archivej['assemblies'])
    assert v['support']==v['archived_support'],(case,mode,v['support'],v['archived_support'])
    print(case,mode,'support',v['support'],'far',v['rollup']['abi_active_far'],'near',v['rollup']['near_pairs'],
        'pair_visits',v['rollup']['pair_visits'],'distinct',v['distinct_oriented_pairs_over_k'], 'quadrature',v['rollup']['abi_node_pairs'],
        'fields',v['field_difference_vs_archived'])
 with np.load(root/(case+'_shipping.npz')) as a,np.load(root/(case+'_nested.npz')) as b:
    out[case]['field_change']={k:norm(b[k],a[k]) for k in ('TE','TM')}
(here/'summary.json').write_text(json.dumps(out,indent=2)+'\n')
