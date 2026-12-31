"""Run each method independently, including the same incident fields."""
from argparse import ArgumentParser
import os
from pathlib import Path
import subprocess
import sys


def cases(name):
    if name=='near':
        for n in (1,64):
            for order in (0,10,16,22):
                method = ['direct'] if not order else ['planes','--order',order]
                yield [*method,'--name','rocket','--looks',n,'--preconditioner','near']
        return
    if name=='balls':
        yield ['reference']
        orders = (4,7,10)
    else:
        orders = (10,16,22)
    # The 64-look direct run also writes the algebraic control.
    prefix = ['--name',name]
    for n in (64,1):
        common = [*prefix,'--looks',n]
        for method in ('dense','direct'):
            yield [method,*common]
        for order in orders:
            yield ['planes',*common,'--order',order]
    if name=='balls':
        for b in (2,16):
            yield ['planes',*prefix,'--order',10,'--block',b]


def run(names):
    env = dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
    for name in names:
        rows = []
        for case in cases(name):
            print(*case,file=sys.stderr,flush=True)
            rows.append(subprocess.check_output([sys.executable,'-m','checks.fmm_trial',*map(str,case)],
                                                env=env,text=True))
        Path(f'results/fmm_{name}.jsonl').write_text(''.join(rows),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--names',nargs='+',default=['balls','rocket','near'],choices=['balls','rocket','near'])
    run(p.parse_args().names)
