"""Regenerate baseline table and lock comparison fields in local scratch."""
from pathlib import Path
import os
import subprocess
import sys

CASES = [('ball', '1.3091'), ('can', '1'), ('disk', '1.5'), ('spindle', '1'),
         ('rocket', '1.5'), ('rocket', '3'), ('rocket', '4')]


def main():
    os.environ.update(OPENBLAS_NUM_THREADS='4', OMP_NUM_THREADS='4', MKL_NUM_THREADS='4')
    Path('results').mkdir(exist_ok=True)
    output = Path('results/baseline.tmp')
    with output.open('w') as out:
        for name, ghz in CASES:
            print(name, ghz, flush=True)
            subprocess.run([sys.executable, '-m', 'checks.baseline', name, ghz, '--save',
                            f'scratch/base-{name}-{ghz}.npy'], stdout=out, check=True)
    output.replace('results/baseline.jsonl')


if __name__ == '__main__':
    main()
