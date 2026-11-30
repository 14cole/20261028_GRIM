"""Cell areas and line intersections for strictly convex straight-sided polygons."""
import numpy as np


def area(poly):
    x, y = np.asarray(poly).T
    return 0.5 * np.sum(x*np.roll(y, -1) - y*np.roll(x, -1))


def read_coating(path):
    segments, mode = {}, None
    for text in path.read_text().splitlines():
        row = text.strip()
        if not row:
            continue
        if row.lower().startswith('properties:'):
            kind = int(row.split()[1])
            if kind not in (3, 4) or kind in segments:
                raise ValueError('Expected one homogeneous coating and one PEC core')
            segments[kind] = []
            mode = kind
        elif row.lower() == 'dielectrics:':
            mode = 'material'
        elif ':' in row:
            mode = None
        elif mode == 'material':
            _, er, ei, mr, mi = map(float, row.split())
            eps, mu = complex(er,ei), complex(mr,mi)
        elif isinstance(mode,int):
            segments[mode].append(list(map(float,row.split())))
    def polygon(rows):
        edge = np.array(rows)
        assert np.allclose(edge[:,2:],np.roll(edge[:,:2],-1,axis=0),rtol=0,atol=1e-15)
        vertices=edge[:,:2]
        if area(vertices)<0: vertices=vertices[::-1].copy()
        d=np.roll(vertices,-1,axis=0)-vertices
        assert np.all(d[:,0]*np.roll(d[:,1],-1)-d[:,1]*np.roll(d[:,0],-1)>=-1e-15)
        return vertices
    return polygon(segments[3]), polygon(segments[4]), eps, mu


def line_fraction(x, y, dx, dy, polygon):
    """Fraction of the parametric segment p + t*(dx,dy), t in [0,1], inside."""
    lo=np.zeros_like(x)
    hi=np.ones_like(x)
    for a,b in zip(polygon,np.roll(polygon,-1,axis=0)):
        vx,vy=b-a
        c=vx*(y-a[1])-vy*(x-a[0])
        slope=vx*dy-vy*dx
        if abs(slope)<1e-18:
            hi=np.where(c>=0,hi,-1)
        elif slope>0:
            lo=np.maximum(lo,-c/slope)
        else:
            hi=np.minimum(hi,-c/slope)
    return np.maximum(hi-lo,0)


def clip(poly, axis, value, sign):
    pts=[]
    if not len(poly): return pts
    for a,b in zip(poly,[*poly[1:],poly[0]]):
        ca,cb=sign*(a[axis]-value),sign*(b[axis]-value)
        if ca>=0: pts.append(a)
        if (ca>=0)!=(cb>=0): pts.append(a+(b-a)*(ca/(ca-cb)))
    return pts


def fractions(x,y,h,poly):
    inside=np.ones(x.shape,bool)
    possible=inside.copy()
    for a,b in zip(poly,np.roll(poly,-1,axis=0)):
        vx,vy=b-a
        c=vx*(y-a[1])-vy*(x-a[0])
        d=(abs(vx)+abs(vy))*h/2
        inside &= c>=d
        possible &= c>=-d
    frac=inside.astype(float)
    for i,j in zip(*np.nonzero(possible & ~inside)):
        overlap=list(poly)
        for axis,v in enumerate([x[i,j],y[i,j]]):
            overlap=clip(overlap,axis,v-h/2,1)
            overlap=clip(overlap,axis,v+h/2,-1)
        if len(overlap)>=3: frac[i,j]=abs(area(overlap))/h**2
    return np.clip(frac,0,1)
