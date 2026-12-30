"""Import the tested PO from a separate tree and reuse the verified R4 geometry."""
from pathlib import Path
import os,sys
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OLD=ROOT/'PO_REVIEW_4/R3'
sys.path.insert(0,str(OLD))
from cases import BLIND,AZ,N,geometry,exterior,m,surface_stats,db
from experiments import radar_frame_basis
from trial import joints
for module in m,joints:
    assert Path(module.__file__).resolve().is_relative_to(Path(os.environ.get('GRIM_ROOT',ROOT)).resolve())
BLIND['E']=(39,25,27,12,.22,9.725,39.)
N['E']=[(7,5,5,3,1),(12,8,9,5,1),(18,11,12,6,2)]
def edge(c,offset,bounce=1,kind='joint'):
    t,f,el,cut,step=geometry(c,offset)
    if kind=='union': t=exterior(c,offset,-1)[0]
    shape=m.MeshShape(m.to_axis_frame(t))
    assert not shape.open_part_count and shape.part_count==(1 if kind=='union' else 2)
    obj=m.MeshBody(shape,bounces=bounce)
    e=obj.edges_at([f])
    z,x,y=e.middle.T
    select=(abs(x)<1.e-10)&(abs(z-t[...,2].max())<1.e-10)&(abs(e.along[:,2])>.9999)
    rim=e.length[select]@e.share[select]@e.rungs[:,-1]*1000
    lift=e.low.height@e.low.share@e.rungs[:,-1]*1000
    return obj,e,len(t),rim,lift,cut,step,f,el
def lower(c):
    i,j=-64,1
    t=.5*BLIND[c][2]
    assert edge(c,i)[3]<t<edge(c,j)[3]
    while i+1<j:
        h=(i+j)//2
        if edge(c,h)[3]<t:i=h
        else:j=h
    return i
STARTS={'B':-21,'D':-6,'E':-1}
REFINE={'B':(21,12,10,7,2),'D':(16,14,11,7,2)}
for c,v in REFINE.items(): N[c].append(v)

if __name__=='__main__':
    for c in ['B','D','E']:
        print(c,lower(c))
