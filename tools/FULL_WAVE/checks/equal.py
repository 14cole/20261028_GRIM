"""Explore comparator resolution. Keep the implementation itself unchanged."""
from argparse import ArgumentParser
from pathlib import Path
import ast
import json
import os
import subprocess
import sys
from time import perf_counter
import numpy as np

from .matched import control


def launch(g,factor,plan,limit,revised=False,sharp=False):
    if not np.isfinite(factor) or not .2<=factor<=3.:
        raise ValueError('Expected a scale factor between 0.2 and 3')
    reference = control(g)
    prefix = 'sharp' if sharp else 'revised' if revised else 'scaled'
    target = f'scratch/{prefix}-{factor:g}-rocket-{g:g}.npy'
    if not Path(reference).is_file():
        from .matched_report import restore
        Path('scratch').mkdir(exist_ok=True)
        reference = f'scratch/csv-control-{g:g}.npy'
        np.save(reference,restore()[g,'reference'])
    env = dict(os.environ,OPENBLAS_NUM_THREADS='4',OMP_NUM_THREADS='4',MKL_NUM_THREADS='4')
    cmd = [sys.executable,'-m','checks.baseline','rocket',str(g),'--factor',str(factor),
           '--limit',str(limit),'--compare',reference,'--save',target]
    if sharp or revised:
        cmd.append('--sharp' if sharp else '--revised')
    start = perf_counter()
    trial = subprocess.run(cmd+['--plan'],env=env,stdout=subprocess.PIPE,text=True,check=True)
    estimate = ast.literal_eval(trial.stdout.strip())
    combined = dict(ghz=g,factor=factor,estimated_GiB=float(estimate['GiB']),
                    limit_GiB=limit,dof=int(estimate['dof']),side=float(estimate['side']))
    if sharp or revised:
        from .baseline import SHARP,REVISED
        combined['rev'] = SHARP if sharp else REVISED
    if plan or combined['estimated_GiB']>limit:
        print(json.dumps(dict(case='plan',**combined,over_limit=combined['estimated_GiB']>limit)),flush=True)
        return
    print(f"{g:g} GHz, scale {factor:g} and {combined['dof']:,} currents",file=sys.stderr,flush=True)
    t = subprocess.run(cmd,env=env,stdout=subprocess.PIPE,text=True,check=True)
    r = json.loads(t.stdout)
    assert r['case']=='baseline' and r['dof']==combined['dof']
    if sharp or revised:
        assert r['rev']==combined['rev']
    r.update(combined,save=target,reference=reference,end_to_end_s=perf_counter()-start)
    print(json.dumps(r,allow_nan=False),flush=True)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('ghz',type=float,choices=[1.5,3.,4.])
    p.add_argument('factor',nargs='+',type=float)
    p.add_argument('--limit',type=float,default=11.)
    p.add_argument('--plan',action='store_true')
    version = p.add_mutually_exclusive_group()
    version.add_argument('--revised',action='store_true')
    version.add_argument('--sharp',action='store_true')
    args = p.parse_args()
    for f in args.factor:
        launch(args.ghz,f,args.plan,args.limit,args.revised,args.sharp)
