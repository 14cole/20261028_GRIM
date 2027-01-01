"""Replay two observed pre- and post-mesh memory readings. Planning only."""
from argparse import ArgumentParser
from time import perf_counter
from unittest.mock import patch

import numpy as np

from fullwave import solve
from .baseline import fixture
from .mesh_trace import order
from .metrics import report
from .rocket_report import read


def run(index):
    old = read('results/pilot10_stage.jsonl')[index]
    assert old['case']=='plan'
    original, = old['plans']
    saved = original['hierarchy']
    start = original['budget_bytes']
    end = saved['allocate']+saved['reserve']
    if index==0:
        assert start>end
    else:
        assert start<end
    sequence = iter((start,start,end))
    t,az,el,_ = fixture('rocket',10.)
    begin = perf_counter()
    with order(index!=0),patch('fullwave.solver._memory_budget',side_effect=lambda _:next(sequence)):
        d, = solve(t,[10.],np.unique(az),np.unique(el),plan=True,
                   options=old['options'],**old['model'])
    assert d['dof']==original['dof']
    h = d['hierarchy']
    assert h['allocate']+h['reserve']+d['sweep_bytes']==d['budget_bytes']==min(start,end)
    assert d['estimated_bytes']<=d['budget_bytes']
    report('guard',begin,source=index,pre=start,post=end,ghz=10.,details=d)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('index',type=int,choices=(0,1))
    run(p.parse_args().index)
