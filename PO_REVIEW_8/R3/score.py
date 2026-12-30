"""Full complex substitutions, tamed by a second band mesh."""
from pathlib import Path
import sys
import pandas as pd
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from study import *
physical=['root_block','no_direct','no_mutual','uncoupled']
stages=['shadow','bounce','fore','aft','tip','skin_edge']

def load(j,f,n):
    with np.load(HERE/f'controls_{n}_{f}.npz') as a:
        z={k:a[k] for k in ['connected','fins','wall']+physical}
    with np.load(HERE/'terms.npz') as q:
        b={k:q[k][:,:,j] for k in ['facets','total','fin','root']+stages}
    z['po']=b['total']
    z['option']=read(HERE.parent/'R2/option_3.npz')[:,:,j]
    light=b['fin']+b['aft']+b['fore']+b['tip']+b['root']
    for m in ['po','option']:
        # Two conventions bracket attribution of multiply-reflected rays.
        for label,which in [('standard',light),('rays',light+b['bounce'])]:
            z[m+'_fin_'+label]=z[m]-which+z['fins']
            z[m+'_wall_'+label]=which+z['wall']
    for k in stages:z['omit_'+k]=z['po']-b[k]
    return z

def run():
    frames=[];changes=[];performance=[]
    for j,f in enumerate([3,5]):
        r=db(reference('full',f))
        df=frame('full',f,r)
        z=load(j,f,5)
        other=load(j,f,4)
        lines={}
        for n in (4,5):
            with np.load(HERE/f'controls_{n}_{f}.npz') as a:
                performance.append(costs(a,'controls',n=n,GHz=f,root=int(a['root_count']),fin_interior=int(a['internal'])))
        for name,a in z.items():
            if name=="omit_shadow":df=df.copy()
            if name in ['fins','wall']:continue
            v=lines[name]=c.record(df,r,name,a)
            control=db(other[name])
            df[name+'_grid4_dBsm']=control.ravel()
            df[name+'_movement_dB']=(v-control).ravel()
            for tag,mask in [('all',np.ones(len(df),bool)),('screened',df.screened),
                         ('both',df.screened&((v-control).__abs__().ravel()<=.5))]:
                d=df[mask&(df.el_deg!=0)]
                e=d[name+'_dB'].abs()
                for k in ['po','option']:
                    base=d[k+'_dB'].abs() if k+'_dB' in d else abs(db(z[k]).ravel()[d.index]-d.ref_dBsm)
                    changes.append(dict(GHz=f,eligibility=tag,method=name,baseline=k,n=len(d),
                         over3=(e>3).sum(),base_over3=(base>3).sum(),median=e.median(),maximum=e.max(),
                         gained=((base>3)&(e<=3)).sum(),lost=((base<=3)&(e>3)).sum(),
                         worse=(e>base+1e-6).sum()))
        frames.append(df)
        sets={'cross':['root_block','no_direct','no_mutual'],'cut':['uncoupled','po','option'],
              'substitute':['po','po_fin_standard','po_wall_standard'],
              'hybrid':['option','option_fin_standard','option_wall_standard'],
              'partition':['po','po_fin_rays','po_wall_rays'],
              'moving':['option','option_fin_rays','option_wall_rays'],
              'path':['omit_shadow','omit_bounce','omit_skin_edge'],
              'edges':['omit_fore','omit_aft','omit_tip']}
        for key,fields in sets.items():
            c.chart(HERE,key,'full',f,r,{k:lines[k] for k in fields},3.,ref_name='Connected')
    report(HERE,frames,list(lines))
    pd.DataFrame(changes).to_csv(HERE/'oblique.csv',index=False)
    pd.DataFrame(performance).to_csv(HERE/'timing.csv',index=False)
if __name__=='__main__':run()
