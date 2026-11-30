"""Geometry-only cost, nearby knot spacing and exact manual-mesh cross-check."""
from pathlib import Path
import argparse
import json
from statistics import median
from time import perf_counter
import numpy as np
from check_geometry import A,B,OUT,write_geo,coords,hausdorff
from facing import plan_geometry,read_edges


def neighbours(mesh,feet):
    rows=[]
    for pt in feet:
        pt=np.asarray(pt); spans=[]
        for x,y in read_edges(mesh)[1]:
            if min(np.linalg.norm(np.asarray(x)-pt), np.linalg.norm(np.asarray(y)-pt))<1e-14:
                spans.append(float(np.linalg.norm(np.subtract(x,y))))
        rows.append(spans)
    return rows


def characterize():
    result={};text=(OUT/'twin.geo').read_text()
    for f in (4.,4.4):
        result[str(f)]={};
        for enable in (False,True):
            mesh,info=plan_geometry(text,frequency_ghz=f,use_projections=enable)
            record=dict(panels=info['submitted_panels'],at_each_foot_m=neighbours(mesh,[z['point'] for z in info['anchors']]))
            manual=OUT/f'manual-{f:g}-12-6.geo'
            if enable and manual.exists():
                literal=manual.read_text();record.update(manual_panels=len(coords(literal)),manual_node_Hausdorff_m=hausdorff(coords(mesh),coords(literal)))
                assert record['manual_panels']==record['panels'] and record['manual_node_Hausdorff_m']<2e-16
            result[str(f)][str(enable)]=record
    for key,rings,sub in [('two',[A,B],1),('two-redundant',[A,B],80),('twelve',[(A if i%2==0 else B)+[.2*(i//2),0.] for i in range(12)],1)]:
        geo=write_geo(rings,split=sub);runs=[]
        for _ in range(9):
            t=perf_counter();m,info=plan_geometry(geo, 4.4);runs.append(perf_counter()-t)
        result[key]=dict(input_primitives=info['input_primitives'],physical_sides=info['physical_sides'],outputs=info['submitted_panels'],pair_count=len(info['pairs']),median_s=median(runs),wall_s=runs)
    return result

if __name__=='__main__':print(json.dumps(characterize(),indent=2))
