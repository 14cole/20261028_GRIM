"""Impedance step abutting a backed absorber, test_twod_corner_grading.py:125-151."""
import numpy as np,scipy.sparse as S
from scipy.sparse.linalg import splu
from contact import gll,k
from run import db
angles=np.array([0,75,200])
def axis(p,l,xaxis):
    nodes=[0,10,30,40] if xaxis else [-10,0,5]
    lo,hi=(-10,50) if xaxis else (-20,20)
    a=np.array(nodes);d=1.9*.25**np.arange(l)
    pad=np.linspace(0,90,6)
    b=np.unique(np.r_[lo-pad-12,lo,a,(a[:,None]+d).ravel(),(a[:,None]-d).ravel(),hi,hi+12+pad])
    t,w,D=gll(p)
    h=np.diff(b)/2;raw=b[:-1,None]+(1+t)*h[:,None]
    x=np.r_[raw[:,:-1].ravel(),b[-1]]
    ids=np.arange(p+1)+p*np.arange(len(h))[:,None]
    stretch=1-10j*(np.maximum(0,np.maximum(raw-hi-12,lo-12-raw))/90)**2
    return x,ids,w*h[:,None]*stretch,D[None,:,:]/(h[:,None]*stretch)[:,:,None]
def fem(pol,p,l,bare=False):
    x,I,WX,DX=axis(p,l,True);y,J,WY,DY=axis(p,l,False)
    N=len(x)*len(y)
    idx=np.arange(N).reshape(len(y),len(x))
    X,Y=np.meshgrid(x,y)
    dx,dy=np.cos(np.radians(angles)),np.sin(np.radians(angles))
    u=np.exp(1j*k*(X.ravel()[:,None]*dx+Y.ravel()[:,None]*dy))
    keep=np.zeros(N,bool);pec=np.zeros(N,bool)
    ii=[];jj=[];vv=[];vt=[]
    q=np.zeros_like(u)
    def add(g,A,inside):
        i,j=np.nonzero(A);ii.append(g[i]);jj.append(g[j]);vv.append(A[i,j]);vt.append(A[i,j]*inside)
    for i,r in enumerate(I):
        for j,t in enumerate(J):
            a,b=x[r].mean(),y[t].mean()
            if 0<a<40 and -10<b<0:continue
            inside=-10<a<50 and -20<b<20
            g=idx[np.ix_(t,r)]
            keep[g]=True
            m,e=(5-1j,5-.1j) if 10<a<30 and 0<b<5 and not bare else (1,1)
            alpha,beta=(e,m) if pol=='HH' else (m,e)
            K=np.kron(np.diag(WY[j]),DX[i].T@(WX[i,:,None]*DX[i]))+np.kron(DY[j].T@(WY[j,:,None]*DY[j]),np.diag(WX[i]))
            M=np.diag(np.kron(WY[j],WX[i]))
            add(g.ravel(),K/beta-k*k*alpha*M,inside)
            def side(ids,wt,coord,limit,dd,metal,Z=0):
                if inside and abs(coord-limit)<1.e-9:q[ids]+=1j*k*dd*wt[:,None]*u[ids]
                if metal:
                    z=Z/376.730313668
                    if not Z and pol=='HH':pec[ids]=True
                    else:add(ids,np.diag(wt*1j*k*(z if pol=='VV' else 1/z)),True)
            side(g[0],WX[i],y[t[0]],-20,-dy,y[t[0]]==0 and 0<a<40,200 if (a<10 or a>30) and not bare else 0)
            side(g[-1],WX[i],y[t[-1]],20,dy,y[t[-1]]==-10 and 0<a<40)
            side(g[:,0],WY[j],x[r[0]],-10,-dx,x[r[0]]==40 and -10<b<0)
            side(g[:,-1],WY[j],x[r[-1]],50,dx,x[r[-1]]==0 and -10<b<0)
    def matrix(v):return S.coo_matrix((np.concatenate(v),(np.concatenate(ii),np.concatenate(jj))),shape=(N,N)).tocsc()
    A,B=matrix(vv),matrix(vt)
    keep[idx[[0,-1],:]]=False;keep[idx[:,[0,-1]]]=False;keep[pec]=False
    total=u.copy();total[pec]=0
    load=q-B@total
    total[keep]+=splu(A[keep,:][:,keep],permc_spec='MMD_AT_PLUS_A').solve(load[keep])
    return np.sum(load*total,axis=0)
def ghost():
    import sys
    from pathlib import Path
    sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'grim/tools/GHOST/tests'))
    import test_twod_corner_grading as t
    body=t.snapshot([('2 -20 20 0 0', [(0, 0), (.01, 0)]), ('4 -20 0 1 0', [(.01, 0), (.03, 0)]),
                     ('2 -20 20 0 0', [(.03, 0), (.04, 0)]), ('2 -20 0 0 0', [(.04, 0), (.04, -.01), (0, -.01), (0, 0)]),
                     ('3 -20 0 1 0', [(.01, 0), (.01, .005), (.03, .005), (.03, 0)])], t.ABSORBER, '20 constant 200 0 0 0')
    with t.execution_scope(dict(factorization='dense',mesh_strategy='adaptive',assembly_threads=1,blas_threads=1)):
        r=t.solve_monostatic_rcs_2d_certified(body,[3.],angles,geometry_units='meters',material_base_dir='.')
    print('cert',r['metadata']['mesh_convergence_certified'],'condition',r['metadata']['condition_est_max'],flush=True)
    for pol in ['HH','VV']:
        yield np.array([complex(s['rcs_amp_real'],s['rcs_amp_imag']) for s in r['co_solved_samples'][pol]])
if __name__=='__main__':
    import seam
    seam.angles=angles
    exact=seam.oracle(.001*np.array([[0.,0],[40,0],[40,-10],[0,-10],[0,0]]),12,9)
    print('Bare PEC HH',abs(exact),flush=True)
    for p,l in [(3,1),(4,2),(5,3)]:
        v=fem('HH',p,l,True)
        print('bare calibration',p,l,abs(v),db(v/exact),flush=True)
    for pol,a in zip(['HH','VV'],ghost()):
        print(pol,'GHOST',abs(a),flush=True)
        for p,l in [(3,1),(4,2),(5,3)]:
            v=fem(pol,p,l)
            print(pol,p,l,abs(v),'dB',db(a/v),'pct',abs(abs(a)-abs(v))/max(abs(v))*100,flush=True)
