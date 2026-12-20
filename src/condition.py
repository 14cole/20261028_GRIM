"""Audit the actual scaled condition in an isolated dense solve. Leave reported estimate intact."""
import sys,os,time,json,hashlib
from pathlib import Path
for k in list(os.environ):
    if k.startswith('GHOST_'):os.environ.pop(k)
for k in ['OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS']:os.environ[k]='1'
os.environ['GHOST_2D_MIRROR_LU']='0'
import numpy as np
import cases
sys.path.insert(0,str(Path(os.environ['TRIAL_TREE'])/'tools/GHOST/scripts'))
import benchmark_twod_asymmetric as b
from ghost_backend.execution.options import validate_options
from ghost_backend.linalg.dense import DenseFactor
from ghost_backend.linalg.onenorm import onenormest
import ghost_backend.twod.solver as rcs
cfg=validate_options(dict(assembly_threads=1,blas_threads=1,basis_order=1,mesh_strategy='global',factorization='dense',angle_batch_size=256,rhs_compression='off'))
original=DenseFactor._condition
def measure(self):
    t=time.process_time()
    original(self)
    elapsed=time.process_time()-t
    rows,cols,norm=self._condition_scaling
    def estimate(count,seed):
        t=time.process_time()
        class Inverse:
            shape=self.a.shape
            def matmat(_,B):return cols[:,None]*self._solve_lu(rows[:,None]*B)
            def rmatmat(_,B):return rows[:,None]*self._solve_lu(cols[:,None]*B,trans=2)
        value=onenormest(Inverse(),t=count,seed=seed)*norm
        return float(value),time.process_time()-t
    from ghost_backend.linalg.onenorm import SEED
    estimates={str(size):estimate(size,SEED) for size in (2,4,8,16)}
    for j in range(1,4):estimates['repeat'+str(j)]=estimate(2,SEED+j)
    orig=float(self.diagnostics['condition_est'])
    assert np.isclose(orig,estimates['2'][0],rtol=1e-9),(orig,estimates)
    n=len(rows)
    t=time.process_time()
    maximum=0.
    for start in range(0,n,128):
        ix=np.arange(start,min(start+128,n))
        B=np.zeros((n,len(ix)),dtype=complex,order='F')
        B[ix,np.arange(len(ix))]=rows[ix]
        X=self._solve_lu(B)
        values=np.sum(abs(X)*cols[:,None],axis=0)*norm
        j=int(np.argmax(values))
        if values[j]>maximum:
            maximum=float(values[j]);worst=int(ix[j])
            vector=X[:,j].copy()
    fulltime=time.process_time()-t
    rhs=np.zeros(n,dtype=complex);rhs[worst]=rows[worst]
    defect=float(np.linalg.norm((self.a@vector-rhs)/rows,1))
    assert max(v[0] for v in estimates.values())<=maximum*(1+1e-9)
    measures.append(dict(estimated=orig,production_cpu=elapsed,alternatives=estimates,literal=maximum,full_cpu=fulltime,worst=worst,scaled_defect=defect))
DenseFactor._condition=measure
for case in sys.argv[1:]:
    if case=='circle_400_2208':
        import shell
        os.environ.update(OFFSET_TEST='1',SLIM='0')
        s,d,f,u=shell.geometry(b,400,2208)
    else:
        s,d,f,u=cases.shape(b,case)
    measures=[]
    t=time.process_time()
    with b.execution_scope(cfg,limit_blas=True),b.compact_samples():
        v=b.solve_monostatic_rcs_2d(s,[f],[0,83,271],geometry_units=u,material_base_dir=d,strict_quality_gate=False,compute_condition_number=True)
    assert len(measures)==2
    fields=np.array([complex(x['rcs_amp_real'],x['rcs_amp_imag']) for x in v['samples']])
    record=dict(case=case,channels=measures,gate=v['metadata']['quality_gate']['passed'],fields=hashlib.sha256(fields.tobytes()).hexdigest(),cpu=time.process_time()-t)
    with open(case+'.json','x') as fo:json.dump(record,fo,allow_nan=False)
    print(case,max(r['estimated'] for r in measures),max(r['literal'] for r in measures),record['gate'],flush=True)
