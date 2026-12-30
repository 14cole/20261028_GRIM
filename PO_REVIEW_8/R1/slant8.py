"""Joint cut between oblique prisms. Include the two uncovered strips in the exterior."""
from round8 import *
import math

def area(x,y):return x[...,0]*y[...,1]-x[...,1]*y[...,0]
def ear(p,rev):
    # Remove a convex ear if its interior and diagonal are free of other vertices.
    cur=list(range(len(p)))
    cap=[]
    while len(cur)>3:
        for idx in (list(reversed(cur)) if rev else cur):
            j=cur.index(idx)
            tri=[cur[j-1],idx,cur[(j+1)%len(cur)]]
            a,b,c=p[tri]
            if area(b-a,c-a)<=1e-8:continue
            v=p[[k for k in cur if k not in tri]]
            if np.any((area(b-a,v-a)>=-1e-9)&(area(c-b,v-b)>=-1e-9)&(area(a-c,v-c)>=-1e-9)):continue
            cur.remove(idx)
            cap.append(tri)
            break
        else:raise AssertionError('No free diagonal')
    return np.asarray(cap+[cur])

def extrusion(p,width,flip):
    k=len(p)
    v=np.column_stack([np.repeat([0,width],k),np.vstack([p,p])])
    cap=ear(p,flip)
    i=np.arange(k);j=(i+1)%k
    sides=np.column_stack([i,j,j+k,i+k])
    if flip:sides=np.roll(sides,1,axis=1)
    mesh=v[np.vstack([cap[:,::-1],cap+k,sides[:,[0,1,2]],sides[:,[0,2,3]]])]*.001
    expected=area(p,np.roll(p,-1,axis=0)).sum()*width*.5e-9
    np.testing.assert_allclose(np.linalg.det(mesh).sum()/6,expected,rtol=1.e-10)
    return mesh

def prisms(k,cut,below,above,pitch,w):
    """CCW contours in y,z. The upper solid shifts along the cut by pitch mm."""
    w0,H,L=120.,340.,420.
    theta=math.radians(cut)
    rise=w0*math.tan(theta)
    a=math.tan(math.radians(below))
    b=math.tan(math.radians(above))
    lower=np.array([[-w0+a*(L-rise),-L],[w0,-L],[w0,rise],[-w0,-rise]])
    upper=np.array([lower[3],lower[2],[w0,H],[-w0+b*(H+rise),H]])+pitch*np.array([math.cos(theta),math.sin(theta)])
    if pitch:
        outline=np.vstack([lower[:3],upper[[1,2,3,0]],lower[3]])
    else:outline=np.vstack([lower[:3],upper[2:],lower[3]])
    assert lower[0,0]<w0-3 and upper[3,0]<upper[2,0]-3
    first=extrusion(lower,w,bool(k%2))
    second=extrusion(upper,w,bool(k%3))
    pair=np.concatenate([first,second])
    soups=[pair,extrusion(outline,w,False),extrusion(outline,w,True)]
    volume=np.array([np.linalg.det(t).sum()/6 for t in soups])
    np.testing.assert_allclose(volume,volume[0],rtol=1e-10)
    return soups,lower[3]*.001

def examples():
    rng=np.random.default_rng(811280)
    for k in range(72):
        cut=rng.uniform(12.,63.)
        a,b=rng.uniform(11.,23.),rng.uniform(11.,19.)
        w=rng.uniform(90,160)
        shift=(0.,-.52,.52,-.94,.94,-1.25,1.25,.28,-.28)[k%9]
        pitch=shift*760*2.5e-4
        f=[1.8,3.1,5.,7.2][(k//9)%4]
        yield k,cut,a,b,pitch,w,f

def run_slants(mode):
    rows=[]
    data={}
    d,basis=radar_frame_basis(AZ,[21.],0.)
    for k,cut,a,b,pitch,w,f in examples():
        soups,loc=prisms(k,cut,a,b,pitch,w)
        for rep in (['union','flip'] if mode=='union' else ['assembly']):
            t=stamp()
            xyz=soups[['assembly','union','flip'].index(rep)]
            shape=m.MeshShape(xyz)
            assert not shape.open_part_count
            assert shape.part_count in ([1] if mode=='union' else [2] if pitch else [1,2])
            body=m.MeshBody(shape,bounces=1)
            edges=body.edges_at([f,1.,10.])
            mask=(abs(edges.along[:,0])>.99999)&(np.linalg.norm(edges.middle[:,1:]-loc,axis=1)<.001)
            hit=edges.length[mask]@edges.share[mask]@edges.rungs
            info=dict()
            if k in (1,4,24,29,39,43,60,69):
                e=body.edges_at([f])
                mask=(abs(e.along[:,0])>.99999)&(np.linalg.norm(e.middle[:,1:]-loc,axis=1)<.001)
                solo=e.length[mask]@e.share[mask]@e.rungs[:,0]
                info['solo_mm']=solo*1.e3
                z=body.fields(d,[f],workers=1,edges=e)
                amp=np.einsum('nai,nab,nbi->ni',basis,z[:,0,[0,2,2,1]].reshape(len(AZ),2,2),basis)
                data[f'S{k}_{rep}']=amp
                print(mode,rep,k,solo*1e3,w,flush=True)
            rows.append(dict(mode=mode,rep=rep,k=k,case=f'S{k}',GHz=f,cut=cut,below=a,above=b,pitch_mm=pitch,
                width_mm=w,triangles=len(xyz),parts=shape.part_count,used=len(shape.triangles),joint_mm=hit[0]*1.e3,low_mm=hit[1]*1.e3,high_mm=hit[2]*1.e3,
                ratio=hit[0]*1e3/w,**info,**cost(t)))
    df=pd.DataFrame(rows)
    print(df.assign(failed=abs(df.ratio-1)>.02).groupby('rep').failed.sum(),flush=True)
    df.to_csv(HERE/f'{mode}_slants.csv',index=False)
    np.savez_compressed(HERE/f'{mode}_slants.npz',**data)
    origin()

if __name__=='__main__':run_slants(sys.argv[1])
