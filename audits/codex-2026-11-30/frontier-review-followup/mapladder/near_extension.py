"""Separate follow-up after original near refusal. Avoids altering the frozen ladder and scores."""
import argparse,json,os,resource,sys,time
from pathlib import Path
import numpy as np
import candidate
from candidate import Cluster,ANGLE,POL,polygons,delta
p=argparse.ArgumentParser();p.add_argument('claude',type=Path);p.add_argument('main',type=Path);a=p.parse_args();root=a.claude.resolve()/'audits'
sys.path[:0]=[str(root/'claude-2026-11-30/frontier-review'),str(root/'claude-2026-11-30/methods-survey'),str(root/'claude-2026-11-29/discretization-study/vendor')]
os.environ['GRIM_ROOT']=str(a.main.resolve())
import tmap
here=Path(__file__).resolve().parent;out=here/'near-extension';out.mkdir(exist_ok=True)
start=time.perf_counter();start_cpu=time.process_time()
candidate.CAP=80
s=Cluster(polygons(root/'claude-2026-11-30/frontier-review/inputs/near.geo'),5.)
values={};degrees=[16,20,24,32,40,48,56,64,72,80]
for q,depth in [(7,8),(9,12)]:
    maps={key:tmap.local_map(poly,r,5.,candidate.CAP,q,depth)[0] for key,(poly,r) in s.shapes.items()}
    values[q]={L:s.couple(maps,L) for L in degrees}
for q,by_l in values.items():
    for L,f in by_l.items():
        np.savez_compressed(out/f'q{q}-L{L}.npz',angles=ANGLE,**f)
records={}
for i,L in enumerate(degrees):
    z={'local_delta':delta(values[9][L],values[7][L])}
    if i:
        z['angular_delta']=delta(values[9][L],values[9][degrees[i-1]])
    if i>=2:
        z['previous_angular_delta']=delta(values[9][degrees[i-1]],values[9][degrees[i-2]])
        z['within_budget']=max(v for vmap in z.values() for v in vmap.values()) <= .0001/3
    records[L]=z
(out/'record.json').write_text(json.dumps(dict(degrees=records,elapsed_s=time.perf_counter()-start,cpu_s=time.process_time()-start_cpu,peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024),indent=2)+'\n')
