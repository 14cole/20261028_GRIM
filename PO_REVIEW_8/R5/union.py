"""Analytic polygon intersections give an equivalent connected exterior for the mixed grid."""
from seams import *
from scipy.optimize import brentq

def union(r,w,n,labels,flip):
    grid=[(n,0.),(n+7,.24),(n-3,.1)]
    def rho(i,t):
        sides,offset=grid[i]
        half=np.pi/sides
        return r*np.cos(half)/np.cos(np.mod(t-2*half*offset,2*half)-half)
    # Between consecutive vertices both radial functions are straight segments in yz.
    # At most one crossing lies strictly inside this angular sector.
    breaks=np.unique(np.round(np.r_[0.,2*np.pi,
          *[2*np.pi*(np.arange(s)+turn)/s for s,turn in grid]],14))
    pivots=[]
    for j in (0,1):
        def gap(x):return rho(j,x)-rho(j+1,x)
        for a,b in zip(breaks,breaks[1:]):
            if gap(a)*gap(b)<0.:
                pivots.append(brentq(gap,a,b,xtol=1.e-14))
    cuts=np.unique(np.round(np.r_[breaks,pivots],12))
    rays=np.column_stack([np.cos(cuts),np.sin(cuts)])
    radii=np.stack([rho(i,cuts) for i in range(3)])
    yz=np.round(radii[:,:,None]*rays[None,:,:],12)
    yz[:,-1]=yz[:,0]
    stations=levels(r,w)
    tri=[];skin=[]
    def line(i,x):return np.column_stack([np.full(len(cuts),stations[x]),yz[i]])
    def add(points,label,reverse=False):
        p=np.array(points)
        for t in ([[0,1,3],[1,2,3]] if flip else [[0,1,2],[0,2,3]]):
            u=p[t]
            if np.linalg.norm(np.roll(u,1,axis=0)-u,axis=1).min()<1.e-9:
                continue
            tri.append(u[::-1] if reverse else u)
            skin.append(label)
    for i,label in enumerate(labels):
        a,b=line(i,i),line(i,i+1)
        for k in range(len(cuts)-1):
            add([a[k],b[k],b[k+1],a[k+1]],label)
        if i in (0,2):
            ring=a if i==0 else b
            for k in range(len(cuts)-1):
                u=np.array([[ring[k,0],0.,0.],ring[k],ring[k+1]])
                tri.append(u if i==0 else u[::-1])
                skin.append(label)
        if i<2:
            a,b=line(i,i+1),line(i+1,i+1)
            for k,(u,v) in enumerate(zip(cuts,cuts[1:])):
                j=(u+v)*.5
                above=rho(i,j)>rho(i+1,j)
                inner,outer=(b,a) if above else (a,b)
                add([inner[k],outer[k],outer[k+1],inner[k+1]],labels[i if above else i+1],above)
    t=np.array(tri)
    verts,ids=np.unique(t.reshape(-1,3).round(10),axis=0,return_inverse=True)
    f=ids.reshape(-1,3)
    edges=np.stack([f,np.roll(f,1,axis=1)],axis=2).reshape(-1,2)
    assert np.all(np.unique(np.sort(edges,axis=1),axis=0,return_counts=True)[1]==2)
    assert len(np.unique(edges,axis=0))==len(edges)
    assert len(verts)-len(edges)//2+len(t)==2
    vol=lambda t:np.linalg.det(t).sum()/6
    orig=mesh(r,w,n,'mixed',labels)[0]
    np.testing.assert_allclose(vol(t),vol(orig),rtol=2e-9)
    return t,np.array(skin),len(cuts)-1,vol(t)
if __name__=='__main__':
    for style in sys.argv[1:]:
        data={}
        for name,(r,w,n,labels) in CASES.items():
            t=time.process_time();wall=time.perf_counter()
            a,b,c,v=union(r,w,n,labels,style=='flip')
            shape=me.MeshShape(a,skin=b)
            print(style,name,len(a),len(shape.triangles),shape.part_count,shape.open_part_count,flush=True)
            assert len(shape.triangles)==len(a) and shape.part_count==1 and not shape.open_part_count
            body=me.MeshBody(shape,bounces=1)
            edges=body.edges_at(BAND)
            amp=body.fields(LOOK,BAND,edges=edges,impedance=Z,workers=1)[:,:,:2]
            ans=dict(amp=amp,cpu_s=time.process_time()-t,wall_s=time.perf_counter()-wall,
                triangles=len(a),solids=1,intervals=c,volume=v,
                peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
                length=lengths(edges,r,w,n,labels))
            print(name,ans['cpu_s'],ans['peak_MiB'],ans['length'][:,0],flush=True)
            data.update({name+'_'+k:v for k,v in ans.items()})
        np.savez_compressed(HERE/f'po_{style}.npz',**data)
