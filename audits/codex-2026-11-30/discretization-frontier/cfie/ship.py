"""Fresh production control, including input, automatic meshing, and public export."""
import argparse,json,resource,sys,time
from pathlib import Path
import numpy as np
here=Path(__file__).resolve().parent
p=argparse.ArgumentParser(description=__doc__);p.add_argument('checkout',type=Path)
p.add_argument('case',choices=['square-core','square-outer','vac-square']);p.add_argument('--out',type=Path,default=here/'shipping');p.add_argument('--repeat',type=int,default=1);args=p.parse_args()
sys.path.insert(0,str(args.checkout.resolve()/'tools/GHOST'))
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.runs.setup import DEFAULT_QUALITY,two_d_request
from ghost_backend.runs.quality import accuracy_target_policy
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified
from ghost_backend.io.solver_export import export_solver_result
from ghost_backend.execution.options import cpu_allocation_scope
st=time.perf_counter()
key={'square-core':'square_lossless_core_1','square-outer':'square_lossy_outer_1','vac-square':'square_vacuum_core_1'}[args.case]
freq={'square-core':299792458.*np.sqrt(2)/.15,'vac-square':299792458.*np.sqrt(2)/.1,
      'square-outer':299792458./2*np.hypot(1/.103,1/.088)}[args.case]*1e-9
source=here/'fixtures'/(args.case+'.geo')
snapshot,base=load_geometry_snapshot(str(source),{})
angle=np.arange(0.,360.,2.)
request=two_d_request([freq],angle.tolist(),'meters',True,'standard','monostatic',None)
request['execution_options'].update(assembly_threads=1,blas_threads=1)
with cpu_allocation_scope(1):
    result=solve_monostatic_rcs_2d_certified(snapshot,[freq],angle.tolist(),geometry_units='meters',material_base_dir=base,
        quality_thresholds=DEFAULT_QUALITY,mesh_convergence_policy=accuracy_target_policy('standard'),solver_method=request['solver_method'],
        execution_options=request['execution_options'])
out=args.out;out.mkdir(exist_ok=True,parents=True)
prefix=out/f'{args.case}-{args.repeat}'
export_solver_result(result,str(prefix.with_suffix('.grim')),source_path=source.name)
dur=time.perf_counter()-st
peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
meta=result['metadata']
with np.load(here/'reference'/(key+'.npz')) as ref,np.load(prefix.with_suffix('.grim')) as z:
    assert np.array_equal(z['azimuths'],angle) and np.array_equal(z['polarizations'],['VV','HH'])
    field=z['rcs_complex'][:,0,0,:]
    error={p:float(np.max(abs(field[:,i]-ref[p]))/np.max(abs(ref[p]))) for i,p in enumerate(['TE','TM'])}
row=dict(case=args.case,reference=key,frequency_GHz=freq,selected=meta['backend_selection']['selected'],n=meta['dense_largest_system'],
         panels=meta['panel_count'],basis=meta['polynomial_degree'],mesh_certified=meta['mesh_convergence_certified'],
         quality=meta['quality_gate']['passed'],wall_s=dur,peak_mib=peak,error_peak=error)
prefix.with_suffix('.json').write_text(json.dumps(row,indent=2)+'\n')
print(row)
