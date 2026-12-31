"""External dense timings for every reference case under a common harness."""
from pathlib import Path
import os
import subprocess
import sys
import numpy as np


def run():
    os.environ.update(OPENBLAS_NUM_THREADS='4',OMP_NUM_THREADS='4',MKL_NUM_THREADS='4')
    for name in ['ball','can','disk','spindle']:
        with np.load(Path('scratch/fixtures')/(name+'.npz')) as data:
            freqs = data['ghz']
        for ghz in freqs:
            subprocess.run([sys.executable,'-m','checks.baseline',name,f'{ghz:g}',
                            '--save',f'scratch/family-base-{name}-{ghz:g}.npy'],check=True)


if __name__=='__main__':
    run()
