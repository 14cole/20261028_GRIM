"""Independent asymmetric quadrilateral PEC core and coating, length units m."""
import argparse
from pathlib import Path
import numpy as np

def write(path, ratio, pieces, per_edge):
    outer=np.array([[-.037,-.031],[-.043,.021],[.023,.036],[.054,-.016]])
    core=np.array([[-.019,-.013],[-.024,.010],[.012,.018],[.032,-.009]])
    lines=['Title: offset quadrilateral, uniform lossy shell']
    for typ,loop in [(3,outer),(4,core)]:
        lines += ['Segment: '+str(typ),f'properties: {typ} {pieces} 0 1 0']
        for a,b in zip(loop,np.roll(loop,-1,axis=0)):
            t=(np.arange(per_edge+1)/per_edge if ratio==0 else
               np.unique(np.r_[0,.5*ratio**2,.5*ratio,np.linspace(.5*ratio,1-.5*ratio,per_edge+1),1-.5*ratio**2,1]))
            q=(1-t[:,None])*a+t[:,None]*b
            lines.extend(' '.join(format(z,'.17g') for z in (*left,*right)) for left,right in zip(q[:-1],q[1:]))
    lines+=['IBCS_Resistances:','','Dielectrics:','1 3.4 -0.2 1.1 -0.03','']
    path.write_text('\n'.join(lines))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('dest',type=Path);p.add_argument('ratio',type=float);p.add_argument('pieces',type=int);p.add_argument('per_edge',type=int)
    a=p.parse_args();write(a.dest,a.ratio,a.pieces,a.per_edge)
