"""Independent aligned and locally graded Galerkin reference on the shifted 60 um twin."""
import argparse
import json
import os
from pathlib import Path
import resource
import sys
import time
import numpy as np

parser = argparse.ArgumentParser()
parser.add_argument('gap_mm', type=float)
parser.add_argument('density', type=int)
parser.add_argument('depth', type=int)
parser.add_argument('--degree', type=int, default=3)
args = parser.parse_args()
root = Path(__file__).resolve().parent
tree = Path(os.environ.get('CLAUDE_TREE', root.parent / 'claude'))
study = Path(os.environ.get('STUDY_DIR', tree / 'audits/claude-2026-11-29/discretization-study'))
sys.path.insert(0, str(study))
import methods
angles = np.arange(0., 360., 2.)
ghz = 15.
gap = args.gap_mm * .001
rects = [(-.06, -.00015, -.020, .020), (-.00015 + gap, -.00015 + gap + .04985, -.015, .025)]
h = .299792458 / ghz / args.density
lines = ['Title: Graded gap']
for i, (x0,x1,y0,y1) in enumerate(rects):
    lines.extend([f'Segment: rect{i} 2', 'properties: 2 1 0 0 0'])
    xf = x1 if i == 0 else x0
    # Use the same clockwise exterior drawing convention as the original twin.
    vertices = np.array([[x0,y0],[x0,y1],[x1,y1],[x1,y0]])
    for p,q in zip(vertices,np.roll(vertices,-1,axis=0)):
        t = [0.,1.]
        if p[0] == q[0] == xf:
            for y in rects[1-i][2:]:
                s = (y-p[1])/(q[1]-p[1])
                if 0 < s < 1:
                    t.append(s)
        cuts = sorted(t)
        for a,b in zip(cuts[:-1], cuts[1:]):
            start = p+a*(q-p)
            end = p+b*(q-p)
            n = max(1,int(np.ceil(np.linalg.norm(end-start)/h)))
            base = np.arange(n+1) / n
            ex = 2.**-np.arange(1,args.depth+1) / n
            xs = np.unique(np.r_[base,ex,1.-ex])
            for lo,hi in zip(xs[:-1],xs[1:]):
                lines.append(' '.join(f'{c:.17g}' for c in (*((1-lo)*start+lo*end),*((1-hi)*start+hi*end))))
lines.extend(['IBCS_Resistances:', '', 'Dielectrics:'])
tag = f'gal-gap{args.gap_mm}-N{args.density}-d{args.depth}-P{args.degree}'
dest = root / 'results' / tag
geo = '\n'.join(lines)+'\n'
Path(str(dest)+'.geo').write_text(geo)
t0=time.perf_counter()
r=methods.ghost(geo,ghz,angles,threads=1,certified=False,factorization='dense',basis_order=args.degree)
sec=time.perf_counter()-t0
np.savez_compressed(str(dest)+'.npz', TE=r['TE'], TM=r['TM'], angles=angles)
record = dict(gap_mm=args.gap_mm,density=args.density,depth=args.depth,requested_degree=args.degree,elapsed_s=sec,peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,**r['info'])
Path(str(dest)+'.json').write_text(json.dumps(record,indent=2)+'\n')
print(record,flush=True)
