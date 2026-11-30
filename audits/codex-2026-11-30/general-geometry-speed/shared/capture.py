"""Read a shipping H-matrix once per actual operator. Write raw factors; solve normally."""
import argparse,hashlib,json,os,time,sys
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser()
p.add_argument('main',type=Path);p.add_argument('case',choices=['airfoil','bean','two_shells'])
p.add_argument('--raw',type=Path,required=True)
a=p.parse_args()
root=Path(__file__).resolve().parent
result=root/'results';a.raw.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(a.main.resolve()/'tools/GHOST'))
from ghost_backend.compressed import hmatrix
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
from ghost_backend.execution.options import cpu_allocation_scope
capture_no=0
original=hmatrix._assemble
def capture(oracle,targets):
    global capture_no
    original(oracle,targets)
    for mat in targets:
        desc=[];decl={};data={}
        for kind in ('far','dense_far','near'):
            rows=getattr(mat,kind)
            decl[kind]={'rows':len(rows),'physical':sum(row.u.nbytes+(row.v.nbytes if row.v is not None else 0) for row in rows),
                        'storage':sum(row.nbytes for row in rows)}
            if kind=='far':
                for i,row in enumerate(rows):
                    if row.v is None: continue
                    desc.append(dict(index=i,row=int(row.row),start=int(row.start),stop=int(row.stop),
                                     ranges=np.asarray(row.ranges,dtype=int).tolist(),rank=int(row.rank)))
                    data[f'U{i}']=row.u;data[f'V{i}']=row.v
        base=a.case+'-'+str(capture_no)
        obj=dict(case=a.case,target=capture_no,arrays=decl,op_bytes=mat.bytes,n=mat.n,
                 tolerance=mat.tolerance,far=desc,leaf=int(mat.leaf),
                 input_sha256=hashlib.sha256((root/(a.case+'.geo')).read_bytes()).hexdigest())
        (result/(base+'-manifest.json')).write_text(json.dumps(obj,indent=2)+'\n')
        np.savez(a.raw/(base+'.npz'),**data)
        print(base,mat.n,len(desc),decl,flush=True)
        capture_no+=1
hmatrix._assemble=capture
snapshot=build_geometry_snapshot(*parse_geometry((root/(a.case+'.geo')).read_text(encoding='utf-8-sig')))
op=dict(assembly_threads=1,blas_threads=1,factorization='compressed',mesh_strategy='global',rhs_compression='auto')
if a.case=='airfoil':
    f,unit,ang=2.,'inches',np.arange(180)*2.
    op.update(basis_order=2,mesh_grading=False)
    snapshot['_2d_hp_coarsening']=8.
    snapshot['_2d_hp_refinements']={}
elif a.case=='bean':
    f,unit,ang=4.,'meters',np.arange(360.)
    op.update(basis_order=1)
else:
    f,unit,ang=10.,'meters',np.arange(180)*2.-180
    op.update(basis_order=1)
with cpu_allocation_scope(1):
    out=solve_monostatic_rcs_2d(snapshot,[f],ang.tolist(),geometry_units=unit,
            strict_quality_gate=True,compute_condition_number=True,execution_options=op)
metadata=out['metadata']
audit={k:metadata.get(k) for k in ('linear_backend','panel_count','dense_largest_system','quality_gate','residual_norm_max')}
audit.update(angular_count=len(ang),freq_GHz=f,affinity=sorted(os.sched_getaffinity(0)),captures=capture_no)
(result/(a.case+'-gate.json')).write_text(json.dumps(audit,indent=2,default=str)+'\n')
fields={k:np.array([complex(v['rcs_amp_real'],v['rcs_amp_imag']) for v in samples]) for k,samples in out['co_solved_samples'].items()}
np.savez_compressed(result/(a.case+'-fields.npz'),angles=ang,**fields)
