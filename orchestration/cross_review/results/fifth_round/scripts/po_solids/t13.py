"""t13.py TREE COVER HEIGHT_MM LENGTH_MM GHZ: a rib that goes around a part of the body, as a solid of its own on a rocket of one solid; against my moment method"""
from lvl import *
sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
cover,h,ln,g=float(sys.argv[2]),float(sys.argv[3])/1e3,float(sys.argv[4])/1e3,float(sys.argv[5]); L,R=.5,.04; H=.36; nose=ogive(L,R,L-H,10); one=[*nose,(R,0),(0,0)]; z1=.12; z2=z1+ln
B=rev(one,48,0,.03); S=saddle(R,h,z1,z2,cover,-cover/2,48)       # the middle of the rib looks along +x
T=np.concatenate([B,S]); b=rb.find_round_body(MeshShape(T).triangles); az=np.arange(-180,180,4.)
print(TREE,f'rocket {L} m, radius {1e3*R:.0f} mm, rib of {cover:g} deg, {1e3*h:g} mm high, {1e3*ln:g} mm long, {g} GHz; radius of GHOST at the rib {1e3*b.outline[(b.outline[:,1]>z1-1e-3)&(b.outline[:,1]<z2+1e-3),0].max():.1f} mm',flush=True)
f=fields(T,g,az)
# the same shape as one closed skin for the moment method
lam=.299792458/g; m=48; k=int(round(m*cover/360)); lo=int(round(-k/2)); inn=lambda i: (i-lo)%m<k; th=2*np.pi*np.arange(m)/m
def zs(a,b): n=max(1,int(np.ceil((b-a)/(lam/9)))); return list(np.linspace(a,b,n+1))[:-1]
Z=np.array(zs(0,z1)+zs(z1,z2)+zs(z2,H)+[H]); tri=[]; pt=lambda r,i,z: np.array([r*math.cos(th[i%m]),r*math.sin(th[i%m]),z])
def quad(a,b,c,d): tri.extend([(a,b,c),(a,c,d)])
for j in range(len(Z)-1):
    mid=(Z[j]+Z[j+1])/2; up=z1<mid<z2
    for i in range(m):
        r=R+h if up and inn(i) else R; quad(pt(r,i,Z[j]),pt(r,i+1,Z[j]),pt(r,i+1,Z[j+1]),pt(r,i,Z[j+1]))
        if up and inn(i) and not inn(i+1): quad(pt(R,i+1,Z[j]),pt(R,i+1,Z[j+1]),pt(R+h,i+1,Z[j+1]),pt(R+h,i+1,Z[j]))
        if up and inn(i+1) and not inn(i): quad(pt(R+h,i+1,Z[j]),pt(R+h,i+1,Z[j+1]),pt(R,i+1,Z[j+1]),pt(R,i+1,Z[j]))
for i in range(m):
    if inn(i): quad(pt(R,i+1,z1),pt(R+h,i+1,z1),pt(R+h,i,z1),pt(R,i,z1)); quad(pt(R,i,z2),pt(R+h,i,z2),pt(R+h,i+1,z2),pt(R,i+1,z2))
def cap(line):     # nose and base, with fewer sides toward the axis kept simple: rings of m sides
    for p,q in zip(line[:-1],line[1:]):
        for i in range(m):
            if p[0]<1e-12: tri.append((np.array([0,0,p[1]]),pt(q[0],i,q[1]),pt(q[0],i+1,q[1])))
            elif q[0]<1e-12: tri.append((pt(p[0],i,p[1]),np.array([0,0,q[1]]),pt(p[0],i+1,p[1])))
            else: quad(pt(p[0],i,p[1]),pt(q[0],i,q[1]),pt(q[0],i+1,q[1]),pt(p[0],i+1,p[1]))
cap([tuple(x) for x in ogive(L,R,L-H,14)]); cap([(R,0),(.75*R,0),(.5*R,0),(.25*R,0),(0,0)])
tri=np.array(tri); vol=np.einsum('ij,ij->i',tri[:,0],np.cross(tri[:,1],tri[:,2])).sum()/6; print('   moment method:',len(tri),'triangles, volume',round(vol*1e6),'cm3, expected',round((np.pi*R*R*H+np.pi*(((R+h)**2)-R*R)*ln*k/m)*1e6),'+ nose',flush=True)
from mom import Mom
a=np.radians(az); looks=np.stack([np.sin(a),0*a,np.cos(a)],1); v=np.tile([0,1.,0],(len(az),1)); hh=np.cross(looks,v); M=Mom(tri,g); print('   unknowns',M.N,flush=True); e=M.fields(looks,v,hh); np.savez(f't13_{TREE}_{cover:g}_{sys.argv[3]}_{sys.argv[4]}_{g:g}.npz',az=az,f=f,e=e)
o=az<0; tell('seen from the gap side',f[o],e[o],-az[o],((0,10),(10,40),(40,80),(80,100),(100,140),(140,180))); q=az>=0; tell('seen from the rib side',f[q],e[q],az[q])
