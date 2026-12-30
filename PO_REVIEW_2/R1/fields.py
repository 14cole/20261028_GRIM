"""Repeat the two calibration cuts with the external solver from Round 1."""
import os
for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[name]='1'
from pathlib import Path
import argparse, shutil, sys, tempfile, time, subprocess, resource
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
AZ=np.arange(0,360,3)
EL=np.array([0])
FREQ=np.linspace(1,3,17)
BODIES=['four','wing','plain']

def run(core, which, shape):
    with tempfile.TemporaryDirectory() as d:
        work=Path(d)
        for name in ['models.py','independent.py','cyclic.py','start.py','runpo.py']:
            shutil.copy(core/name,work/name)
        sys.path[:0]=[d,str(ROOT),str(ROOT/'tools/GHOST')]
        import models
        if which=='EFIE':
            for stem in ['kernel','orbit']:
                subprocess.run(['g++','-O3','-std=c++17','-fPIC','-shared',str(core/(stem+'.cpp')),
                                '-o',str(work/(stem+'.so'))],check=True)
            import cyclic
            cyclic.A,cyclic.E=AZ,EL
            def solve(n,f):
                return cyclic.cyclic(shape,n,f,4 if shape=='four' else 2)[:,0,:2]
            results=[]
            for f in FREQ:
                results.append(np.stack([solve(n,f) for n in [1,2]]))
            out=np.stack(results,1)
            # Check the phase and level against Round 1 on overlapping bearings.
            for i,f in [(0,1),(-1,3)]:
                if shape=='plain' and f==3: continue
                r=np.load(core/'raw'/f'ref_{shape}_{f}_2.npy')
                az,here,there=np.intersect1d(AZ,models.A,return_indices=True)
                assert np.max(abs(out[1,i,here]-r[there,0,:2])) < 1e-9
        else:
            from runpo import stl,m
            mesh=work/'calibration.stl'
            stl(mesh,models.model(shape,1))
            info=m.estimate_body_from_mesh(mesh,units='meters',output_grim=work/'out.grim',
                frequencies_ghz=FREQ,azimuths_deg=AZ,elevations_deg=EL,round_body=which=='Hybrid')
            print(info['triangle_count'],info['warnings'],flush=True)
            with np.load(info['output']) as z:
                out=z['rcs_complex'][:,0,:,:2].transpose(1,0,2)
        assert np.isfinite(out).all()
        np.save(HERE/f'{shape}_{which}.npy',out)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('core',type=Path)
    parser.add_argument('which',choices=['EFIE','PO','Hybrid'])
    parser.add_argument('shape',choices=BODIES)
    args=parser.parse_args()
    t=time.perf_counter()
    run(args.core.resolve(),args.which,args.shape)
    print(args.shape,args.which,'elapsed s',time.perf_counter()-t,'peak KiB',
          resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
