"""Cross-check the independent Fourier meridian assembly and contact laws."""
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter
import numpy as np

from .flange import CASES,geometry
from .ghost_compare import data,FREQUENCIES,misses
from .ring_trace import backscatter
from .metrics import report,score

LEVELS = {
    'coarse':dict(per_wave=14,grading=2,modes=10,order=5,near=9,angular=22),
    'medium':dict(per_wave=22,grading=4,modes=12,order=6,near=11,angular=27),
    'fine':dict(per_wave=32,grading=6,modes=14,order=7,near=13,angular=34),
    'tight':dict(per_wave=44,grading=8,modes=15,order=8,near=15,angular=40)
}


def run(name,level,bridge=False):
    root = Path('scratch')
    root.mkdir(exist_ok=True)
    other = name not in CASES
    g = FREQUENCIES[name] if other else 1.2
    obj = data(name) if other else geometry(name,0.)
    tag = name+('-bridge' if bridge else '')
    path = root/f'ring-{tag}-{level}.npz'
    theta = np.arange(0.,180.1,2.5)
    cfg = LEVELS[level]
    t = perf_counter()
    field,diag = backscatter(obj,g,theta,bridge=bridge,**cfg)
    checks = {}
    def compare(key,file):
        with np.load(file) as inp:
            np.testing.assert_array_equal(inp['theta'],theta)
            v = inp['truth']
            checks[key] = dict(**score(field,v),misses=misses(field,v,theta))
    if other:
        compare('ghost',root/f'ghost-{name}-{g:g}-2.5-32.npz')
    if level!='coarse':
        previous = list(LEVELS)[list(LEVELS).index(level)-1]
        compare(previous,root/f'ring-{tag}-{previous}.npz')
    if name=='loaded':
        for width in (.001,.0005,.00025):
            compare(str(width),root/f'flange-loaded-1.2-{width:g}.npz')
    if bridge:
        compare('stopped',root/f'ring-{name}-{level}.npz')
    report('meridian',t,name=name,level=level,ghz=g,bridge=bridge,settings=cfg,
           checks=checks,path=str(path),**diag)
    np.savez(path,truth=field,theta=theta)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('name',choices=[*CASES,'opaque','inductive','capacitive','fin'])
    p.add_argument('level',choices=LEVELS)
    p.add_argument('--bridge',action='store_true')
    run(**vars(p.parse_args()))
