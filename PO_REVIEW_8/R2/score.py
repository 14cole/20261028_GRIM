"""Joint mesh, integration, diagonal, end-section and mode sensitivity at 10 GHz."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from study import *
names={'nominal':'6_10_16_high','denser':'7_10_16_high','shell':'6_10_12_high',
       'coarser':'5_10_16_high','flip':'6_10_16_reverse','finer':'6_10_16_finer'}
def run():
    z={};timing=[];allm=[]
    for label,stem in names.items():
        with np.load(HERE/f'fields_{stem}.npz') as a:
            z[label]=a['amp'][-1]
            allm.extend(a['amp'])
            if label=='nominal':z['lower']=a['amp'][0]
            timing.append(costs(a,label,rank=int(a['audit'][0,2]),audit=a['audit'][:,-1].max(),
                                retained=int(a['audit'][:,1].sum())))
    k=list(z)
    r=db(np.stack([z[s] for s in k]))
    df=frame('full',10,r)
    df['extended_range_dB']=np.ptp(db(np.stack(allm)),axis=0).ravel()
    df['recent_range_dB']=np.ptp(r[[i for i,s in enumerate(k) if s!='coarser']],axis=0).ravel()
    for label,stem in [('old','5_10_12_std'),('old_high','5_10_12_quad'),('old_shell','5_10_16_std'),('old_band','6_10_12_std')]:
        z[label]=read(OLD/f'fields_{stem}.npz')[-1]
    for label in ('po','option'):
        with np.load(HERE/(label+'_3.npz')) as a:
            z[label]=a['amp'][:,:,2]
            timing.append(costs(a,label))
            prev=read(OLD/(label+'_3.npz'))[:,:,2]
            df[label+'_revision_dB']=(db(z[label])-db(prev)).ravel()
    levels={s:c.record(df,r,s,a) for s,a in z.items()}
    report(HERE,[df],list(z),'po')
    pd.DataFrame(timing).to_csv(HERE/'timing.csv',index=False)
    full=[]
    for a,b in [('coarser','nominal'),('nominal','denser'),('nominal','flip'),('nominal','finer'),
                ('shell','nominal'),('lower','nominal'),('old_shell','coarser'),('old_band','shell'),
                ('old_high','coarser'),('old_high','shell')]:
        diff=abs(levels[b]-levels[a]).ravel()
        for group,mask in [('broadside',df.el_deg==0),('oblique',df.el_deg!=0)]:
            d=diff[mask]
            full.append(dict(first=a,second=b,region=group,n=d.size,half=(d<=.5).sum(),over3=(d>3).sum(),
                     median=np.median(d),maximum=d.max()))
    pd.DataFrame(full).to_csv(HERE/'sensitivity.csv',index=False)
    sets={'tab':['po','option'],'band':['coarser','denser','flip'],'integration':['finer','lower','shell'],
          'earlier':['old','old_high','old_shell']}
    for key,lines in sets.items():
        c.chart(HERE,key,'full',10,r,{s:levels[s] for s in lines},3 if key=='tab' else .5,ref_name='Band 6, shell 16')
if __name__=='__main__':run()
