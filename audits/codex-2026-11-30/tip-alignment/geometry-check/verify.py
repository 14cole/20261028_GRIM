"""Check the archived classifications and generated segment coverage."""
from pathlib import Path
import json
import numpy as np

from check import variants
ROOT=Path(__file__).resolve().parent/'results'
EPS=2e-12

def actual_sides(text):
    rows=[]
    for line in text.splitlines():
        try: vals=list(map(float,line.split()))
        except ValueError:continue
        if len(vals)==4: rows.append(np.array(vals).reshape(2,2))
    return rows

def maximal_sides(poly):
    incoming=poly-np.roll(poly,1,axis=0);outgoing=np.roll(poly,-1,axis=0)-poly
    determinant=incoming[:,0]*outgoing[:,1]-incoming[:,1]*outgoing[:,0]
    poly=poly[np.abs(determinant)>1e-16]
    return list(zip(poly,np.roll(poly,-1,axis=0)))

rows={r['case']:r for r in json.loads((ROOT/'summary.json').read_text())}
for name,polys,expected,forbidden in variants():
    row=rows[name]
    assert row['forbidden_found']==[] and row['extra']==[]
    assert row['missing']==([[0.,.003],[0.,.014]] if name=='partly_blocked' else [])
    physical=[(a,b) for poly in polys for a,b in maximal_sides(poly)]
    partition=[[] for side in physical]; segments=actual_sides((ROOT/(name+'-mesh.geo')).read_text())
    for pair in segments:
        matched=[]
        for i,(a,b) in enumerate(physical):
            L=np.linalg.norm(b-a);t=(b-a)/L;n=np.array([-t[1],t[0]])
            projected=(pair-a)@t
            if np.max(np.abs((pair-a)@n))<EPS and projected.min()>=-EPS and projected.max()<=L+EPS:
                matched.append((i,tuple(sorted(projected))))
        assert len(matched)==1,(name,pair,matched)
        i,span=matched[0];partition[i].append(span)
    for (a,b),parts in zip(physical,partition):
        intervals=np.array(sorted(parts)); assert abs(intervals[0,0])<EPS and abs(intervals[-1,1]-np.linalg.norm(b-a))<EPS
        assert np.all(np.abs(intervals[:-1,1]-intervals[1:,0])<EPS) and np.all(intervals[:,1]>intervals[:,0])
    nodes=np.array(segments).reshape(-1,2)
    assert all(np.min(np.linalg.norm(nodes-point,axis=1))<EPS for point in row['actual'])
    print(name,len(segments),len(row['actual']),len(row['missing']))
