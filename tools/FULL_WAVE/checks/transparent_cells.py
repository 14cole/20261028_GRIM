"""Resolve a weak bistatic polarization by volume currents on explicit grids."""
from argparse import ArgumentParser
from time import perf_counter,process_time
from unittest.mock import patch

from fullwave import solve,volume
from .dual_orbits import reference
from .dual_series import setup,compare,pack,report


TRIALS = [('weak',.02,n,t) for n in (12,18,26,36,48) for t in (None,1.e-13)]+[
    ('weak',2.e-8,18,1.e-13), ('solid',2.e-8,18,1.e-13),
    ('magnetic',2.e-8,18,1.e-13), ('matched',2.e-8,18,1.e-13),
    ('strong',2.e-8,18,1.e-13), ('matched',.02,18,1.e-13)]


def run(index):
    name,ka,cells,tol = TRIALS[index]
    args = setup(name,ka,0)
    args['options'] = dict(volume_cells=cells,threads=1)
    ref = reference(name,ka)
    standard = volume._fields
    tolerances = []
    def fields(*a,**kw):
        # Hold tensor, spectrum, grid and source fixed. Set only
        # the requested inner iteration tolerance.
        x = list(a)
        if tol is not None:
            x[8] = tol
        tolerances.append(x[8])
        return standard(*x,**kw)
    start,tick = perf_counter(),process_time()
    label = dict(index=index,kind=name,ka=ka,cells=cells,requested=tol)
    with patch.object(volume,'_fields',fields):
        try:
            out = solve(**args)
        except ValueError as err:
            report('cell_refused',start,**label,error=str(err),cpu_s=process_time()-tick)
            return
    wall,cpu = perf_counter()-start,process_time()-tick
    assert len(tolerances)==1
    v = out.field.reshape(-1,4)
    score = compare(v,ref,False)
    score.pop('misses')
    report('transparent_cells',start,**label,tolerance=tolerances[0],detail=out.diagnostics[0],
           wall=wall,cpu_s=cpu,score=score,values=pack(v))


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('index',type=int,choices=range(len(TRIALS)))
    run(**vars(p.parse_args()))
