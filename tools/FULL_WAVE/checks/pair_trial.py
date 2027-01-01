"""Changes to the scatter path and to the Green function reciprocal square root."""
from argparse import ArgumentParser
from time import perf_counter,process_time
import numpy as np

from fullwave.axial import _layout
from .axial_cost import setup
from .mesh_trace import order
from .metrics import report
from .pair_kernel import build,NAMES,PIN
from .tiling_trial import compare


def run(kind,ghz,threads,cycles,rows,lanes,shape,width):
    lib = build()
    if max(lanes)>lib.fw_lanes():
        raise ValueError("Select a vector width supported by this CPU")
    begin = perf_counter()
    with order(False):
        plan = setup(ghz,kind,'survey',2048 if kind=='loaded' else 1280,1.e-5,threads,None)
    op = plan.operator
    cfg = plan.diagnostics['hierarchy']
    raw,_,_,_,sources,_ = _layout(op,plan.blocks,1<<cfg['depth'],cfg['symmetric'])
    start = len(raw)//2
    if shape=='slab':
        test = raw[start:start+rows]
    else:
        test = raw[np.linspace(0,len(raw)-1,rows,dtype=int)]
    source = sources if not width else sources[len(sources)//2:len(sources)//2+width]
    if len(test)!=rows or (width and len(source)!=width):
        raise ValueError("The requested matrix block extends beyond the model")
    args = dict(ghz=ghz,kind=kind,threads=threads,cycles=cycles,rows=rows,lanes=lanes,shape=shape,width=width)
    op.native = lib
    op.par[11] = 0.
    control = op.submatrix(test,source,threads=threads)
    prepared = perf_counter()-begin
    rng = np.random.default_rng(731)
    for lane in lanes:
        op.par[11] = {4:3.,8:4.}[lane]
        for cycle in range(cycles):
            for mode in ([0,*rng.permutation(np.arange(1,len(NAMES)))] if not cycle else rng.permutation(len(NAMES))):
                lib.fw_experiment(int(mode))
                start,pre = perf_counter(),process_time()
                result = op.submatrix(test,source,threads=threads)
                wall,cpu = perf_counter()-start,process_time()-pre
                if cycle==0 and not mode:
                    ordinary = result
                base,ref = compare(result,ordinary),compare(result,control)
                report('pair',start,revision=PIN,args=args,lane=lane,cycle=cycle,method=NAMES[mode],
                       dof=int(op.size),triangles=op.nt,columns=len(source),setup_s=prepared,
                       assembly_s=wall,worker_s=cpu,change=base,scalar=ref)
                if not ref['relative']<3.e-12 or not base['relative']<3.e-12:
                    raise ArithmeticError("Batch disagrees with the portable integration path")
                del result


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('kind',choices=['loaded','pec'])
    p.add_argument('ghz',type=float)
    p.add_argument('--threads',type=int,default=4)
    p.add_argument('--cycles',type=int,default=3)
    p.add_argument('--rows',type=int,default=96)
    p.add_argument('--lanes',type=int,nargs='+',choices=[4,8],default=[4,8])
    p.add_argument('--shape',choices=['slab','sample'],default='slab')
    p.add_argument('--width',type=int,default=0)
    run(**vars(p.parse_args()))
