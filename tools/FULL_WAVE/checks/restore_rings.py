"""Recover just the immutable controls needed by later rotational studies."""
from argparse import ArgumentParser
from pathlib import Path

import numpy as np

from .compete_report import restore
from .rim_compete import TARGETS,cache,THETA


def prepare(keys):
    data = restore()
    Path('scratch').mkdir(exist_ok=True)
    for key in keys:
        for method in ('reference','standard'):
            field = data[key,method]
            if field.shape!=(len(THETA),2 if method=='reference' else 4):
                raise ValueError('Unexpected number of stored directions or polarizations')
            path = cache(key,method)
            if path.exists():
                with np.load(path,allow_pickle=False) as f:
                    np.testing.assert_array_equal(f['field'],field)
                    np.testing.assert_array_equal(f['theta'],THETA)
                continue
            arrays = dict(field=field,theta=THETA)
            if method=='reference':
                arrays['coarse'] = data[key,'coarse']
            with path.open('xb') as f:
                np.savez(f,**arrays)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('targets',nargs='*')
    opts = p.parse_args()
    if any(k not in TARGETS for k in opts.targets):
        p.error('Choose among '+', '.join(TARGETS))
    prepare(opts.targets or TARGETS)
