import argparse,json,os,sys,time,resource
from pathlib import Path
start=time.perf_counter();cpu_start=time.process_time()
import numpy as np
from placement import install
ROOT=Path(__file__).resolve().parent
p=argparse.ArgumentParser()
p.add_argument('fixture');p.add_argument('solver');p.add_argument('policy');p.add_argument('resolution',type=int);p.add_argument('depth',type=int);p.add_argument('--rep',type=int,default=0)
a=p.parse_args()
name=f'{a.fixture}-{a.solver}-{a.policy}-{a.resolution}-{a.depth}'+(f'-rep{a.rep}' if a.rep else '')
out=ROOT/'results'/name
study=Path(os.environ.get('CLAUDE_REVIEW',ROOT.parent/'claude/audits/claude-2026-11-30/survey-rebuttal'))
sys.path[:0]=[str(study),str(study.parent/'precision-review')]
import multi
text=(ROOT/'inputs'/(a.fixture+'.geo')).read_text()
chains=[];med={1:(3.2-.18j,1.18-.055j)};body=None
for line in text.splitlines():
    if line.startswith('properties:'):
        k=int(line.split()[1]);body=[];chains.append((body,0,-1 if k==2 else 1))
    elif line=='IBCS_Resistances:':break
    elif line and line[0] in '0123456789-.' and body is not None:
        x=np.array(line.split(),float)
        if not body:body.append(x[:2])
        assert np.array_equal(body[-1],x[:2])
        body.append(x[2:])
raw=multi.place
audit=install(multi,a.policy)
ghz=6;angles=np.arange(0.,360.,2.)
hw=1/a.resolution if a.solver in ('ghost','mesh') else .5
st,en,_,_,rec,_=multi.place(chains,med,ghz,a.depth,True,hw)
if a.policy=='exact':
    pristine=raw(chains,med,ghz,a.depth,True,hw)
    assert all(np.array_equal(x,y) for x,y in zip((st,en),pristine[:2]))
meta=dict(name=name,panels_planned=len(st),placement=rec.copy(),trace=list(audit),target=next((r for r in audit if r['point']),None))
try:
    if a.solver=='mesh': pass
    elif a.solver=='multi':
        f,info=multi.run(chains,med,ghz,a.resolution,a.depth,angles,rule=True)
        np.savez_compressed(str(out)+'.npz',angles=angles,**f)
        meta['info']=info
    elif a.solver=='guard':meta['sigma']=multi.air_sigma(chains,med,ghz)
    elif a.solver=='strict':
        import fx,routes
        f,info,pairs=routes.run('S',text,ghz,angles,0.001)
        np.savez_compressed(str(out)+'.npz',angles=angles,**f)
        meta['info']=info
    else:
        import fx
        from fx import methods
        geo=multi.geo(chains,med,fixed=(hw,a.depth),ghz=ghz)
        if a.solver=='auto':
            z=methods.ghost(text,ghz,angles,threads=1,certified=True)
        else:z=methods.ghost(geo,ghz,angles,threads=1,basis_order=3,factorization='dense')
        f={p:z[p] for p in ('TE','TM')}
        np.savez_compressed(str(out)+'.npz',angles=angles,**f)
        meta['info']=z['info']
    meta['ok']=True
except Exception as e:
    meta.update(ok=False,reason=str(e))
meta.update(wall=time.perf_counter()-start,cpu_s=time.process_time()-cpu_start,process_peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
out.with_suffix('.json').write_text(json.dumps(meta,indent=1,default=str)+'\n')
print(name,meta['ok'],meta.get('reason',''),meta['wall'],meta['panels_planned'],flush=True)
