"""Run the same streamed factors with alternate projection retention."""
import argparse
import functools
import json
import os
from pathlib import Path
import subprocess
import sys

from fullwave import hierarchy
from . import measure


def sweep(ghz,threads,leaf,quality,algorithm,rev):
    base = f'scratch/{"projected" if ghz==1.5 else "local"}-rocket-{ghz:g}.npy'
    if quality=='standard':
        base = f'scratch/standard-rocket-{ghz:g}.npy'
    if not Path(base).exists():
        raise ValueError('Run the matching dense profile first')
    env = dict(os.environ,OPENBLAS_NUM_THREADS=str(threads),MKL_NUM_THREADS=str(threads),
               OMP_NUM_THREADS=str(threads))
    config = json.dumps(dict(quality=quality,threads=threads,algorithm=algorithm,leaf_size=leaf))
    for method in ['base','trim','variable'][::(-1 if rev else 1)]:
        name = f'scratch/{method}-{algorithm}-{quality}-{leaf}-rocket-{ghz:g}.npy'
        call = [sys.executable,'-m','checks.trim_sweep','--single',method,'rocket',str(ghz),
                '--options',config,'--compare',base,'--save',name]
        result = subprocess.run(call,stdout=subprocess.PIPE,text=True,env=env,check=True)
        print(json.dumps(dict(json.loads(result.stdout),method=method)),flush=True)


if __name__=='__main__':
    if sys.argv[1:2]==['--single']:
        method = sys.argv[2]
        del sys.argv[1:3]
        hierarchy.approximate = functools.partial(hierarchy.approximate,trim=method!='base',
                                                   adaptive=method=='variable')
        measure.main()
    else:
        p = argparse.ArgumentParser()
        p.add_argument('--ghz',type=float,default=1.5)
        p.add_argument('--threads',type=int,default=4)
        p.add_argument('--leaf',type=int,default=512)
        p.add_argument('--quality',default='survey')
        p.add_argument('--algorithm',default='hierarchical')
        p.add_argument('--rev',action='store_true')
        sweep(**vars(p.parse_args()))
