"""Independent SI dimensions, topology and conservative site clearance checks."""
from solve18 import generator,model,patch,connected,np,HERE
import pandas as pd

DEG=np.pi/180.
R=.1016
AXIS=12.*DEG
ANGLE=1.875*DEG

def radius(z):
    rho=(R*R+.6096**2)/(2*R)
    return np.where(z<=.254,R*(2+z/.254)/3,
        R+np.sqrt(rho**2-np.maximum(z-1.8288,0.)**2)-rho)

def SIgrid(span):
    # Direct dimensions, in a frame whose first row points out from the body.
    # Compare coordinates by transforming mesh panels back into this frame.
    seg=np.linspace(0.,1.,33)
    line=np.linspace(.0508,.2032,33)
    u=radius(line)
    root=np.tile(np.array([np.cos(ANGLE)*u, np.sin(ANGLE)*u,line]).T,(2,1,1))
    root[0,:,1]*=-1.
    tip=np.empty_like(root)
    tip[:,:,0]=R*5/6*np.cos(ANGLE)+.254/3
    tip[:,:,1]=-.0127/3+np.array([-.00225,.00225])[:,None]
    tip[:,:,2]=.0254+.1016*seg
    s=np.linspace(0.,1.,span+1)[:,None,None,None]
    return (1.-s)*root+s*tip

def row_basis():
    c,s=np.cos(AXIS),np.sin(AXIS)
    return np.array([[c,s,0],[-s,c,0],[0,0,1]])

def triangle_data(x,t):
    # Barycentric coordinates of orthogonal projection and of a ray hit.
    a=t[:,0]
    b=t[:,1]-a
    c=t[:,2]-a
    dot=lambda u,v:(u*v).sum(axis=-1)
    n=np.cross(b,c)
    size=dot(n,n)
    valid=size>1.e-35
    n2=np.where(valid,size,1.)
    def inside(y):
        u=dot(np.cross(y,c),n)/n2
        v=dot(np.cross(b,y),n)/n2
        return valid&(u>=0)&(v>=0)&(u+v<=1.)
    d=x-a
    height=dot(d,n)
    direction=np.array([.8347303,.5367157,.00010273])
    speed=n@direction
    distance=np.divide(-height,speed,out=np.zeros_like(height),where=abs(speed)>1.e-18)
    crossing=inside(d+distance[:,None]*direction)&(distance>0.)
    nearest=np.where(inside(d),height*height/n2,np.inf)
    for j in range(3):
        e=t[:,(j+1)%3]-t[:,j]
        r=x-t[:,j]
        length=dot(e,e)
        lam=np.divide(dot(e,r),length,out=np.zeros_like(length),where=length>0.)
        w=r-lam.clip(0,1)[:,None]*e
        nearest=np.minimum(nearest,dot(w,w))
    return crossing,np.sqrt(nearest)

def clearances(q,loc):
    # Enclose each whole bilinear patch in the convex hull of its four corners.
    # Distance to the chosen triangulation differs by at most ||mixed||/4.
    p=q[:,0]-q[:,1]+q[:,2]-q[:,3]
    offset=np.linalg.norm(p,axis=1)/4
    mid=q.mean(axis=1)
    sphere=np.linalg.norm(q-mid[:,None],axis=2).max(1)
    lo=q[:,:,2].min(1);hi=q[:,:,2].max(1)
    out=[]
    for j,x in enumerate(loc):
        radial=np.linalg.norm(mid-x,axis=-1)-sphere
        # Include every possible crossing of a ray with small positive z
        # component and every panel that could be closer than 0.16 m.
        # Horizontal diameter < 0.4 m and the ray's x speed exceeds 0.8.
        z=x[2]
        near=(radial<.16)|((hi>=z)&(lo<=z+.0002))
        t=q[near][:,[[0,1,2],[2,3,0]]].reshape(-1,3,3)
        hit,delta=triangle_data(x,t)
        gap=delta.reshape(-1,2).min(1)-offset[near]
        lower=min(.16,gap.min())
        assert hit.sum()%2 and lower>.002,(j,hit.sum(),lower)
        out.append(dict(location=j,x_m=x[0],y_m=x[1],z_m=x[2],crossings=hit.sum(),
            group='fit' if j<48 else ('body' if j<79 else 'fin'),clearance_lower_mm=1.e3*lower))
    return pd.DataFrame(out)

def drawing(name):
    with patch.object(model.mesh,'make',generator()):
        return model.vehicle(name)

def inspect(name):
    mesh=drawing(name)
    p,ix,arm,j,t,meta=mesh
    grid=SIgrid(meta['span'])
    E=row_basis()
    def faces(v):
        return np.stack((v[:-1,:-1],v[1:,:-1],v[1:,1:],v[:-1,1:]),axis=-2).reshape(-1,4,3)
    ref=np.concatenate([faces(grid[:,0]),faces(grid[:,1]),faces(grid[:,:,0]),
                        faces(grid[:,:,-1]),faces(grid[-1])])
    actual=arm[:meta['fin_panels_per_arm']]@E.T
    diff=np.abs(actual-ref).max()
    assert diff<2.e-15
    n=meta['span']
    s=np.array([3*n//8,6*n//8])
    points=grid[s].mean(axis=1)[:,[8,16,24]].reshape(6,3)@E
    np.testing.assert_allclose(connected.midpoints(mesh),points,rtol=0.,atol=1.e-15)
    b,k=connected.locations('standard')
    assert k==48 and len(b)==79
    loc=np.vstack([b,points])
    # Body profile and angular stations are derived without the mesh routines.
    assert p.shape==(96,871,4,3)
    line=p[0,:,3,2]
    assert np.all(np.diff(line)>=0.) and abs(line[-1]-2.4384)<1.e-14
    assert np.count_nonzero(line==0.)==14
    desired=radius(line)
    desired[line==0.]=2*R/3*np.arange(1,15)/14
    a=AXIS-ANGLE+np.arange(96)*2*ANGLE
    np.testing.assert_allclose(p[:,:,3,0],np.cos(a)[:,None]*desired,atol=1.e-14,rtol=0.)
    np.testing.assert_allclose(p[:,:,3,1],np.sin(a)[:,None]*desired,atol=1.e-14,rtol=0.)
    q,d,ids,mapped,info=model.geometry.physical(mesh)
    assert info['euler']==2 and info['trace_edges']==264
    checks=clearances(q,loc)
    info.update(grid=name,span=n,tip_error_m=diff,body_intervals=871,
                gap_mm=checks.clearance_lower_mm.min())
    checks['grid']=name
    return mesh,info,checks,ids

if __name__=='__main__':
    for name in ['standard','fine']:
        m,stats,c,_=inspect(name)
        print(name,stats,flush=True)
        print(c.groupby('group').clearance_lower_mm.min(),flush=True)
