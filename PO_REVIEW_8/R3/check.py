"""Recompute the reference, totals and substitutions from the archived complex fields."""
from score import *
df=pd.read_csv(HERE/'levels.csv')
assert len(df)==864
eq=lambda x,y: np.testing.assert_allclose(x,y,atol=1e-8,rtol=1e-10)
with np.load(HERE/'terms.npz') as a:
    eq(a['total'],read(HERE.parent/'R2/po_3.npz'))
    eq(a['facets']+sum(a[k] for k in ['root','tip','fore','aft','skin_edge','bounce']),a['total'])
    assert a['counts'].tolist()==[48,0,32,64,80]
tab=pd.read_csv(HERE/'oblique.csv')
for j,f in enumerate([3,5]):
    r=db(reference('full',f))
    d=df[df.GHz==f]
    eq(d.range_dB,np.ptp(r,axis=0).ravel())
    assert d.screened.sum()==[428,368][j]
    for n in [4,5]:
        z=load(j,f,n)
        with np.load(HERE/f'controls_{n}_{f}.npz') as u:
            assert u['error']<1e-9
            eq(u['connected'],read(HERE/f'fields_{n}_{f}_12_check.npz')[-1])
            eq(u['connected'],read(OLD/f'fields_{n}_{f}_12_std.npz')[-1])
        eq(z['fins']+z['wall'],z['connected'])
        for m in ['po','option']:
            for name in ['standard','rays']:
                eq(z[m+'_fin_'+name]+z[m+'_wall_'+name],z['connected']+z[m])
        for m in set(z)-{'fins','wall'}:
            eq(db(z[m]).ravel(),d[m+('_grid4_dBsm' if n==4 else '_dBsm')])
            eq(d[m+'_dBsm']-d.ref_dBsm,d[m+'_dB'])
    for q in tab[tab.GHz==f].itertuples():
        mask=(d.el_deg!=0)
        if q.eligibility!='all':mask&=d.screened
        if q.eligibility=='both':mask&=abs(d[q.method+'_movement_dB'])<=.5
        err=abs(d.loc[mask,q.method+'_dB'])>3
        old=abs(d.loc[mask,q.baseline+'_dB'])>3
        assert (q.n,q.over3,q.gained,q.lost)==(len(err),err.sum(),(old&~err).sum(),(err&~old).sum())
assert len(list(HERE.glob('*.png')))==16
print('R3 verified complex sums, signed comparisons, mesh screens and substitutions.')
if (HERE/'wings/check.py').is_file():
    import subprocess
    subprocess.run([sys.executable,'-B','check.py'],cwd=HERE/'wings',check=True)
