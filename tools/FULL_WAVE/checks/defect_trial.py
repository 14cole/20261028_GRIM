"""Instrument a full-operator defect correction on archived sectors or sweeps."""
from argparse import ArgumentParser
from contextlib import contextmanager
from pathlib import Path
import sys
from unittest.mock import patch

from fullwave.hierarchy import Budget,Hierarchy
from fullwave import correction as defect
from . import measure,tree_replay
from .mesh_trace import order


@contextmanager
def active(tolerance,log=None):
    """Apply a trial only inside the requested benchmark."""
    normal = Hierarchy._factor
    release = Budget.finish_factor
    def prepare(self,stats,cancel):
        return defect.prepare(self,stats,cancel,tolerance,normal)
    def finish(budget,f):
        if isinstance(f,defect.Inverse):
            if log is not None:
                log.update(f.log)
        release(budget,f)
    with patch.object(Hierarchy,'factor',prepare),patch.object(Budget,'finish_factor',finish):
        yield


def main():
    p = ArgumentParser()
    p.add_argument('tolerance',type=float)
    p.add_argument('--sector',type=Path)
    p.add_argument('--tag')
    p.add_argument('--old',action='store_true')
    a,args = p.parse_known_args()
    if not 1.e-5<=a.tolerance<=.1:
        raise ValueError('Choose a positive trial tolerance up to 0.1')
    if a.sector and not a.tag:
        raise ValueError('Name the trial with --tag')
    log = {}
    target = tree_replay if a.sector else measure
    report = target.report
    def record(key,begin,**data):
        report(key,begin,**data,defect=log,old=a.old,inverse_tolerance=a.tolerance)
    with active(a.tolerance,log),patch.object(target,'report',record),order(not a.old):
        if a.sector:
            tree_replay.run(a.sector,'ldl',a.tag,'current',False,800,3.,96)
        else:
            sys.argv[1:] = args
            measure.main()


if __name__=='__main__':
    main()
