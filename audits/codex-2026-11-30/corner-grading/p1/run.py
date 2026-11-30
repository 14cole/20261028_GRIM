"""Fresh, single-thread public GHOST solve. The elapsed limit captures stage and stack."""
import argparse, faulthandler, json, resource, signal, sys, time, traceback
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser()
p.add_argument('checkout',type=Path);p.add_argument('geo',type=Path);p.add_argument('frequency',type=float);p.add_argument('order',type=int);p.add_argument('out',type=Path);p.add_argument('--limit',type=float,default=8);p.add_argument('--dump',type=float,default=4);p.add_argument('--trace',action='store_true')
a=p.parse_args();a.out.parent.mkdir(exist_ok=True,parents=True)
sys.path.insert(0,str(a.checkout.resolve()/'tools/GHOST'))
from ghost_backend.geometry.io import build_geometry_snapshot,parse_geometry
from ghost_backend.twod import solver,operators as op
from ghost_backend.execution.options import cpu_allocation_scope
start=time.perf_counter(); marks=[]
record={'frequency_ghz':a.frequency,'basis_order':a.order,'geometry':a.geo.name,'limit':a.limit,'outcome':None,'marks':marks}
diag=a.out.with_suffix('.stack').open('w')
def alarm(signum,frame):
    faulthandler.dump_traceback(file=diag,all_threads=True);raise TimeoutError('trial time budget')
def hook(frame,event,arg):
    if event=='call' and frame.f_code.co_name in ('_solve_multi_region_indirect','_build_linear_mesh','_solve_fields','assemble_pair','_assemble_polarization','_assemble_galerkin','plan_for_solve','assemble_system'):
        if len(marks)<180:marks.append([frame.f_code.co_name,time.perf_counter()-start])
if a.trace:sys.setprofile(hook)
try:
    faulthandler.dump_traceback_later(a.dump,repeat=True,file=diag)
    signal.signal(signal.SIGALRM,alarm);signal.setitimer(signal.ITIMER_REAL,a.limit)
    snap=build_geometry_snapshot(*parse_geometry(a.geo.read_text()));marks.append(['parsed',time.perf_counter()-start])
    opts=dict(factorization='dense',basis_order=a.order,mesh_strategy='global',assembly_threads=1,blas_threads=1,rhs_compression='off',angle_batch_size=180)
    with cpu_allocation_scope(1):
        out=solver.solve_monostatic_rcs_2d(snap,[a.frequency],list(range(0,360,2)),geometry_units='meters',strict_quality_gate=True,compute_condition_number=True,execution_options=opts)
    elapsed=time.perf_counter()-start
    md=out['metadata'];record.update(outcome='solved',wall_s=elapsed,panels=md['panel_count'],unknowns=md['dense_largest_system'],gate=md['quality_gate']['passed'])
    assert record['gate']
    channels={}
    for pol,ch in [('TE','VV'),('TM','HH')]:
        v=out['co_solved_samples'][ch]
        channels[pol]=np.array([complex(i['rcs_amp_real'],i['rcs_amp_imag']) for i in v])
    np.savez_compressed(a.out.with_suffix('.npz'),**channels,angles=np.arange(0,360,2))
except Exception as e:
    record.update(outcome=type(e).__name__,detail=str(e),wall_s=time.perf_counter()-start);traceback.print_exc(file=diag)
finally:
    sys.setprofile(None);signal.setitimer(signal.ITIMER_REAL,0)
    faulthandler.cancel_dump_traceback_later();diag.close()
record['peak_mib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
a.out.with_suffix('.json').write_text(json.dumps(record,indent=2)+'\n')
print(a.out.name,record['outcome'],record['wall_s'],record.get('detail',''),flush=True)
