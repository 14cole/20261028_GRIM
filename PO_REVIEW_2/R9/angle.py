"""Local oblique slab trial on spheres with known layers, limited to facet returns."""
import csv
import time
import resource
import sys
import numpy as np
from spheres import HERE,AZ,RADII,FREQ,COATS,EX,Path,TemporaryDirectory
from exact import material,D
from GRIM_Backend.po.calculation import coated_skin
from GRIM_Backend.po.calculation.mesh_estimate import estimate_body_from_mesh
from GRIM_Backend.tests.test_assembly_features import write_stl
from GRIM_Backend.tests.test_assembly_mesh import round_mesh
from ghost_backend.execution import options


def trial(coat):
    properties=[material(coat,f) for f in FREQ]
    lookup=np.array([prop[2] for prop in properties])

    def return_at(z,c,v,h):
        idx=abs(lookup-z[0]).argmin()
        assert np.max(abs(lookup[idx]-z))<1e-10
        eps,mu=properties[idx][:2]
        s=np.sqrt(eps*mu-1+c*c)
        a=1j*np.tan(2*np.pi*FREQ[idx]*D/.299792458*s)
        te=a*mu/s
        tm=a*s/eps
        transverse=(1-te*c)/(1+te*c)
        parallel=(c-tm)/(c+tm)
        diff=transverse-parallel
        return parallel+diff*v*v,parallel+diff*h*h,diff*v*h

    return return_at


def run(method):
    options.fresh_cpu_budget=lambda **kw: 1
    levels=[]
    cpu=wall=0.
    base=coated_skin.facet_return
    with TemporaryDirectory() as tmp:
        for radius in RADII:
            n=32
            angle=np.linspace(0,np.pi,n+1)
            rho=np.sin(angle)
            rho[[0,-1]]=0
            t=round_mesh(np.c_[rho,np.cos(angle)]*radius*.001,2*n)
            p=Path(tmp)/'sphere.stl'
            write_stl(p,t)
            for coat in COATS:
                t0=time.process_time()
                t1=time.perf_counter()
                try:
                    if method=='angle':
                        coated_skin.facet_return=trial(coat)
                    else:
                        assert method=='stock'
                    info=estimate_body_from_mesh(
                        p,units='meters',output_grim=p.with_suffix('.grim'),
                        coating=EX/f'{coat}_100mil.csv',frequencies_ghz=FREQ,
                        azimuths_deg=AZ,elevations_deg=[0.])
                    assert info['sharp_edge_count']==0
                    with np.load(info['output']) as z:
                        x=z['rcs_complex'][:,0,:,:2]
                    a=10*np.log10(4*np.pi*abs(x)**2)
                finally:
                    coated_skin.facet_return=base
                cpu+=time.process_time()-t0
                wall+=time.perf_counter()-t1
                for i,j,k in np.ndindex(a.shape):
                    levels.append([coat,radius,FREQ[j],AZ[i],['VV','HH'][k],a[i,j,k]])
    print(method,cpu,wall,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,flush=True)
    with (HERE/(method+'.csv')).open('w',newline='') as out:
        w=csv.writer(out,lineterminator='\n')
        w.writerow(['material','mm','GHz','az','pol',method])
        w.writerows(levels)


if __name__=='__main__':
    run(sys.argv[1])
