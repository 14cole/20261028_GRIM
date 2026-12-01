from pathlib import Path
import numpy as np
import triangle as tr
from shapely.geometry import LineString,Point
from shapely.ops import polygonize

def parse(path,unit=1.):
    edges=[];media={0:(1+0j,1+0j)};mode=None
    for row in Path(path).read_text().splitlines():
        row=row.split('#')[0].strip()
        if not row:continue
        s=row.split()
        if s[0].lower()=='properties:':
            code,_,ibc,pos,neg=map(int,s[1:6])
            if ibc or code not in (2,3,4,5):raise ValueError(row)
            sides={2:(0,-1),3:(0,pos),4:(pos,-1),5:(pos,neg)}[code];mode='edges'
        elif s[0].lower()=='dielectrics:':mode='media'
        elif ':' in s[0]:mode=None
        elif mode=='edges':
            a,b=np.round(np.array(s,float).reshape(2,2)*unit,13)
            edges.append((a,b,*sides))
        elif mode=='media':
            i,er,ei,mr,mi=map(float,s)
            media[int(i)]=(complex(er,ei),complex(mr,mi))
        else:raise ValueError(row)
    return edges,media

def triangulate(path,k,ppw,depth,radius_factor=1.,project=True,unit=1.,selective=False):
    from skfem import MeshTri
    edges,media=parse(path,unit); corners=np.unique([a for edge in edges for a in edge[:2]],axis=0)
    c=(corners.min(0)+corners.max(0))/2
    wave=2*np.pi/k
    rad=radius_factor*(1.32*np.max(np.linalg.norm(corners-c,axis=1))+.27*wave)
    phi=np.arange(24)*2*np.pi/24
    ring=c+rad*np.column_stack([np.cos(phi),np.sin(phi)])
    loop=list(zip(ring,np.roll(ring,-1,axis=0)))
    cells=list(polygonize([LineString([a,b]) for a,b in loop]+[LineString([a,b]) for a,b,_,_ in edges]))
    cell_id=[]
    for cell in cells:
        tags=set()
        for a,b,left,right in edges:
            t=b-a;n=np.array([-t[1],t[0]])/np.linalg.norm(t)
            for sign,mat in ((1,left),(-1,right)):
                if cell.contains(Point((a+b)/2+sign*1e-8*n)):tags.add(mat)
        if len(tags)!=1:raise RuntimeError(('ambiguous physical face',tags))
        cell_id.append(tags.pop())
    vertices=[];ids={};segments=[];markers=[]
    def idx(x):
        key=tuple(np.round(x,13))
        if key not in ids:ids[key]=len(vertices);vertices.append(key)
        return ids[key]
    def chain(points,tag):
        seq=[idx(x) for x in points]
        for i,j in zip(seq,seq[1:]):
            if i!=j:segments.append((i,j));markers.append(tag)
    speed={i:abs(np.sqrt(e*u)) for i,(e,u) in media.items()}
    rays={}
    for a,b,_,_ in edges:
        vec=b-a
        for point,ray in [(a,vec),(b,-vec)]:
            rays.setdefault(tuple(point),[]).append(ray/np.linalg.norm(ray))
    flagged={xy:(len(v)!=2 or np.dot(v[0],v[1])>-np.cos(np.deg2rad(12))) for xy,v in rays.items()}
    for a,b,left,right in edges:
        v=b-a;l=np.linalg.norm(v);h=wave/(ppw*max(speed.get(left,0),speed.get(right,0)))
        cuts=[0.,1.]
        if project:
            for p in corners:
                s=(p-a)@v/l**2; distance=np.linalg.norm(p-(a+s*v))
                if 1e-8<s<1-1e-8 and 1e-11<distance<min(.17*l,.03*wave):
                    cuts.append(float(s))
        for lo,hi in zip(np.unique(cuts)[:-1],np.unique(cuts)[1:]):
            nc=max(1,int(np.ceil(l*(hi-lo)/h)))
            f=list(np.linspace(0.,1.,nc+1))
            for j in range(1,depth+1):
                q=0.5**j/nc
                if not selective or lo!=0 or flagged[tuple(a)]:f.append(q)
                if not selective or hi!=1 or flagged[tuple(b)]:f.append(1-q)
            s=np.unique(np.round(f,14))
            chain(a+(lo+(hi-lo)*s[:,None])*v,2 if -1 in (left,right) else 1)
    for a,b in loop:
        pieces=max(1,int(np.ceil(np.linalg.norm(b-a)*ppw/wave)))
        chain(a+np.linspace(0,1,pieces+1)[:,None]*(b-a),3)
    pts=[];holes=[]
    for cell,i in zip(cells,cell_id):
        xy=cell.representative_point().coords[0]
        if i<0:holes.append(xy)
        else:pts.append([*xy,10+i,.42*(wave/(ppw*speed[i]))**2])
    spec=dict(vertices=np.array(vertices),segments=np.array(segments),segment_markers=np.array(markers),regions=np.array(pts))
    if holes:spec['holes']=np.array(holes)
    tri=tr.triangulate(spec,'pq25aAQ')
    m=MeshTri(tri['vertices'].T,tri['triangles'].T)
    rid=tri['triangle_attributes'].ravel().astype(int)-10
    areas={}
    xyz=m.p[:,m.t]
    ar=abs((xyz[0,1]-xyz[0,0])*(xyz[1,2]-xyz[1,0])-(xyz[1,1]-xyz[1,0])*(xyz[0,2]-xyz[0,0]))/2
    for i in media:
        true=sum(cell.area for cell,tag in zip(cells,cell_id) if tag==i)
        assert abs(np.sum(ar[rid==i])-true)<1e-12
        areas[i]=true
    fmap={tuple(f):j for j,f in enumerate(m.facets.T)}
    tags=np.zeros(m.nfacets,dtype=int)
    for edge,tag in zip(tri['segments'],tri['segment_markers'].ravel()):
        tags[fmap[tuple(sorted(edge))]]=tag
    assert np.all(np.isin(tags[m.boundary_facets()],[2,3]))
    return m,rid,tags,media,c,rad,areas
