"""RWG method of moments (EFIE) for bare metal, closed bodies or open sheets. fields(tri_m, ghz, looks) -> dBsm (look, VV HH), v,h as GRIM's"""
import ctypes, numpy as np, math, os, time
from scipy.linalg import lu_factor, lu_solve
_l=ctypes.CDLL(os.path.join(os.path.dirname(os.path.abspath(__file__)),'rwg.so'))
C0=299792458.
class Mom:
    def __init__(s,tri,ghz,threads=2,most=8500):
        tri=np.asarray(tri,float); s.k=k=2*math.pi*ghz*1e9/C0
        pts,c=np.unique(np.round(tri.reshape(-1,3)/1e-8).astype(np.int64),axis=0,return_inverse=True); c=c.reshape(-1,3)
        P=np.zeros((len(pts),3)); P[c.ravel()]=tri.reshape(-1,3); tri=P[c]
        ok=(c[:,0]!=c[:,1])&(c[:,1]!=c[:,2])&(c[:,2]!=c[:,0]); tri,c=tri[ok],c[ok]
        sides=np.sort(np.stack([c[:,[1,2]],c[:,[2,0]],c[:,[0,1]]],1).reshape(-1,2),axis=1); _,e,u=np.unique(sides,axis=0,return_inverse=True,return_counts=True); e=e.ravel()
        s.open=int((u==1).sum()); assert (u<=2).all(),'more than two triangles at a side: %d'%(u>2).sum()
        num=np.full(len(u),-1); num[u==2]=np.arange((u==2).sum()); s.N=N=int((u==2).sum()); s.M=M=len(tri)
        first=np.zeros(len(u),int); first[e[::-1]]=np.arange(len(e))[::-1]; sign=np.where(first[e]==np.arange(len(e)),1.,-1.)
        L=np.linalg.norm(tri[:,[1,2,0]]-tri[:,[2,0,1]],axis=2).ravel(); 
        # open sides: put into a dummy last column
        loc=num[e]; dummy=loc<0; n=N+(1 if dummy.any() else 0); loc=np.where(dummy,N,loc).astype(np.int64); sg=np.where(dummy,0.,sign*L)
        assert n<=most,f'{n} unknowns'; s.tri,s.loc,s.sg=tri,loc,sg
        t0=time.time(); U=np.zeros((n,n),complex); f=_l.fill; p=lambda a,t: a.ctypes.data_as(ctypes.POINTER(t))
        tt=np.ascontiguousarray(tri); f(ctypes.c_long(M),p(tt,ctypes.c_double),p(loc,ctypes.c_long),p(sg,ctypes.c_double),ctypes.c_long(n),ctypes.c_double(k),U.ctypes.data_as(ctypes.c_void_p),ctypes.c_int(threads)); s.fill=time.time()-t0
        U=U[:N,:N]; Z=U+U.T; del U; t0=time.time(); s.lu=lu_factor(Z,overwrite_a=True,check_finite=False); s.solve=time.time()-t0
        s.area=.5*np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)
    def rhs(s,looks,e):
        B=np.array([[.108103018168070,.445948490915965,.445948490915965],[.445948490915965,.108103018168070,.445948490915965],[.445948490915965,.445948490915965,.108103018168070],[.816847572980459,.091576213509771,.091576213509771],[.091576213509771,.816847572980459,.091576213509771],[.091576213509771,.091576213509771,.816847572980459]]); W=np.array([.223381589678011]*3+[.109951743655322]*3)
        q=np.einsum('ga,max->mgx',B,s.tri); V=np.zeros((len(looks),s.N+1),complex)
        for i,(u,v) in enumerate(zip(looks,e)):
            w=np.exp(1j*s.k*(q@u))*W
            for a in range(3): np.add.at(V[i],s.loc.reshape(-1,3)[:,a],.5*s.sg.reshape(-1,3)[:,a]*np.einsum('mg,mg->m',w,(q-s.tri[:,a][:,None])@v))
        return V[:,:s.N].T
    def fields(s,looks,v,h):
        a,b=s.rhs(looks,v),s.rhs(looks,h); x,y=lu_solve(s.lu,a),lu_solve(s.lu,b)
        return -np.stack([(a*x).sum(0),(b*y).sum(0)],1)/(4*math.pi)
def exact_mom(tri,ghz,looks,**k):
    from ghost_backend.assembly.line_expansion import _pol_unit_vectors
    looks=np.asarray(looks,float); v,h=_pol_unit_vectors(looks); m=Mom(tri,ghz,**k); f=m.fields(looks,v,h); f=20*np.log10(np.maximum(np.abs(f),1e-9))+10*math.log10(4*math.pi)
    return f,m
