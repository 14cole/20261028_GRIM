"""Black-box comparisons for small, faceted, PEC calibration models."""
import os
for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[name]='1'
import sys,shutil,tempfile,time,subprocess
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
AZ=np.arange(-90,91)
FAMILIES=['sweep','span','nose','opening','tip']
def variant(family,index,n):
    from models import model
    t=model('cup' if family=='opening' else 'four',n)
    x,y,z=t.transpose(2,0,1)
    extent=np.maximum(abs(x),abs(z))
    r=np.hypot(x,z)
    root=.048*np.cos(np.pi/16)
    s=np.clip((extent-root)/.072,0,1)
    s[s<1e-9]=0
    # The body facets at azimuths other than the attachments are inside this box.
    assert np.all(s[y>0]==0)
    if family=='sweep':y+=s*(index-4.5)*.007
    if family=='span':
        off=(index-4.5)*.006*s
        x+=np.where(abs(x)>abs(z),np.sign(x)*off,0.)
        z+=np.where(abs(z)>abs(x),np.sign(z)*off,0.)
    if family=='nose':y+=np.maximum(0,y-.17)*(index-4.5)*.08
    if family=='opening':
        # Change only the cavity depth, preserving the lip.
        y+=np.where((y<-.24)&(r<.027),(index-4.5)*.008*(y+.32)/.07,0.)
    if family=='tip':
        # Change tip offset and chord together. This also moves the intermediate stations.
        front=-.12+s*(-.022-.06*.32)
        y+=s*(index-4.5)*.007*(front-y)/(.12*(1-.32*s))
    return t.round(12)

def main(core,family):
    with tempfile.TemporaryDirectory() as d:
        work=Path(d)
        for name in ['models.py','independent.py','cyclic.py','start.py','runpo.py']:
            shutil.copy(core/name,work/name)
        sys.path[:0]=[d,str(ROOT),str(ROOT/'tools/GHOST')]
        for stem in ['kernel','orbit']:
            subprocess.run(['g++','-O3','-std=c++17','-fPIC','-shared',str(core/(stem+'.cpp')),
                            '-o',str(work/(stem+'.so'))],check=True)
        import cyclic
        from runpo import stl,m
        cyclic.A,cyclic.E=AZ,[0.]
        cyclic.model=variant
        for i in range(10):
            start=time.perf_counter()
            # A matching linear subdivision at each density is crucial for convergence checks.
            def triangles(name,n):
                return variant(name,i,n)
            cyclic.model=triangles
            t=triangles(family,1)
            stl(work/'case.stl',t)
            args=dict(units='meters',output_grim=work/f'case{i}.grim',frequencies_ghz=[1.],
                      azimuths_deg=AZ,elevations_deg=[0.])
            info=m.estimate_body_from_mesh(work/'case.stl',**args)
            with np.load(info['output']) as file:
                po=file['rcs_complex'][:,0,0,:2]
                np.testing.assert_allclose(file["azimuths"],AZ)
            ref=[cyclic.cyclic(family,n,1.,4)[:,0,:2] for n in [1,2]]
            out=np.stack([po,*ref])
            assert np.isfinite(out).all()
            np.save(HERE/f'{family}{i}.npy',out)
            print(family,i,len(t),time.perf_counter()-start,flush=True)
if __name__=='__main__':
    for key in sys.argv[2:]:
        assert key in FAMILIES
        main(Path(sys.argv[1]),key)
