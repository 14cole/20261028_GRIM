"""Evaluate connected-root reductions against independent and internal controls separately."""
from pathlib import Path
import sys
import pandas as pd
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from study import *

def run():
    frames=[];timing=[];groups=[]
    for shape in ['full','quad','offset']:
        for j,f in enumerate([3,5]):
            amp=reference(shape,f)
            r=db(amp)
            df=frame(shape,f,r)
            z={}
            for n,m in [(2,'light'),(3,'medium'),(3,'high')]:
                if shape=='full':path=HERE/f"fields_{n}_{f}_8_{'high' if m=='high' else 'reduced'}.npz"
                else:path=HERE/f"{shape}{'high' if m=='high' else ''}_{n}_{f}.npz"
                with np.load(path) as q:
                    z[m]=q['amp'][-1]
                    rec=costs(q,m,shape=shape,GHz=f)
                    if 'used' in q:rec.update(cpu_s=float(q['used']),wall_s=float(q['elapsed']),peak_MiB=float(q['rss']))
                    timing.append(rec)
            for m in ['po','option']:
                path=HERE.parent/'R2'/f'{m}_3.npz' if shape=='full' else HERE/f'{shape}_4_{m}.npz'
                with np.load(path) as q:
                    z[m]=q['amp'][:,:,j]
                    if not j:timing.append(costs(q,m,shape=shape,GHz='3+5+10' if shape=='full' else '3+5'))
            v={m:c.record(df,r,m,a) for m,a in z.items()}
            for m,a in z.items():
                df[m+'_delta_m']=abs(a-amp[0]).ravel()
                for region,take in [('all',df.screened),('oblique',df.screened&(df.el_deg!=0)),('broadside',df.screened&(df.el_deg==0))]:
                    d=df[take]
                    err=d[m+'_dB'].abs()
                    for base in ['po','option','medium']:
                        e=d[base+'_dB'].abs()
                        groups.append(dict(shape=shape,GHz=f,region=region,baseline=base,method=m,n=len(d),
                                  over3=(err>3).sum(),over_half=(err>.5).sum(),base_over3=(e>3).sum(),
                                  every=(d[m+'_best_dB']>3).sum(),any=(d[m+'_worst_dB']>3).sum(),
                                  gains=((e>3)&(err<=3)).sum(),losses=((e<=3)&(err>3)).sum(),
                                  larger=(err>e+1e-6).sum(),worst=err.max(),median=err.median()))
            frames.append(df)
            ref='Band 5, shell 12' if shape=='full' else 'Whole EFIE'
            for tag,methods in [('grids',['light','medium','high']),('comparison',['po','option','high'])]:
                c.chart(HERE,tag,shape,f,r,{m:v[m] for m in methods},3.,ref_name=ref)
    report(HERE,frames,list(z))
    pd.DataFrame(timing).to_csv(HERE/'timing.csv',index=False)
    pd.DataFrame(groups).to_csv(HERE/'eligible.csv',index=False)

if __name__=='__main__':run()
