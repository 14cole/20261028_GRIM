"""Fresh automatic refinement trial on literal coated PEC polygons, without reference data."""
import argparse
import json
import os
from pathlib import Path
import resource
import sys
from time import perf_counter, process_time
import numpy as np

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('fixture',type=Path)
p.add_argument('output',type=Path)
p.add_argument('--target',type=float,required=True)
p.add_argument('--max-levels',type=int,default=12)
p.add_argument('--max-unknowns',type=int,default=2304)
p.add_argument('--angles',type=int,choices=(180,360),default=180)
args=p.parse_args()
assert args.target>0 and args.max_levels>0 and args.max_unknowns>0
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'nystrom'))
from coated import solve
assert not args.output.exists()
args.output.mkdir(parents=True)
# The input file is the only data source. No reference or earlier run is opened.
t0,cpu0=perf_counter(),process_time()
f=json.loads(args.fixture.read_text())
outer,core=np.asarray(f['outer_ccw']),np.asarray(f['core_ccw'])
angles=np.asarray(f['angles_deg'],float) if args.angles==180 else np.arange(360.)
assert np.array_equal(angles,np.arange(0.,360.,360/args.angles))
pols=('TE','TM')
levels=[(4,0),(6,0),(8,0)]+[(6,depth) for depth in range(1,10)]
output={'fixture':f['name'],'target':args.target,'angle_count':args.angles,'frequency_ghz':f['frequency_ghz'],
        'accepted':False,'status':'level_limit','max_unknowns':args.max_unknowns,
        'level_limit':args.max_levels,'half_target':args.target/2,'consecutive_required':2,
        'schedule':levels,'cpu_affinity':sorted(os.sched_getaffinity(0)),'levels':[]}
fields_out={'angles_deg':angles}
previous=None
streak=0
for idx,(order,depth) in enumerate(levels[:args.max_levels]):
    estimated=(2*len(outer)+len(core))*order*max(1,2*depth)
    if estimated>args.max_unknowns:
        output.update(status='unknown_limit',next_level=dict(order=order,depth=depth,estimated=estimated))
        break
    t,c=perf_counter(),process_time()
    try:
        result=solve(outer,core,f['frequency_ghz'],complex(*f['eps_r']),complex(*f['mu_r']),angles,
                     order=order,depth=depth,near_order=24,batch_size=128,heldout=False)
    except Exception as exc:
        output.update(status='solver_error',reason=repr(exc),failed_level=[order,depth])
        break
    fields={key:np.asarray(result['fields'][key]) for key in pols}
    info=result['diagnostics']
    record=dict(index=idx,order=order,depth=depth,unknowns=estimated,
                elapsed=perf_counter()-t,cpu=process_time()-c,solver_timing=result['timings'],
                diagnostic=info)
    output['levels'].append(record)
    for pol in pols:
        fields_out[f'{idx}_{pol}']=fields[pol]
    # A missing original-system residual or nonfinite field fails this research trial.
    ok=all(field.shape==(len(angles),) and np.isfinite(field).all() and np.max(abs(field))>0 for field in fields.values())
    for pol in pols:
        assert info[pol]['system_size']==estimated
        residual=float(info[pol]['max_relative_residual'])
        condition=float(info[pol]['condition_estimate'])
        ok &= np.isfinite(residual) and residual<=1.e-10 and np.isfinite(condition) and condition>0.
    if not ok:
        output.update(status='linear_check_failed')
        break
    if previous is None:
        record['change']=None
    else:
        delta={pol:float(np.max(abs(fields[pol]-previous[pol]))/np.max(abs(fields[pol]))) for pol in pols}
        record['change']=delta
        streak=streak+1 if max(delta.values())<=args.target/2 else 0
    record['streak']=streak
    print(f['name'],args.target,args.angles,idx,order,depth,round(record['elapsed'],3),record['change'],streak,flush=True)
    if streak>=2:
        output.update(status='stable',accepted=True)
        break
    previous=fields
output.update(wall=perf_counter()-t0,cpu=process_time()-cpu0,
              peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
def encode(value):
    if isinstance(value,np.ndarray):return value.tolist()
    if isinstance(value,np.generic):return value.item()
    raise TypeError(type(value).__name__)
(args.output/'record.json').write_text(json.dumps(output,indent=2,default=encode)+'\n')
np.savez_compressed(args.output/'fields.npz',**fields_out)
print('finished',output['status'],output['wall'],output['peak_MiB'],flush=True)
