"""A hidden lossless rectangular conductor mode. Compare a guard on the outer contour and the full system."""
import argparse,json,sys,time,resource
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser()
p.add_argument('claude',type=Path)
p.add_argument('offset',type=float)
p.add_argument('method',choices=['multi','native'])
p.add_argument('a',type=int);p.add_argument('b',type=int)
p.add_argument('out',type=Path)
args=p.parse_args()
study=args.claude.resolve()
sys.path[:0]=[str(study),str(study.parent/'precision-review')]
import multi
start=time.perf_counter()
# The chosen outer contour is a nonsquare quadrilateral. Inner rectangular PEC is unshifted.
from core_fixture import chains,material,core_mode_ghz
f=core_mode_ghz*(1+args.offset)
angles=np.arange(0.,360.,2.)
(Path(__file__).resolve().parent/'core.geo').write_text(multi.geo(chains,material))
args.out.parent.mkdir(exist_ok=True,parents=True)
rec=dict(offset=args.offset,ghz=f,method=args.method,first=args.a,second=args.b)
if args.method=='multi':
    condition_time=[]
    cond=np.linalg.cond
    def timed_condition(*values,**options):
        t=time.perf_counter()
        try:return cond(*values,**options)
        finally:condition_time.append(time.perf_counter()-t)
    np.linalg.cond=timed_condition
    problem=multi.Problem(chains,material,f,args.a,args.b)
    fields={}
    for pol in ['TE','TM']:
        fields[pol]=problem.solve(pol,angles)
        rec[pol+'_condition_1']=problem.cond
    rec.update(air_guard=multi.air_sigma(chains,material,f),panels=problem.npan,unknowns=problem.unknowns,condition_s=condition_time)
else:
    from fx import methods
    text=multi.geo(chains,material,fixed=(1/args.a,args.b),ghz=f)
    Path(str(args.out)+'.geo').write_text(text)
    r=methods.ghost(text,f,angles,threads=1,certified=False,factorization='dense',basis_order=3,mesh_grading=False)
    fields={pol:r[pol] for pol in ('TE','TM')}
    rec.update(metadata=r['info'])
np.savez_compressed(Path(str(args.out)+'.npz'),angles=angles,**fields)
rec.update(seconds=time.perf_counter()-start, rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
Path(str(args.out)+'.json').write_text(json.dumps(rec,indent=2,default=str)+'\n')
print(args.out,rec.get('air_guard'),rec.get('TE_condition_1'),rec.get('TM_condition_1'),rec['seconds'],flush=True)
