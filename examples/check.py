"""Coated square examples at 3 GHz, in mm in the spectral element mesh."""
from pathlib import Path
import sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'plane'))
import numpy as np,scipy.sparse as S
from scipy.sparse.linalg import splu
from contact import gll,k
from run import db
angles=np.unique(np.r_[np.arange(0,91,5),12,48,86])
def axis(p,l,xaxis):
    nodes=[-50,-40,40,50]
    lo,hi=-60,60
    a=np.array(nodes);d=1.9*.25**np.arange(l)
    pad=np.linspace(0,105,8)
    b=np.unique(np.r_[lo-pad-12,lo,np.arange(-30,31,10),a,(a[:,None]+d).ravel(),(a[:,None]-d).ravel(),hi,hi+12+pad])
    t,w,D=gll(p)
    h=np.diff(b)/2;raw=b[:-1,None]+(1+t)*h[:,None]
    x=np.r_[raw[:,:-1].ravel(),b[-1]]
    ids=np.arange(p+1)+p*np.arange(len(h))[:,None]
    stretch=1-10j*(np.maximum(0,np.maximum(raw-hi-12,lo-12-raw))/105)**2
    return x,ids,w*h[:,None]*stretch,D[None,:,:]/(h[:,None]*stretch)[:,:,None]
def fem(pol,p,l,core=0,bare=False):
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
            if max(abs(a),abs(b))<40:continue
            inside=max(abs(a),abs(b))<60
            g=idx[np.ix_(t,r)]
            keep[g]=True
            m,e=(1,2.8-.06j) if max(abs(a),abs(b))<50 and not bare else (1,1)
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
            side(g[0],WX[i],y[t[0]],-60,-dy,y[t[0]]==40 and abs(a)<40,core)
            side(g[-1],WX[i],y[t[-1]],60,dy,y[t[-1]]==-40 and abs(a)<40,core)
            side(g[:,0],WY[j],x[r[0]],-60,-dx,x[r[0]]==40 and abs(b)<40,core)
            side(g[:,-1],WY[j],x[r[-1]],60,dx,x[r[-1]]==-40 and abs(b)<40,core)
    def matrix(v):return S.coo_matrix((np.concatenate(v),(np.concatenate(ii),np.concatenate(jj))),shape=(N,N)).tocsc()
    A,B=matrix(vv),matrix(vt)
    keep[idx[[0,-1],:]]=False;keep[idx[:,[0,-1]]]=False;keep[pec]=False
    total=u.copy();total[pec]=0
    load=q-B@total
    total[keep]+=splu(A[keep,:][:,keep],permc_spec='MMD_AT_PLUS_A').solve(load[keep])
    return np.sum(load*total,axis=0)
def run(kind,units):
    from ghost_backend.geometry.io import build_geometry_snapshot,parse_geometry
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified
    from ghost_backend.execution.options import automatic_options
    root=here.parents[1]/'grim/tools/GHOST/ghost_backend/geometry/geometries/material_examples'
    drawing=build_geometry_snapshot(*parse_geometry((root/f'type4_{kind}_backed_coating.geo').read_text()))
    if units=='inches':
        for s in drawing['segments']:
            for pair in s['point_pairs']:
                for f in ['x1','x2','y1','y2']:pair[f]=float(pair[f])/.0254
    ans=solve_monostatic_rcs_2d_certified(drawing,[3.],angles.tolist(),geometry_units=units,
        execution_options=dict(automatic_options(),assembly_threads=1,blas_threads=1))
    meta=ans['metadata']
    print(kind,units,meta['mesh_convergence_certified'],meta.get('polynomial_degree'),meta['condition_est_max'],flush=True)
    assert meta['mesh_convergence_certified']
    return np.array([[complex(z['rcs_amp_real'],z['rcs_amp_imag']) for z in ans['co_solved_samples'][pol]] for pol in ['HH','VV']])
def build():
    import seam
    seam.angles=angles
    hh=seam.oracle(.04*np.array([[-1.,-1],[-1,1],[1,1],[1,-1],[-1,-1]]),12,9)
    for order,lev in [(4,2),(5,3)]:
        u=fem('HH',order,lev,bare=True)
        print('bare',order,lev,max(abs(abs(u)-abs(hh)))/max(abs(hh)),max(abs(db(u/hh))),flush=True)
    assert max(abs(abs(u)-abs(hh)))/max(abs(hh))<.002
    for kind,z in [('pec',0),('ibc',35+8j)]:
        for p,l in [(4,2),(5,3),(5,4)]:
            print('FEM',kind,p,l,flush=True)
            v=np.array([fem(pol,p,l,z) for pol in ['HH','VV']])
            np.save(here/f'{kind}{l}.npy',v)
        for units in ['meters','inches']:np.save(here/f'{kind}{units}.npy',run(kind,units))
def report():
    for kind in ['pec','ibc']:
        a,b,c,g,h=[np.load(here/f'{kind}{v}.npy') for v in [2,3,4,'meters','inches']]
        for j,pol in enumerate(['HH','VV']):
            y=c[j];z=g[j];v=abs(y).max();ds=db(z/y);i=np.argmax(abs(ds))
            print(kind,pol,'first and last dB',max(abs(db(a[j]/b[j]))),max(abs(db(b[j]/y))),'last %',100*max(abs(b[j]-y))/v,
                'inches dB',max(abs(db(h[j]/z))),'worst',angles[i],abs(z[i]),abs(y[i]),ds[i],db(y[i]/v),
                100*abs(abs(z[i])-abs(y[i]))/v,'max %',100*max(abs(abs(z)-abs(y)))/v,'fault %',100*max(abs(1.02*abs(y)-abs(y)))/v)
if __name__=='__main__':
    if 'build' in sys.argv:build()
    report()
