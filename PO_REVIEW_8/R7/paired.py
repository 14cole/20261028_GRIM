"""Secondary screen on paired differences, plus full denominators before any screening."""
from pathlib import Path
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
p=pd.read_csv(HERE/'pairs.csv.gz')
p['paired']=(p.high_dB-p.low_dB<=.5)&(p.high_dB*p.low_dB>0)
results=[]
for m in ['po','option','band2','band3','rule']:
    v=p['band3_dB' if m=='rule' else m+'_dB']
    kept=p.accept if m=='rule' else np.ones(len(p),bool)
    q=p.assign(method=m,calls=kept,checked=kept&p.eligible,unverified=kept&~p.eligible,
               paired_calls=kept&p.paired,paired_right=kept&p.paired&(v*p.ref_dB>0),
               paired_over3=kept&p.paired&(abs(v-p.ref_dB)>3))
    results.append(q)
q=pd.concat(results)
keys=['test','split','width_deg','method']
for name,extra in [('paired',[]),('paired_cuts',['el_deg','pol'])]:
    cols=['stable','eligible','calls','checked','unverified','paired','paired_calls','paired_right','paired_over3']
    q.groupby(keys+extra).agg(total=('pol','size'),**{k:(k,'sum') for k in cols}).reset_index().to_csv(HERE/(name+'.csv'),index=False)
