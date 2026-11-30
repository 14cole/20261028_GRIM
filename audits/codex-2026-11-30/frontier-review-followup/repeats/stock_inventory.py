"""Inspect tracked input edge graphs at the specified production Git commit (stdlib + git)."""
from pathlib import Path
import argparse
import collections
import hashlib
import json
import math
import subprocess

DEFAULT='394f7826bd80e69c71cd0d749424bcf45331c0be'

def primitive_rows(text):
    records=[]
    active=False
    props=None
    for line in text.splitlines():
        line=line.split('#',1)[0].strip()
        if not line: continue
        word=line.split(':',1)[0].lower()
        if word=='segment':
            active=True;props=None
        elif word=='properties':
            props=tuple(int(x) for x in line.split(':',1)[1].split())
            if not active or len(props)!=5: raise ValueError(line)
        elif ':' in line:
            active=False
        elif active:
            if props is None:raise ValueError('segment missing properties')
            coords=tuple(map(float,line.split()))
            if len(coords)!=4:raise ValueError(line)
            records.append((coords[:2],coords[2:],props))
    return records

def classify(text,paths,snap):
    edges=primitive_rows(text)
    positions=[p for edge in edges for p in edge[:2]]
    dx=max(x for x,y in positions)-min(x for x,y in positions)
    dy=max(y for x,y in positions)-min(y for x,y in positions)
    tol=1e-11*max(dx,dy,1.e-9)
    pts=[]
    def node(p):
        for i,q in enumerate(pts):
            if p==q or (snap and math.dist(p,q)<=tol): return i
        pts.append(p);return len(pts)-1
    inc=collections.defaultdict(list)
    for a,b,prop in edges:
        i,j=node(a),node(b)
        inc[i].append(j);inc[j].append(i)
    seen=set(); comps=[]
    for i in inc:
        if i in seen:continue
        stack=[i];component=set(stack)
        while stack:
            n=stack.pop()
            for m in inc[n]:
                if m not in component:stack.append(m);component.add(m)
        seen.update(component);comps.append(sorted(component))
    disks=[]; groups=collections.Counter()
    pure_pec=all(prop[0]==2 and prop[2:]==(0,0,0) for _,_,prop in edges)
    all_polygons=all(len(c)>=3 and all(len(inc[i])==2 for i in c) for c in comps)
    if all_polygons:
        for c in comps:
            center=tuple((min(pts[i][j] for i in c)+max(pts[i][j] for i in c))*.5 for j in (0,1))
            disks.append((center,max(math.dist(pts[i],center) for i in c)))
            ordered=[c[0]];prev=None
            while len(ordered)<len(c):
                nxt=next(i for i in inc[ordered[-1]] if i!=prev)
                prev=ordered[-1];ordered.append(nxt)
            centered=[tuple(round((pts[i][j]-center[j])/tol) for j in (0,1)) for i in ordered]
            # Compare every rotation of either traversal; physical rotations/reflections are not transformations.
            key=min(tuple(v[k:]+v[:k]) for v in (centered,centered[::-1]) for k in range(len(v)))
            groups[key]+=1
    disk_gaps=[math.dist(a,c)-b-d for i,(a,b) in enumerate(disks) for c,d in disks[:i]]
    bor=any('/bor/' in path.lower() or Path(path).name.startswith('bor_') for path in paths)
    disjoint=all(x>tol for x in disk_gaps)
    eligible=not bor and pure_pec and all_polygons and len(comps)>1 and disjoint and any(count>1 for count in groups.values())
    return dict(line_count=len(edges),type_counts=dict(collections.Counter(p[0] for _,_,p in edges)),is_bor_example=bor,
                pure_pec=pure_pec,component_count=len(comps),degree_histogram=dict(collections.Counter(map(len,inc.values()))),
                all_components_closed_polygons=all_polygons,
                centered_shape_multiplicities=sorted(groups.values(),reverse=True),disk_gap_min=min(disk_gaps,default=None),
                matches_repeated_pec_route=eligible,snap_tolerance=tol if snap else 0.)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('repo',help='ordinary Git repository path or path to a bare repository')
    parser.add_argument('--commit',default=DEFAULT)
    parser.add_argument('--output',type=Path,default=Path(__file__).resolve().parent/'stock_inventory.json')
    a=parser.parse_args()
    def git(*args):return subprocess.check_output(['git','-C',a.repo,*args])
    commit=git('rev-parse',a.commit+'^{commit}').decode().strip()
    groups=collections.defaultdict(list)
    for line in git('ls-tree','-rz',commit).split(b'\0'):
        if not line:continue
        meta,path=line.split(b'\t',1)
        if path.lower().endswith(b'.geo'):groups[meta.split()[-1].decode()].append(path.decode())
    out=[]
    for blob,paths in groups.items():
        data=git('cat-file','blob',blob)
        assert hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==blob
        text=data.decode('utf-8-sig')
        out.append(dict(blob=blob,paths=paths,title=text.splitlines()[0],exact=classify(text,paths,False),**classify(text,paths,True)))
    summary=dict(commit=commit,tracked_paths=sum(map(len,groups.values())),unique_blobs=len(out),bor_blobs=sum(r['is_bor_example'] for r in out),
                 unique_2d_blobs=sum(not r['is_bor_example'] for r in out),whole_drawing_pec_2d_blobs=sum(r['pure_pec'] and not r['is_bor_example'] for r in out),
                 multiple_closed_pecs_2d_blobs=sum(r['pure_pec'] and not r['is_bor_example'] and r['all_components_closed_polygons'] and r['component_count']>1 for r in out),
                 eligible_repeated_pec_blobs=sum(r['matches_repeated_pec_route'] for r in out),
                 eligible_without_endpoint_snapping=sum(r['exact']['matches_repeated_pec_route'] for r in out))
    a.output.write_text(json.dumps({'summary':summary,'blobs':out},indent=2)+'\n')
    print(json.dumps(summary))
    for r in out:
        print(Path(r['paths'][0]).name,r['component_count'],r['pure_pec'],r['all_components_closed_polygons'],r['degree_histogram'])
if __name__=='__main__':main()
