"""Time the full public hierarchical solver and compare with dense fields."""
from pathlib import Path
import json
import os
import subprocess
import sys
import numpy as np

from .metrics import score


def trial(out,ghz,tol,leaf=1280,precision='auto',threads=4):
    tag = f'hr{tol:g}-{leaf}-{precision}-rocket-{ghz:g}'
    field = Path('scratch')/(tag+'.npy')
    cmd = [sys.executable,'-m','checks.measure','rocket',f'{ghz:g}','--options',
           json.dumps(dict(quality='survey',algorithm='hierarchical',precision=precision,
                           leaf_size=leaf,rank_tolerance=tol)),
           '--save',str(field),'--compare',f'scratch/base-rocket-{ghz:g}.npy']
    env = dict(os.environ,OPENBLAS_NUM_THREADS=str(threads),MKL_NUM_THREADS=str(threads),
               OMP_NUM_THREADS=str(threads))
    result = subprocess.run(cmd,env=env,stdout=subprocess.PIPE,text=True,check=True)
    row = json.loads(result.stdout)
    prefix = 'projected' if ghz==1.5 else 'local'
    if row['case']=='production':
        dense = np.load(f'scratch/{prefix}-rocket-{ghz:g}.npy')
        approx = np.load(field)
        row['dense'] = score(approx[:,:2],dense[:,:2])
        row['dense']['all_pol_peak'] = float(abs(approx-dense).max()/abs(dense).max())
    print(json.dumps(row),file=out,flush=True)


if __name__=='__main__':
    with Path('results/stream_trial.jsonl').open('w') as out:
        for item in [(1.5,1.e-5,512),(3.,1.e-5),(3.,1.e-4),(4.,1.e-5)]:
            trial(out,*item)
