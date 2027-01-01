"""Count a real fundamental mesh at a frequency beyond the full-model guard."""
from argparse import ArgumentParser
import math
from time import process_time,perf_counter
from unittest.mock import patch

import numpy as np

from fullwave import solver
from fullwave.forecast import surface_seconds
from fullwave.hierarchy import plan
from fullwave.proximity import discover
from fullwave.remesh import remesh
from fullwave.symmetry import sector
from .baseline import fixture
from .coated_suite import model
from .large_cases import settings
from .metrics import report


class Complete(Exception):
    pass


def capacity(ghz,spacing):
    start = perf_counter()
    cpu = process_time()
    mesh,az,el,_ = fixture('rocket',ghz)
    kind,_,cfg = settings('bevel',dict(spacing=spacing))

    def capture(scene,ghz,looks,options,cancel,progress,*args,**kw):
        ratio = max(math.sqrt(abs(e*m)) for e,m in scene.materials.values())
        step,grading,minimum = options.settings()
        k = 2*np.pi*1.e9*ghz/solver.C0
        h = min(2*np.pi*step/(k*ratio),math.sqrt(3.45*scene.area/minimum))
        guess = int(3.45*scene.area/h**2)
        base = scene.coating.base
        sym = scene.symmetry
        assert sym.order==8 and scene.coating.bevel is not None
        assert options.gap_refine and not options.tip_refine
        clearance = discover(scene.mesh,solver._exterior_sign(scene,scene.mesh),h)
        bounds = {} if clearance is None else dict(
            refinement=lambda p: clearance.sizes_at(p+sym.center),
            pinned=clearance.pins-sym.center)
        wedge = remesh(sector(base,sym),h,grading=grading,max_faces=1000000,**bounds)
        f = len(wedge.faces)
        n = 9*f*sym.order//2
        # Count only the support faces present on each side. No extra
        # elements for bridged ridges or split faces enter the forecasts.
        q = n//sym.order
        sizes = [q,q,n//4,n//2-3*q,q]
        times = surface_seconds(n,q,sizes,looks,options.threads,False,options.algorithm,
                                options.precision,len(scene.materials))
        probes = []
        for leaf in (128,256,512,1024,1280,1536,2048,3072,4096):
            probes.append(plan(n,sizes,looks,options.threads,options.precision,
                               options.rank_tolerance,leaf,32000000000,True,axial_rows=q,
                               symmetric=True,pack_scratch=True))
        report('capacity',start,ghz=ghz,spacing=step,target_m=h,guess=guess,looks=looks,
               index=ratio,faces=f,order=sym.order,base_dof=n,media=len(scene.materials),
               model_seconds=times,model_threads=options.threads,plans=probes,
               cpu_seconds=process_time()-cpu,nominal_leaf=options.leaf_size)
        raise Complete

    try:
        with patch.object(solver,'_preflight',capture):
            solver.solve(mesh,[ghz],np.unique(az),np.unique(el),options=cfg,
                         **model(kind),plan=True,progress=None)
    except Complete:
        return
    raise RuntimeError('Expected a surface preflight')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('ghz',type=float)
    p.add_argument('--spacing',type=float)
    capacity(**vars(p.parse_args()))
