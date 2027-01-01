"""Fixed single-grid comparisons in the gap between default and verification."""
from argparse import ArgumentParser
from pathlib import Path
import json
import os
import subprocess
import sys

import numpy as np

from .audit import csv_fields
from .coated_suite import model


# Standard quadrature throughout. Carry the splitRim skin setting over
# to metal. Use the nominal edge lengths of the second verification
# grid for each wall, and test shortening just the graded rim.
CASES = [
    ('metal','edge',.16,.585),
    ('metal','splitRim',.142,.58),
    ('metal','short',.1232,.585),
    ('skin','edge',.142,.47),
    ('skin','short',.1232,.585),
]
GHZ = 1.5


def run(plan):
    folder = Path('scratch')
    folder.mkdir(exist_ok=True)
    controls = {
        'metal':csv_fields('matched_fields',2)[str(GHZ),'reference'],
        'skin':csv_fields('loaded_fields')['fine'],
    }
    env = dict(os.environ,OPENBLAS_NUM_THREADS='4',OMP_NUM_THREADS='4',MKL_NUM_THREADS='4')
    for group,tag,spacing,grading in CASES:
        label = group+'-'+tag
        print(label,file=sys.stderr,flush=True)
        options = dict(threads=4,quality='standard',fin_refine=True,
                       spacing=spacing,grading=grading,
                       algorithm='axial' if group=='metal' else 'symmetric')
        cmd = [sys.executable,'-m','checks.measure','rocket',str(GHZ),'--options',json.dumps(options)]
        if group=='skin':
            cmd += ['--model',json.dumps(model('loaded'))]
        if plan:
            cmd.append('--plan')
        else:
            control = str(folder/('intermediate-'+group+'-control.npy'))
            np.save(control,controls[group])
            cmd += ['--compare',control,'--save',str(folder/('intermediate-'+label+'.npy'))]
        result = subprocess.run(cmd,env=env,text=True,stdout=subprocess.PIPE,check=True)
        row = json.loads(result.stdout)
        row.update(tag=tag,group=group)
        print(json.dumps(row,allow_nan=False),flush=True)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--plan',action='store_true')
    run(**vars(p.parse_args()))
