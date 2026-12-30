"""Three coaxial solids and one connected skin control for the estimator."""
from geometry import *
from axes import *
import time,resource,sys,os
ROOT=Path(os.environ['GRIM_ROOT']).resolve()
sys.path[:0]=[str(ROOT),str(ROOT/'tools/GHOST')]
from GRIM_Backend.po.calculation import mesh_estimate as me
assert Path(me.__file__).resolve().is_relative_to(ROOT)
LOOK=np.stack([np.cos(np.deg2rad(AZ)),np.sin(np.deg2rad(AZ)),np.zeros(len(AZ))],axis=1)
def ring(r,x,count,turn=0.,split=1):
    a=2*np.pi*(np.arange(count)+turn)/count
    p=np.stack([np.full(count,x),r*np.cos(a),r*np.sin(a)],axis=1)
    if split>1:
        p=(p[:,None]+(np.roll(p,-1,axis=0)-p)[:,None]*np.arange(split)[None,:,None]/split).reshape(-1,3)
    return p

def solid(r,x,labels,n,turn=0.,split=1,offset=0.):
    def cap(x):
        v=ring(r,x,n,turn,split)
        return np.stack([np.tile([x,offset*r,0.],(len(v),1)),v,np.roll(v,-1,axis=0)],axis=1)
    parts=[]; skins=[]
    def append(t,s):
        parts.append(t)
        skins.append(np.full(len(t),s,int))
    append(cap(x[0]),labels[0])
    for a,b,id in zip(x,x[1:],labels):
        first,last=[ring(r,u,n,turn,split) for u in (a,b)]
        right,other=[np.roll(u,-1,axis=0) for u in (first,last)]
        for panel in ((first,last,other),(first,other,right)):
            append(np.stack(panel,axis=1),id)
    append(cap(x[-1])[:,::-1],labels[-1])
    return np.concatenate(parts),np.concatenate(skins)

def mesh(r,w,n,style,labels=(0,1,2)):
    x=levels(r,w)
    if style in ['whole','whole2']:
        return solid(r,x,labels,n,0.,1 if style=='whole' else 2)
    grid={'matched':[(n,0.,1),(n,0.,1,.16),(n,0.,1)],'split':[(n,0.,1),(n,0.,2),(n,0.,1)],
          'shift':[(n,0.,1),(n,.41,1),(n,0.,1)],
          'mixed':[(n,0.,1),(n+7,.24,1),(n-3,.1,1)]}[style]
    a,b=zip(*(solid(r,[u,v],[id],*row) for u,v,id,row in zip(x,x[1:],labels,grid)))
    return np.concatenate(a),np.concatenate(b)
def setup(r,w,n,style,labels=(0,1,2)):
    a,s=mesh(r,w,n,style,labels)
    shape=me.MeshShape(a,skin=s)
    assert shape.part_count==(1 if 'whole' in style else 3)
    assert not shape.open_part_count
    body=me.MeshBody(shape,bounces=1)
    edges=body.edges_at(BAND)
    return body,edges

def lengths(edges,r,w,n,labels=(0,1,2)):
    sel=(abs(edges.middle[:,0])<.010)&(abs(edges.along[:,0])<.1)
    L=2*n*r*np.sin(np.pi/n)
    ans=[]
    for side,pair in [(1,labels[:2]),(-1,labels[1:])]:
        code=tuple(sorted(pair,reverse=True))
        here=sel & (edges.middle[:,0]*side>0)
        right=(edges.skins==code).all(axis=1)
        for mask in (here,here & right):
            ans.append(edges.length[mask] @ edges.share[mask] @ edges.rungs/L)
    return np.array(ans)
