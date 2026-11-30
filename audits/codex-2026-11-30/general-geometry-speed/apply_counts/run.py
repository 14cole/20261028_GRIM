"""Trace actual coefficient-operator products. Run one fresh worker with one thread."""
import argparse, collections, json, os, sys, time, weakref
from pathlib import Path
import numpy as np

p=argparse.ArgumentParser()
p.add_argument('main',type=Path)
p.add_argument('case',choices=['airfoil','two_shells'])
a=p.parse_args()
root=Path(__file__).resolve().parent
shared=root.parent/'shared'
sys.path.insert(0,str(a.main.resolve()/'tools/GHOST'))
from ghost_backend.compressed import hmatrix
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
from ghost_backend.execution.options import cpu_allocation_scope
cls=hmatrix.HMatrixOperator
ident=weakref.WeakKeyDictionary()
far={}
events=[]
active=[]
assemble=hmatrix._assemble
def assign(oracle,targets):
    result=assemble(oracle,targets)
    for op in targets:
        index=len(far)
        ident[op]=index
        far[index]={id(row) for row in op.far if row.v is not None}
    return result
hmatrix._assemble=assign

def site():
    f=sys._getframe(2)
    return '/'.join(f'{Path(k.f_code.co_filename).stem}:{k.f_code.co_name}' for k in
                    (f,f.f_back,f.f_back.f_back))
def run_event(op,kind,x,mode,call,parent,h=0,w=0):
    e={'operator':ident[op], 'n':op.n, 'kind':kind,'trans':int(mode),'h':h or op.n,
       'w':w or op.n,'rhs':x.shape[1] if x.ndim==2 else 1,'caller':parent,
       'far_row_visits':0,'far_s':0.}
    t=time.perf_counter()
    active.append(e)
    try:return call()
    finally:
        e['seconds']=time.perf_counter()-t
        assert active.pop() is e
        events.append(e)
original_full=cls.matmul_positions
def full(self,x,trans=0):
    return run_event(self,'full',x,trans,lambda: original_full(self,x,trans),site())
cls.matmul_positions=full
original_range=cls.range_matmul
def subrange(self,r0,r1,c0,c1,x,adjoint=False):
    return run_event(self,'range',x,2 if adjoint else 0,
                 lambda: original_range(self,r0,r1,c0,c1,x,adjoint),site(),r1-r0,c1-c0)
cls.range_matmul=subrange
original_block=cls.block_matmul
def block(self,rows,cols,x,row_plan=None,col_plan=None,trans=0):
    return run_event(self,'subset',x,trans,lambda: original_block(self,rows,cols,x,row_plan,col_plan,trans),
                     site(),len(rows),len(cols))
cls.block_matmul=block
original_passes=cls._passes
def passes(self,fn):
    if not active or active[-1]['kind']!='full' or active[-1]['trans']!=0:
        return original_passes(self,fn)
    e=active[-1]
    eligible=far[ident[self]]
    def measured(row):
        if id(row) not in eligible:return fn(row)
        t=time.perf_counter();result=fn(row)
        e['far_s']+=time.perf_counter()-t
        e['far_row_visits']+=1
        return result
    out=original_passes(self,measured)
    assert e['far_row_visits']==len(eligible)
    return out
cls._passes=passes
t=time.perf_counter()
snapshot=build_geometry_snapshot(*parse_geometry((shared/(a.case+'.geo')).read_text(encoding='utf-8-sig')))
opts=dict(assembly_threads=1,blas_threads=1,factorization='compressed',mesh_strategy='global',rhs_compression='auto')
if a.case=='airfoil':
    freq,units,angles=2.,'inches',np.arange(180)*2.
    opts.update(basis_order=2,mesh_grading=False)
    snapshot.update(_2d_hp_coarsening=8.,_2d_hp_refinements={})
else:
    freq,units,angles=10.,'meters',np.arange(180)*2.-180
    opts.update(basis_order=1)
with cpu_allocation_scope(1):
    out=solve_monostatic_rcs_2d(snapshot,[freq],angles.tolist(),geometry_units=units,
            strict_quality_gate=True,compute_condition_number=True,execution_options=opts)
wall=time.perf_counter()-t
fields={k:np.array([complex(v['rcs_amp_real'],v['rcs_amp_imag']) for v in samples]) for k,samples in out['co_solved_samples'].items()}
with np.load(shared/'results'/(a.case+'-fields.npz')) as ref:
    np.testing.assert_array_equal(angles,ref['angles'])
    error={k:float(max(abs(v-ref[k]))/max(abs(ref[k]))) for k,v in fields.items()}
    assert max(error.values())<1e-12
m=out['metadata']
assert m['quality_gate']['passed']
result=dict(case=a.case,physical_angles=len(angles),wall_s=wall,affinity=sorted(os.sched_getaffinity(0)),field_differences=error,
            gate=m['quality_gate']['passed'],n=m['dense_largest_system'],low_rank_far_rows={k:len(v) for k,v in far.items()},events=events)
(root/'results'/(a.case+'.json')).write_text(json.dumps(result,indent=2)+'\n')
print(a.case,wall,m['dense_largest_system'],len(events),flush=True)
