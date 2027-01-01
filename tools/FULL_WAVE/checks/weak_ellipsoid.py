"""First and higher-order transmission returns for tilted weak solids."""
from argparse import ArgumentParser
from time import perf_counter,process_time
from unittest.mock import patch

from fullwave import solve
from .ellipsoid import STUDY,MEDIA,KA,job,target,compare,pack,report


PROBES = {
    'oblique':('slant',1.0001-.00001j,1.),
    'magnetic':('slant',1.,1.0001-.00001j),
    'flat':('blade',1.003-.0005j,1.),
    'rod':('long',1.00002-.00001j,1.),
    'dual':('slant',1.0001-.00001j,1.0001-.00001j),
    'mixed':('long',1.002-.0001j,1.0003-.00006j),
}
BASES = (180,500)
CELLS = (16,32)
TRIALS = {
    'surface':[(k,n) for n in BASES for k in PROBES],
    'volume':[(k,n) for n in CELLS for k in PROBES],
}


def setup(name,mode,n):
    kind,e,m = PROBES[name]
    with patch.dict(MEDIA,{name:(*STUDY[kind][:2],e,m)}):
        y,meta = target(name)
        args = job(name,-n,KA,3,False)
    if mode=='volume':
        args['options'] = dict(threads=1,volume_cells=n)
    return y,args


def run(mode,index):
    name,n = TRIALS[mode][index]
    y,args = setup(name,mode,n)
    start,tick = perf_counter(),process_time()
    out = solve(**args)
    wall,cpu = perf_counter()-start,process_time()-tick
    x = out.field.reshape(-1,4)
    s = compare(x,y,False)
    s.pop('misses')
    report('weak_ellipsoid',start,index=index,n=n,kind=name,ka=KA,method=mode,
           wall=wall,cpu_s=cpu,detail=out.diagnostics[0],values=pack(x),score=s)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('mode',choices=list(TRIALS))
    p.add_argument('index',type=int)
    run(**vars(p.parse_args()))
