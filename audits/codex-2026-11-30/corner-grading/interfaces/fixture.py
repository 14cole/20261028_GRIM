"""Literal regions in metres and equal-count polynomial endpoint refinements."""
import numpy as np

def paths(scene):
    if scene=="junction":
        top=(.016,.023); bot=(.020,-.020)
        return [(2,[bot,(-.037,-.025),(-.043,.012),(-.020,.029),top]),
                (3,[top,(.038,.016),(.046,-.002),(.035,-.019),bot]),
                (4,[top,bot])]
    if scene=="thin":
        # Parallel offsets of a convex four-edge core. 25 micrometres normal
        # to each edge; solve neighboring shifted line intersections exactly.
        v=np.asarray([[-.037,-.018],[-.042,.022],[.026,.030],[.040,-.025]])
        d=np.roll(v,-1,axis=0)-v
        n=np.column_stack((-d[:,1],d[:,0]))/np.linalg.norm(d,axis=1)[:,None]
        b=np.sum(v*n,axis=1)+25e-6
        o=np.array([np.linalg.solve(np.vstack([n[i-1],n[i]]),[b[i-1],b[i]]) for i in range(len(v))])
        return [(3,np.vstack([o,o[0]])),(4,np.vstack([v,v[0]]))]
    if scene in ("gap","gap_aligned"):
        left=[(-.055,-.023),(-.047,.028),(-.018,.035),(0,.024),(0,-.023),(-.055,-.023)]
        right=[(.00024,-.026),(.00024,.018),(.019,.030),(.050,.014),(.044,-.032),(.00024,-.026)]
        return [(2,left),(2,right)]
    raise ValueError(scene)

def make(scene,count,ratio):
    lines=[f"Title: independent {scene} {count} {ratio}"]
    lengths=[]
    for j,(typ,points) in enumerate(paths(scene)):
        # Uniform references use one literal source primitive per physical
        # edge and a native count. The graded cases provide explicit knots.
        p=np.asarray(points,float)
        native_uniform=ratio==1 and scene!="gap_aligned"
        properties=f"{typ} {count if native_uniform else 1} 0 {int(typ!=2)} 0"
        lines += [f"Segment: arc_{j}",f"properties: {properties}"]
        if native_uniform:
            knots=[0.,1.]
        else:
            assert count>=6
            w=np.ones(count)
            w[:2]=[ratio**2,ratio];w[-2:]=[ratio,ratio**2]
            knots=np.r_[0,np.cumsum(w)/sum(w)]
        for a,b in zip(p[:-1],p[1:]):
            edge_knots=np.array(knots,copy=True)
            if scene=="gap_aligned" and a[0] == b[0] and a[0] in (0.,.00024):
                # Move one interior knot to the perpendicular projection of the
                # opposite tip. Keep exactly the same number of submitted panels.
                marker=.018 if a[0]==0. else -.023
                fraction=(marker-a[1])/(b[1]-a[1])
                assert 0 < fraction < 1
                nearest=1+np.argmin(abs(edge_knots[1:-1]-fraction))
                edge_knots[nearest]=fraction
                assert np.all(np.diff(edge_knots)>0)
            v=a+edge_knots[:,None]*(b-a)
            v[0]=a;v[-1]=b
            for x,y in zip(v[:-1],v[1:]):
                lines.append(" ".join(f"{z:.17g}" for z in [*x,*y]))
                lengths.append(float(np.linalg.norm(y-x))/(count if native_uniform else 1))
    lines+=["IBCS_Resistances:","","Dielectrics:"]
    if scene!="gap":lines+=["1 2.8 -0.08 1.05 -0.015"]
    return "\n".join(lines)+"\n",min(lengths),max(lengths)
