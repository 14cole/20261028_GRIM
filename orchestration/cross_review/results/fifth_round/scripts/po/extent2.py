"""extent2.py TREE THICK STEPS FAR GHZ EL"""
from flat import *
from mom import *
from ghost_backend.assembly.line_expansion import _pol_unit_vectors
thick,n,far,g=float(sys.argv[2]),int(sys.argv[3]),float(sys.argv[4]),float(sys.argv[5]); wl=11.80285/g
P=np.array([(0,0),(-6,0),(-7,5),(-4,5)],float); az=np.arange(-90,91,10.)
t=slab(P,thick/2,n,None,inner=False,corner_deg=45); tet=np.array([[(0,0,0),(0,1,0),(1,0,0)],[(0,0,0),(1,0,0),(0,0,1)],[(0,0,0),(0,0,1),(0,1,0)],[(1,0,0),(0,1,0),(0,0,1)]],float)*.05*INCH+np.array([-3*INCH,far*INCH,0]); both=np.r_[t,tet]
m=Mom(slab(P,thick/2,2,wl/9,corner_deg=90),g); print('MoM',m.N)
for el in [float(a) for a in sys.argv[6:]]:
    L=around(az,el); v,h=_pol_unit_vectors(L); f=db(m.fields(L,v,h)); A={(w,r):db((field(x,L,g,r)-(field(tet,L,g,r) if w=='far' else 0))[:,0,:2]) for w,x in (('alone',t),('far',both)) for r in (False,True)}
    print('el',el,'az   ',row(az))
    for k,p in ((0,'VV'),(1,'HH')):
        print(p,'MoM        ',row(f[:,k])); [print(f'   {w:5s} {"new" if r else "old"}',row(x[:,k])) for (w,r),x in A.items()]
s=MeshShape(both).roundings; q=MeshShape(t).roundings
for name,r in (('far',s),('alone',q)): print(name,'sharp bends',int(r.sharp.sum()),'of them drawn',int(r.drawn.sum()),'largest turn of non-drawn',np.degrees(r.turn[~r.drawn]).max().round(1),'finest',r.finest/INCH,'in')
b=MeshBody(MeshShape(both),bounces=1); e=b.edges_at([g]); a=MeshBody(MeshShape(t),bounces=1).edges_at([g])
for name,x in (('far',e),('alone',a)):
    lead=np.abs(x.middle[:,1]-2.5*INCH)<2.4*INCH; big=lead&(x.length>1*INCH); print(name,'edges',len(x.length),'long ones:'); 
    for i in np.flatnonzero(big)[:12]: print('    mid',(x.middle[i]/INCH).round(3),'len',round(x.length[i]/INCH,2),'angle',round(math.degrees(x.angle[i]),1),'share',x.share[i].round(3),'doubt deg',np.degrees(x.doubt[i]).round(3),'n1',x.faces[i,0].round(4),'n2',x.faces[i,1].round(4),'lift',round(float(np.linalg.norm(x.seen_from[i]-x.middle[i]))/INCH,5),'clear',(x.clear[i]/INCH).round(5))
