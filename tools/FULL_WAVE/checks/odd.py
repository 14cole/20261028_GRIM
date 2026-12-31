"""Independent exterior construction for the four supplied contact examples."""
import itertools
import numpy as np


def fins(double):
    """Extrude known cross sections in three intervals along the cylinder."""
    a = np.arange(36)*np.pi/18.
    base = .1*np.column_stack([np.sin(a),np.cos(a)])
    ordinary,extended,ends = [],[],[]
    for i,v in enumerate(base):
        if i!=9 and (i!=27 or not double):
            ordinary.append(v)
            extended.append(v)
            continue
        side = 1. if i==9 else -1.
        # Intersect a straight polygon side with each fin face.
        upper = np.array([.1-.003*np.tan(np.pi/36.),.003])*side
        lower = upper*[1.,-1.]
        tip = np.array([.1*side,0.])
        patch = [upper,np.array([.2,.003])*side,np.array([.2,-.003])*side,lower]
        ordinary.extend([upper,tip,lower])
        extended.extend(patch)
        ends.extend([[tip,p,q] for p,q in zip(patch,patch[1:])])
    def layer(ring,y):
        x,z = np.asarray(ring).T
        return np.column_stack([x,np.full(len(x),y),z])
    triangles = []
    for ring,y0,y1 in [(ordinary,-.25,-.24),(extended,-.24,-.1),(ordinary,-.1,.25)]:
        a,b = layer(ring,y0),layer(ring,y1)
        for i in range(len(a)):
            triangles.extend([[a[i-1],b[i-1],a[i]],[a[i],b[i-1],b[i]]])
    for y in (-.25,.25):
        a = layer(ordinary,y)
        triangles.extend([[[0.,y,0.],a[i-1],a[i]] for i in range(len(a))])
    for y in (-.24,-.1):
        triangles.extend(layer(t,y) for t in ends)
    return np.asarray(triangles)


def boxes(cross):
    """Expose only the grid faces with one occupied neighbor."""
    occupied = [([-.1]*3,[.1]*3),([0.]*3,[.2]*3) if cross else ([-.05,-.05,.1],[.05,.05,.2])]
    coords = [np.unique(np.array(occupied)[:,:,i]) for i in range(3)]
    inside = set()
    for key in itertools.product(*(range(len(c)-1) for c in coords)):
        center = np.array([(c[i]+c[i+1])/2 for c,i in zip(coords,key)])
        if any(np.all(center>low) and np.all(center<high) for low,high in occupied):
            inside.add(key)
    triangles = []
    for cell in sorted(inside):
        for i,j in itertools.product(range(3),[0,1]):
            direction = np.eye(3,dtype=int)[i]
            if tuple(cell+(2*j-1)*direction) in inside:
                continue
            face = []
            for dx,dy in ((0,0),(0,1),(1,1),(1,0)):
                index = cell+j*direction+dx*np.roll(direction,1)+dy*np.roll(direction,2)
                face.append(np.array([v[k] for v,k in zip(coords,index)]))
            a,b,c,d = face
            triangles.extend([[a,b,c],[a,c,d]])
    return np.array(triangles)


CLEAN = dict(fins_go_into_can=lambda:fins(True),fin_touches_can=lambda:fins(False),
             boxes_cross=lambda:boxes(True),box_stands_on_box=lambda:boxes(False))
