"""Controlled changes of paired coating mesh, integration or factor tolerance."""
from argparse import ArgumentParser
from contextlib import nullcontext
import sys
from unittest.mock import patch
from fullwave import miter,regions
from . import measure
from .mesh_trace import order


def run(ratio,strong=False):
    if ratio<1.:
        raise ValueError('Use an edge cap of at least one bulk side')
    structural = miter.split_offsets
    def trial(points,faces,delta,depth,h,limit,cancel):
        # split_offsets tests edge length against 1.85 times h.
        return structural(points,faces,delta,depth,h*(ratio/1.85),limit,cancel)
    system = regions.transmission_system
    def higher(mesh,symmetry,k,pairs,media,high,cancel,screen=None,laws=None):
        # Select the fine interaction quadrature without changing the
        # geometric fit, clearance thresholds or sizing policy.
        return system(mesh,symmetry,k,pairs,media,True,cancel,screen,laws)
    ordinary = measure.report
    def report(case,start,**record):
        return ordinary(case,start,cap_ratio=ratio,strong_rules=strong,**record)
    # Hold the order of tied collapses and flips fixed at the historical
    # survey control while changing the miter splitting cap.
    override = patch.object(regions,'transmission_system',higher) if strong else nullcontext()
    with order(False),patch.object(miter,'split_offsets',trial),patch.object(measure,'report',report),override:
        measure.main()


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--cap',required=True,type=float)
    p.add_argument('--strong',action='store_true')
    a,args = p.parse_known_args()
    sys.argv[1:] = args
    run(a.cap,a.strong)
