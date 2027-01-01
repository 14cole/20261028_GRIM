"""Rerun the finned PEC sweep after making mesh priorities stable across CPUs."""
from argparse import ArgumentParser
import json
import os
from pathlib import Path
import subprocess
import sys

import numpy as np

from .matched_report import restore


PROFILES = {
    'default':{},
    'coarse':dict(algorithm='axial',quality='survey'),
    'lean':dict(algorithm='axial',spacing=.183,grading=.69,fin_refine=True),
    'tight':dict(quality='fine',spacing=.115,grading=.52,fin_refine=True,
                 algorithm='axial',leaf_size=1536,rank_tolerance=5.e-6,
                 scratch_dir='scratch',scratch_gb=23.5,cache_waves=True),
    'checked':dict(verify=True),
}


def launch(ghz,tag,options,plan):
    if not tag.isalnum():
        raise ValueError('Choose an alphanumeric tag')
    Path('scratch').mkdir(exist_ok=True)
    control = f'scratch/previous-control-{ghz:g}.npy'
    np.save(control,restore()[ghz,'reference'])
    path = f'scratch/current-{tag}-rocket-{ghz:g}.npy'
    cfg = dict(PROFILES.get(tag,{}),**options)
    cfg['threads'] = 4
    command = [sys.executable,'-m','checks.measure','rocket',str(ghz),
               '--save',path,'--options',json.dumps(cfg),'--compare',control]
    if plan:
        command.append('--plan')
    elif cfg.get('verify') or cfg.get('strict'):
        command += ['--grid',str(Path(path).with_suffix('.grim'))]
    print(f"{tag} {ghz:g} GHz",file=sys.stderr,flush=True)
    env = dict(os.environ,OPENBLAS_NUM_THREADS='4',MKL_NUM_THREADS='4',OMP_NUM_THREADS='4')
    result = subprocess.run(command,env=env,text=True,stdout=subprocess.PIPE,check=True)
    row = json.loads(result.stdout)
    print(json.dumps(dict(row,tag=tag),allow_nan=False),flush=True)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('tag')
    p.add_argument('--ghz',nargs='+',type=float,choices=[1.5,3.,4.],default=[1.5,3.,4.])
    p.add_argument('--options',type=json.loads,default={})
    p.add_argument('--plan',action='store_true')
    a = p.parse_args()
    if a.tag not in PROFILES and not a.options:
        p.error('Unknown tag. Supply --options or choose '+', '.join(PROFILES))
    for g in a.ghz:
        launch(g,a.tag,a.options,a.plan)
