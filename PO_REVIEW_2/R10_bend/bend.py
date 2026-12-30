"""Fixed S-bend control. Mesh coordinates in meters, positive x toward mouth."""
import csv
import os
from pathlib import Path
import resource
import subprocess
import sys
import tempfile
import time

for name in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS"):
    os.environ[name]="1"
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
F4="74a63159f82d4c92bb5e8c67fb76d7826c12a29f"
SRC="PO_SOLVER_CROSS_REVIEW/followup/maxwell/"
AZ=np.arange(0,360,5)
FREQ=(1,3,5,10)
POLS=("VV","HH")


def mesh(n):
    triangles=[]
    def panel(a,b,c,d,axis,sign):
        a,b,c,d=map(lambda v: np.asarray(v,float),(a,b,c,d))
        np.testing.assert_allclose(a+c,b+d)
        if np.cross(b-a,d-a)[axis]*sign<0:
            b,d=d,b
        assert np.cross(b-a,d-a)[axis]*sign>0
        def vertex(i,j):
            return a+(b-a)*i/n+(d-a)*j/n
        for i in range(n):
            for j in range(n):
                u,v,w,x=vertex(i,j),vertex(i+1,j),vertex(i+1,j+1),vertex(i,j+1)
                triangles.extend([[u,v,w],[u,w,x]])
    for sign in (-1,1):
        x=sign*20
        for y in (-15,-5,5):
            for z in (-15,-5,5):
                if x==20 and y==z==-5:
                    continue
                panel((x,y,z),(x,y+10,z),(x,y+10,z+10),(x,y,z+10),0,sign)
        q=sign*15
        for x in (-20,-10,0,10):
            for p in (-15,-5,5):
                panel((x,q,p),(x+10,q,p),(x+10,q,p+10),(x,q,p+10),1,sign)
                panel((x,p,q),(x+10,p,q),(x+10,p+10,q),(x,p+10,q),2,sign)
        for x,y,t in [(20,0,0),(10,0,5),(0,5,5)]:
            r=sign*5
            panel((x,y+r,-5),(x-10,t+r,-5),(x-10,t+r,5),(x,y+r,5),1,-sign)
            panel((x,y-5,r),(x-10,t-5,r),(x-10,t+5,r),(x,y+5,r),2,-sign)
    panel((-10,0,-5),(-10,10,-5),(-10,10,5),(-10,0,5),0,1)
    tri=np.array(triangles)*1e-3
    assert len(tri)==156*n*n
    np.testing.assert_allclose(np.linalg.det(tri).sum()/6,(40*30*30-30*10*10)*1e-9)
    return tri


def build(work):
    for name in ("models.py","mie_ref.py","independent.py","combined.py","cyclic.py",
                 "kernel.cpp","magnetic.cpp","orbit.cpp"):
        (work/name).write_bytes(subprocess.check_output(["git","show",F4+":"+SRC+name],cwd=HERE))
        if name.endswith(".cpp"):
            subprocess.run(["g++","-std=c++17","-O3","-shared","-fPIC",name,"-o",name[:-4]+".so"],
                           cwd=work,check=True)
    sys.path.insert(0,str(work))
    import combined
    return combined


def store(w,method,n,f,a):
    assert a.shape==(len(AZ),2) and np.isfinite(a).all()
    for az,pair in zip(AZ,a):
        for pol,val in zip(POLS,pair):
            w.writerow([method,n,156*n*n,f,az,0,pol,val.real,val.imag])


def references():
    with tempfile.TemporaryDirectory() as folder,(HERE/"reference.csv").open("w") as out, \
            (HERE/"diagnostics.csv").open("w") as log:
        fw=build(Path(folder))
        w=csv.writer(out,lineterminator="\n")
        w.writerow("method n triangles GHz az_deg el_deg pol re_m im_m".split())
        d=csv.writer(log,lineterminator="\n")
        d.writerow("n GHz method unknowns condition_estimated max_nonreciprocity_m both_seconds peak_MiB".split())
        for n in (1,2,3):
            tri=mesh(n)
            for f in FREQ:
                start=time.perf_counter()
                amp,diag=fw.system(tri,f,az=AZ,el=[0],weights=(1.,.5),cond=True)
                elapsed=time.perf_counter()-start
                print(n,f,round(elapsed,3),flush=True)
                for name,vals,info in zip(("EFIE","CFIE"),amp,diag):
                    store(w,name,n,f,vals[:,0,:2])
                    d.writerow([n,f,name,int(info[1]),1/info[4],info[6],elapsed,
                                resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024])
                out.flush()
                log.flush()


if __name__=="__main__":
    references()
