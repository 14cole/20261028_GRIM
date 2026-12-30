"""Recheck every method against the independent six-grid ensemble."""
from assess import *
def check(shape):
    folder=HERE/('R1' if shape=='full' else 'R4')
    d=pd.read_csv(folder/'levels.csv')
    z=pd.read_csv(folder/'comparisons.csv')
    eq=lambda x,y:np.testing.assert_allclose(x,y,atol=1e-8,rtol=1e-10)
    assert len(d)==864
    for f in (3,5):
        r,a,_=data(shape,f)
        x=d[d.GHz==f]
        assert len(x)==432
        fields=db(np.stack(list(r.values())))
        eq(x.ref_dBsm,fields[0].ravel())
        eq(x.range_dB,np.ptp(fields,axis=0).ravel())
        eq(x.depth_dB,(fields[0].max(axis=0)-fields[0]).ravel())
        assert (x.screened==(x.range_dB<=.5)).all()
        for m,amp in r.items():
            with np.load(folder/f'{shape}_{f}_{m}.npz') as b:
                assert b['diag'][:,1].max()<1.e-7 and b['symmetry'].max()<1.e-7
                assert 2*b['panels']-b['M']==b['unknowns']
                eq(b['bare'][:18]+b['sector'].sum(0).reshape(18,3,2),amp[:18])
            eq(db(amp).ravel(),x['whole_'+m+'_dBsm'])
        for m,amp in a.items():
            eq(db(amp).ravel(),x[m+'_dBsm'])
            eq(x[m+'_dB'],x[m+'_dBsm']-x.ref_dBsm)
            eq(np.min(abs(fields-db(amp)),axis=0).ravel(),x[m+'_best_dB'])
            eq(np.max(abs(fields-db(amp)),axis=0).ravel(),x[m+'_worst_dB'])
        masks={'all':np.ones(len(x),bool),'screened':x.screened,'excluded':~x.screened,
               'last_pair':x.fine_pair_dB<=.5,'previous':x.previous_screen,'both':x.previous_screen&x.screened}
        for q in z[z.GHz==f].itertuples():
            y=x[masks[q.scope]]
            delta=abs(y[q.method+'_dB'])
            miss=delta>3
            old=abs(y[q.baseline+'_dB'])>3
            assert (q.n,q.over3,q.over_half,q.gained,q.lost)==(len(y),miss.sum(),(delta>.5).sum(),
                         (old&~miss).sum(),(~old&miss).sum())
    print('Checked both frequencies on',shape,'with six independent grids, signed levels and all gain/loss counts.')
if __name__=='__main__':check(sys.argv[1])
