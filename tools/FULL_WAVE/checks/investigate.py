"""Rebuild the preselection tables in isolated processes, one at a time."""
import os
import subprocess
import sys
from pathlib import Path


def study(name, module, commands):
    path = Path('results', name+'.jsonl')
    with path.with_suffix('.tmp').open('w') as out:
        for args in commands:
            print(module, args, flush=True)
            subprocess.run([sys.executable, '-m', 'checks.'+module, *args.split()],
                           stdout=out, check=True)
    path.with_suffix('.tmp').replace(path)


def main():
    os.environ.update(OPENBLAS_NUM_THREADS='4', OMP_NUM_THREADS='4', MKL_NUM_THREADS='4')
    Path('scratch').mkdir(exist_ok=True)
    Path('results').mkdir(exist_ok=True)
    study('equations', 'equations', ['conductor', 'material', 'fe'])
    study('quadrature', 'quadrature', [''])
    study('penalty', 'penalty', [''])
    study('sweeps', 'sweeps', [''])
    study('elements', 'elements',
          [f'{level} {family} {order} {flag}' for family in ['rt0', 'bdm1', 'rt1']
           for level, order in [(0, 5), (0, 9), (1, 6)] for flag in ['', '--curved']])
    study('volume', 'dipoles', [f'{n} {s} {eps}' for eps in ['2.5-0.1j', '8']
                                for n, s in [(4, 1), (4, 4), (6, 1), (6, 4), (8, 4)]])
    study('separation', 'separation', [''])
    study('symmetry', 'symmetry_trial', [''])
    study('algebra', 'algebra', ['generate', 'gmres 1', 'gmres 8', 'lu 1', 'lu 8', 'lu',
                                'sytrf', 'single', 'refine', 'blr', 'hodlr', 'fft', 'svd',
                                'blr 360 .001', 'hodlr 360 .001'])


if __name__ == '__main__':
    main()
