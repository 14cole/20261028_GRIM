"""Closed quadrilateral body, connected arms and disk-backed electric blocks."""
from pathlib import Path
import sys,time,resource
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
R12=ROOT/'PO_REVIEW_12'
R14=ROOT/'PO_REVIEW_14'
sys.path.insert(0,str(R12/'R1'))
import stream,geometry
from stream import whole,mesh,build_wall,build_cross
sys.path.insert(0,str(ROOT/'PO_REVIEW_13/R5'))
import drawing
sets={
    'center':('A',10000.,(3,4,6),16),
    'offset':('A',10000.028,(3,4,6),16),
    'standard':('A',10000.,(2,4,6),16),
    'swept':('B',10000.,(2,4,6),16),
    'fine':('A',10000.,(2,4,6),24),
    'fineB':('B',10000.,(2,4,6),24),
    'compact':('A',10000.,(2,4,6),2)}
def vehicle(name):
    case,MHz,rule,s=sets[name]
    build=stream.make if case=='A' else drawing.make
    return build(2,2,2,True) if name=='compact' else build(32,s,56,False)
def elapsed(cpu,w):
    return [time.process_time()-cpu,time.perf_counter()-w,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024]
def build(out,name):
    whole.library(out/'enhanced')
    cpu,w=time.process_time(),time.perf_counter()
    case,MHz,rule,_=sets[name]
    p,i,a,j,t,meta=vehicle(name)
    h=2*p.shape[1]-1;K=int(abs(j).max())
    k=2*np.pi*MHz/299.792458
    print('build',name,meta,flush=True)
    with (out/'wall').open('w+b') as wall,(out/'cross').open('w+b') as cross:
        build_wall(wall,p,i,k,h,rule)
        first=elapsed(cpu,w)
        print('wall',name,first,flush=True)
        build_cross(cross,a,j,p,i,k,h,K,rule)
        disk=wall.seek(0,2)+cross.seek(0,2)
    assert disk==16*(49*h*h+96*h*K)
    cost=elapsed(cpu,w)
    np.savez(out/'built.npz',name=name,wall=first,cost=cost,disk=disk)
    print('built',name,cost,disk,flush=True)
if __name__=='__main__':build(Path(sys.argv[1]),sys.argv[2])
if __name__=='__main__' and sys.argv[2]=='offset':
    import subprocess
    subprocess.run([sys.executable,'-B',HERE/'benchmark.py',sys.argv[1]],check=True)
