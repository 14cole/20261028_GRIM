"""Tighten both stages only on the high contrast flux rows, with the opposite polarization untouched."""
from unittest.mock import patch
import sys, json
from pathlib import Path
import model, selective, probe, transfer
from audit import grid
from ghost_backend.compressed.hmatrix import HMatrixOperator

def both(mask,a,b,cols):
    if mask is None or not mask[a:b].any():return 1.,1.
    return .5,.5

def run(case,n,seed,arm):
    angles=probe.inputs(n) if case in ('grain','dual') else grid(case)
    init=HMatrixOperator.__init__
    def reset(self,*args,**kwargs):
        if seed:kwargs['seed']=seed
        return init(self,*args,**kwargs)
    with patch.object(HMatrixOperator,'__init__',reset),patch.object(selective,'scale',both):
        if arm in ('interface','lu'):
            probe.experiment(n,case,*angles,arm,'targeted',stem='t'+str(seed))
        else:
            assert seed==0 and case=='grain'
            selective.mode='interface'
            a,r=model.run(case,'weighted',*angles,n=n)
            ref=json.loads(Path(f'targeted/grain{n}t0-interface.json').read_text())
            assert r['digest']==ref['digest'] and r['requests']==ref['requests'] and r['gate']
            r.update(profile='target'+str(n),arm='interface',trial=int(arm))
            with open(f'bench/target{n}-interface-{arm}.json','x') as f:json.dump(r,f,allow_nan=False)
            print(arm,round(r['seconds'],2),r['rss'],r['requests'],flush=True)
if __name__=='__main__':run(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4])
