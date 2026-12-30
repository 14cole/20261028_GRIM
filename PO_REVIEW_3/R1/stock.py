"""Run unmodified PO on the same calibration grids as the numerical references."""
import sys,tempfile,time,resource
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path[:0]=[str(Path(sys.argv[1]).resolve()),str(ROOT),str(ROOT/'tools/GHOST')]
from runpo import stl,model,m
from ghost_backend.execution import options
options.fresh_cpu_budget=lambda **kw:1
for target in ['four','wing']:
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'mesh.stl'
        t=model(target,1)
        stl(path,t)
        for f in [1,3]:
            tic=time.perf_counter()
            az=np.arange(0,360,12);el=[0.,15.]
            info=m.estimate_body_from_mesh(path,units='meters',output_grim=Path(d)/'result.grim',
                azimuths_deg=az,elevations_deg=el,frequencies_ghz=[f])
            with np.load(info['output']) as z:amp=z['rcs_complex'][:,:,0,:2]
            cost=[time.perf_counter()-tic,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024]
            np.savez(HERE/f'{target}_{f}_po.npz',amp=amp,az=az,el=el,cost=cost,triangles=len(t))
            print(target,f,cost,flush=True)
