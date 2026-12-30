"""Offline check of archived fields, all pairings and the physical comparison. No solver imports."""
from score import db,load,H,read,motions,coatings,corners,cross_rows,PREV
import numpy as np
import pandas as pd

if not __debug__:raise RuntimeError('Run without -O.')
def equal(x,y):
    np.testing.assert_allclose(np.ravel(x),np.ravel(y),rtol=0.,atol=2.e-9,equal_nan=True)

full=read('levels')
expected=pd.concat([*motions(),*corners(),*coatings()],ignore_index=True)
pd.testing.assert_frame_equal(full,expected,check_dtype=False,rtol=0.,atol=2.e-9)
assert not full.duplicated(['test','case','az_deg','el_deg','GHz','pol']).any()
for label in ('stock','trial'):
    equal(full[label+'_dB'],full[label+'_dBsm']-full[label+'_ref_dBsm'])
    peak=full.groupby(['test','case','GHz','pol'])[label+'_ref_dBsm'].transform('max')
    equal(full[label+'_depth_dB'],peak-full[label+'_ref_dBsm'])
    table=load('metal_'+label)
    for key in ['box','flat','panel','round']:
        equal(table[key+'_mixed'][:,0],table[key+'_bare'][:,0])
    if label=='trial':assert abs(table['table']).max()<1.e-10
    else:assert abs(table['table']).max()>1.e-6
for row in read('totals').itertuples():
    d=full[full.test==row.test]
    e=d[row.method+'_dB'].abs()
    equal([row.n,row.over3,row.max_abs_dB,row.gained,row.lost],[len(d),(e>3).sum(),e.max(),d.gain.sum(),d.loss.sum()])
for row in read('depth').itertuples():
    d=full[(full.test==row.test)&(full.pol==row.pol)&(10*(full[row.method+'_depth_dB']//10)==row.depth_from_dB)]
    equal([row.n,row.over3],[len(d),(abs(d[row.method+'_dB'])>3).sum()])
for name in ('stock','pose','planar'):
    for k,x in load(name+'_motion').items():
        if len(x)==4:equal(x[0],x[1:].sum(axis=0))
x=read('cross')
pd.testing.assert_frame_equal(x,pd.concat(list(cross_rows()),ignore_index=True),check_dtype=False,rtol=0.,atol=2.e-9)
for row in read('cross_totals').itertuples():
    d=x[x.test==row.test]
    equal([row.n,row.over3],[len(d),(d[row.method+'_dB'].abs()>3).sum()])
for tag in ('stock','trial','parent'):
    c=read('corners_'+tag)
    assert (abs(c.raw_deg-90.)<.001).all()
    if tag!='stock':assert not c.missing.any()
    else:assert c[c.ratio==0].missing.sum()==3
print('R6 checked',len(full),'paired numerical comparisons and',len(x),'cross-checks.')
v=read('physical/levels')
assert len(v)==1728 and v.screened.sum()==1091
for key in ('quad','offset'):
    for j,freq in enumerate([3,5]):
        t=v[(v['shape']==key)&(v.GHz==freq)]
        rows=[]
        for n,tag in [(4,''),(3,''),(3,'_flip')]:
            with np.load(PREV/f'R5/ref_{key}_{n}_{freq}{tag}.npz') as z:rows.extend(db(z['amp']))
        equal(t.range_dB,np.ptp(rows,axis=0))
        equal(t.ref_dBsm,rows[0])
        equal(t.depth_dB,rows[0].max(0)-rows[0])
        equal(t.screened,np.ptp(rows,axis=0)<=.5)
        for name in ('stock','pose','planar'):
            d=db(load('physical_'+name)[key][:,:,j])
            equal(t[name+'_dBsm'],d)
            equal(t[name+'_dB'],d-rows[0])
for row in read('physical/totals').itertuples():
    t=v[v.screened] if row.scope=='screened' else v
    e=abs(t[row.method+'_dB'])
    b=abs(t.stock_dB)
    equal([row.n,row.over3,row.gained,row.lost],[len(t),(e>3).sum(),((e<=3)&(b>3)).sum(),((e>3)&(b<=3)).sum()])
print('R6 checked 1,728 whole-surface comparisons per method, six field controls per level.')
