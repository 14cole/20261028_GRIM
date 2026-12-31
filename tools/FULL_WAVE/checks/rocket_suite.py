"""Matched 360-look geometry and scoring of each solver against a common mesh.

Commands produce one JSON line per fresh process, with .npy fields in
scratch/. Preserve the frequency label in the saved names. There is no
measured truth for this airframe. Scores measure sensitivity or agreement.
"""
import argparse
import json
from pathlib import Path
import os
import subprocess
import sys

import numpy as np
from .metrics import score


COMMON = dict(quality='fine',spacing=.132,grading=.55,algorithm='hierarchical',
              rank_tolerance=.000005,compress_rhs=True)


def run(prefix,options,freq,reference=None,plan=False):
    Path('scratch').mkdir(exist_ok=True)
    env = dict(os.environ,OPENBLAS_NUM_THREADS='4',OMP_NUM_THREADS='4',MKL_NUM_THREADS='4')
    for g in freq:
        path = f'scratch/{prefix}-rocket-{g:g}.npy'
        cmd = [sys.executable,'-m','checks.measure','rocket',f'{g:g}',
               '--options',json.dumps(options),'--save',path]
        if reference:
            cmd += ['--compare',f'scratch/{reference}-rocket-{g:g}.npy']
        if plan:
            cmd += ['--plan']
        subprocess.run(cmd,env=env,check=True)


def detail(field,ref):
    scores = score(field[:,:2],ref[:,:2])
    j,ch = divmod(scores['index'],2)
    delta = 20*np.log10(np.maximum(abs(field[:,:2]),1.e-100)/np.maximum(abs(ref[:,:2]),1.e-100))
    weak = abs(ref[:,:2])<abs(ref[:,:2]).max()*.01
    scores.update(channel=['VV','HH'][ch],worst_az=int(j),
                  over_1dB=int(np.count_nonzero(~weak & (abs(delta)>1))),
                  misses=[[int(i),['VV','HH'][k],float(delta[i,k]),bool(weak[i,k])]
                          for i,k in zip(*np.nonzero(abs(delta)>3))])
    return scores


def compare(files,reference='ref'):
    for path in files:
        for line in Path(path).read_text().splitlines():
            row = json.loads(line)
            if row.get('name')!='rocket' or row.get('case') not in ('baseline','production'):
                continue
            g = row['ghz']
            f = row.get('save') or f'scratch/base-rocket-{g:g}.npy'
            target = f'scratch/{reference}-rocket-{g:g}.npy'
            if Path(f)==Path(target):
                raise ValueError('Use a separate reference run')
            data,ref = np.load(f),np.load(target)
            if len(data)!=360 or len(ref)!=360:
                raise ValueError("Both runs must illuminate 360 azimuths at zero elevation")
            detail_row = {k:row[k] for k in ('case','ghz','seconds','peak_MiB','cpu','system','threads')}
            detail_row.update(dof=row.get('details',row)['dof'],source=str(path),fields=f,
                              reference=target,**detail(data,ref))
            print(json.dumps(detail_row,allow_nan=False),flush=True)


if __name__=='__main__':
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest='action',required=True)
    a = sub.add_parser('run')
    a.add_argument('prefix',help='Use ref for the finer common comparison')
    a.add_argument('--ghz',type=float,nargs='+',default=[1.5,3.,4.])
    a.add_argument('--options',type=json.loads)
    a.add_argument('--plan',action='store_true')
    a.add_argument('--reference',default=None,help='Prefix of saved reference fields')
    a = sub.add_parser('score')
    a.add_argument('files',nargs='+')
    a.add_argument('--reference',default='ref')
    args = p.parse_args()
    if args.action=='run':
        ref = args.prefix=='ref'
        opts = args.options if args.options is not None else COMMON if ref else {}
        target = args.reference or ('base' if ref else 'ref')
        run(args.prefix,opts,args.ghz,None if target=='none' or args.plan else target,args.plan)
    else:
        compare(args.files,args.reference)
