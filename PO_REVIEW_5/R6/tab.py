"""Compare the actual PO and round-body option using read-only application code."""
import os,sys,tempfile,time,resource
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=Path(os.environ['GRIM_ROOT']).resolve()
sys.path[:0]=[str(HERE.parent/'R1'),str(ROOT),str(ROOT/'tools/GHOST')]
from geometry import exterior,AZ,EL
from GRIM_Backend.po.calculation import mesh_estimate as m
from ghost_backend.execution import options
options.fresh_cpu_budget=lambda **kw:1
assert Path(m.__file__).is_relative_to(ROOT)
def stl(p,t):
    with p.open('w') as f:
        print('solid exterior',file=f)
        for tri in t:
            print('facet normal 0 0 0\nouter loop',file=f)
            for v in tri:print('vertex %.17g %.17g %.17g'%tuple(v),file=f)
            print('endloop\nendfacet',file=f)
        print('endsolid exterior',file=f)

def go(key,n,method):
    with tempfile.TemporaryDirectory() as temp:
        src=Path(temp)/'body.stl'
        t=exterior(key,n)
        stl(src,t)
        start,cpu=time.perf_counter(),time.process_time()
        meta=m.estimate_body_from_mesh(src,units='meters',output_grim=src.with_suffix('.grim'),
              frequencies_ghz=[3.,5.],azimuths_deg=AZ,elevations_deg=EL,round_body=(method=='option'))
        sec=time.perf_counter()-start
        cost=time.process_time()-cpu
        with np.load(meta['output']) as z:
            amp=z['rcs_complex'][...,:2] if 'rcs_complex' in z else (z['rcs_amp_real']+1j*z['rcs_amp_imag'])[...,:2]
        print(key,n,method,cost,sec,amp.shape,meta['warnings'],flush=True)
        assert amp.shape==(len(AZ),len(EL),2,2) and np.isfinite(amp).all()
        np.savez_compressed(HERE/f'{key}_{n}_{method}.npz',amp=amp,triangles=len(t),cpu_s=cost,wall_s=sec,
          peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,warnings=str(meta['warnings']))
if __name__=='__main__':go(sys.argv[1],int(sys.argv[2]),sys.argv[3])
