"""Reprice the saved ten-GHz meshes with the compressed disk path."""
import json
from pathlib import Path
from fullwave.hierarchy import plan
from fullwave.symmetry import fold_looks, Symmetry
from fullwave.files import frame
import numpy as np


def run():
    symmetry = Symmetry(np.zeros(3),(0,2),(0,2))
    r,e = frame(np.arange(360),np.zeros(360))
    looks = len(fold_looks(symmetry,0.,r,e)[0])
    for row in map(json.loads,Path('results/rocket_10_plan.jsonl').read_text().splitlines()):
        s = row['plans'][0]
        h = plan(s['dof'],s['sizes'],looks,4,'auto',1.e-5,1280,s['budget_bytes'],True)
        print(json.dumps(dict(model=row['model'],dof=s['dof'],looks=looks,**h)))


if __name__=='__main__':
    run()
