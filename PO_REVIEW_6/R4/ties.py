"""Bisect unique maxima normally. Subdivide all sides on a longest-side tie."""
import numpy as np
COUNTS=[]

def split(triangles, owner, longest):
    count=0
    done,owners=[triangles[:0]],[owner[:0]]
    while len(triangles):
        sides=np.linalg.norm(triangles-triangles[:,[1,2,0]],axis=2)
        maximum=sides.max(axis=1)
        big=maximum>longest
        done.append(triangles[~big])
        owners.append(owner[~big])
        tied=big&((sides>=(1-1e-12)*maximum[:,None]).sum(axis=1)>1)
        count+=int(tied.sum())
        x,y,z=triangles[tied].transpose(1,0,2)
        u,v,w=.5*(x+y),.5*(y+z),.5*(z+x)
        keep=big&~tied
        t=triangles[keep]
        side=sides[keep].argmax(axis=1)
        row=np.arange(len(t))
        a,b,c=(t[row,(side+j)%3] for j in range(3))
        h=.5*(a+b)
        groups=([a,h,c],[h,b,c],[x,u,w],[u,y,v],[v,z,w],[u,v,w])
        triangles=np.concatenate([np.stack(k,axis=1) for k in groups])
        owner=np.concatenate([owner[keep]]*2+[owner[tied]]*4)
    result=np.concatenate(done)
    COUNTS.append((count,len(result)))
    return result,np.concatenate(owners)
