"""Independent known-coordinate .geo controls for the geometry-only prototype."""
from pathlib import Path
import argparse
import json
import sys

import numpy as np

ROOT = Path(__file__).resolve().parent

def rectangle(x0, x1, y0, y1):
    return np.array([[x0,y0], [x0,y1], [x1,y1], [x1,y0]])

def encode(polygons):
    lines=['Title: independent controls']
    for name,verts in zip(['a','b','c'],polygons):
        lines.extend([f'Segment: outline {name}', 'properties: 2 -20 0 0 0'])
        for a,b in zip(verts, np.roll(verts,-1,axis=0)):
            lines.append(' '.join(f'{x:.17g}' for x in [*a,*b]))
    return '\n'.join(lines+['IBCS_Resistances:','','Dielectrics:',''])

def variants():
    left = rectangle(-.020,0,0,.018)
    right= rectangle(.00045,.01445,.003,.014)
    orig=[(0,.003),(0,.014)]
    yield 'offset',[left,right],orig,[]
    # Split its right boundary at specified distances from the lower right endpoint.
    finer=np.concatenate([left[:3],[[0,.018*f] for f in (.83,.45,.12)],left[-1:]])
    th=np.deg2rad(23); r=np.array([[np.cos(th),-np.sin(th)],[np.sin(th),np.cos(th)]])
    def transform(v):return np.asarray(v)@r.T+[.035,-.023]
    yield 'transformed',[transform(v[::-1]) for v in (right,finer)],transform(orig),[]
    left_projs=[(0,y) for y in (.006,.011)];right_projs=[(.00045,y) for y in (.006,.011)]
    yield 'partly_blocked',[left,right,rectangle(.00020,.00028,.006,.011)],orig+left_projs+right_projs,[]
    yield 'fully_blocked',[left,right,rectangle(.00020,.00028,.002,.015)],[(.00028,.003),(.00028,.014),(0,.002),(0,.015)],orig
    yield 'outside_cutoff',[left,rectangle(.00101,.01501,.003,.014)],[],[]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--detector',type=Path,default=ROOT.parent/'detector');p.add_argument('--out',type=Path,default=ROOT/'results'); a=p.parse_args()
    sys.path.insert(0,str(a.detector.resolve()))
    from facing import plan_geometry
    a.out.mkdir(parents=True,exist_ok=True); output=[]
    for name,polys,expected,forbidden in variants():
        literal=encode(polys); (a.out/(name+'.geo')).write_text(literal)
        expected=np.array(expected).reshape(-1,2)
        try:
            geom, rec=plan_geometry(literal,frequency_ghz=4.4,ppw=12,layers=6,gap_max_m=.001)
        except ValueError as exc:
            output.append({'case':name,'expected':expected.tolist(),'abstention':str(exc)});continue
        (a.out/(name+'-mesh.geo')).write_text(geom); (a.out/(name+'-plan.json')).write_text(json.dumps(rec,indent=1)+'\n')
        actual=np.array([x['point'] for x in rec['anchors']]).reshape(-1,2)
        def missing(q,list_of_points):
            return [pt.tolist() for pt in np.array(q).reshape(-1,2) if not any(np.linalg.norm(np.asarray(other)-pt)<2e-12 for other in list_of_points)]
        forbidden_found=[q for q in forbidden if not missing([q],actual)]
        output.append(dict(case=name,expected=expected.tolist(),actual=actual.tolist(),missing=missing(expected,actual),extra=missing(actual,expected),forbidden_found=forbidden_found))
    (a.out/'summary.json').write_text(json.dumps(output,indent=1)+'\n')
    for row in output:print(row['case'], {k:row[k] for k in ('missing','extra','forbidden_found','abstention') if k in row})

if __name__=='__main__':main()
