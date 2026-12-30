"""Refine the scaled faceted example without rounding off the fins or changing the sections."""
import numpy as np
from scipy.spatial import Delaunay

def area(t):
    return np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1).sum()/2

def patch(tri,pitch):
    # Preserve each original boundary using identical edge points on both adjacent faces.
    sides=np.roll(tri,-1,axis=0)-tri
    lengths=np.linalg.norm(sides,axis=1)
    axis=sides[0]/lengths[0]
    n=np.cross(axis,sides[1])
    n/=np.linalg.norm(n)
    basis=np.stack([axis,np.cross(n,axis)])
    coord=(tri-tri[0])@basis.T
    points=[]
    for a,b,d in zip(tri,np.roll(tri,-1,axis=0),lengths):
        count=max(1,round(d/pitch))
        if max(a[1],b[1])<-.659 and abs(a[1]-b[1])<1e-11 and d<.014:
            count=1
        points.extend([((count-j)*a+j*b)/count for j in range(count)])
    if len(points)==3:return [tri]
    vec=np.roll(coord,-1,axis=0)-coord
    for j in range(1,int(coord[2,1]/(.866*pitch))+1):
        for x in np.arange(coord[:,0].min()+(.5 if j%2 else 0)*pitch,coord[:,0].max(),pitch):
            q=np.array([x,.866*j*pitch])
            ds=((q-coord)*np.stack([-vec[:,1],vec[:,0]],axis=1)).sum(1)/lengths
            if min(ds)>.55*pitch:
                points.append(tri[0]+q@basis)
    points=np.array(points)
    p=(points-tri[0])@basis.T
    ijk=Delaunay(p).simplices
    a,b,c=p[ijk].transpose(1,0,2)
    valid=((b-a)[:,0]*(c-a)[:,1]-(b-a)[:,1]*(c-a)[:,0])>1e-14
    return points[ijk[valid]]

def build(pitch_mm):
    from start import read_surface_blocks,rocket
    t=read_surface_blocks(str(rocket))[0]*np.array([8/6,96/60,8/6])*.0254
    if pitch_mm==0:return t
    pitch=pitch_mm/1000
    # Regular quadrilaterals from station -16.25 inches through the last complete ring.
    y0=-16.25*1.6*.0254
    lo=t[:,:,1].min(1)
    regular=(lo>=y0-1e-8)&(lo<29.5461*1.6*.0254)
    bands=t[regular].reshape(-1,2,3,3)
    assert np.array_equal(bands[:,0,0],bands[:,1,0]) and np.array_equal(bands[:,0,2],bands[:,1,1])
    result=[]
    for q,r in bands:
        a,b,c=q
        d=r[2]
        n=max(1,round(np.linalg.norm(a-b)/pitch))
        p=np.linspace(a,b,n+1)
        s=np.linspace(d,c,n+1)
        for j in range(n):
            result.extend([[p[j],p[j+1],s[j+1]],[p[j],s[j+1],s[j]]])
    # Generate only one member of each rotation orbit in the irregular end sections.
    count=0
    for tri in t[~regular]:
        x,y,z=tri.mean(0)
        if not (x>1.e-10 and z>=-1.e-10):continue
        fragments=np.array(patch(tri,pitch))
        for _ in range(4):
            result.extend(fragments)
            fragments=fragments[:,:,[2,1,0]]*[-1,1,1]
        count+=4
    assert count==(~regular).sum()
    tri=np.round(np.array(result),12)
    assert abs(area(tri)-area(t))<1e-9
    assert abs(np.linalg.det(tri).sum()-np.linalg.det(t).sum())<1e-9
    return tri

if __name__=='__main__':
    import sys
    sys.path.insert(0,sys.argv[1])
    from cyclic import mesh,order
    for v in sys.argv[2:]:
        t=build(float(v))
        l=np.linalg.norm(t-np.roll(t,1,1),axis=2)
        print(v,len(t),len(t)*3//8,np.round(np.percentile(l,[0,50,90,100])*1000,4),flush=True)
        mesh(t)
        order(t,4)
