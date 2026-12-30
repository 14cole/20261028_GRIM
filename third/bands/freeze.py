"""Causal intervention only. Keep all material properties fixed at the tie."""
from jobs import sol, run, patch
from weak import X, MU
from audit import read,truth,db
from pathlib import Path
import numpy as np
import json


def crossover(x):
    exact = dict(family='rank',x=x,delta=0.,outer_mu=MU)
    ref,_,_=truth(exact)
    records=read()
    for side in (-1e-8,1e-8):
        measured=next(rec for rec in records if rec['job']==dict(exact,delta=side))
        degrees=measured['weights'][0]
        def force(media,*args,**kwargs):
            assert len(media)==len(degrees)==3
            return list(np.exp(1j*np.deg2rad(degrees)))
        with patch.object(sol,'_region_equation_weights',force):
            result=run(exact)
        result['borrowed_from_delta']=side
        for pol in ['VV','HH']:
            z=complex(*result[pol][0][1:])
            a=complex(*measured[pol][0][1:])
            result[pol+'_level_residual_dB']=db(z,a)
            result[pol+'_complex_residual_pct']=100*abs((z-a)/ref)
        print(json.dumps(result),flush=True)


if __name__=='__main__':
    crossover(X)
