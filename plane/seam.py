"""Differential HH, PEC open rectangular slot on a rectangular body."""
from pathlib import Path
import numpy as np,sys,json
from scipy.special import roots_legendre,j1,y1
from scipy.linalg import solve
f=3.
k=2*np.pi*f/.299792458
angles=np.arange(0,91,5)
def contour(w,slot):
    a,b=.5575,.076
    return np.array([(-w/2,b)]+([(-w/2,b-2*w),(w/2,b-2*w)] if slot else [])+
       [(w/2,b),(a,b),(a,-b),(-a,-b),(-a,b),(-w/2,b)])
def oracle(p,q,levels):
    # exterior double layer, independent piecewise Gauss product on adjacent faces
    x,t=roots_legendre(q)
    v=np.diff(p,axis=0)
    xy=[];weights=[];normals=[];idx=[]
    for i,(start,d) in enumerate(zip(p,v)):
        L=np.linalg.norm(d);norm=np.array([-d[1],d[0]])/L
        g=min(L/2,.024)*.25**np.arange(levels-1,-1,-1)
        b=np.unique(np.r_[0,g,np.linspace(g[-1],L-g[-1],1+int(np.ceil((L-2*g[-1])/.05))),L-g,L])
        a=(b[:-1,None]+(1+x)*np.diff(b)[:,None]/2).ravel()
        wt=(t*np.diff(b)[:,None]/2).ravel()
        xy.extend(start+a[:,None]*(d/L));weights.extend(wt);normals.extend([norm]*len(a));idx.extend([i]*len(a))
    xy,normals,weights,idx=map(np.asarray,(xy,normals,weights,idx))
    M=.5*np.eye(len(xy),dtype=complex)
    lap=np.zeros(len(xy))
    for i,d in enumerate(v):
        j=np.flatnonzero(idx==i)
        r=np.flatnonzero(idx!=i)
        dot=(xy[r]-p[i])@normals[j[0]]
        R=np.linalg.norm(xy[r,None]-xy[j],axis=2)
        lap[r]+=dot/(2*np.pi)*((1/R**2)@weights[j])
        M[np.ix_(r,j)]=-.25j*k*(j1(k*R)-1j*y1(k*R))/R*dot[:,None]*weights[j]
    M[np.diag_indices(len(xy))]-=lap+.5
    a=np.deg2rad(angles)
    look=np.array([np.cos(a),np.sin(a)])
    b=np.exp(1j*k*xy@look)
    return np.sum(solve(M,-b)*weights[:,None]*b*(1j*k*(normals@look)),axis=0)
def ghost(p,units,n):
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified_single_polarization as cert
    from ghost_backend.twod.geometry import _reference_panel_counts
    pairs=[dict(zip(('x1','y1','x2','y2'),z)) for z in np.c_[p[:-1],p[1:]]/(.0254 if units=='inches' else 1.)]
    g=dict(segments=[dict(name='panel',properties=['2',str(n),'0','0','0'],seg_type=2,point_pairs=pairs)])
    cnt=sum(c for c,_ in _reference_panel_counts(g,.0254 if units=='inches' else 1.,2*np.pi/k))
    out=cert(g,[f],angles,'HH',geometry_units=units,execution_options=dict(assembly_threads=1,blas_threads=1))
    m=out['metadata']; ad=m['adaptive_mesh']
    print('N',n,units,'reference',cnt,'panels',m['panel_count'],'hp',ad.get('used'),'coarsen',ad.get('initial_coarsening'),'cert',m['mesh_convergence_certified'],'change',m['mesh_convergence']['max_abs_db'],flush=True)
    return np.array([complex(r['rcs_amp_real'],r['rcs_amp_imag']) for r in out['samples']])
def report(w,mode):
    pairs=[contour(w,slot) for slot in (False,True)]
    result=[]
    if mode=='ref':
        for q,l in [(10,9),(13,10),(16,11)]:
            a,b=[oracle(p,q,l) for p in pairs]
            result.append([a,b]);print('q',q,'levels',l,'delta',np.abs((b-a)[-1]),flush=True)
        np.save('plane/seam'+str(w)+'.npy',np.array(result))
        return
    rr=np.load('plane/seam'+str(w)+'.npy')
    plain=rr[-1,0];(low,mid,high)=rr[:,1]-rr[:,0]
    db=lambda z:20*np.log10(np.abs(z))
    units='inches' if mode=='inch' else 'meters'
    n={'matched':-19,'dense':-21}.get(mode,0)
    a,b=[ghost(p,units,n) for p in pairs]
    peak=np.max(abs(high));base=np.max(abs(plain))
    for i,theta in enumerate(angles):
        row=dict(deg=int(theta),width=w,mode=mode,true=abs(high[i]),actual=abs(b[i]-a[i]),
            dB=db((b[i]-a[i])/high[i]),plain_dB=db(a[i]/plain[i]),slot_dB=db(b[i]/rr[-1,1,i]),
            level=db(high[i]/peak),panel_level=db(high[i]/base),pct=100*abs(abs(b[i]-a[i])-abs(high[i]))/peak,
            panel_pct=100*abs(abs(b[i]-a[i])-abs(high[i]))/base,ref1=db(low[i]/mid[i]),ref2=db(mid[i]/high[i]))
        print(json.dumps(row),flush=True)
if __name__=='__main__':report(float(sys.argv[1]),sys.argv[2])
