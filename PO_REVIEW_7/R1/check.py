"""Offline checks of archived fields, list order and independent linear combinations."""
from pathlib import Path
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
PRIOR=HERE.parents[1]/'PO_REVIEW_6/R1'

def equal(x,y):
    np.testing.assert_allclose(np.ravel(x),np.ravel(y),rtol=0,atol=1e-9)
def db(x):
    return 10*np.log10(4*np.pi*abs(x)**2)

def verify(d,a,b):
    assert len(d)==144
    for method,(r,x) in [('before',a),('after',b)]:
        equal(d[method+'_ref_dBsm'],db(r))
        equal(d[method+'_dBsm'],db(x))
        equal(d[method+'_dB'],db(x)-db(r))
        equal(d[method+'_depth_dB'],db(r).max(axis=0)-db(r))
        equal(d[method+'_m'],abs(x-r))

v=pd.read_csv(HERE/'levels.csv')
w=v[v.suite!='single']
assert len(w)==3312 and len(v)==4464
assert (abs(w.before_dB)>1.e-6).sum()==354 and (abs(w.before_dB)>3).sum()==8
assert abs(v.after_dB).max()<1.e-6 and abs(v.after_m).max()<1.e-12
with np.load(PRIOR/'stock.npz') as old,np.load(HERE/'stock.npz') as new:
    for (suite,case),g in w.groupby(['suite','case']):
        key=f'{suite}_{case}'
        verify(g,old[key],new[key])
with np.load(PRIOR/'separate.npz') as old,np.load(HERE/'single.npz') as new:
    for key,g in v[v.suite=='single'].groupby('case'):
        r,x,_,*pieces=old[key+'_5']
        wt=old[key+'_5_weights']
        assert abs(np.sum(np.stack(pieces)*wt[:,None,None],axis=0)-r).max()<1.e-12
        verify(g,(r,x),(r,new[key]))

p=pd.read_csv(HERE/'precision.csv')
rays=pd.read_csv(HERE/'grazing.csv')
assert np.array_equal(rays.visible,[22,22,22,0,0,0]) and (rays.visible==rays.direct_count).all()
with np.load(HERE/'graze.npz') as z:
    for eps in (-10.,-.1,10.):
        name=f'{eps:g}'
        r,e,b=[z[name+'_'+key] for key in ['rounded','exact','pair']]
        verify(p[p.case==name],(e,r),(r,b))
    r=(z['weights'][:,None,None]*z['isolated']).sum(axis=0)
    verify(p[p.suite=='coalesce'],(r,z['joint']),(r,z['joint']))
assert abs(p.after_dB).max()<1.e-6 and 1.<abs(p.before_dB).max()<3.
u=pd.read_csv(HERE/'metal.csv')
with np.load(HERE/'current_metal.npz') as a,np.load(HERE/'partition_metal.npz') as b:
    assert b['max_table_error'].max()<1.e-10 and a['max_table_error'].max()>1.e-4
    for case in ['strict','slot','tilt']:
        for i,f in enumerate(a[case+'_f'][1:],1):
            before=lambda z:(z[case+'_uniform'][:,i],z[case+'_mixed'][:,i])
            verify(u[(u.case==case)&(u.GHz==f)],before(a),before(b))
        assert abs(a[case+'_mixed'][:,0]-b[case+'_mixed'][:,0]).max()<1.e-12
        assert abs(a[case+'_uniform']-b[case+'_uniform']).max()<1.e-12
assert len(u)==1152 and abs(u.before_dB).max()>.04 and abs(u.after_dB).max()<1.e-6

with np.load(HERE/'saved.npz') as r,np.load(HERE/'stock.npz') as q:
    for name,key in [('F','rails_F'),('picked','selected_picked')]:
        equal(db(r[name+'_alone']),db(r[name+'_list']))
        equal(db(r[name+'_alone']),db(q[key][0]))
    with np.load(HERE/'current_metal.npz') as z,np.load(HERE/'partition_metal.npz') as ctrl:
        equal(db(r['slot_uniform']),db(z['slot_uniform']))
        equal(db(r['slot_mixed']),db(z['slot_mixed']))
        equal(db(r['slot_partition']),db(ctrl['slot_mixed']))

d=pd.read_csv(HERE/'challenge.csv')
with np.load(HERE/'old_challenge.npz') as old,np.load(HERE/'mid_challenge.npz') as m,np.load(HERE/'new_challenge.npz') as q:
    equal(old['frequency'],q['frequency'])
    equal(m['frequency'],q['frequency'])
    for case in ('G','H','I'):
        w=d[d.case==case]
        fetch=lambda k:q[case+'_'+k]
        a,v,rev,x=map(fetch,['alone','group','rev','exact'])
        o,y=old[case+'_group'],m[case+'_group']
        ref=(fetch('pieces')*fetch('weights')[:,None,:,None]).sum(axis=0)
        assert abs(ref-fetch('reference')).max()<1.e-12 and abs(ref-v).max()<1.e-12
        assert abs(a-v).max()<1.e-12 and abs(a-rev).max()<1.e-12
        for i,f in enumerate(q['frequency']):
            t=w[abs(w.GHz-f)<1.e-12]
            verify(t[t.suite=='lists'],(a[:,i],v[:,i]),(a[:,i],rev[:,i]))
            verify(t[t.suite=='lifts'],(ref[:,i],x[:,i]),(ref[:,i],v[:,i]))
            verify(t[t.suite=='versions'],(o[:,i],y[:,i]),(y[:,i],v[:,i]))
            if i in [0,2,6]:
                verify(t[t.suite=='octaves'],(y[:,i],y[:,i+1]),(v[:,i],v[:,i+1]))
        for j,i in enumerate(fetch('seq')):
            b=fetch('scramble')[:,j]
            assert abs(b-a[:,i]).max()<1.e-12
            verify(w[(w.suite=='shuffled')&(w.position==j)],(a[:,i],v[:,i]),(a[:,i],b))
assert len(d)==18144
o=d[d.suite=='octaves']
assert len(o)==1296 and 1.55<abs(o.after_dB).max()<1.56
assert abs(o[o.case=='G'].before_dB).max()<1.e-6
assert abs(d[d.suite=='lifts'].after_dB).max()<1.e-6
isolate=pd.read_csv(HERE/'isolate.csv')
with np.load(HERE/'old_challenge.npz') as old,np.load(HERE/'only_challenge.npz') as only,np.load(HERE/'mid_challenge.npz') as mid:
    for case in 'GHI':
        k=case+'_group'
        for i,f in enumerate(old['frequency']):
            g=isolate[(isolate.case==case)&(abs(isolate.GHz-f)<1.e-12)]
            verify(g,(old[k][:,i],only[k][:,i]),(only[k][:,i],mid[k][:,i]))
q=pd.concat([pd.read_csv(HERE/'levels.csv'),p,u,d,isolate],ignore_index=True)
for x in pd.read_csv(HERE/'totals.csv').itertuples():
    t=q[q.suite==x.suite]
    err=abs(t[x.method+'_dB'])
    assert (x.n,x.shift,x.over3)==(len(t),(err>1.e-6).sum(),(err>3).sum())
    equal(err.max(),x.max_abs_dB)
print('R1 verified 3,312 prior list checks, 1,152 weighted controls, 12,960 extra list comparisons, precision and mixed-metal controls.')
