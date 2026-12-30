"""Score both absolute agreement with whole EFIE and sensitivity to the intervention."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
import study as s

names=['connected','root_zero','no_direct','no_mutual','uncoupled']
legend=['Connected','Zero root flux','Omit direct','Omit all mutual','Disconnect wall']

def score():
    frames=[]; stats=[]; timing=[]; pairs=[]
    for f in (3,5):
        r=s.db(s.reference('offset',f))
        d=s.frame('offset',f,r)
        z={}
        for n in (3,4):
            with np.load(HERE/f'wings_{n}_{f}.npz') as q:
                z[n]={k:q[k] for k in names}
                timing.append(s.costs(q,'wing controls',GHz=f,n=n,**{key:q[key].item() for key in
                      ['wing1','wing2','wall','root_count','error','constraint','connected_check_m','root_zero_check_m']}))
        result={}
        stable=[]
        for name in names:
            v=result[name]=s.c.record(d,r,name,z[4][name])
            a=s.db(z[3][name])
            d[name+'_grid3_dBsm']=a.ravel()
            d[name+'_movement_dB']=(v-a).ravel()
            d[name+'_change_dB']=(v-result['connected']).ravel()
            stable.append(abs(v-a).ravel()<=.5)
        d['common']=d.screened & np.all(stable,axis=0)
        frames.append(d)
        # Compare losses directly to expose cancellation between contributions.
        direct=d.no_direct_dB.abs()>3
        both=d.no_mutual_dB.abs()>3
        masks={'all':np.ones(len(d),bool),'screened':d.screened,
               'mutual_pair':d.screened & stable[0] & stable[2] & stable[3],'common':d.common}
        for label,ok in masks.items():
            pairs.append(dict(GHz=f,scope=label,n=ok.sum(),direct_only=(ok&direct&~both).sum(),
                          both_only=(ok&~direct&both).sum(),overlap=(ok&direct&both).sum(),
                          direct_robust=(ok&(d.no_direct_best_dB>3)&(d.no_mutual_worst_dB<=3)).sum(),
                          both_robust=(ok&(d.no_direct_worst_dB<=3)&(d.no_mutual_best_dB>3)).sum()))
        base=d.connected_dB.abs()
        for i,name in enumerate(names):
            delta=d[name+'_change_dB'].abs()
            move=d[name+'_movement_dB'].abs()
            err=d[name+'_dB'].abs()
            alt=abs(d[name+'_grid3_dBsm']-d.ref_dBsm)
            sets={'all':np.ones(len(d),bool),'screened':d.screened,
                  'paired':d.screened & stable[0] & stable[i],'common':d.common}
            for label,ok in sets.items():
                stats.append(dict(GHz=f,method=name,scope=label,n=ok.sum(),nominal_over3=((err>3)&ok).sum(),
                    coarse_over3=((alt>3)&ok).sum(),connected_over3=((base>3)&ok).sum(),
                    gained=((err<=3)&(base>3)&ok).sum(),lost=((err>3)&(base<=3)&ok).sum(),
                    all_six_over3=((d[name+'_best_dB']>3)&ok).sum(),move_over_half=((move>.5)&ok).sum(),
                    move_over3=((move>3)&ok).sum(),max_move=move[ok].max(),
                    change_over3=((delta>3)&ok).sum(),max_change=delta[ok].max(),
                    median_abs=err[ok].median(),max_abs=err[ok].max()))
        for tag,idx in [('mutual',[0,2,3]),('root',[0,1,4])]:
            lines={legend[i]:result[names[i]] for i in idx}
            s.c.chart(HERE,tag,'offset',f,r,lines,3.)
    s.report(HERE,frames,names,'connected')
    pd.DataFrame(timing).to_csv(HERE/'timing.csv',index=False)
    pd.DataFrame(pairs).to_csv(HERE/"overlap.csv",index=False)
    pd.DataFrame(stats).to_csv(HERE/'sensitivity.csv',index=False)

if __name__=='__main__':score()
