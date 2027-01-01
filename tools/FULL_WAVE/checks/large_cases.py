"""Budget and rerun the largest sweeps on this branch, one solver process per case."""
from argparse import ArgumentParser
import json
import os
from pathlib import Path
import subprocess
import sys
import numpy as np

from .coated_suite import model
from .host_load import sample,interval
from .large_pec import load

# Every configuration below is paired with a recorded options object in
# the output. Large memory estimates are useful even on a smaller computer.
PROFILES = {
    'same':('pec',True,{}),
    'other':('pec',False,dict(quality='standard',spacing=.194)),
    'standard':('pec',False,dict(quality='standard')),
    'bulk':('pec',False,dict(spacing=.24)),
    'skin':('loaded',True,{}),
    'economy':('loaded',False,dict(spacing=.24)),
    'regular':('loaded',False,dict(quality='standard')),
    'bevel':('layer',False,dict(bevel_ratio=3.)),
    'explicit':('layer',False,{}),
}


def settings(tag,options=None):
    kind,legacy,updates = PROFILES[tag]
    cfg = dict(threads=4,quality='survey',scratch_dir='scratch',scratch_gb=27.7,pack_scratch=True)
    if kind=='pec':
        cfg.update(algorithm='axial',leaf_size=1280)
    else:
        cfg.update(algorithm='symmetric',leaf_size=2048,rank_tolerance=3.e-5)
    cfg.update(updates)
    cfg.update(options or {})
    return kind,legacy,cfg


def run(tag,ghz,options,plan,label):
    name = label or tag
    if not name.isalnum():
        raise ValueError('Use an alphanumeric name for the sweep')
    kind,legacy,cfg = settings(tag,options)
    module = 'checks.legacy_measure' if legacy else 'checks.measure'
    folder = Path('scratch')
    folder.mkdir(exist_ok=True)
    args = [sys.executable,'-m',module,'rocket',str(ghz),'--options',json.dumps(cfg)]
    if kind!='pec':
        args += ['--model',json.dumps(model(kind))]
    if plan:
        args += ['--plan']
    else:
        args += ['--save',str(folder/f'large-{name}-rocket-{ghz:g}.npy')]
        if ghz==10. and kind!='layer':
            source,filename = ('direct','large_pec.csv') if kind=='pec' else ('loaded10','large_skin.csv')
            ref = folder/f'archived-{source}.npy'
            np.save(ref,load(source,filename))
            args += ['--compare',str(ref)]
    env = dict(os.environ,OPENBLAS_NUM_THREADS='4',OMP_NUM_THREADS='4',MKL_NUM_THREADS='4')
    print(name,ghz,'GHz',file=sys.stderr,flush=True)
    before = sample()
    out = subprocess.run(args,check=True,stdout=subprocess.PIPE,text=True,env=env)
    window = interval(before,sample())
    row = json.loads(out.stdout)
    if window is not None:
        row.update(host=window)
    assert row['case'] in ['plan' if plan else 'production','refused']
    row.update(kind=kind,legacy=legacy,tag=tag,label=name,plan=plan)
    print(json.dumps(row,allow_nan=False),flush=True)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('tag',choices=PROFILES)
    p.add_argument('--ghz',type=float,default=10.)
    p.add_argument('--options',type=json.loads)
    p.add_argument('--label')
    p.add_argument('--plan',action='store_true')
    run(**vars(p.parse_args()))
