"""Independent Cartesian dyadic checks against the potential-based interior rows."""
from pathlib import Path
import sys,time,resource
import numpy as np
from probe18 import P,H,points,band_block,end_block,incident,library

def contour():
    z=np.arange(769)*.003175
    r=.1016
    rho=(.6096**2+r*r)/(2*r)
    rad=np.where(z<=.254,r*(2+z/.254)/3,
                 np.where(z<=1.8288,r,r+np.sqrt(rho*rho-(z-1.8288)**2)-rho))
    rad[-1]=0.
    upper=np.column_stack([rad[68:],z[68:]])[::-1]
    lower=np.vstack([np.column_stack([rad[:13],z[:13]])[::-1],
                     np.column_stack([np.linspace(2*r/3,0.,22)[1:],np.zeros(21)])])
    assert len(upper)==701 and len(lower)==34
    return upper,lower

def support():
    # Test compactly supported basis functions only. A lone half-RWG
    # at a seam needs a separate boundary term in the dyadic formula.
    t=np.load(H/'PO_REVIEW_16/R2/mesh.npz')['t']
    z=np.load(H/'PO_REVIEW_16/R1/currents.npz')
    ed=z['ed']
    closed=np.bincount(abs(ed.ravel()))==2
    roots=np.abs(z['root'][[0,8,13,25,39,120]])
    wall=np.unique(abs(ed[~z['mask']]))
    wall=wall[closed[wall]][::960][:5]
    centroid=t.mean(1)
    fin=[]
    for pt in points()[-6:]:
        i=np.argmin(np.linalg.norm(centroid-pt,axis=1))
        assert z['mask'][i]
        fin.append(abs(ed[i,0]))
    ids=np.concatenate([wall,roots,fin])
    assert closed[ids].all() and len(np.unique(ids))==len(ids)
    pairs=[np.argwhere(abs(ed)==v) for v in ids]
    return t,ed,ids,pairs

def factors(d,k):
    r=np.linalg.norm(d,axis=-1)
    u=d/r[...,None]
    g=np.exp(-1j*k*r)/(4*np.pi*r)
    q=-g*(1+1j*k*r)/(k*r)**2
    return g+q,-g-3*q,u

def dyadic(p,J,x,k):
    a,b,u=factors(x[None,:]-p,k)
    return a[:,None]*J+b[:,None]*u*np.sum(u*J,axis=1)[:,None]

def direct_band(t,ed,pairs,sites,k):
    # Reverse the triangle parametrization. Use the dyadic tensor with
    # the physical current, with no explicit divergence.
    g,w=np.polynomial.legendre.leggauss(36)
    u,v=np.meshgrid((1+g)/2,(1+g)/2)
    u,v=u.ravel(),v.ravel()
    wt=(((w[:,None]*w[None,:])/4).ravel()*u)[:,None]
    D=np.stack([u*v,u*(1-v),1-u],axis=1)
    out=np.zeros((len(pairs),len(sites),3),complex)
    for i,pair in enumerate(pairs):
        assert sum(np.sign(ed[l,s]) for l,s in pair)==0
        for l,s in pair:
            xy=D@t[l]
            J=np.sign(ed[l,s])*wt*(xy-t[l,s])
            for j,x in enumerate(sites):out[i,j]+=dyadic(xy,J,x,k).sum(0)
    return out

HARMONICS=np.arange(-40,41)
NODES=[[1,75,193,424,683,699],[1,7,12,18,27,32]]
def direct_end(nodes,h,sites,k):
    # Independent full circle integration. No moment recurrence or symmetry.
    g,w=np.polynomial.legendre.leggauss(10)
    u=np.repeat((1+g)/2,512)
    a=np.tile(2*np.pi*(np.arange(512)+.37)/512,len(g))
    cs,sn=np.cos(a),np.sin(a)
    wt=np.repeat(w*np.pi/512,512)
    phase=np.exp(1j*a[None,:]*HARMONICS[:,None])
    out=np.zeros((len(HARMONICS),len(sites),3,2),complex)
    for r,z in nodes[[h-1,h+1]]:
        dr,dz=nodes[h]-[r,z]
        rho=r+u*dr;length=np.hypot(dr,dz)
        f=np.column_stack([rho*cs,rho*sn,z+u*dz])
        # Each hat rises toward the center node. The current tangent
        # points in the direction of increasing node index.
        T=np.column_stack([dr*cs,dr*sn,dz*np.ones_like(cs)])/length
        if np.array_equal(nodes[h+1],[r,z]):T=-T
        F=np.column_stack([-sn,cs,np.zeros_like(cs)])
        for col,A in enumerate([T,F]):
            J=A*(length*wt*rho*u)[:,None]
            for b,x in enumerate(sites):out[:,b,:,col]+=phase@dyadic(f,J,x,k)
    return out

def launch(work,dest):
    cpu,wall=time.process_time(),time.perf_counter()
    t,ed,ids,pairs=support()
    loc=np.ascontiguousarray(points()[[0,1,15,41,48,54,78,79,82,84]])
    k=2*np.pi*10/.299792458
    lib=library(work)
    tri=band_block(lib,t,ed,int(abs(ed).max()),loc,k,8,26)[:,ids-1].T.reshape(len(ids),len(loc),3)
    ctr=direct_band(t,ed,pairs,loc,k)
    modes=[];oracle=[]
    size=2*sum(map(len,contour()))
    joined=np.zeros((len(HARMONICS),3*len(loc),size),complex)
    off=0
    for nodes,selection in zip(contour(),NODES):
        v=end_block(lib,nodes,loc,k,7,256,HARMONICS,joined[:,:,off:off+2*len(nodes)])
        off+=2*len(nodes)
        for h in selection:
            modes.append(v[:,:,[h,h+len(nodes)]].reshape(len(HARMONICS),len(loc),3,2))
            oracle.append(direct_end(nodes,h,loc,k))
    cost=[time.process_time()-cpu,time.perf_counter()-wall,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024]
    np.savez_compressed(dest,locations=loc,k=k,tri=tri,dyad=ctr,modes=modes,oracle=oracle,index=ids,
                        harmonics=HARMONICS,nodes=NODES,cost=cost)
    return audit(dest)

def audit(dest):
    z=np.load(dest)
    _,_,ids,_=support()
    np.testing.assert_array_equal(ids,z['index'])
    np.testing.assert_array_equal(z['harmonics'],HARMONICS)
    np.testing.assert_array_equal(z['nodes'],NODES)
    assert z['modes'].shape==(12,81,10,3,2)
    assert z['tri'].shape==(len(ids),10,3)
    for a,b in [('tri','dyad'),('modes','oracle')]:
        f,g=z[a].reshape(len(z[a]),-1),z[b].reshape(len(z[a]),-1)
        r=np.linalg.norm(f-g,axis=1)/np.linalg.norm(g,axis=1)
        print(a,'max aggregate relative gap across supports',r.max(),flush=True)
        assert np.isfinite(r).all() and max(r)<1.e-7
    f,g=[z[key].swapaxes(0,1).reshape(81,-1) for key in ('modes','oracle')]
    r=np.linalg.norm(f-g,axis=1)/np.linalg.norm(g,axis=1)
    print('Max per-order relative discrepancy',r.max(),flush=True)
    assert r.max()<1.e-7 and np.isfinite(r).all()
    return z['cost']
if __name__=='__main__':
    print(launch(Path(sys.argv[1]),P/'row_tests.npz'))
