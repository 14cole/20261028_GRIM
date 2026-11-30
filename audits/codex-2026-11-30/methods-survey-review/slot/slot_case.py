"""One exact Claude PEC solve, varying quadrature, facing-edge nodes, or projection of opposing corners."""
import argparse
import json
from pathlib import Path
import os
import resource
import sys
import time
start = time.perf_counter()
import numpy as np
from unittest.mock import patch
parser = argparse.ArgumentParser()
parser.add_argument('gap_mm',type=float)
parser.add_argument('order',type=int)
parser.add_argument('depth',type=int)
parser.add_argument('near',type=int)
parser.add_argument('face',choices=['stock','split2','split4','align','aligngrade','offgrade'])
parser.add_argument('--plain',action='store_true')
parser.add_argument('--radius',type=float,default=.9)
args = parser.parse_args()
root = Path(__file__).resolve().parent
claude = Path(os.getenv('CLAUDE_TREE',root.parent/'claude'))
survey = claude/'audits/claude-2026-11-30/methods-survey'
sys.path.insert(0,str(survey))
import nystrom_pec as ny
if args.radius != .9:
    # Controlled one-token change to which target/panel pairs receive product integration.
    import inspect
    source = inspect.getsource(ny.cc.layers)
    assert source.count('0.9*length') == 1
    exec(source.replace('0.9*length',f'{args.radius}*length'),ny.cc.__dict__)
polys = [ny.fx.TWIN_A.copy(), ny.fx.TWIN_B.copy()]
polys[1][:,0] += args.gap_mm*.001 - .0003
gxf = [np.max(polys[0][:,0]), np.min(polys[1][:,0])]
original = ny.methods.split_graded

def adjust(vertices, h, depth):
    out = []
    body = int(np.mean(vertices[:,0])>0)
    opposite = polys[1-body]
    for a,b in zip(vertices,np.roll(vertices,-1,axis=0)):
        length = np.linalg.norm(b-a)
        face = a[0] == b[0] and abs(a[0]-gxf[body]) < 1e-14
        factor = 1
        if face and args.face.startswith('split'):
            factor = int(args.face[5:])
        n = max(1, int(np.ceil(length/h)))*factor
        end = .5**np.arange(1,depth+1) / n
        ts = list(np.r_[np.arange(n) / n, end, 1-end])
        if face and args.face in ('align','aligngrade','offgrade'):
            for y in np.unique(opposite[:,1]):
                s = (y-a[1])/(b[1]-a[1])
                if args.face == 'offgrade':
                    s += .07 if s>.5 else -.07
                if 0 < s < 1:
                    ts.append(s)
                    if args.face in ('aligngrade','offgrade'):
                        # Dyadic points towards the projected tip, stopping at ~gap/3.
                        hfrac = 1/n
                        layers = max(0,int(np.ceil(np.log2((hfrac*length)/(args.gap_mm*.001/3)))))
                        for j in range(1,layers+1):
                            delta = hfrac * .5**j
                            ts.extend(v for v in (s-delta,s+delta) if 0<v<1)
        unique = []
        for x in sorted(ts):
            if x>=1-1.e-13: continue
            if not unique or abs(x-unique[-1])>1.e-12:
                unique.append(x)
        out.extend(a+x*(b-a) for x in unique)
    return np.asarray(out)

with patch.object(ny.methods,'split_graded',original if args.face=='stock' else adjust):
    b = ny.Bodies(polys,15.,args.order,args.depth,.5,args.near)
angles = np.arange(0.,360.,2.)
pols = {}
# Claude computes dense diagnostic SVD on the plain A after solving, including for CHIEF. It affects no field.
# Keep it in these fresh job costs.
for pol,kind in [('TM','cfie'),('TE','plain' if args.plain else 'chief')]:
    f,ext,sec = b.solve(pol,angles,kind)
    pols[pol] = dict(field=f, extinction=ext, solve_s=sec, cond=b.cond)
name=f'ny-gap{args.gap_mm}-o{args.order}-d{args.depth}-q{args.near}-{args.face}'+('-plain' if args.plain else '')+(f'-r{args.radius}' if args.radius != .9 else '')
dest=root/'results'/name
geo=[q.tolist() for q in polys]
rec=dict(**vars(args),n=len(b.z),interior_rows=len(b.inside),assembly_s=b.assembly_s,wall_s=time.perf_counter()-start,peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,polygon_vertices=geo)
for p in pols:
    rec[p]={k:pols[p][k] for k in ('solve_s','cond')}
np.savez_compressed(str(dest)+'.npz',angles=angles,**{p:pp['field'] for p,pp in pols.items()},**{'ext_'+p:pp['extinction'] for p,pp in pols.items()})
Path(str(dest)+'.json').write_text(json.dumps(rec,indent=2)+'\n')
print(name,len(b.z),rec['wall_s'],flush=True)
