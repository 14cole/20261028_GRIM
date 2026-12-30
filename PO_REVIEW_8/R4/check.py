"""Verify screens, costs and gains on three mesh studies and the reserved shape."""
from score import *
eq=lambda x,y:np.testing.assert_allclose(x,y,rtol=1e-10,atol=1e-9)
for folder,n in [(HERE,2592),(HERE/'resolution',864),(HERE/'resolution/five',432),(HERE/'swept',432)]:
    d=pd.read_csv(folder/'levels.csv')
    assert len(d)==n
    for (shape,f),x in d.groupby(['shape','GHz']):
        assert len(x)==432
        if shape=='swept':
            r=db(np.concatenate([read(folder/f'fields_{k}.npz')[::-1] for k in ('6_5_12_std','5_5_12_std','5_5_12_flip')]))
            eq(db(read(folder/'fields_4_5_8_reduced.npz')[-1]).ravel(),x.trial_dBsm)
            assert x.screened.sum()==348
        else:
            r=db(reference(shape,f))
            if folder==HERE:
                for k,g in [('light',2),('medium',3),('high',3)]:
                    if shape=='full':file=f"fields_{g}_{f}_8_{'high' if k=='high' else 'reduced'}.npz"
                    else:file=f"{shape}{'high' if k=='high' else ''}_{g}_{f}.npz"
                    eq(db(read(folder/file)[-1]).ravel(),x[k+'_dBsm'])
            else:
                eq(db(read(HERE/f'fields_4_{f}_10_M16.npz')[-1]).ravel(),x.combined_dBsm)
                assert x[['po_list_change_dB','option_list_change_dB']].abs().max().max()<1e-8
                if f==5:
                    for k,t in [('band','4_5_8_M16'),('shell','3_5_10_M16'),('modes','3_5_8_M24')]:
                        eq(db(read(HERE/f'fields_{t}.npz')[-1]).ravel(),x[k+'_dBsm'])
        for m in ['po','option']:
            if shape=='swept':path=folder/f'{m}_3.npz'
            elif shape!='full':path=HERE/f'{shape}_4_{m}.npz'
            elif folder==HERE:path=HERE.parent/'R2'/f'{m}_3.npz'
            else:path=HERE/f'{m}_3.npz'
            eq(db(read(path)[:,:,int(f==5 and shape!='swept')]).ravel(),x[m+'_dBsm'])
        eq(x.ref_dBsm,r[0].ravel())
        eq(x.range_dB,np.ptp(r,axis=0).ravel())
        eq(x.depth_dB,(r[0].max(0)-r[0]).ravel())
        assert np.all(x.screened==(x.range_dB<=.5))
    for q in pd.read_csv(folder/'by_run.csv').itertuples():
        x=d[(d['shape']==q.shape)&(d.GHz==q.GHz)]
        if q.scope=='screened':x=x[x.screened]
        e=x[q.method+'_dBsm']-x.ref_dBsm
        eq(e,x[q.method+'_dB'])
        old=abs(x['medium_dB' if folder.name=='five' else 'po_dB'])>3
        miss=abs(e)>3
        assert (q.n,q.over3,q.gained,q.lost)==(len(x),miss.sum(),(old&~miss).sum(),(~old&miss).sum())
for folder in [HERE,HERE/'resolution',HERE/'swept']:
    d=pd.read_csv(folder/'timing.csv')
    assert (d.cpu_s>0).all() and (d.peak_MiB>0).all() and d.residual.max()<1e-9
print('R4 verified two full-size shapes, both smaller controls, timing and resolution trials.')
