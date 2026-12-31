"""Re-run all the supplied round-body frequencies in isolated Python processes."""
import argparse
from pathlib import Path
import os
import subprocess
import sys
import json
import numpy as np


def family(prefix='standard',options=None,omit=None):
    os.environ.update(OPENBLAS_NUM_THREADS='4',OMP_NUM_THREADS='4',MKL_NUM_THREADS='4')
    for name in ['ball','can','disk','spindle']:
        with np.load(Path('scratch/fixtures')/(name+'.npz')) as data:
            freqs = data['ghz']
        for freq in freqs:
            key = f'{name}-{freq:g}'
            if omit and key in omit:
                continue
            cmd = [sys.executable,'-m','checks.measure',name,f'{freq:g}','--save',f'scratch/{prefix}-{key}.npy',
                   '--options',json.dumps(options or {})]
            subprocess.run(cmd,check=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--prefix',default='standard')
    parser.add_argument('--options',type=json.loads)
    parser.add_argument('--omit',nargs='+')
    args = parser.parse_args()
    family(**vars(args))
