"""Separate two diagonal changes on the band 6 reference candidate."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
from study import *
def get():
    fields={};rows=[]
    for m,tag in [('normal','high'),('wall','wall'),('fins','fins'),('both','reverse')]:
        folder=HERE if tag in ('wall','fins') else HERE.parent
        with np.load(folder/f'fields_6_10_16_{tag}.npz') as a:
            fields[m]=a['amp'][-1]
            assert a['residual'].max()<1e-9
            rows.append(costs(a,m))
    return fields,rows
def score():
    a,rows=get()
    base=pd.read_csv(HERE.parent/'levels.csv')
    r=np.stack([base[k+'_dBsm'].to_numpy().reshape(72,3,2) for k in
               ('nominal','denser','coarser','flip','shell','lower','finer')]+[db(a[k]) for k in ('wall','fins')])
    d=frame('full',10,r)
    d['parent_range_dB']=base.range_dB
    d['nonadditive_m']=abs(a['both']-a['fins']-a['wall']+a['normal']).ravel()
    l={m:c.record(d,r,m,z) for m,z in a.items()}
    report(HERE,[d],list(a),'normal')
    pd.DataFrame(rows).to_csv(HERE/'timing.csv',index=False)
    c.chart(HERE,'change','full',10,r,{m:l[m] for m in ('wall','fins','both')},3,ref_name='Unchanged band 6')
if __name__=='__main__':score()
