"""Run the original survey job in a fresh interpreter, metering exactly its diagnostic."""
import argparse,json,runpy,sys,time
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser()
p.add_argument('survey',type=Path);p.add_argument('route',choices=['exact','omit','native_auto','native_reference']);p.add_argument('out',type=Path)
a=p.parse_args()
survey=a.survey.resolve();out=a.out.resolve()
sys.path[:0]=[str(survey),str(survey.parent/'precision-review')]
import multi
times=[];calls=[]
real_cond=np.linalg.cond
def costed_cond(A,p=None,*args,**kwargs):
    if sys._getframe(1).f_code is not multi.Problem.solve.__code__ or p!=1:
        return real_cond(A,p,*args,**kwargs)
    tic=time.perf_counter();calls.append(A.shape[0])
    try:
        if a.route=='omit':
            # Nonphysical sentinel in the diagnostic field; not read to form or qualify any field.
            return -1.0
        return real_cond(A,p,*args,**kwargs)
    finally: times.append(time.perf_counter()-tic)
if a.route in ['exact','omit']:
    np.linalg.cond=costed_cond
    tail=['ladder','tri','real','3.0','1e-3']
else:
    import fx,routes
    if a.route=='native_auto':
        real_routes=routes.run
        def one_cpu(*args,**kwargs):return real_routes(*args,threads=1,**kwargs)
        routes.run=one_cpu
        tail=['auto','tri','real','3.0','1e-3']
    else:
        real_ghost=fx.methods.ghost
        def one_cpu(*args,**kwargs):
            kwargs['threads']=1
            return real_ghost(*args,**kwargs)
        fx.methods.ghost=one_cpu
        tail=['ghostfix','tri','real','3.0','8','12']
sys.argv=['job.py',*tail,str(out)]
runpy.run_path(str(survey/'job.py'),run_name='__main__')
out.with_suffix('.meter.json').write_text(json.dumps(dict(dimensions=calls,postsolve_cond_seconds=times),indent=2)+'\n')
doc=json.loads(out.with_suffix('.json').read_text())
assert doc['published'],doc
if a.route in ['exact','omit']:assert len(calls)==2*len(doc['levels'])==4
