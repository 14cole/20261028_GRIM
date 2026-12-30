"""Compare the pinned joint revisions on frozen Round 6 and Round 7 controls."""
import sys
from pathlib import Path
from contextlib import nullcontext
import numpy as np
import pandas as pd

HERE=Path(__file__).resolve().parent
OLD=HERE.parents[1]/'PO_REVIEW_7/R2'
sys.path.insert(0,str(OLD))
import replay
from replay import origin,body,m,checks,radar_frame_basis
from lips7 import EXTRA,AZ
import pressure
import contacts
from unittest.mock import patch

def run(mode):
    origin()
    contacts.run('base').assign(method=mode).to_csv(HERE/f'{mode}_contacts.csv',index=False)
    replay.CASES.update(EXTRA)
    # Reuse drawings only. No substitutions in the target estimator.
    with patch.object(pressure,'trial',lambda x:nullcontext()):
        for name,fn in [('pressure',pressure.random_lips),('short',pressure.short_lips),('guard',pressure.guard)]:
            current=pd.DataFrame(row for row in fn() if row['method']=='new').assign(method=mode)
            if name=='pressure':
                current=current.drop(columns=['skip_mm'])
                current['confirmation_mm']=2.5*current['weld_mm']
                print(current[['expected','miss','false_hit','wrong_place','list_change']].sum(),flush=True)
            current.to_csv(HERE/f'{mode}_{name}.csv',index=False)
    del replay.CASES['near']
    data={}
    for key in replay.CASES:
        for label,bounce in [('one',1),('auto',None)]:
            q=body.run(key,'base',bounce)
            data.update({f'{key}_{label}_{tag}':value for tag,value in q.items()})
            print(mode,key,label,q['rim_mm'],abs(q['amp']-q['batch']).max(),flush=True)
    np.savez_compressed(HERE/f'{mode}_prior.npz',**data)
    origin()

if __name__=='__main__':run(sys.argv[1])
