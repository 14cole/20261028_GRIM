"""Record actual regional layout and recovery admission without changing solver choices."""
from functools import wraps
import json, runpy, sys, time
from pathlib import Path
driver, tree, geo, freq, prefix, *extra = sys.argv[1:]
sys.path.insert(0,str(Path(tree).resolve()/'tools/GHOST'))
from ghost_backend.execution import dense_memory, selection
from ghost_backend.twod.formulations import regions
from ghost_backend.twod import solver
out=Path(prefix+'.events.jsonl')
def log(event, **kw):
    with out.open('a') as f:
        print(json.dumps(dict(t=time.monotonic(),event=event,**kw)),file=f)
original_layout=regions.build_layout
@wraps(original_layout)
def layout(*a,**kw):
    result=original_layout(*a,**kw)
    props={key:{field:str(v[field]) for field in ('eps','mu','k')} for key,v in result['region_props'].items()}
    log('layout',pol=result['polarization'],dofs=result['n_dof'],regions=props,
        interfaces=[dict(regions=[x['r_m'],x['r_p']],nodes=x['n']) for x in result['ifaces']])
    return result
regions.build_layout=layout
original_guard=dense_memory.admit_regional_retry_matrices
@wraps(original_guard)
def guard(dofs,count=1):
    active=selection.dense_retry_active()
    log('guard_enter',active=active,dofs=dofs,count=count)
    try:
        ans=original_guard(dofs,count)
    except Exception as e:
        log('guard_raised',active=active,dofs=dofs,count=count,error=repr(e)); raise
    log('guard_pass',active=active,dofs=dofs,count=count)
    return ans
dense_memory.admit_regional_retry_matrices=guard
orig=solver.solve_monostatic_rcs_2d_single_polarization
@wraps(orig)
def channel(*a,**kw):
    from ghost_backend.execution.options import current_options
    o=current_options() or {}
    context=dict(pol=kw.get('polarization'),mode=o.get('factorization'),order=o.get('basis_order'))
    log('channel_begin',**context)
    try:
        return orig(*a,**kw)
    except Exception as e:
        log('channel_fail',**context,error=repr(e)); raise
    finally: log('channel_end',**context)
solver.solve_monostatic_rcs_2d_single_polarization=channel
sys.argv=[driver,tree,geo,freq,prefix,*extra]
runpy.run_path(driver,run_name='__main__')
