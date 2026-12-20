"""Vary diagnostic probe streams, preserving the exact scaling and solve. TE case only."""
import os,sys,json,csv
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
from ghost_backend.linalg.onenorm import onenormest,SEED
cfg=validate_options(dict(assembly_threads=1,blas_threads=1,basis_order=1,mesh_strategy='global',factorization='dense',angle_batch_size=256,rhs_compression='off'))
original=DenseFactor._condition
def sample(self):
    original(self)
    if seen:return
    seen.append(True)
    rows,cols,norm=self._condition_scaling
    n=len(rows)
    data=json.loads(Path('conditions',case+'-audit.json').read_text())['tests'][0]
    inv=np.empty((n,n),order='F',dtype=complex)
    for start in range(0,n,128):
        ix=np.arange(start,min(start+128,n))
        B=np.zeros((n,len(ix)),dtype=complex,order='F')
        B[ix,np.arange(len(ix))]=rows[ix]
        inv[:,ix]=cols[:,None]*self._solve_lu(B)
    literal=np.linalg.norm(inv,1)*norm
    assert abs(literal/data['full']-1)<1e-10 and literal>1e6
    adj=inv.conj().T.copy(order='F')
    class Explicit:
        shape=(n,n)
        def matmat(_,B):return inv@B
        def rmatmat(_,B):return adj@B
    for i in range(64):
        vals={str(t):onenormest(Explicit(),t=t,seed=SEED+i)*norm for t in [2,8,16]}
        if i==0:
            for w,v,*_ in data['reps']:assert abs(vals[str(w)]/v-1)<1e-9
        if i==0 or vals['8']<=1e6 or vals['16']<=1e6:
            import ghost_backend.twod.solver as rcs
            from unittest.mock import patch
            for w in [2,8,16]:
                with patch.object(rcs,'_deterministic_onenormest',lambda op:onenormest(op,t=w,seed=SEED+i)):
                    original(self)
                    assert abs(self.diagnostics['condition_est']/vals[str(w)]-1)<1e-9
        table.append(dict(case=case,stream=i,full=literal,**vals))
DenseFactor._condition=sample
table=[]
for case in sys.argv[1:]:
    s,d,f,u=cases.shape(b,case)
    seen=[]
    with b.execution_scope(cfg,limit_blas=True),b.compact_samples():
        b.solve_monostatic_rcs_2d(s,[f],[0,83,271],geometry_units=u,material_base_dir=d,strict_quality_gate=False,compute_condition_number=True)
    print(case,[sum(x[k]<=1.e6 for x in table if x['case']==case) for k in ['2','8','16']],flush=True)
with open('stream/streams.csv','x') as f:
    w=csv.DictWriter(f,fieldnames=table[0],lineterminator='\n')
    w.writeheader()
    w.writerows(table)
