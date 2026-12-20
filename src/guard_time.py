"""Confirm elapsed time for the guarded candidate in independent fresh processes."""
import sys,json,hashlib
from pathlib import Path
import numpy as np
import time_run as t
from guard import guarded
import spectrum as sp

if __name__=='__main__':
    tag,arm,rep=sys.argv[1:]
    case,mode,cols,n,threads=t.profiles[tag]
    inc=json.loads(Path('raw/'+case+'-points.json').read_text())['roots'][0]
    a=(np.arange(cols)*360/cols+inc['inc'])%360
    o=np.r_[np.mod(inc['obs']+np.arange(n-1)*360/(n-1),360.),inc['obs']+.003]
    if arm=='guarded':t.K.farfield=guarded
    v,rec=t.model.run(case,mode,a,o,threads=threads,rhs='auto')
    key='timing/'+tag+'-'+('direct' if arm=='direct' else 'spectral')
    assert rec['gate'] and np.array_equal(v,np.load(key+'.npy',allow_pickle=False))
    assert bool(sp.trace)==(arm=='guarded')
    rec.update(arm=arm,trial=int(rep),profile=tag,trace=sp.trace)
    with open('guarded/'+tag+'-'+arm+'-'+rep+'.json','x') as f:json.dump(rec,f,indent=1)
    print(tag,arm,rep,rec['seconds'],rec['rss'],flush=True)
