"""Reprice the saved ten-GHz meshes with the compressed disk path."""
import argparse
import json
from pathlib import Path
from fullwave.hierarchy import plan
from fullwave.symmetry import fold_looks, Symmetry
from fullwave.files import frame
import numpy as np


def run(symmetric=False,leaf=1280):
    symmetry = Symmetry(np.zeros(3),(0,2),(0,2))
    r,e = frame(np.arange(360),np.zeros(360))
    looks = len(fold_looks(symmetry,0.,r,e)[0])
    for row in map(json.loads,Path('results/rocket_10_plan.jsonl').read_text().splitlines()):
        s = row['plans'][0]
        if symmetric and not row['model']:
            continue
        h = plan(s['dof'],s['sizes'],looks,4,'auto',1.e-5,leaf,s['budget_bytes'],True,
                 axial_rows=s['rows'] if symmetric else 0,symmetric=symmetric)
        if symmetric:
            h['interior_bytes'] = 3*20*16*(s['dof']+max(s['sizes'])+2*looks)
            h['total_estimate'] = h['estimate']+h['interior_bytes']
        print(json.dumps(dict(model=row['model'],dof=s['dof'],looks=looks,**h)))


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--symmetric',action='store_true')
    p.add_argument('--leaf',type=int,default=1280)
    run(**vars(p.parse_args()))
