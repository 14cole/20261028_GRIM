"""Recompute all paired scores and control selections from the published solves."""
import sys
from pairs18 import *
from joint18 import joint

def verify_screens(q,x):
    # Independent groupby implementation with predictions alone. The
    # center-only decisions must not depend on either offset's solutions.
    for name in TESTS+['pooled']:
        a=q[q.method.isin(['T12','G12'])&((q.variant==name)|(name=='pooled'))]
        for source in ['center','three']:
            g=a if source=='three' else a[a.tag=='center']
            t=x[(x.scope==name)&(x.screen_from==source)]
            w=g.groupby(KEY,sort=False)
            same=(w.change_dB.min()>.5)|(w.change_dB.max()<-.5)
            equal(t.same,same)
            equal(t.same_close,same&((w.A_dBsm.max()-w.A_dBsm.min())<=.5)&
                  ((w.C_dBsm.max()-w.C_dBsm.min())<=.5))
            equal(t.cross_signal,(w.C_dBsm.min()-w.A_dBsm.max()>.5)|
                  (w.C_dBsm.max()-w.A_dBsm.min()<-.5))

def tables(folder):
    b,r,q=load(folder)
    x=pairs(b,r,q)
    assert len(x)==12960
    z={'paired.csv.gz':x}
    for name,cols in [('summary',[]),('depth',['depth_bin']),('cuts',['el_deg','pol']),('region',['region'])]:
        z[name+'.csv']=counts(x,cols)
    z['center.csv.gz'],z['center_counts.csv']=sensitivity(x,b)
    z['frequency.csv.gz'],z['frequency_counts.csv']=frequency(x)
    z['joint.csv.gz'],z['joint_counts.csv']=joint(x,b)
    verify_screens(x,z['joint.csv.gz'])
    return z

def run(folder,make):
    data=tables(folder)
    for name,d in data.items():
        assert len(d)>0 and np.isfinite(d.select_dtypes(include=np.number)).all().all(),name
        if make:
            d.to_csv(folder/name,index=False,compression=(
                dict(method='gzip',mtime=1) if name.endswith('.gz') else None))
        pd.testing.assert_frame_equal(pd.read_csv(folder/name),d.reset_index(drop=True),
                                     check_dtype=False,check_exact=False,rtol=1.e-9,atol=1.e-9)
    if make:
        from charts18 import figures
        figures(folder,data['paired.csv.gz'])
    print('Verified',len(data['paired.csv.gz']),'paired changes,',
          len(data['center.csv.gz']),'center comparisons against all 16 pairings,',
          len(data['frequency.csv.gz']),'frequency trajectories and',
          len(data['joint.csv.gz']),'agreement decisions.')

if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in ([],['generate'])
    run(HERE,sys.argv[1:]==['generate'])
