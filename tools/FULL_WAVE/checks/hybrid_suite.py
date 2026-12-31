"""Run the coupled tests in fresh, single-threaded processes."""
from argparse import ArgumentParser
from pathlib import Path
import os
import subprocess
import sys


def cases():
    yield 'link',[['hybrid_link']]
    labels = 'taps stationary matched phase exterior slab aligned'.split()
    yield 'stages',[['hybrid_stages',v] for v in labels]
    yield 'trace',[['hybrid_trace','--cells',n] for n in (10,6,8,12)]
    yield 'mesh',[['hybrid_mesh',m] for m in (120,138,180,260,420,650)]
    rows = ('gauss 2 .16','midpoint 2 0','gauss 3 0','midpoint 3 0','gauss 4 0')
    yield 'sampling',[['hybrid_sampling',*line.split()] for line in rows]
    yield 'ablation',[['hybrid_runs','dielectric','--cells',10,'--looks',1,'--label',q]
                      for q in ('phase','stationary','matched','exterior')]
    energy = ['balance','--names','coupled','coupled_loss','--minimum',240,'--threads',1,
              '--ghz',.52,'--order',11,'--volume-cells',6]
    yield 'energy',[[*energy,'--initial-contacts']]
    yield 'balance',[energy]
    for label,name in [('taps','taps'),('exterior','exterior'),('aligned','final')]:
        yield name,[['hybrid_runs',kind,'--cells',c,'--label',label] for c in (6,10)
                    for kind in ('air','dielectric','magnetic','separated')]


def run(groups):
    env = dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
    for name,rows in cases():
        if groups and name not in groups:
            continue
        data = []
        for module,*args in rows:
            print(name,module,*args,file=sys.stderr,flush=True)
            cmd = [sys.executable,'-m','checks.'+module,*map(str,args)]
            data.append(subprocess.check_output(cmd,env=env,text=True))
        Path(f'results/hybrid_{name}.jsonl').write_text(''.join(data),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--only',nargs='+',choices=list(dict(cases())))
    run(p.parse_args().only)
