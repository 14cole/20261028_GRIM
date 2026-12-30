from score import *
a,_=get()
d=pd.read_csv(HERE/'levels.csv')
assert len(d)==432 and (d.screened==(d.el_deg==0)).all()
for m,z in a.items():
    np.testing.assert_allclose(db(z).ravel(),d[m+'_dBsm'],rtol=1e-10,atol=1e-10)
    np.testing.assert_allclose(d[m+'_dB'],d[m+'_dBsm']-d.ref_dBsm,atol=1e-10)
    assert (abs(d[m+'_dB'])>3).sum()==dict(wall=76,fins=160,both=196,normal=0)[m]
assert (d.range_dB+1e-10>=d.parent_range_dB).all()
print('R2 verified wall and fin reversals independently on 432 samples.')
