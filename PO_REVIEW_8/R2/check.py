"""Check complex field identity and recompute the seven- and twelve-way screens."""
from score import *
d=pd.read_csv(HERE/'levels.csv')
eq=lambda x,y:np.testing.assert_allclose(x,y,atol=2e-9,rtol=1e-10)
v=[]
for label,stem in names.items():
    with np.load(HERE/f'fields_{stem}.npz') as z:
        assert z['mode'].tolist()==[32,40]
        assert z['amp'].shape==(2,72,3,2)
        eq(z['seams'],[.2159,.0381])
        assert np.max(z['residual'])<1e-9 and np.max(z['sym'])<1e-9 and z['projection']<1e-9
        assert np.isfinite(z['root']).all() and max(z['audit'][:,-1])<1e-8
        v.extend(db(z['amp']))
        eq(v[-1].ravel(),d[label+'_dBsm'])
with np.load(HERE/'parts.npz') as q:
    po=read(HERE/'po_3.npz')
    op=read(HERE/'option_3.npz')
    np.testing.assert_allclose(q['po'],po,atol=2e-12,rtol=0)
    np.testing.assert_allclose(po-q['alone']+q['ghost'],op,atol=2e-12,rtol=0)
    eq(db(po[:,:,2]).ravel(),d.po_dBsm)
    eq(db(op[:,:,2]).ravel(),d.option_dBsm)
v=np.stack(v)
r=v[[1,0,3,5,7,9,11]]
eq(d.ref_dBsm,r[0].ravel())
eq(d.depth_dB,(r[0].max(axis=0)-r[0]).ravel())
eq(d.range_dB,np.ptp(r,axis=0).ravel())
eq(d.extended_range_dB,np.ptp(v,axis=0).ravel())
eq(d.recent_range_dB,np.ptp(np.delete(r,4,axis=0),axis=0).ravel())
assert np.array_equal(d.screened,d.range_dB<=.5)
for q in pd.read_csv(HERE/'by_run.csv').itertuples():
    x=d if q.scope=='all' else d[d.screened]
    delta=x[q.method+'_dBsm']-x.ref_dBsm
    eq(delta,x[q.method+'_dB'])
    missed=abs(delta)>3
    before=abs(x.po_dB)>3
    assert (q.n,q.over3,q.gained,q.lost)==(len(x),missed.sum(),(before&~missed).sum(),(missed&~before).sum())
print('R2 verified all 12 complex controls, solver residuals and the submitted PO and GHOST combination.')
