"""Uniform spherical controls on the two shipped 100 mil coatings."""
import os
for key in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS"):
    os.environ[key]="1"
import csv
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import time
import resource
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'tools/GHOST')]
EX = ROOT/'GRIM_Backend/po/example'
FREQ = [1.,3.,5.,7.,10.]
AZ = np.arange(0,360,15)
RADII = [8,25,50]
COATS = ['dielectric','magnetic']


def run():
    from GRIM_Backend.po.calculation.mesh_estimate import estimate_body_from_mesh
    from GRIM_Backend.tests.test_assembly_features import write_stl
    from GRIM_Backend.tests.test_assembly_mesh import round_mesh
    from ghost_backend.execution import options
    options.fresh_cpu_budget=lambda **kw: 1
    with TemporaryDirectory() as tmp, (HERE/'raw.csv').open('w',newline='') as stream:
        w = csv.writer(stream,lineterminator='\n')
        w.writerow(['material','mm','triangles','GHz','az','el','pol','po','ghost'])
        for radius in RADII:
            for coat in COATS:
                for n in [16,32]:
                    angle = np.linspace(0,np.pi,n+1)
                    rho = np.sin(angle)
                    rho[[0,-1]]=0
                    t = round_mesh(np.c_[rho,np.cos(angle)]*radius*.001,2*n)
                    p=Path(tmp)/'sphere.stl'
                    write_stl(p,t)
                    results=[]
                    for ghost in [False,True]:
                        start=time.perf_counter()
                        info=estimate_body_from_mesh(
                            p,units='meters',output_grim=p.with_suffix('.grim'),
                            coating=EX/f'{coat}_100mil.csv',frequencies_ghz=FREQ,
                            azimuths_deg=AZ,elevations_deg=[0.],round_body=ghost)
                        assert info['triangle_count']==len(t)
                        with np.load(info['output']) as z:
                            x=z['rcs_complex'][:,0,:,:2]
                        levels=10*np.log10(4*np.pi*abs(x)**2)
                        assert levels.shape==(len(AZ),len(FREQ),2)
                        assert np.isfinite(levels).all()
                        results.append(levels)
                        print(radius,coat,n,ghost,time.perf_counter()-start,
                              resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,flush=True)
                    for i,j,k in np.ndindex(levels.shape):
                        w.writerow([coat,radius,len(t),FREQ[j],AZ[i],0,['VV','HH'][k],
                                    *(a[i,j,k] for a in results)])
                    stream.flush()


if __name__=='__main__':
    run()
