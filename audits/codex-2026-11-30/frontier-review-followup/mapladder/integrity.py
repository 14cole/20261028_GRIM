"""Probe membership and numerical equivalence of projected high-order map slices, independent of physical references."""
from pathlib import Path
import argparse, os, sys, json
import numpy as np
from candidate import polygons, ANGLE,delta
here=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('claude',type=Path);p.add_argument('main',type=Path);a=p.parse_args();root=a.claude.resolve()/'audits'
os.environ['GRIM_ROOT']=str(a.main.resolve())
sys.path[:0]=[str(root/'claude-2026-11-30/frontier-review'),str(root/'claude-2026-11-30/methods-survey'),str(root/'claude-2026-11-29/discretization-study/vendor')]
import tmap
out=here/'consistency';out.mkdir(exist_ok=True)
records={};probes={}
for g in sorted((root/'claude-2026-11-30/frontier-review/inputs').glob('*.geo')):
    if g.stem.startswith('held'):continue
    polys=polygons(g);members=[]
    for poly in polys:
        c=poly.mean(0)
        z=[]
        for scale in (.35,.7):
            q=c+scale*(poly-c)
            for start,end in zip(q,np.roll(q,-1,axis=0)):
                z.extend(start+t*(end-start) for t in (.1,.37,.63,.9))
        z=np.array(z); inside=np.zeros(len(z),bool)
        for v,w in zip(poly,np.roll(poly,-1,axis=0)):
            if v[1]==w[1]:continue
            inside ^= ((v[1]>z[:,1])!=(w[1]>z[:,1])) & (z[:,0]<(w[0]-v[0])*(z[:,1]-v[1])/(w[1]-v[1])+v[0])
        members.append(dict(probes=len(z),exterior=int(np.sum(~inside))))
    probes[g.stem]=members
    if g.stem not in ('rep3','near'):continue
    rec=json.loads((here/'results'/f'{g.stem}_5_0.001/candidate.json').read_text())
    f,cost=tmap.solve(polys,5.,rec['L'],rec['order'],rec['depth'],ANGLE)
    with np.load(here/'results'/f'{g.stem}_5_0.001/fields.npz') as z:
        diff=delta(f,z)
    np.savez_compressed(out/(g.stem+'.npz'),angles=ANGLE,**f)
    assert max(diff.values())<1e-9,diff
    records[g.stem]=dict(delta=diff,stats=cost)
(out/'check.json').write_text(json.dumps({'unmodified_tmap_replay':records,'probe_membership':probes},indent=2)+'\n')
