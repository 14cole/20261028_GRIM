"""Recreate the dense-pilot low-rank comparison after preparing factor-3.npz."""
from pathlib import Path
import subprocess
import os
import sys


def run(out,threads,module,*args):
    env = dict(os.environ,OPENBLAS_NUM_THREADS=str(threads),MKL_NUM_THREADS=str(threads),
               OMP_NUM_THREADS=str(threads))
    subprocess.run([sys.executable,'-m','checks.'+module,*args],stdout=out,env=env,check=True)


if __name__=='__main__':
    with Path('results/range.jsonl').open('w') as out:
        for threads,batch in [(1,48),(4,64),(4,128)]:
            run(out,threads,'range_test','--batch',str(batch))
    with Path('results/hodlr_pilot.jsonl').open('w') as out:
        for threads,tol in [(1,'1e-5'),(4,'1e-4'),(4,'1e-5'),(4,'1e-6')]:
            run(out,threads,'hodlr_trial','--tol',tol)
