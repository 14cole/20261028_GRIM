"""Separate edge grading, combined-field share, size and quadrature effects."""
from argparse import ArgumentParser
import json
import os
from pathlib import Path
import subprocess
import sys

# Vary one or two related parameters at a time on the small training case.
VARIANTS = {
    'current':{},
    'share':dict(share=.01),
    'graded':dict(grading=.50),
    'size':dict(spacing=.16),
    'balanced':dict(spacing=.16,grading=.57),
    'finer':dict(spacing=.15,grading=.55),
    'quadrature':dict(quality='fine',spacing=.175,grading=.65,minimum=2600),
    'tighter':dict(quality='fine',spacing=.16,grading=.57,minimum=2600),
    'control':dict(quality='fine',spacing=.103,grading=.48,minimum=4800,
                   algorithm='hierarchical',rank_tolerance=5.e-6,compress_rhs=True)
}


def main():
    p = ArgumentParser()
    p.add_argument('variants',nargs='+',choices=VARIANTS)
    p.add_argument('--ghz',nargs='+',type=float,default=[1.5])
    p.add_argument('--threads',type=int,default=1)
    p.add_argument('--fixture',default='rocket')
    p.add_argument('--reference',default='ref')
    p.add_argument('--algorithm',default=None)
    a = p.parse_args()
    Path('scratch').mkdir(exist_ok=True)
    env = dict(os.environ,OPENBLAS_NUM_THREADS=str(a.threads),OMP_NUM_THREADS=str(a.threads),
               MKL_NUM_THREADS=str(a.threads))
    for g in a.ghz:
        for name in a.variants:
            config = dict(spacing=.175,grading=.65,minimum=2600,share=.03,threads=a.threads)
            config.update(VARIANTS[name])
            if a.algorithm:
                config['algorithm'] = a.algorithm
            suffix = f'-{a.fixture}-{g:g}.npy'
            cmd = [sys.executable,'-m','checks.measure',a.fixture,f'{g:g}',
                   '--options',json.dumps(config),'--save',f'scratch/edge-{name}{suffix}']
            if a.reference:
                cmd += ['--compare',f'scratch/{a.reference}{suffix}']
            subprocess.run(cmd,env=env,check=True)


if __name__=='__main__':
    main()
