"""Repeat preflight of past wedge inputs to check which formerly quiet cases get warnings."""
from pathlib import Path
from time import perf_counter

from fullwave import solve
from .air_prism import THETA
from .bevel_wave import surface
from .edge_layer import geometry_at
from .metrics import report
from .rocket_report import read


def name(r):
    return r.get('label') or '-'.join([r['name'],r['method'],r['quality']])


def pilot():
    for file in ('edge_layer','wedge'):
        for r in read(Path('results',file+'.jsonl')):
            if r['method'].isdigit() or file=='wedge' and r['method']!='plain':
                continue
            yield file,r


def run():
    for file,r in pilot():
        start = perf_counter()
        if file=='wedge':
            t,desc = surface(r['name'],r['sides'],True)
        else:
            t,desc = geometry_at(r['name'],r['sides'])
        opt = dict(r['options'],threads=1)
        d, = solve(t,[r['ghz']],[0.],90.-THETA,**desc,options=opt,plan=True,progress=None)
        assert d['dof']==r['details']['dof']
        report('plan',start,file=file,label=name(r),dof=d['dof'],before=r['details']['alerts'],
               alerts=d['alerts'],acute=d.get('acute_wedges'))


if __name__=='__main__':
    run()
