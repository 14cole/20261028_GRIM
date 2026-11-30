"""Verify the exact Claude 6/6 cross-method counterexample against four independently constructed reference arrays."""
import json
from pathlib import Path
import numpy as np
h=Path(__file__).resolve().parent
d=h/'offset'/'slot-0.5-0.2-4.15';pols=('TE','TM')
refs={k:np.load(d/f) for k,f in {'p3_28':'ref-p3-28.npz','p3_18':'ref.npz','p2_34':'ref-p2-34.npz','trace_nystrom':'ref-trace/fields.npz'}.items()}
R=refs['p3_28'];N=np.load(d/'n.npz')
def norm(a,b,den):
 return {s:float(np.max(abs(a[s]-b[s]))/np.max(abs(den[s]))) for s in pols}
def summarize(g):
 return dict(g_error=norm(g,R,R),n_error=norm(N,R,R),pair_on_g=norm(N,g,g),pair_on_n=norm(N,g,N))
for x in refs.values():assert np.array_equal(x['angles'], np.arange(0.,360.,2.))
allrec=dict(reference_spreads={k:norm(v,R,R) for k,v in refs.items()}, n_error=norm(N,R,R), comparison={},automatic={})
for fn in sorted(d.glob('g-3-*.npz')):
 g=np.load(fn);assert np.array_equal(g['angles'],N['angles'])
 allrec['comparison'][fn.stem]=summarize(g)
for fn in sorted(d.glob('s-*.json')):
 j=json.loads(fn.read_text());data={k:j.get(k) for k in ('ok','reason','wall','peak_mib','panel_count','polynomial_degree','mesh_convergence_certified','policy')}
 if j['ok']:data.update(summarize(np.load(fn.with_suffix('.npz'))))
 allrec['automatic'][fn.stem]=data
published=allrec['automatic']['s-95-standard']
assert published['ok'] and published['mesh_convergence_certified']
assert max(*published['pair_on_g'].values(),*published['pair_on_n'].values())<.00057
assert published['g_error']['TE']>.0024 and published['n_error']['TE']>.0029
assert not allrec['automatic']['s-95-strict']['ok']
core=allrec['comparison']['g-3-68'];assert max(core['pair_on_g'].values())<1.1e-4 and max(core['pair_on_n'].values())<1.1e-4
assert .0025<core['g_error']['TE']<.0035 and .0025<core['n_error']['TE']<.0035
assert max(max(s.values()) for s in allrec['reference_spreads'].values())<.00002
(h/'exact_witness.json').write_text(json.dumps(allrec,indent=2)+'\n')
print('Spread',allrec['reference_spreads'],'Headline',core)
for key,v in allrec['comparison'].items():
 if max(*v['pair_on_g'].values(),*v['pair_on_n'].values())<.001:print(key,max(*v['pair_on_g'].values(),*v['pair_on_n'].values()),v['g_error']['TE'])
print('Automatic', {k:(v['ok'],str(v.get('reason'))[:160]) for k,v in allrec['automatic'].items()})
