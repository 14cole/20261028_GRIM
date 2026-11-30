"""Build disjoint constant-material polygons from the oriented native interface lines."""
from pathlib import Path
import hashlib
from collections import defaultdict

import numpy as np
import shapely
from shapely.geometry import LineString
from shapely.ops import polygonize, unary_union


def regions(path, unit=0.0254):
    mode=None
    edges=[]
    media={}
    for line in path.read_text().splitlines():
        t=line.strip().lower()
        if not t or t.startswith('#'):continue
        if t.startswith('properties:'):
            k,_,flag,pos,neg=map(int,t.split(':',1)[1].split())
            if flag or k not in (2,3,4,5): raise ValueError('Only closed ideal PEC and bulk interfaces supported')
            sides={2:(0,-1),3:(0,pos),4:(pos,-1),5:(pos,neg)}[k]
            mode='edge'
        elif t.startswith('dielectrics:'):mode='mat'
        elif ':' in t:mode=None
        elif mode=='edge':
            pts=np.array(t.split(),float).reshape(2,2)*unit
            edges.append((pts,*sides))
        elif mode=='mat':
            k,er,ei,mr,mi=map(float,t.split())
            media[int(k)]=(complex(er,ei),complex(mr,mi))
    polys=list(polygonize([LineString(e) for e,_,_ in edges]))
    groups=defaultdict(list)
    for poly in polys:
        q=poly.representative_point()
        winding=defaultdict(int)
        for ((x1,y1),(x2,y2)),left,right in edges:
            if (y1<=q.y<y2 or y2<=q.y<y1):
                cross=x1+(q.y-y1)*(x2-x1)/(y2-y1)
                if cross>q.x:
                    step=1 if y2>y1 else -1
                    winding[left]+=step
                    winding[right]-=step
        ids=[m for m,w in winding.items() if m and w==1]
        if not ids and all(w==0 for m,w in winding.items() if m): continue
        assert len(ids)==1 and all(w in (0,1) for m,w in winding.items() if m), dict(winding)
        groups[ids[0]].append(poly)
    shapes={m:unary_union(ps) for m,ps in groups.items()}
    assert set(shapes)=={-1,*media} and all(p.is_valid and p.area>0 for p in shapes.values())
    # Verify the native plus/minus labels away from every junction on its two sides.
    for (p1,p2),left,right in edges:
        d=p2-p1
        n=np.array([-d[1],d[0]])/np.linalg.norm(d)
        for sign,label in ((1,left),(-1,right)):
            sample=(p1+p2)/2+sign*n*min(1e-8,np.linalg.norm(d)*1e-4)
            got=[i for i,poly in shapes.items() if poly.contains(shapely.Point(*sample))]
            assert got==([] if label==0 else [label]),(sample,got,label)
    return shapes,media,len(edges)


def fraction_table(x,y,h,shapes,dx,dy,cell=False):
    """Exact polygon area fraction for a cell or covered length for an axis-aligned segment."""
    frac={}
    for key,region in shapes.items():
        w,s,e,n=region.bounds
        near=(x>=w-h)&(x<=e+h)&(y>=s-h)&(y<=n+h)
        xx,yy=x[near],y[near]
        if cell:
            objects=shapely.box(xx-h/2, yy-h/2, xx+h/2, yy+h/2)
            portion=shapely.area(shapely.intersection(objects,region))/h**2
        else:
            lines=shapely.linestrings(np.stack([np.column_stack((xx,yy)),np.column_stack((xx+dx,yy+dy))],axis=1))
            portion=shapely.length(shapely.intersection(lines,region))/h
        f=np.zeros(x.shape)
        f[near]=np.clip(portion,0,1)
        frac[key]=f
    assert np.max(sum(frac.values())) < 1+1e-8
    frac[0]=np.maximum(1-sum(frac.values()),0)
    return frac
