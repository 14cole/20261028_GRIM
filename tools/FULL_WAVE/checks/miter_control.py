"""Change only the maximum shared edge size of the coating experiment."""
from argparse import ArgumentParser
import sys
from unittest.mock import patch
from fullwave import miter
from . import measure
from .mesh_trace import order


def run(ratio):
    if ratio<1.:
        raise ValueError('Use an edge cap of at least one bulk side')
    structural = miter.split_offsets
    def trial(points,faces,delta,depth,h,limit,cancel):
        # split_offsets tests edge length against 1.85 times h.
        return structural(points,faces,delta,depth,h*(ratio/1.85),limit,cancel)
    ordinary = measure.report
    def report(case,start,**record):
        return ordinary(case,start,cap_ratio=ratio,**record)
    # Hold the order of tied collapses and flips fixed at the historical
    # survey control while changing the miter splitting cap.
    with order(False),patch.object(miter,'split_offsets',trial),patch.object(measure,'report',report):
        measure.main()


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--cap',required=True,type=float)
    a,args = p.parse_known_args()
    sys.argv[1:] = args
    run(a.cap)
