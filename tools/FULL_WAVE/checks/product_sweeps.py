"""Measure a complete material sweep with alternate BLAS reduction lengths."""
from argparse import ArgumentParser
from contextlib import nullcontext
from unittest.mock import patch

from . import blas_runs
from .coated_suite import model
from .metrics import report
from .product_tiles import alternative, DEPTH


def options(kind):
    assert kind=='skin'
    return (dict(threads=4,quality='survey',algorithm='symmetric',leaf_size=1280,
                 rank_tolerance=1.e-5,scratch_dir='scratch',cache_waves=False),model('loaded'))


def run(method,turn,plan):
    trial = nullcontext({}) if method=='ordinary' else alternative(method)
    def emit(label,start,**data):
        report('product_sweep' if not plan else 'product_plan',start,method=method,
               changes=counts,**data)
    with trial as counts,patch.object(blas_runs,'options',options),patch.object(blas_runs,'report',emit):
        blas_runs.case('skin',turn,4.,plan)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('method',choices=['ordinary',*DEPTH])
    p.add_argument('turn',type=int)
    p.add_argument('--plan',action='store_true')
    run(**vars(p.parse_args()))
