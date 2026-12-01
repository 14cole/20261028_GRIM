"""Single fresh GHOST fixed-mesh solve, with a single deterministic pre-validation research hook."""
from pathlib import Path
import argparse,json,os,resource,sys,time
start=time.perf_counter()
import numpy as np
p=argparse.ArgumentParser()
p.add_argument('selection', choices=['dense','none','sampled','hidden'])
p.add_argument('gain',type=float)
p.add_argument('output',type=Path)
p.add_argument('--p',type=int,default=1);p.add_argument('--panels-per-side',type=int,default=80)
p.add_argument('--list-units',action='store_true')
args=p.parse_args()
root=Path(__file__).resolve().parent
sys.path.insert(0,str(Path(os.environ['GRIM_ROOT'])/'tools/GHOST'))
from ghost_backend.compressed import hmatrix
from ghost_backend.compressed.hmatrix_factor import HMatrixFactor
from ghost_backend.execution.options import cpu_allocation_scope
from ghost_backend.geometry.io import build_geometry_snapshot,parse_geometry
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
receipt=dict(selection=args.selection,input_gain=args.gain,list_units=args.list_units,degree=args.p,panels_per_side=args.panels_per_side,operators=[],exact_residuals=[])
orig_index=hmatrix.HMatrixOperator._index
chosen=None
def before_index(op):
    global chosen
    if chosen is None and args.selection!='dense':
        b=min(op.far,key=lambda b:(-(b.stop-b.start)*len(b.columns),b.start,b.row))
        m,w=b.stop-b.start,len(b.columns)
        sampled=op.sample_rows[(op.sample_rows>=b.start)&(op.sample_rows<b.stop)]
        i=int(min(sampled,key=lambda i:(abs(i-(b.start+b.stop)//2),i)))
        if args.selection=='hidden' or args.selection=='none':
            i=int(min(set(range(b.start,b.stop))-set(sampled),key=lambda j:(abs(i-j),j)))
        row=b.values(np.array([i-b.start]))[0]
        scaled=op.compression_rows[i]*row*op.compression_columns[b.columns]
        limit=op.tolerance*op.compression_norm*np.sqrt(m/w)
        entire=op.oracle.get_with_error(np.array([op.order[i]]),np.arange(op.n))[0]
        gain=args.gain*limit/np.linalg.norm(scaled) if args.list_units else args.gain
        chosen=(op,int(op.order[i]),entire[0])
        receipt['injection']=dict(pol=op.oracle.pol,dimension=op.n,list_id=int(b.row),block_start=b.start,block_stop=b.stop,columns=w,rank=b.rank,total_samples=len(op.sample_rows),row_in_sample=bool(i in sampled),row_position=i,physical_row=int(op.order[i]),effective_gain=gain,scaled_perturbation_over_list_tolerance=abs(gain)*np.linalg.norm(scaled)/limit,operator_norm=op.compression_norm)
        if gain: b.u[i-b.start]*=(1+gain)
    return orig_index(op)
hmatrix.HMatrixOperator._index=before_index
orig_validate=hmatrix.HMatrixOperator._validate
def validate(op):
    entry=dict(pol=op.oracle.pol,dimension=op.n,lsts=len(op.far))
    receipt['operators'].append(entry)
    try: orig_validate(op)
    except Exception as ex:
        entry['error']=str(ex);raise
    finally:
        entry['gate']=getattr(op,'scaled_sampled_row_error',None)
hmatrix.HMatrixOperator._validate=validate
orig_samples=HMatrixFactor.sampled_errors
def samples(f,x,b):
    result=orig_samples(f,x,b)
    if chosen is not None and f.a is chosen[0]:
        _,i,r=chosen
        xx,bb=map(np.asarray,(x,b))
        if xx.ndim==1:xx=xx[:,None];bb=bb[:,None]
        e=np.abs(r@xx-bb[i])/(np.max(abs(xx),axis=0)*f.a.operator_norm+np.max(abs(bb),axis=0))
        receipt['exact_residuals'].append(dict(cols=xx.shape[1],sampled=float(np.max(result)),withheld=float(np.max(e))))
    return result
HMatrixFactor.sampled_errors=samples
text=(root/'fault.geo').read_text().replace('3 80 0 1 0',f'3 {args.panels_per_side} 0 1 0')
snapshot=build_geometry_snapshot(*parse_geometry(text))
angles=2.*np.arange(180)
try:
    with cpu_allocation_scope(1):
        r=solve_monostatic_rcs_2d(snapshot,[7.1],angles.tolist(),geometry_units='meters',strict_quality_gate=True,compute_condition_number=True,execution_options=dict(basis_order=args.p,mesh_strategy='global',mesh_grading=False,factorization='dense' if args.selection=='dense' else 'compressed',assembly_threads=1,blas_threads=1,rhs_compression='auto'))
    fields={};resids={}
    for pol,rr in [('TE','VV'),('TM','HH')]:
        seq=r['co_solved_samples'][rr]
        fields[pol]=np.array([complex(s['rcs_amp_real'],s['rcs_amp_imag']) for s in seq])
        for key in seq[0]:
            if 'residual' in key:
                resids[pol+'_'+key]=np.array([s.get(key,np.nan) for s in seq],float)
    np.savez_compressed(str(args.output)+'.npz',angles=angles,**fields,**resids)
    meta=r['metadata'];receipt['published']=True
    for k in ['quality_gate','residual_norm_max','condition_est_max','linear_backend','dense_largest_system','panel_count','channels']:
        if k in meta and k!='channels':receipt[k]=meta[k]
    receipt['hmatrix_fallback']=sorted(set(q.get('error','') for q in receipt['operators'])-{''})
except Exception as ex:
    receipt['published']=False
    receipt['error']=repr(ex)
    import traceback
    traceback.print_exc()
receipt.update(wall_s=time.perf_counter()-start,peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
Path(str(args.output)+'.json').write_text(json.dumps(receipt,indent=2,default=lambda x:x.item())+'\n')
print(args.output,receipt['published'],receipt.get('error'),receipt.get('injection'),receipt['wall_s'],flush=True)
