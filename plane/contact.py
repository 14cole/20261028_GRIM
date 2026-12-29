"""VV independent spectral-element check. Distances in mm. Time +iwt."""
import numpy as np
import scipy.sparse as S
from scipy.sparse.linalg import splu
from scipy.special import roots_jacobi,eval_legendre
import run
k=2*np.pi*3/299.792458
angles=np.arange(0,181,15)
def gll(p):
    x=np.r_[-1,roots_jacobi(p-1,1,1)[0],1]
    a=eval_legendre(p,x)
    W=2/((p+1)*p*a**2)
    D=(a[:,None]/a)/(x[:,None]-x+np.eye(p+1))
    D-=np.diag(D.sum(axis=1))
    return x,W,D
def grid(p,levels,side,L):
    # endpoint gradings in x and y, physical air buffer, PML
    pad=np.linspace(0,L,6)[1:]
    b=3*.22**np.arange(levels)
    if side:
        edges=np.r_[-40-pad,-40,-23,-6,0,6-b,6,6+b,17,29,40-b,40,40+b,56,73,80,80+pad]
    else:edges=np.r_[-40-pad,-40,-23,-10,-b,0,b,10,23,40,40+pad]
    e=np.unique(edges)
    t,w,D=gll(p)
    h=np.diff(e)/2
    raw=e[:-1,None]+(1+t)*h[:,None]
    x=np.r_[raw[:,:-1].ravel(),e[-1]]
    ids=np.arange(p+1)+p*np.arange(len(h))[:,None]
    start,end=(-40,80) if side else (-40,40)
    stretch=1-1j*10*(np.maximum(0,np.maximum(raw-end,start-raw))/L)**2
    return x,ids,w*h[:,None]*stretch,D[None,:,:]/(h[:,None]*stretch)[:,:,None]
def calc(e,R,p,l,L=90,mu=1):
    x,I,WX,DX=grid(p,l,True,L);y,J,WY,DY=grid(p,l,False,L)
    gridid=np.arange(x.size*y.size).reshape(len(y),len(x))
    sel=(x>6+1e-10)&(x<40-1e-10)
    N=gridid.size+sum(sel)
    upper=gridid.copy()
    zero=np.argmin(abs(y)); assert abs(y[zero])<1e-8
    upper[zero,sel]=gridid.size+np.arange(sum(sel))
    X,Y=np.meshgrid(x,y)
    coords=np.column_stack([np.r_[X.ravel(),x[sel]],np.r_[Y.ravel(),x[sel]*0]])
    a=np.deg2rad(angles); wave=np.exp(1j*k*(coords@np.array([np.cos(a),np.sin(a)])))
    load=np.zeros_like(wave);contrast=np.zeros_like(wave)
    ii=[];jj=[];vv=[]
    def add(g,A):
        i,j=np.nonzero(A);ii.append(g[i]);jj.append(g[j]);vv.append(A[i,j])
    def forcing(g,V):
        z=V@wave[g]
        load[g]+=z;contrast[g]+=z
    for i,u in enumerate(I):
        for j,v in enumerate(J):
            g=(upper if v[0]>=zero else gridid)[np.ix_(v,u)].ravel()
            inside=abs(x[u].mean())<6 and abs(y[v].mean())<3
            M=np.diag(np.kron(WY[j],WX[i]))
            K=np.kron(np.diag(WY[j]),DX[i].T@(WX[i,:,None]*DX[i]))+np.kron(DY[j].T@(WY[j,:,None]*DY[j]),np.diag(WX[i]))
            if inside:
                forcing(g,(1-1/e)*K+k*k*(mu-1)*M)
                add(g,K/e-k*k*mu*M)
            else:add(g,K-k*k*M)
        if 6<x[u].mean()<40:
            g=upper[zero,u];b=gridid[zero,u]
            W=np.r_[WX[i],WX[i]]
            jump=np.r_[g,b]
            A=1j*k*R/376.730313668*np.diag(WX[i])
            add(jump,np.block([[A,-A],[-A,A]]))
            fn=WX[i,:,None]*wave[g]*(1j*k*np.sin(a))
            load[g]+=fn;load[b]-=fn
            contrast[g]+=fn;contrast[b]-=fn
    M=S.coo_matrix((np.concatenate(vv),(np.concatenate(ii),np.concatenate(jj))),shape=(N,N)).tocsc()
    keep=np.ones(N,bool)
    keep[gridid[[0,-1],:]]=False;keep[gridid[:,[0,-1]]]=False
    scattered=np.zeros_like(load)
    scattered[keep]=splu(M[keep,:][:,keep],permc_spec='MMD_AT_PLUS_A').solve(load[keep])
    return ((wave+scattered)*contrast).sum(axis=0)
def check():
    # Uniform permeability contrast, the TE volume equation, sheet removed in limit R >> eta
    for p,l in [(4,3),(5,5)]:
        v=calc(1,1.e9,p,l,mu=4)
        y=run.ref.body(3,.012,.006,4,angles,32,16)
        print('volume',p,l,max(abs(v-y))/max(abs(y)),flush=True)
        # Uniform weak sheet, normalized magnetic jump tends to incident derivative/(ikR/eta)
        c=calc(1,1.e6,p,l)
        print('weak sheet broadside ratio',p,l,c[6]/(1j*k*34*376.730313668/1.e6),flush=True)
def sweep():
    for e in [4,5,5.8]:
        for R in [377,37.67]:
            c=['contact',3,.012,.006,e,0,.034,R,0]
            low=calc(e,R,4,3,80)
            v=calc(e,R,5,5)
            from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified_single_polarization as cert
            try:
                result=cert(run.geometry(c,'meters'),[3.],angles,'VV',geometry_units='meters',execution_options=dict(assembly_threads=1,blas_threads=1))
            except Exception as exc:print(e,R,'refused',str(exc)[:180],flush=True);continue
            a=np.sqrt(np.array([s['rcs_linear'] for s in result['samples']])*4*k*1.e3)
            i=np.argmax(abs(run.db(a/v)))
            m=result['metadata']
            print(e,R,m['adaptive_mesh']['used'],m['condition_est_max'],'max ref dB',max(abs(run.db(low/v))),'at',angles[i],a[i],abs(v[i]),'level',run.db(v[i]/max(abs(v))),'err',run.db(a[i]/v[i]),'peak pct',100*max(abs(a-abs(v)))/max(abs(v)),flush=True)
if __name__=='__main__':check();sweep()
