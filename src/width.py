"""Exercise the actual production dense-factor estimator on the same LU. No release changes."""
import numpy as np
import time,os,sys,json,resource,hashlib
from pathlib import Path
from unittest.mock import patch
import cases
from ghost_backend.linalg.dense import DenseFactor
from ghost_backend.linalg.onenorm import onenormest, SEED
import ghost_backend.twod.solver as rcs
from ghost_backend.execution.options import validate_options
sys.path.insert(0,os.environ['G']+'/scripts')
import benchmark_twod_asymmetric as b
cfg=validate_options(dict(assembly_threads=1,blas_threads=1,basis_order=1,mesh_strategy='global',factorization='dense',angle_batch_size=256,rhs_compression='off'))
os.environ['GHOST_2D_MIRROR_LU']='0'
native=DenseFactor._condition
def run(case,mode='audit'):
    tests=[]
    def diagnostic(f):
        reps=[]
        orders=[(2,8,16),(16,2,8),(8,16,2),(16,8,2),(2,16,8),(8,2,16)]
        for w in ([v for row in orders for v in row] if mode=='audit' else [int(mode)]):
            calls=[]
            def probe(op):
                calls.append(op.shape)
                return onenormest(op,t=w)
            with patch.object(rcs,'_deterministic_onenormest',probe):
                cpu=time.process_time()
                wall=time.perf_counter()
                native(f)
                reps.append((w,float(f.diagnostics['condition_est']),time.process_time()-cpu,time.perf_counter()-wall))
                assert len(calls)==1
        y=dict(reps=reps,n=len(f.a))
        if mode=='audit':
            native(f)
            assert reps[0][1]==f.diagnostics['condition_est']
            row,col,norm=f._condition_scaling
            peak=0.
            for start in range(0,len(row),128):
                ii=np.arange(start,min(len(row),start+128))
                u=np.zeros((len(row),len(ii)),complex,order='F')
                u[ii,np.arange(len(ii))]=row[ii]
                z=f._solve_lu(u)
                value=(abs(z)*col[:,None]).sum(axis=0)*norm
                j=int(value.argmax())
                if value[j]>peak:peak=float(value[j]);idx=int(ii[j]);x=z[:,j].copy()
            diff=(f.a@x)/row;diff[idx]-=1
            y.update(full=peak,defect=float(np.linalg.norm(diff,1)),column=idx)
            assert max(z[1] for z in reps)<=peak*(1+1e-8)
        tests.append(y)
    s,d,f,u=cases.shape(b,case)
    start=time.perf_counter()
    with patch.object(DenseFactor,'_condition',diagnostic),b.execution_scope(cfg,limit_blas=True),b.compact_samples():
        v=b.solve_monostatic_rcs_2d(s,[f],list(range(361)) if mode!='audit' else [0,83,271],geometry_units=u,material_base_dir=d,strict_quality_gate=False,compute_condition_number=True)
    fields=np.array([complex(x['rcs_amp_real'],x['rcs_amp_imag']) for x in v['samples']])
    assert len(tests)==2 and np.isfinite(fields).all()
    out=dict(case=case,mode=mode,tests=tests,gate=bool(v['metadata']['quality_gate']['passed']),digest=hashlib.sha256(fields.tobytes()).hexdigest(),
             wall=time.perf_counter()-start,peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
    path=Path('conditions' if mode=='audit' else 'bench')/(case+'-'+mode+'.json')
    with path.open('x') as fp:json.dump(out,fp,allow_nan=False)
    print(case,mode,tests[0].get('full'),[int(r[1]) for r in tests[0]['reps'][:3]],round(out['wall'],1),flush=True)
if __name__=='__main__':run(*sys.argv[1:])
