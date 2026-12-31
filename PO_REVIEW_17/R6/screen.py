"""Test a fixed frequency sensitivity screen against center reference misses."""
import numpy as np
import pandas as pd

def screen(levels,old):
    hist=pd.read_csv(old/'R1/levels.csv.gz')
    hist=hist[hist.method=='T8'].reset_index(drop=True)
    key=['az_deg','el_deg','pol']
    rows=[]
    for method,x in levels.groupby('method',sort=False):
        slices=[x[x.tag==t].reset_index(drop=True) for t in ['low','center','high']]
        for y in slices:pd.testing.assert_frame_equal(y[key],hist[key])
        a,b,c=slices
        np.testing.assert_allclose(b.ref_dBsm,hist.ref_dBsm,rtol=0,atol=1.e-8)
        v=b.copy()
        v['low_dBsm']=a.level_dBsm
        v['high_dBsm']=c.level_dBsm
        v['eight_range_dB']=hist.eight_range_dB
        v['eight']=hist.eight
        v['components']=hist.components
        v['trial_range_dB']=np.ptp(np.stack([y.level_dBsm for y in slices]),axis=0)
        v['alarm']=v.trial_range_dB>.5
        v['hit']=v.alarm&v.over3
        v['false_alarm']=v.alarm&~v.over3
        v['missed']=~v.alarm&v.over3
        v['quiet_good']=~v.alarm&~v.over3
        v['all_offsets_pass']=~(a.over3|b.over3|c.over3)
        rows.append(v)
    q=pd.concat(rows,ignore_index=True)
    sums=[]
    for name in ['all','eight','components']:
        w=q if name=='all' else q[q[name]]
        for reg in ['both','oblique','broadside']:
            z=w if reg=='both' else w[w.region==reg]
            p=z.groupby('method',sort=False)
            t=p['over3 alarm hit false_alarm missed quiet_good all_offsets_pass'.split()].sum()
            t.insert(0,'n',p.size())
            assert (t.n==t.hit+t.false_alarm+t.missed+t.quiet_good).all()
            sums.append(t.reset_index().assign(selection=name,region=reg))
    return {'screen.csv.gz':q,'screen_counts.csv':pd.concat(sums,ignore_index=True)}
