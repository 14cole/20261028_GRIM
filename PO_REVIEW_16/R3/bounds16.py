"""Conservative over-3 counts over the observed grid and body-fit ranges."""
from comparisons import KEY,GRIDS,METHODS
import pandas as pd
import numpy as np

def interval(d,p):
    rows=[]
    for case in ['A','B','B-A']:
        if case=='B-A':
            a=p
            x,y=p.four_low_dB,p.four_high_dB
        else:
            a=d[(d.case==case)&(d.field=='amp')]
            fields=a[[h+'_'+g+'_dBsm' for h in ('half','fit') for g in GRIDS]]
            x,y=fields.min(axis=1),fields.max(axis=1)
        for h in METHODS[2:]:
            if case=='B-A':
                m,n=p[h+'_low_dB'],p[h+'_high_dB']
            else:
                vals=a[[h+'_'+g+'_dBsm' for g in GRIDS]]
                m,n=vals.min(axis=1),vals.max(axis=1)
            out=a[KEY+['GHz','region','depth_dB','depth_bin']].copy()
            out['measure']=case
            out['method']=h
            out['ref_low']=x
            out['ref_high']=y
            out['estimate_low']=m
            out['estimate_high']=n
            assert ((x<=y)&(m<=n)).all()
            out['min_dB']=m-y
            out['max_dB']=n-x
            out['nearest_dB']=np.maximum(m-y,0)+np.minimum(n-x,0)
            out['within']=(m-y>=-3)&(n-x<=3)
            out['outside']=abs(out.nearest_dB)>3
            out['unresolved']=~(out.within|out.outside)
            assert not (out.within&out.outside).any()
            tag='_departure_dB' if case=='B-A' else '_dB'
            for g in GRIDS:
                step=a[h+'_'+g+tag]
                assert ((out.min_dB<=step+1.e-10)&(out.max_dB>=step-1.e-10)).all()
            rows.append(out)
    return pd.concat(rows,ignore_index=True)

def summarize(t,by):
    return t.groupby(['measure','method']+by,sort=False).agg(n=('within','size'),
        within=('within','sum'),outside=('outside','sum'),unresolved=('unresolved','sum'),
        worst_min_dB=('nearest_dB',lambda z:z.abs().max())).reset_index()
