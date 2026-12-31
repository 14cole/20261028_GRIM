"""Run both solvers on the same host with no other solver running.

This uses the external test dependency described in METHOD.md. No external
solver or stored comparison fields are needed by the standalone application.
"""
from argparse import ArgumentParser
import json
import os
from pathlib import Path
import subprocess
import sys


PROFILES = {
    'standard':dict(fin_refine=False),
    'fins':dict(fin_refine=True),
    'axial':dict(fin_refine=True,algorithm='axial'),
    'survey':dict(quality='survey'),
    'baseline':None,
}
DEFAULT = ['standard','axial','fins','baseline']


def control(ghz):
    tag = 'edge-control' if ghz==1.5 else 'ref'
    return f'scratch/{tag}-rocket-{ghz:g}.npy'


def launch(method,ghz):
    env = dict(os.environ,OPENBLAS_NUM_THREADS='4',OMP_NUM_THREADS='4',MKL_NUM_THREADS='4')
    options = PROFILES[method]
    module = 'checks.baseline' if options is None else 'checks.measure'
    target = f'scratch/matched-{method}-rocket-{ghz:g}.npy'
    reference = control(ghz)
    if not Path(reference).is_file():
        raise FileNotFoundError('Generate the common controls first. Missing '+reference)
    cmd = [sys.executable,'-m',module,'rocket',f'{ghz:g}','--save',target,'--compare',reference]
    if options is not None:
        # Historical controls used the pre-crossover dense-memory rule.
        # Pin the outcome even if the host memory allowance is different.
        if method in ('standard','fins'):
            options = dict(options,algorithm='hierarchical' if method=='fins' and ghz==4. else 'dense')
        cmd.extend(['--options',json.dumps(dict(options,threads=4))])
    print(f'Running {method} at {ghz:g} GHz',file=sys.stderr,flush=True)
    proc = subprocess.run(cmd,env=env,check=True,stdout=subprocess.PIPE,text=True)
    r = json.loads(proc.stdout)
    if r['case'] not in ('production','baseline','refused'):
        raise ValueError('Missing complete measurement')
    r.update(method=method,reference=reference,save=target)
    print(json.dumps(r,allow_nan=False),flush=True)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--ghz',type=float,default=[1.5,3.,4.],choices=[1.5,3.,4.],nargs='+')
    p.add_argument('--methods',choices=PROFILES,nargs='+',default=DEFAULT)
    args = p.parse_args()
    for frequency in args.ghz:
        for method in args.methods:
            launch(method,frequency)
