"""Geometric projection of facing PEC tips for a bounded 2-D meshing experiment."""
from collections import defaultdict
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path
import argparse
import json
import math

import numpy as np

C0 = 299792458.0


def cross(a, b):
    return a[0] * b[1] - a[1] * b[0]


def area2(v):
    loc = v - v[0]
    return sum(cross(a, b) for a, b in zip(loc, np.roll(loc, -1, axis=0)))


def inside(v, point):
    x, y = point
    return sum((a[1] > y) != (b[1] > y) and
               x < a[0] + (y-a[1])*(b[0]-a[0])/(b[1]-a[1])
               for a, b in zip(v, np.roll(v, -1, axis=0))) % 2 == 1


def read_edges(text):
    """Read straight-edge records in the uncoated type-2, zero-flag subset of .geo."""
    title, section, label, props = 'Geometry', 'geometry', None, None
    edges = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        key, colon, val = line.partition(':')
        key = key.lower().strip()
        if colon:
            if key == 'title':
                title = val.strip()
            elif key in ('ibcs', 'ibcs_resistances', 'dielectrics'):
                section = 'tables'
            elif key == 'segment' and section == 'geometry':
                label, props = val.strip(), None
            elif key == 'properties' and section == 'geometry' and label and props is None:
                props = [float(t) for t in val.split()]
                if len(props) != 5 or props[0] != 2 or props[2:] != [0., 0., 0.] or not np.isfinite(props).all():
                    raise ValueError('Only pure closed type-2 PEC, without material or IBC flags, is supported')
                # Shipping permits a numeric type suffix in the Segment header.
                last = label.split()[-1]
                if last.isdigit() and int(last) != 2:
                    raise ValueError('Segment type and properties disagree')
            else:
                raise ValueError('Unsupported or misplaced header: '+line)
        elif section == 'geometry' and props is not None:
            coords = [float(t) for t in line.split()]
            if len(coords) != 4 or not np.isfinite(coords).all():
                raise ValueError('Expected four finite coordinates on the boundary')
            edges.append((tuple(coords[:2]), tuple(coords[2:])))
        else:
            raise ValueError('Expected empty material tables and labeled type-2 edge records')
    if not edges:
        raise ValueError('No boundary edges')
    return title, edges


def contains_crossing(a, b, c, d, tol):
    if np.any(np.minimum(a,b)>np.maximum(c,d)+tol) or np.any(np.minimum(c,d)>np.maximum(a,b)+tol):
        return False
    def sides(x,y,v,w):
        u = (y-x)/np.linalg.norm(y-x)
        return (cross(u, v-x), cross(u, w-x))
    for v, w in (sides(a,b,c,d), sides(c,d,a,b)):
        if min(v,w)>tol or max(v,w)<-tol:
            return False
    return True


def polygons(edges, tol):
    graph = defaultdict(set)
    for a,b in edges:
        if np.linalg.norm(np.subtract(a,b)) <= tol or b in graph[a]:
            raise ValueError('Degenerate or duplicate boundary edge')
        graph[a].add(b); graph[b].add(a)
    if any(len(v)!=2 for v in graph.values()):
        raise ValueError('Boundary endpoints must form exact degree-two cycles')
    unseen = set(graph); rings = []
    while unseen:
        first = min(unseen); p = first; prev = None; coords = []
        while p in unseen:
            unseen.remove(p); coords.append(p)
            nxt = min(v for v in graph[p] if v!=prev)
            prev,p = p,nxt
        if p!=first or len(coords)<3:
            raise ValueError('Incomplete boundary loop')
        v = np.asarray(coords)
        keep = []
        for idx, (a, b, c) in enumerate(zip(np.roll(v,1,axis=0),v,np.roll(v,-1,axis=0))):
            u=b-a; w=c-b
            if abs(cross(u,w))/max(np.linalg.norm(u),np.linalg.norm(w)) <= tol:
                if u@w <= 0:
                    raise ValueError('Boundary backtracks along a straight side')
            else:
                keep.append(idx)
        # A long chain of individually near-collinear short edges could still
        # trace an arc. Check its *whole* chord before removing intermediate joins.
        for i, j in zip(keep, keep[1:]+keep[:1]):
            if (j-i) % len(v) <= 1:
                continue
            chord = v[j]-v[i]
            length = np.linalg.norm(chord)
            if length <= tol:
                raise ValueError('Degenerate collapsed chain')
            axis = chord/length
            k = (i+1) % len(v)
            while k != j:
                delta = v[k]-v[i]
                if abs(cross(axis,delta)) > tol or not -tol <= axis@delta <= length+tol:
                    raise ValueError('Unresolved chain deviates from its supporting segment')
                k = (k+1) % len(v)
        v = v[keep]
        if len(v)<3 or abs(area2(v)) <= tol*sum(np.linalg.norm(x-y) for x,y in zip(v,np.roll(v,-1,axis=0))):
            raise ValueError('Zero-area boundary')
        if area2(v)>0:
            v = v[::-1]  # Clockwise traversal; every exterior normal points to the left.
        j = min(range(len(v)),key=lambda i:tuple(v[i])); rings.append(np.roll(v,-j,axis=0))
    return sorted(rings,key=lambda v:tuple(v[0]))


@dataclass(eq=False)
class Side:
    body: int
    index: int
    a: np.ndarray
    b: np.ndarray

    def __post_init__(self):
        self.length = float(np.linalg.norm(self.b-self.a))
        self.t = (self.b-self.a)/self.length
        self.n = np.array([-self.t[1],self.t[0]])


def validate_domains(rings, sides, tol):
    for s,t in combinations(sides,2):
        if s.body==t.body and (s.index-t.index)%len(rings[s.body]) in (1,len(rings[s.body])-1):
            continue
        if contains_crossing(s.a,s.b,t.a,t.b,tol):
            raise ValueError('Intersecting or numerically touching boundaries')
    for a,b in combinations(rings,2):
        if inside(a,b[0]) or inside(b,a[0]):
            raise ValueError('Nested bodies are outside the disjoint PEC domain')


def cuts_open_strip(a,b,quad,tol):
    """Clip line segment against the interior of the convex quadrilateral."""
    lo,hi = 0.,1.
    for v,w in zip(quad,np.roll(quad,-1,axis=0)):
        side = (w-v)/np.linalg.norm(w-v)
        d0, d1 = cross(side,a-v)-tol, cross(side,b-v)-tol
        if max(d0,d1)<=0:
            return False
        if min(d0,d1)<=0:
            t=d0/(d0-d1)
            if d0<d1: lo=max(lo,t)
            else: hi=min(hi,t)
        if hi<=lo: return False
    return True


def corridor(s,t,sides,tol,gap_max,min_cos):
    if s.n@t.n > -min_cos:
        return None
    axis=s.t-t.t; axis/=np.linalg.norm(axis)
    origin=s.a
    def station(p):return float((p-origin)@axis)
    def at(e,u):return e.a+((u-station(e.a))/(e.t@axis))*e.t
    l=max(min(station(s.a),station(s.b)),min(station(t.a),station(t.b)))
    h=min(max(station(s.a),station(s.b)),max(station(t.a),station(t.b)))
    if h-l<=8*tol:return None
    sa,sb,ta,tb=at(s,l),at(s,h),at(t,l),at(t,h)
    for d in (ta-sa,tb-sb):
        if min(d@s.n,-d@t.n)<=tol or np.linalg.norm(d)>gap_max+tol:
            return None
    quad=np.array([sa,sb,tb,ta]); quad=quad if area2(quad)>0 else quad[::-1]
    # Require the entire overlapping corridor clear, including partial occluders.
    for u in sides:
        if u is not s and u is not t and cuts_open_strip(u.a,u.b,quad,tol):
            return None
    return h-l,[float(np.linalg.norm(ta-sa)),float(np.linalg.norm(tb-sb))]


def detect_anchors(sides,tol,gap_max,angle):
    pairs=[]; anchors=defaultdict(list); min_cos=math.cos(math.radians(angle))
    for s,t in combinations(sides,2):
        if s.body==t.body:continue
        q=corridor(s,t,sides,tol,gap_max,min_cos)
        if q is None:continue
        points=[]
        for donor,recv in ((s,t),(t,s)):
            for p in (donor.a,donor.b):
                h=float((p-recv.a)@recv.t); gap=float((p-recv.a)@recv.n)
                if not (tol<h<recv.length-tol and tol<gap<=gap_max+tol):continue
                foot=recv.a+recv.t*h; step=foot-p
                if step@donor.n<=tol:continue
                # Clip off rounding-scale contacts at the expected two source surfaces.
                direction=step/np.linalg.norm(step); trim=min(16*tol,gap*.1)
                if any(u is not donor and u is not recv and contains_crossing(p+trim*direction,foot-trim*direction,u.a,u.b,tol) for u in sides):continue
                anchors[recv].append(h)
                points.append(dict(body=recv.body,side=recv.index,source=p.tolist(),point=foot.tolist(),distance_m=gap))
        pairs.append(dict(sides=[[s.body,s.index],[t.body,t.index]],overlap_m=q[0],gaps_m=q[1],projections=points))
    return pairs,anchors


def plan_geometry(geo_text, frequency_ghz, ppw=12, layers=6, gap_max_m=.001, use_projections=True, max_angle_deg=5.):
    """Return a literal specified-panel .geo and a JSON-serializable detector record."""
    if not all(np.isfinite(v) for v in (frequency_ghz,ppw,gap_max_m,max_angle_deg)) or min(frequency_ghz,ppw,gap_max_m)<=0 or not 0<=max_angle_deg<90 or type(layers) is not int or layers<0:
        raise ValueError('Invalid positive geometry, frequency, spacing or layer controls')
    title,edges=read_edges(geo_text);pts=np.asarray(edges).reshape(-1,2)
    diameter=np.linalg.norm(np.ptp(pts,axis=0));tol=64*np.finfo(float).eps*diameter+4*np.spacing(max(abs(pts).max(),diameter))
    if diameter<=0 or layers > math.ceil(math.log2(diameter/tol)):
        raise ValueError('Geometry or requested dyadic layers cannot be resolved at input precision')
    rings=polygons(edges,tol);sides=[Side(i,j,a,b) for i,v in enumerate(rings) for j,(a,b) in enumerate(zip(v,np.roll(v,-1,axis=0)))];validate_domains(rings,sides,tol)
    pairs,anchors=detect_anchors(sides,tol,gap_max_m,max_angle_deg); max_length=C0/(frequency_ghz*1.e9*ppw)
    lines=['Title: '+title]; nrows=0; shortest=math.inf; longest=0.
    for bid,ring in enumerate(rings):
        lines += [f'Segment: research PEC body {chr(65+bid) if bid<26 else "x"+str(bid)}','properties: 2 1 0 0 0']
        for side in [s for s in sides if s.body==bid]:
            knots=[0.]
            for h in sorted(anchors[side] if use_projections else []):
                if h-knots[-1]>tol:knots.append(h)
            knots.append(side.length)
            for h0,h1 in zip(knots,knots[1:]):
                n=max(1,math.ceil((h1-h0-tol)/max_length));u={j/n for j in range(n+1)}
                for j in range(1,layers+1):
                    y=2.**(-j)/n;u.update([y,1-y])
                def point(f):
                    if h0==0 and f==0:return side.a
                    if h1==side.length and f==1:return side.b
                    if f==1:return side.a+h1*side.t
                    return side.a+(h0+f*(h1-h0))*side.t
                coords=[point(f) for f in sorted(u)]
                for a,b in zip(coords,coords[1:]):
                    le=float(np.linalg.norm(b-a));shortest=min(shortest,le);longest=max(longest,le)
                    if le<=tol:raise ValueError('Requested layers cannot be represented at input coordinate precision')
                    lines.append(' '.join(f'{z:.17g}' for z in (*a,*b)));nrows+=1
    lines += ['IBCS_Resistances:','','Dielectrics:','']; pts=[a for p in pairs for a in p['projections']]
    record=dict(pairs=pairs, anchors=pts, input_primitives=len(edges), physical_sides=len(sides), bodies=len(rings), submitted_panels=nrows, max_panel_m=longest, min_panel_m=shortest, use_projections=use_projections,frequency_ghz=frequency_ghz,ppw=ppw,layers=layers,gap_max_m=gap_max_m,max_angle_deg=max_angle_deg,coordinate_tolerance_m=tol)
    return '\n'.join(lines),record


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('input','output','record'):parser.add_argument(name,type=Path)
    parser.add_argument('--frequency-ghz',type=float,required=True);parser.add_argument('--ppw',type=float,default=12.)
    parser.add_argument('--layers',type=int,default=6);parser.add_argument('--gap-max-m',type=float,default=.001)
    parser.add_argument('--max-angle-deg',type=float,default=5.);parser.add_argument('--unaligned',action='store_true')
    a=parser.parse_args();mesh,record=plan_geometry(a.input.read_text(),frequency_ghz=a.frequency_ghz,ppw=a.ppw,layers=a.layers,gap_max_m=a.gap_max_m,max_angle_deg=a.max_angle_deg,use_projections=not a.unaligned)
    a.output.write_text(mesh);a.record.write_text(json.dumps(record,indent=2)+'\n')
