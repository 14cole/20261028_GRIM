"""Separate SI dimension and closed-mesh checks on the two reference grids."""
from reference19 import *
import pandas as pd
sys.path.insert(0,str(ROOT/'PO_REVIEW_18/R2'))
from geometry18 import clearances

# Local coordinates in millimeters, after scaling from the fixture.
MM=np.array([80+13/30,21+1/6,101.6,2+7/60,4.8])
def measure(case):
    p=MM.copy()
    if case=='S':p[0]+=2+7/60
    if case=='O':p[3]+=1+7/120
    if case=='K':p[2]+=2+7/60
    return p

def cone(z):
    # All linear dimensions in mm, including the two different axial stations.
    rho=863.6
    return np.where(z<=254.,(508.+z)/7.5,
        101.6+np.sqrt(rho**2-np.maximum(z-1270.,0.)**2)-rho)

def angles(d):
    d=np.deg2rad(d)
    return np.cos(d),np.sin(d)

c,s=angles(12.)
LOCAL=np.array([[c,s,0],[-s,c,0],[0,0,1]])
def grid(case,ns,n):
    span,a,b,offset,width=measure(case)
    c,s=angles(1.875)
    z=np.linspace(50.8,203.2,n+1)
    r=cone(z)
    v=np.array([-.5,.5])[:,None]
    left=np.empty((2,n+1,3))
    left[:,:,0]=c*r
    left[:,:,1]=2*v*s*r
    left[:,:,2]=z
    right=np.empty_like(left)
    right[:,:,0]=cone(127)*c+span
    right[:,:,1]=offset+v*width
    right[:,:,2]=np.linspace(a,b,n+1)
    t=np.linspace(0.,1.,ns+1)[:,None,None,None]
    return ((1.-t)*left+t*right)*.001

def plates(p):
    def faces(v):
        return np.stack((v[:-1,:-1],v[1:,:-1],v[1:,1:],v[:-1,1:]),axis=-2).reshape(-1,4,3)
    return np.concatenate([faces(p[:,0]),faces(p[:,1]),faces(p[:,:,0]),
                        faces(p[:,:,-1]),faces(p[-1])])

def root_map(m,ids):
    # Identify the fin side of each signed junction edge and combine into
    # four common axial intervals on both long sides plus the two ends.
    nf=m[-1]['fin_panels_per_arm']
    arm,ie=m[2][:nf],m[3][:nf]
    j,k=np.where(np.isin(abs(ie),ids+1))
    order=np.argsort(abs(ie[j,k]))
    j,k=j[order],k[order]
    np.testing.assert_array_equal(ie[j,k],ids+1)
    line=arm[j[:,None],np.array([[0,3],[1,2],[0,1],[3,2]])[k]]@LOCAL.T*1000.
    np.testing.assert_allclose(np.linalg.norm(line[:,:,:2],axis=2),cone(line[:,:,2]),atol=1.e-10)
    lo,hi=np.min(line[:,:,2],1),np.max(line[:,:,2],1)
    t=m[-1]['n']//4
    p=np.zeros((10,len(ids)))
    for e,(a,b) in enumerate(zip(lo,hi)):
        if abs(b-a)<1.e-8:
            y=8+int(a>127.)
            assert abs(a-(203.2 if y==9 else 50.8))<1.e-8
        else:
            side=int(line[e,0,1]>0)
            chunk=int(((a+b)*.5-50.8)/38.1)
            assert a>50.8+chunk*38.1-1.e-7 and b<50.8+(chunk+1)*38.1+1.e-7
            y=4*side+chunk
        p[y,e]=1.
    np.testing.assert_array_equal(p.sum(1),[t]*8+[1,1])
    np.testing.assert_array_equal(p.sum(0),1.)
    return p

def verify_grid(case,resolution):
    tag=case+'5'+resolution
    m=geometry(tag)
    p,ix,arm,j,t,meta=m
    n,ns,front=GRIDS[resolution]
    nodes=grid(case,ns,n)
    q=plates(nodes)
    actual=arm[:meta['fin_panels_per_arm']]@LOCAL.T
    delta=np.max(abs(actual-q))
    assert delta<1.e-14,delta
    # Two fixed span positions and three chord positions at each.
    sel=nodes[[3*ns//8,6*ns//8]].mean(1)[:,[n//4,n//2,3*n//4]]
    tip=sel.reshape(6,3)@LOCAL
    np.testing.assert_allclose(connected.midpoints(m),tip,rtol=0.,atol=1.e-14)
    body,nfit=sites('standard')
    loc=np.concatenate([body,tip])
    h=p[0,:,3,2]*1000.
    assert np.all(np.diff(h)>=0.) and abs(h[-1]-1676.4)<1.e-10
    assert abs(h-1270.).min()<1.e-10
    expected=cone(h)
    nend=(h==0).sum()
    expected[:nend]=np.linspace(0.,101.6*2/3,nend+1)[1:]
    c,s=angles(10.125+np.arange(96)*3.75)
    np.testing.assert_allclose(p[:,:,3,0],.001*c[:,None]*expected,atol=1.e-14,rtol=0.)
    np.testing.assert_allclose(p[:,:,3,1],.001*s[:,None]*expected,atol=1.e-14,rtol=0.)
    full,dense,ids,mapped,info=model.geometry.physical(m)
    assert info['euler']==2 and info['trace_edges']==8*(n+1)
    check=clearances(full,loc)
    info.update(case=case,grid=resolution,chord=n,span=ns,forward=front,tip_error_m=delta,
                intervals=meta['intervals'],max_step_mm=meta['max_step_mm'],
                gap_mm=check.clearance_lower_mm.min())
    check['case']=case
    check['grid']=resolution
    return m,info,check,ids,root_map(m,ids)

if __name__=='__main__':
    for tag in DRAWINGS:
        for level in GRIDS:
            m,info,*_=verify_grid(tag,level)
            print(tag,level,info,flush=True)
