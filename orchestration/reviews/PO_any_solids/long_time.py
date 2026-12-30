"""long_time.py CHECKOUT BODY [GHZ=...]: time and memory to find the edges of bodies drawn in long strips. BODY: tube (3 m, 360 sides, one row), fins (tube with 4 fins, rounded edges in 8 strips), hexagon, box."""
import os, sys, time, resource
for n in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'): os.environ.setdefault(n, '1')
tree=sys.argv[1]; sys.path[:0]=[tree, tree+'/tools/GHOST']
import numpy as np
from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
opt=dict(a.split('=') for a in sys.argv[3:]); ghz=[float(x) for x in opt.get('GHZ','.1,.3,1,3,10').split(',')]
def turned(line, sides, z=0.):
    a=np.linspace(0,2*np.pi,sides,endpoint=False); t=[]
    ring=lambda p: np.stack([p[1]*np.cos(a),p[1]*np.sin(a),np.full(sides,p[0])],1)
    for p,q in zip(line[:-1],line[1:]):
        P,Q=ring(p),ring(q); P2,Q2=np.roll(P,-1,0),np.roll(Q,-1,0)
        t+=[np.stack([P,P2,Q2],1),np.stack([P,Q2,Q],1)]
    t=np.concatenate(t); n=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1); return t[n>1e-12]
def slab(L, H, T, strips, x0):
    """a flat fin with a rounded front edge along z, length L, height H, thickness T"""
    r=T/2; arc=[(H-r+r*np.cos(x), r*np.sin(x)) for x in np.linspace(-np.pi/2,np.pi/2,strips+1)]; o=np.array([(0,-r),*arc,(0,r)]); n=len(o); t=[]
    at=lambda k,z: np.array([x0+o[k%n][0],o[k%n][1],z])
    for k in range(n): t+=[[at(k,0.),at(k+1,0.),at(k+1,L)],[at(k,0.),at(k+1,L),at(k,L)]]
    for k in range(1,n-1): t+=[[at(0,0.),at(k+1,0.),at(k,0.)],[at(0,L),at(k,L),at(k+1,L)]]
    return np.array(t)
body=sys.argv[2]
line=[(3.,0.),(2.6,.12),(2.3,.15),(0.,.15),(0.,0.)]
if body=='tube': t=turned(line,360)
elif body=='hexagon': t=turned(line,6)
elif body=='box': t=turned([(3.,0.),(3.,.2),(0.,.2),(0.,0.)],4)
elif body=='fins':
    t=[turned(line,360)]
    for k in range(4):
        s=slab(1.5,.3,.008,8,.1501); c,d=np.cos(k*np.pi/2),np.sin(k*np.pi/2); t.append(s@np.array([[c,d,0],[-d,c,0],[0,0,1.]]))
    t=np.concatenate(t)
t0=time.process_time(); shape=MeshShape(t); b=MeshBody(shape,bounces=1); t1=time.process_time()
print(f'{tree.rstrip("/").split("/")[-1]} {body}: {len(t)} triangles, prepared in {t1-t0:.1f} s; edges at '+', '.join('%g GHz %.2f s (%d)'%(g,*(lambda s: (time.process_time()-s[0], s[1]))((lambda s0: (s0, len(b.edges_at(np.array([g])).length)))(time.process_time()))) for g in ghz)+f'; {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024:.0f} MiB')
