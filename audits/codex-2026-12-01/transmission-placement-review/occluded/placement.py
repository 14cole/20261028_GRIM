"""Compare the unmodified rule with strictly localized geometry-only interventions."""
import inspect
import numpy as np

def cross(a,b):
    return a[0]*b[1]-a[1]*b[0]

def crossings(source,target,edges):
    ray=target-source
    hits=[]
    for j,(a,b,*_) in enumerate(edges):
        tangent=b-a
        den=cross(ray,tangent)
        if abs(den)<1e-16:continue
        t=cross(a-source,tangent)/den
        v=cross(a-source,ray)/den
        if 1e-9<t<1-1e-9 and 1e-9<v<1-1e-9:
            hits.append(dict(edge=j,t=float(t),xy=(source+t*ray).tolist()))
    return hits

def install(multi,method):
    original=multi.place
    if method=='none':
        def off(*args,**kwargs):
            c,m,f,d,*rest=args
            hw=rest[1] if len(rest)>1 else kwargs.get('hw',.5)
            return original(c,m,f,d,False,hw)
        multi.place=off
        return []
    audit=[]
    def allow(vertex,foot,edges,ie):
        hits=crossings(vertex,foot,edges)
        point=bool(np.linalg.norm(vertex-(.0024,.00285))<1e-11 and np.linalg.norm(foot-(.0024,0))<1e-11)
        keep={'exact':True,'visible':not hits,'single':not point}[method]
        audit.append(dict(point=point,vertex=vertex.tolist(),foot=foot.tolist(),target=ie,hits=hits,keep=keep))
        return keep
    before='                    m = int(np.ceil(np.log2(piece / dist)))'
    after='                    if not record_and_allow(V, a+foot*tau, edges, ie):continue\n'+before
    src=inspect.getsource(original)
    assert src.count(before)==1
    namespace=dict(multi.__dict__,record_and_allow=allow)
    exec(src.replace(before,after),namespace)
    multi.place=namespace['place']
    return audit
