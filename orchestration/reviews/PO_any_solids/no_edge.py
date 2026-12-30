"""no_edge.py CHECKOUT: the bodies of test_where_there_is_no_such_edge, in long strips and with rows of triangles, and the shares of joined edges found on them."""
import sys, os
tree=sys.argv[1]; sys.path[:0]=[tree, tree+'/tools/GHOST']; os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import numpy as np
from GRIM_Backend.tests.test_assembly_mesh import round_mesh
from GRIM_Backend.po.calculation.mesh_estimate import MeshShape
def cut(line, step):
    out=[line[0]]
    for p,q in zip(np.array(line,float),np.array(line[1:],float)):
        n=max(1,int(np.ceil(np.linalg.norm(q-p)/step))); out+= [tuple(p+(q-p)*(i+1)/n) for i in range(n)]
    return out
bodies={'tube':([(0.0, 0.35), (0.05, 0.2), (0.05, 0.0), (0.0, 0.0)],96),
 'nose in few sides':([(0.0, 0.6), (0.004, 0.588), (0.0135, 0.559), (0.05, 0.4), (0.05, 0.0), (0.0, 0.0)],18)}
for name,(line,n) in bodies.items():
    for step in (10.,.05,.02,.01,.0075,.004):
        mesh=round_mesh(cut(line,step) if step<5 else line,n); s=MeshShape(mesh); e,alone,low,_=s.roundings.joined([.2,.1,.05]); w=np.abs(e.share).sum(axis=1)
        z=e.middle[:,2] if len(w) else np.zeros(0); big=np.argsort(-w*(e.length if len(w) else 1))[:4]
        print(f'{tree.split("/")[-1]} {name:18s} rows of {step*1e3:6.1f} mm, {len(mesh):6d} triangles: {len(w):5d} joined edges, shares {w.sum():8.3f}, share times length over all of the sides {(w*e.length).sum():7.4f} m; per rung '+' '.join('%.3f'%x for x in (np.abs(e.share)*e.length[:,None]).sum(axis=0))+'; largest at '+' '.join('z=%.3f r=%.3f (%.2f, %.1f mm)'%(e.middle[k,2],np.hypot(*e.middle[k,:2]),w[k],e.length[k]*1e3) for k in big))
