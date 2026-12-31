"""Compare surface and material models of the scaled body in fresh processes."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys


def model(key):
    spec = dict(minus='pec',plus='air')
    data = dict(blocks={'*':spec})
    if key=='layer':
        spec['layers'] = [dict(material='outer',thickness_m=.002)]
        data['materials'] = dict(outer=dict(eps=[2.72,-.08],mu=[1.15,-.02]))
    else:
        spec['impedance'] = dict(loaded=[100.,15.],inductive=[5.,245.],capacitive=[10.,-163.])[key]
    return data


def run(kind,tag,ghz,options,reference,plan,threads,full_leaves=False):
    Path('scratch').mkdir(exist_ok=True)
    env = dict(os.environ,OPENBLAS_NUM_THREADS=str(threads),OMP_NUM_THREADS=str(threads),
               MKL_NUM_THREADS=str(threads))
    config = dict(quality='survey',algorithm='symmetric',threads=threads)
    if tag=='fine':
        config.update(quality='fine',spacing=.132,grading=.55,rank_tolerance=5.e-6)
    config.update(options)
    for g in ghz:
        prefix = f'{kind}-{tag}'
        path = f'scratch/{prefix}-rocket-{g:g}.npy'
        worker = 'checks.diagonal_control' if full_leaves else 'checks.measure'
        cmd = [sys.executable,'-m',worker,'rocket',f'{g:g}','--options',json.dumps(config),
               '--model',json.dumps(model(kind)),'--save',path]
        if plan:
            cmd.append('--plan')
        elif reference:
            if reference==tag:
                raise ValueError('Use a different label for the reference')
            cmd += ['--compare',f'scratch/{kind}-{reference}-rocket-{g:g}.npy']
        subprocess.run(cmd,env=env,check=True)


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('kind',choices=('loaded','inductive','capacitive','layer'))
    p.add_argument('tag')
    p.add_argument('--ghz',nargs='+',type=float,default=[1.5,3.,4.])
    p.add_argument('--options',type=json.loads,default={})
    p.add_argument('--threads',type=int,default=4)
    p.add_argument('--plan',action='store_true')
    p.add_argument('--reference')
    p.add_argument('--full-leaves',action='store_true',help='Control with full symmetric leaves on disk')
    run(**vars(p.parse_args()))
