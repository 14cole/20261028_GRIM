"""Production low-frequency sweeps for dissipative scalar sheets in air."""
from argparse import ArgumentParser
from contextlib import nullcontext
from unittest.mock import patch
from time import perf_counter,process_time

from fullwave import axis_cycle,solve

from .long_wave import job
from .loaded_loops import truth,RESISTANCE
from .metrics import report
from .prism_sweeps import pack
from .tensor_cases import compare


LOADS = dict(small=.003,usual=85.+15j,large=RESISTANCE)
CASES = [(name,x,300) for name in LOADS for x in (.09,.00051,2.e-6,2.e-10)]
CASES += [(name,x,0) for name,x in (('small',2.e-6),('usual',2.e-10),('large',.09),('large',2.e-10))]


def run(name,ka,minimum,ordinary=False,release=False):
    z = LOADS[name]
    y = truth(ka,z)
    data = job('pec',ka,minimum)
    settings = data['options']
    settings.update(algorithm='auto' if ordinary or ka<.0005 else 'loop_tree',power_check='passive')
    if not minimum:
        del settings['minimum']
    data['blocks'] = {'*':dict(sheet=z)}
    record = dict(name=name,ohms=[z.real,z.imag],ka=ka,ghz=data['frequencies'][0],
                  minimum=minimum,options=settings)
    start,cpu = perf_counter(),process_time()
    # Keep the original controls without the rotational projection.
    with_cycle = nullcontext() if release else patch.object(axis_cycle,'lost',return_value=None)
    try:
        with with_cycle:
            out = solve(**data)
    except ValueError as exc:
        report('sheet_loop_refused',start,**record,reason=str(exc),cpu_s=process_time()-cpu)
        return
    wall,ticks = perf_counter()-start,process_time()-cpu
    f = out.field.reshape(-1,4)
    report('sheet_loop',start,**record,wall=wall,cpu_s=ticks,detail=out.diagnostics[0],
           score=compare(f,y,False),truth=pack(y),values=pack(f))


if __name__=='__main__':
    parser = ArgumentParser()
    parser.add_argument('index',type=int,choices=range(len(CASES)))
    parser.add_argument('--ordinary',action='store_true')
    parser.add_argument('--release',action='store_true')
    a = parser.parse_args()
    run(*CASES[a.index],ordinary=a.ordinary,release=a.release)
