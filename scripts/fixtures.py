"""Construct a partner error missed by the actual draw, on small asymmetric material systems."""
import json,os,sys
from pathlib import Path
import numpy as np
from paired import hm,ProbeStop,install
from census import inspect
import sample as driver
desc,arm,ref=sys.argv[1:]
state={}
def hook(lib,rule,seed):
    events=[]
    if arm=='dense':return events
    ctx=install(events,seed,arm,inspect)
    make=hm.BlockRow.__init__
    sequence={}
    def challenge(b,row,start,stop,ranges,u,v,kind=0):
        if kind==1 and v is not None and arm!='plain':
            idx=sequence.get(row,0)
            sequence[row]=idx+1
            pos=list(sequence).index(row)
            assert idx in (0,1)
            if pos==0 or (pos==1 and arm=='two'):
                t=ctx['ops'][idx]
                rows=np.arange(start,stop)
                cal=ctx['cal']
                val=hm._validation_rows(t.tree,len(cal),np.random.default_rng(seed))
                chosen=~np.isin(rows,cal)
                # Suppress evidence on the partner draw, not on the triggering channel.
                if idx==(1 if arm=='reverse' else 0):chosen &= ~np.isin(rows,val)
                u=u.copy()
                u[chosen]*=1.+2.e-6
        make(b,row,start,stop,ranges,u,v,kind)
    hm.BlockRow.__init__=challenge
    state['events']=events
    return events
driver.install=hook
try:
    driver.run(desc,'dense' if arm=='dense' else 'stock','audit',arm,ref,'34')
except ProbeStop:
    print(json.dumps(state['events'],default=int,allow_nan=False))
