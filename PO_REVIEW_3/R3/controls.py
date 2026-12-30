"""Closed PEC cylinders and local panel supports for the cyclic elimination test."""
import csv
import os
from pathlib import Path
import subprocess
import sys
import tempfile

for env in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[env] = "1"

import numpy as np

BASE = Path(__file__).resolve().parent
F4 = "74a63159f82d4c92bb5e8c67fb76d7826c12a29f"
SRC = "PO_SOLVER_CROSS_REVIEW/followup/maxwell/"
AZ = np.arange(0,360,5)
EL = np.array([0.,25.])
POLS = ("VV", "HH")
FREQ = (1,3,5,10)
MESH = (1,2,3)

# Units are mm. Each panel replaces a strip of a single polygonal face.
# Ring order, radius, length, [(sector, first axial strip, strip count, height, axial shift)].
CONTROLS = {
    "single": (16,18,60, [(0,1,2,14,0)]),
    "offset": (20,16,52, [(3,1,2,15,6)]),
    "pair":   (12,20,68, [(1,0,1,17,0),(8,2,2,10,0)]),
}


def load(work):
    # Only the existing external reference kernels and bindings are compiled.
    for name in ("models.py","independent.py","family.py","cyclic.py","combined.py","mie_ref.py",
                 "kernel.cpp","part.cpp","orbit.cpp","magnetic.cpp"):
        source = subprocess.check_output(["git","show",F4+":"+SRC+name],cwd=BASE)
        (work/name).write_bytes(source)
        if name.endswith(".cpp"):
            subprocess.run(["g++","-O3","-std=c++17","-fPIC","-shared",name,"-o",name[:-4]+".so"],
                           cwd=work,check=True)
    sys.path.insert(0,str(work))
    import family,combined
    family.A, family.E = AZ, EL
    return family,combined


def make(name,n,attached=True):
    sectors,radius,length,panels=CONTROLS[name]
    x=np.linspace(length/2,-length/2,5)
    triangles=[]
    def tri(a,b,c):
        def point(i,j):
            return a+(b-a)*(i/n)+(c-a)*(j/n)
        for i in range(n):
            for j in range(n-i):
                triangles.append([point(i,j),point(i+1,j),point(i,j+1)])
                if i+j+1<n:
                    triangles.append([point(i+1,j),point(i+1,j+1),point(i,j+1)])
    def quad(a,b,c,d):
        tri(a,b,c)
        tri(a,c,d)
    def p(i,j):
        theta=(j%sectors-.5)*2*np.pi/sectors
        return np.array([x[i],radius*np.cos(theta),radius*np.sin(theta)])
    used=set()
    extra=0
    if attached:
        for j,start,count,height,shift in panels:
            stop=start+count
            theta=j*2*np.pi/sectors
            u=np.array([shift,height*np.cos(theta),height*np.sin(theta)])
            for i in range(start,stop):
                assert (i,j) not in used
                used.add((i,j))
                quad(p(i,j)+u,p(i+1,j)+u,p(i+1,j+1)+u,p(i,j+1)+u)
            path=[p(i,j) for i in range(start,stop+1)]+[p(i,j+1) for i in range(stop,start-1,-1)]
            for a,b in zip(path,path[1:]+path[:1]):
                quad(a,b,b+u,a+u)
            extra+=count*length/4*2*radius*np.sin(np.pi/sectors)*height
    for j in range(sectors):
        tri(np.array([x[0],0,0]),p(0,j),p(0,j+1))
        tri(np.array([x[-1],0,0]),p(-1,j+1),p(-1,j))
        for i in range(4):
            if (i,j) not in used:
                quad(p(i,j),p(i+1,j),p(i+1,j+1),p(i,j+1))
    t=np.round(np.asarray(triangles)*.001,14)
    t[t==0]=0.
    expected=(.5*sectors*radius**2*np.sin(2*np.pi/sectors)*length+extra)*1e-9
    np.testing.assert_allclose(np.linalg.det(t).sum()/6,expected,rtol=1e-10)
    return t


def put(path,rows):
    with (BASE/path).open("w") as h:
        w=csv.DictWriter(h,fieldnames=rows[0].keys(),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def cases():
    for n in MESH:
        for name in CONTROLS:
            for f in FREQ:
                yield name,n,f
