"""Brute-force ray/plane and triangle inclusion checks on the loaded CAD surfaces."""
from solve import *

def first_hit(t,x,d,bias):
    # Intersect rays with the plane of each original triangle, then use oriented
    # half-plane inequalities. No solver ray-tree, face grouping or visibility calls.
    p,q,r=t.transpose(1,0,2)
    n=np.cross(q-p,r-p)
    n/=np.linalg.norm(n,axis=1)[:,None]
    divisor=n@d
    distance=np.einsum('ij,ij->i',n,p-x)/np.where(abs(divisor)>1e-13,divisor,1.)
    dots=x+distance[:,None]*d
    ok=(abs(divisor)>1e-13)&(distance>bias)
    for u,v in ((p,q),(q,r),(r,p)):
        ok&=np.einsum('ij,ij->i',n,np.cross(v-u,dots-u))>=-1e-15
    if not ok.any():return (-1,np.full(3,np.nan))
    i=np.argmin(np.where(ok,distance,np.inf))
    return i,dots[i]

def trace(name,t,el,log):
    body=prepare(t)
    e=body.edges_at([3.4,7.])
    d,_=radar_frame_basis(AZ,[el],90.)
    # Use the submitted inputs to its visibility call, including face bias.
    up=e.faces[:,0]
    across=np.mod(np.arctan2(d@up.T,d@np.cross(up,e.along).T),2*np.pi)
    across=np.where(across>np.pi+.5*e.angle,across-2*np.pi,across)
    above=np.stack([across,e.angle-across])
    counted=np.clip(.5+.5*above/e.doubt.T[:,None],0.,1.).prod(axis=0)
    rows,cols=np.nonzero((counted>0)&~e.free)
    side=np.argmin(above[:,rows,cols],axis=0)
    near,faces=above[side,rows,cols],e.faces[cols,side]
    starts=e.seen_from[cols]+e.clear[cols,side,None]*faces
    direction=d[rows]+np.maximum(2*m._ALONG_A_FACE-near,0.)[:,None]*faces
    bias=body._occluder.bias
    active=(e.share[cols]@e.rungs[:,0])>0
    # D, E, F and the two controls all give one lower inactive and one upper active step.
    np.testing.assert_allclose(e.low.share@e.rungs[:,0],[0.,1.],atol=1e-12)
    origins=[starts+1.01*h*faces for h in np.r_[0.,e.low.height]]
    orig,lo,hi=[body._occluder._rays_clear(x,direction,bias,None) for x in origins]
    affected=np.flatnonzero(active&~orig&lo&~hi)
    print(name,len(affected),AZ[np.unique(rows[affected])],flush=True)
    for j in affected:
        for h,x,free in zip(np.r_[0.,e.low.height],origins,[orig,lo,hi]):
            origin=x[j][[1,2,0]]
            ray=direction[j][[1,2,0]]
            i,hit=first_hit(t,origin,ray,bias)
            assert (i<0)==free[j], (name,j,h,i,free[j])
            log.writerow([name,AZ[rows[j]],el,cols[j],h*1e3,free[j],*origin*1e3,*ray,i,*hit*1e3])

if __name__=='__main__':
    with (HERE/'ray_paths.csv').open('w') as fp:
        log=csv.writer(fp,lineterminator='\n')
        log.writerow('case az_deg el_deg edge lift_mm clear x_mm y_mm z_mm dx dy dz hit_triangle hit_x_mm hit_y_mm hit_z_mm'.split())
        for name,t,el in bodies():
            if name in ('rail','lid_off','D','E','F'):
                trace(name,t,el,log)
    origin()
