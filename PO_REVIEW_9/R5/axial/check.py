"""Compare the 10 GHz shell with the two direct, smooth CFIE results."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
from assess import c,db,frame

def collect(draw=False):
    g=[]
    for p in [12,8]:
        with np.load(HERE.parent/f'smooth_10_{p}.npz') as q:
            assert q['converged'] and int(q['GHz'])==10
            g.append(q['amp'])
    ref=db(np.stack(g))
    d=frame('bare',10,ref)
    d['overall_depth_dB']=(ref[0].max(axis=(0,1))-ref[0]).ravel()
    stats=[];timing=[];amps={}
    for n in (32,40,48):
        for hi in (False,True):
            label=('high' if hi else 'base')+str(n)
            old=n==32 and not hi
            path=(HERE.parent/'full_10_dense.npz' if old else
                  HERE/('bare_'+str(n)+('_high' if hi and n!=32 else '')+'.npz'))
            with np.load(path) as q:
                assert q['M']==96 and q['n']==n and q['GHz']==10
                np.testing.assert_equal(q['rule'],[3,5,8] if hi else [2,4,6])
                assert q['diag'][:,1].max()<1.e-8 and q['symmetry'].max()<1.e-8
                mer=int(q['intervals' if old else 'meridian'])
                timing.append(dict(method=label,meridian=mer,panels=mer*96,unknowns=mer*192-96,
                    cpu_s=q['cpu_s'].item(),peak_MiB=q['peak_MiB'].item(),elapsed_s=q['wall_s'].item(),
                    includes_fins=old,residual=q['diag'][:,1].max(),cond=q['diag'][:,0].max()))
                amps[label]=a=q['bare']
            c.record(d,ref,label,a)
            d[label+'_phase_deg']=np.angle(a/g[0],deg=True).ravel()
            d[label+'_distance_mm']=1000*abs(a-g[0]).ravel()
            if hi:
                y=amps['base'+str(n)]
                d['integration_'+str(n)+'_dB']=(db(a)-db(y)).ravel()
                d['integration_'+str(n)+'_deg']=np.angle(a/y,deg=True).ravel()
            for e in [-60,0,60,'oblique','all']:
                t=d if e=='all' else d[d.el_deg!=0] if e=='oblique' else d[d.el_deg==e]
                v=abs(t[label+'_dB'])
                stats.append(dict(method=label,elevation=str(e),n=len(v),over3=(v>3).sum(),
                    over_half=(v>.5).sum(),maximum_dB=v.max(),median_dB=v.median(),
                    max_phase_deg=abs(t[label+'_phase_deg']).max(),max_distance_mm=t[label+'_distance_mm'].max()))
    d['last_four_dB']=np.ptp(np.stack([db(x) for k,x in amps.items() if not k.endswith('32')]),axis=0).ravel()
    depth=[]
    for low,t in d.groupby(10*(d.overall_depth_dB//10)):
        for k in amps:
            y=abs(t[k+'_dB'])
            depth.append(dict(depth_from_dB=low,method=k,n=len(t),over3=(y>3).sum(),over_half=(y>.5).sum()))
    for name,x in [('levels',d),('summary',pd.DataFrame(stats)),('timing',pd.DataFrame(timing)),('depth',pd.DataFrame(depth))]:
        target=HERE/(name+'.csv')
        if draw:x.to_csv(target,index=False)
        pd.testing.assert_frame_equal(pd.read_csv(target),x,check_dtype=False,rtol=1.e-9,atol=1.e-9)
    if draw:
        for k in ('base','high'):
            c.chart(HERE,k,'bare',10,ref,{key:db(x) for key,x in amps.items() if key.startswith(k)},.5,ref_name='Direct GHOST')
    print('Verified six angle, phase and integration controls on the 10 GHz bare hull.')

if __name__=='__main__':collect('generate' in sys.argv[1:])
