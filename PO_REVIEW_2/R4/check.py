"""Convergence test using the unchanged external Round 1 solver on GRIM's example."""
import os
for name in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS']:
    os.environ[name]='1'
from pathlib import Path
import sys, time, resource, argparse, tempfile, shutil, subprocess
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
AZ=np.arange(0,360,5)
EL=np.array([0,15])
CUTS=['48','30','48+35']
FREQ=[3,5,10]
def run(source,method,f):
    tic=time.perf_counter()
    with tempfile.TemporaryDirectory() as d:
        work=Path(d)
        sys.path[:0]=[d,str(ROOT),str(ROOT/'tools/GHOST')]
        for file in ['models','independent','cyclic','combined','rocket','start','runpo','mie_ref']:
            shutil.copy(source/(file+'.py'),work)
        from start import read_surface_blocks,rocket
        t=read_surface_blocks(str(rocket))[0]*.0254
        scale=np.array([8/6,96/60,8/6])
        if method=='PO':
            from runpo import stl,m
            stl(work/'scaled.stl',t*scale)
            meta=m.estimate_body_from_mesh(work/'scaled.stl',units='meters',output_grim=work/'test.grim',
                azimuths_deg=AZ,elevations_deg=EL,frequencies_ghz=[f])
            print(meta['warnings'],flush=True)
            with np.load(meta['output']) as z:
                y=z['rcs_complex'][:,:,0,:2]
        else:
            for stem in ['kernel','orbit','magnetic']:
                subprocess.run(['g++','-O3','-march=native','-std=c++17','-shared','-fPIC',
                                str(source/(stem+'.cpp')),'-o',str(work/(stem+'.so'))],check=True)
            from rocket import shape,system
            tri=shape(method)*scale
            sizes=np.linalg.norm(tri-np.roll(tri,1,1),axis=-1)
            print('edges in wavelengths p50 p90 max',np.percentile(sizes,[50,90,100])*f/.299792458,flush=True)
            z,info=system(tri,f,N=4,az=AZ,el=EL,weights=(1.,),cond=True)
            print('diagnostic',info.tolist())
            y=z[0,:,:,:2]
        assert y.shape==(len(AZ),len(EL),2) and np.isfinite(y).all()
        np.save(HERE/f'{method}_{f}.npy',y)
        print(method,f,'elapsed s',time.perf_counter()-tic,'peak KiB',
              resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,flush=True)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('maxwell',type=Path)
    parser.add_argument('mode',choices=['PO']+CUTS)
    parser.add_argument('freq',type=int,choices=FREQ)
    args=parser.parse_args()
    run(args.maxwell.resolve(),args.mode,args.freq)
