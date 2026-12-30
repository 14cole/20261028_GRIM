"""Score the saved two-frequency GRIM calls, using the R1 reference selection."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from compare import CASES,reference,record,report,chart
time=[]
frames=[]
for key in CASES:
    for j,f in enumerate([3,5]):
        r,t=reference(key,f)
        z={}
        for name in ['po','option']:
            with np.load(HERE/f'{key}_4_{name}.npz') as w:
                if j==0:time.append(dict(shape=key,method=name,**{k:w[k].item() for k in w.files if k!='amp'}))
                z[name]=record(t,r,name,w['amp'][:,:,j])
        chart(HERE,'tab',key,f,r,{'PO':z['po'],'PO with GHOST':z['option']},3.)
        frames.append(t)
df=report(HERE,frames,['po','option'],'po')
pd.DataFrame(time).to_csv(HERE/'timing.csv',index=False)
print(pd.DataFrame(time).groupby('method').agg(dict(cpu_s='sum',wall_s='sum',peak_MiB='max')))
z=df[df.screened]
print(z.groupby(['shape','GHz'])[['po_dB','option_dB']].agg(lambda x:sum(abs(x)>3)))
for chunk in [z[(abs(z.po_dB)>3)&(abs(z.option_dB)<=3)],z[(abs(z.option_dB)>3)&(abs(z.po_dB)<=3)]]:
    d=abs(abs(chunk.option_dB)-abs(chunk.po_dB))
    print(chunk.loc[d.idxmax()].to_dict())
