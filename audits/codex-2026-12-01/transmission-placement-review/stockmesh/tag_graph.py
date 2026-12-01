"""Attribute the all-vertex grading cost to true junctions and changes in edge direction."""
from collections import Counter,defaultdict
import json
from pathlib import Path
import numpy as np

root=Path(__file__).resolve().parent
edges=[]
for line in (root/'airfoil.geo').read_text().splitlines():
    tok=line.lower().split()
    if not tok:continue
    if tok[0]=='properties:':
        typ,_,ibc,pos,neg=map(int,tok[1:6]);sig=(typ,ibc,pos,neg);continue
    if tok[0]=='dielectrics:':break
    if len(tok)!=4 or any(':' in x for x in tok):continue
    p,q=np.array(tok,float).reshape(2,2)*.0254
    edges.append((p,q,sig))
def key(p):return tuple(p)
at=defaultdict(list)
for a,b,sig in edges:
    tangent=(b-a)/np.linalg.norm(b-a)
    at[key(a)].append((sig,tangent))
    at[key(b)].append((sig,-tangent))
vertices={}
for v,refs in at.items():
    if len(refs)==2 and refs[0][0]==refs[1][0]:
        ray0,ray1=(item[1] for item in refs)
        turn=float(np.rad2deg(np.arctan2(abs(ray0[0]*ray1[1]-ray0[1]*ray1[0]),-ray0@ray1)))
    else:turn=None
    vertices[v]=turn
counts={str(t):sum(a is None or a>=t for a in vertices.values()) for t in (1,5,12,30)}
rows={}
for fn in sorted((root/'results').glob('*ppw.json')):
    source=json.loads(fn.read_text());layers=source['depth']
    stats={}
    for th in (0,1,5,12,30):
        count=0
        for info,(a,b,_) in zip(source['edges'],edges,strict=True):
            length=np.linalg.norm(b-a);n=info['base'];piece=length/n
            points=[np.arange(n+1)*piece];grade=piece*.5**np.arange(1,layers+1)
            for endpoint,breaks in ((a,grade),(b,length-grade)):
                turn=vertices[key(endpoint)]
                if turn is None or turn>=th:
                    points.append(breaks)
            s=np.unique(np.concatenate(points));s=s[np.r_[True,np.diff(s)>1e-9]]
            count+=len(s)-1
        stats[str(th)]=count
    assert stats['0']==source['counts']['endpoint_graded']
    if 'rule_native_layout' in source:
        n=max(source['rule_native_layout']['unknowns'].values())
        raw=16*n*n/1024**3
    else:raw=None
    rows[fn.stem]={'after_endpoint_grading_before_any_projections':stats,'one_dense_complex128_matrix_GiB':raw}
report=dict(physical_edges=len(edges),distinct_vertices=len(vertices),
            degree_counts=Counter(len(x) for x in at.values()),angle_agnostic_or_material_change=sum(a is None for a in vertices.values()),
            marked_vertices=counts,runs=rows)
(root/'summary.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
