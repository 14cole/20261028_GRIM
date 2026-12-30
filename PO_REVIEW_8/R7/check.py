"""Rebuild sector power averages independently and validate each rank and abstention."""
from score import *
l=pd.read_csv(HERE/'levels.csv.gz')
p=pd.read_csv(HERE/'pairs.csv.gz')
assert len(l)==40500 and len(p)==164700
def eq(x,y):np.testing.assert_allclose(x,y,atol=1e-8,rtol=1e-10)
fields={}
for (phase,s,w),x in l.groupby(['test','span_mm','width_deg'],sort=False):
    with np.load(HERE/f'span_{s}.npz') as z:
        if phase=='fine':
            with np.load(HERE/f'fine_{s}.npz') as a:r=[a['amp4'],z['whole3'],a['amp3']]
        else:r=[z['whole3'],z['whole2'],z['whole2r']]
        power=4*np.pi*abs(np.concatenate(r+[np.stack([z['po'],z['option'],z['band2'][1],z['band3'][1]])]))**2
    if w:
        wrap=np.concatenate((power,power[:,:w]),axis=1)
        half=.5*(wrap[:,1:]+wrap[:,:-1])
        avg=np.stack([half[:,i:i+w].mean(1) for i in range(90)],axis=1)
    else:avg=power
    v=10*np.log10(avg)
    fields[phase,s,w]=v.reshape(10,-1)
    eq(x.ref_dBsm,v[0].ravel())
    eq(x.depth_dB,(v[0].max(0)-v[0]).ravel())
    eq(x.range_dB,np.ptp(v[:6],axis=0).ravel())
    for m,y in zip(methods,v[6:]):
        eq(x[m+'_dBsm'],y.ravel())
        eq(x[m+'_dB'],(y-v[0]).ravel())
for (phase,s,t,w),x in p.groupby(['test','span1','span2','width_deg'],sort=False):
    a,b=fields[phase,s,w],fields[phase,t,w]
    z=b-a
    stable=(np.ptp(a[:6],0)<=.5)&(np.ptp(b[:6],0)<=.5)
    ok=stable&np.all(np.sign(z[:6])==np.sign(z[0]),axis=0)&(z[0]!=0)
    np.testing.assert_array_equal(ok,x.eligible)
    assert (x.wrapped==(x.az_deg+w>=90)).all()
    eq(x.ref_dB,z[0])
    eq(x.low_dB,z[:6].min(0))
    eq(x.high_dB,z[:6].max(0))
    for m,y in zip(methods,z[6:]):eq(x[m+'_dB'],y)
    np.testing.assert_array_equal(x.accept,(z[8]*z[9]>0)&(abs(z[9])>=.05)&(abs(z[9])>=2*abs(z[8]-z[9])))
groups=p[p.eligible].groupby(['test','split','width_deg'])
for row in pd.read_csv(HERE/'rates.csv').itertuples():
    x=groups.get_group((row.test,row.split,row.width_deg))
    assert len(x)==row.eligible
    if row.method=='rule':x=x[x.accept]
    y=x[('band3' if row.method=='rule' else row.method)+'_dB']
    assert (len(y),(y*x.ref_dB>0).sum(),(abs(y-x.ref_dB)>3).sum())==(row.calls,row.right,row.over3)
assert len(list(HERE.glob('*.png')))==14
for name in ['po','option','rule']:assert pd.read_csv(HERE/f'isolated_{name}.csv').peak_MiB.min()>0
print('R7 verified 40,500 sector levels and 164,700 pair directions, including averages and abstentions.')
sets=p.groupby(['test','split','width_deg','el_deg','pol'])
for row in pd.read_csv(HERE/'paired_cuts.csv').itertuples():
    x=sets.get_group((row.test,row.split,row.width_deg,row.el_deg,row.pol))
    paired=((x.low_dB>0)|(x.high_dB<0))&(x.high_dB-x.low_dB<=.5)
    keep=x.accept if row.method=='rule' else np.ones(len(x),bool)
    y=x[('band3' if row.method=='rule' else row.method)+'_dB']
    assert row.total==len(x) and row.unverified==(keep&~x.eligible).sum()
    assert row.paired==paired.sum() and row.paired_calls==(paired&keep).sum()
    assert row.paired_right==(paired&keep&(x.ref_dB*y>0)).sum()
print('R7 verified paired-change sensitivity and eligible coverage in all cuts.')
