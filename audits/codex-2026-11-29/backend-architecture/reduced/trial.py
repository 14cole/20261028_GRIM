"""Fixed-mesh GHOST current subspaces trained on other frequencies, with full held-out equation and field checks."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import perf_counter
from unittest.mock import patch

import numpy as np
import scipy.linalg as la

args=argparse.ArgumentParser(description=__doc__)
args.add_argument("checkout",type=Path)
args.add_argument("out",type=Path)
args.add_argument("--panels",type=int,default=256)
a=args.parse_args()
a.out.mkdir(parents=True,exist_ok=False)
sys.path.insert(0,str(a.checkout.resolve()/"tools/GHOST"))
from ghost_backend.execution.options import cpu_allocation_scope
from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
from ghost_backend.io.solver_export import export_solver_result
from ghost_backend.linalg import dense
from ghost_backend.twod import solver
from ghost_backend.twod.formulations import dielectric

angles=np.arange(0,360,2,dtype=float)
t=-2*np.pi*np.arange(a.panels)/a.panels
radius=.042*(1+.14*np.cos(2*t-.07)+.12*np.sin(3*t+.77)+.04*np.cos(5*t+.22))
pts=np.column_stack([1.23*radius*np.cos(t),radius*np.sin(t)])
edges=[" ".join(f"{x:.17g}" for x in (*p,*q)) for p,q in zip(pts,np.roll(pts,-1,axis=0))]
geometry="\n".join(["title: asymmetric dielectric specimen","segment: body","properties: 3 1 0 1 0",*edges,
                    "ibcs:","dielectrics:","1 3.10 -0.35 1.25 -0.05",""])
(a.out/"model.geo").write_text(geometry)
snapshot=build_geometry_snapshot(*parse_geometry(geometry))
systems={}
truth={}
field_data={}
old_assemble=dielectric.assemble_system
old_fields=solver._solve_fields
old_init=dense.DenseFactor.__init__
old_solve=dense.DenseFactor.solve
current={}
def assemble(mesh,infos,pol,*args,**kw):
    start=perf_counter()
    matrix=old_assemble(mesh,infos,pol,*args,**kw)
    assembly_s=perf_counter()-start
    nodes=np.asarray([node.xy for node in mesh.nodes],dtype=float)
    topo=np.asarray([e.node_ids for e in mesh.elements],dtype=int)
    key=sha256(nodes.tobytes()+topo.tobytes()+b'dielectric-first-exterior-second-interior').hexdigest()
    current.update(pol={"TE":"VV","TM":"HH"}[pol],matrix=matrix.copy(),key=key,assembly_s=assembly_s)
    return matrix
def init(factor,*args,**kw):
    start=perf_counter()
    old_init(factor,*args,**kw)
    current["setup_s"]=perf_counter()-start

def solved(factor,rhs):
    current["B"]=rhs.copy()
    start=perf_counter()
    x=old_solve(factor,rhs)
    current["solve_s"]=perf_counter()-start
    current["X"]=x.copy()
    current["scales"]=factor._condition_scaling
    return x
def fields(mesh,matrix,k,phi,rhs,diagnostics,label,**kw):
    record=old_fields(mesh,matrix,k,phi,rhs,diagnostics,label,**kw)
    n=len(mesh.nodes)
    assert matrix.shape==(2*n,2*n) and np.array_equal(angles,phi)
    eye=np.eye(n)
    def projection(potential):
        return solver._farfield_linear_density_many(mesh,eye,k,phi,potential,order=kw['order'],projection='grid')
    P=projection("DLP")+1j*k*projection("SLP")
    x=current['X']
    f=np.einsum('ia,ia->a',P,x[:n])
    assert np.max(abs(f-record[1]))/np.max(abs(record[1])) < 3e-13
    current.update(P=P,sub_amplitude=record[1].copy())
    systems[(current["freq"],current["pol"])]=current.copy()
    return record

def public_solve(freq):
    current["freq"]=freq
    start=perf_counter()
    with patch.object(dielectric,'assemble_system',assemble),patch.object(solver,'_solve_fields',fields),patch.object(dense.DenseFactor,'__init__',init),patch.object(dense.DenseFactor,'solve',solved),cpu_allocation_scope(1):
        result=solver.solve_monostatic_rcs_2d(snapshot,[freq],angles.tolist(),geometry_units="meters",strict_quality_gate=True,
            compute_condition_number=True,execution_options=dict(mesh_strategy='global',basis_order=1,factorization='dense',
            angle_batch_size=256,rhs_compression='off',blas_threads=1,assembly_threads=1))
    secs=perf_counter()-start
    assert result['metadata']['quality_gate']['passed']
    export_solver_result(result,str(a.out/f'{freq:g}.grim'),source_path='model.geo')
    with np.load(a.out/f'{freq:g}.grim') as export:
        for i,pol in enumerate(export['polarizations']):
            d=systems[freq,pol]
            reference=export['rcs_complex'][:,0,0,i]
            field_contract_delta=np.max(abs(d['sub_amplitude']-reference))/np.max(abs(reference))
            assert field_contract_delta<2e-13
            d['reference']=reference.copy()
            truth[f'{freq:g}-{pol}']=dict(matrix_size=len(d['X']),ordered_dof_sha256=d['key'],assembly_s=d['assembly_s'],
                dense_constructor_s=d['setup_s'],direct_solve_and_check_s=d['solve_s'],instrumented_full_reference_s=secs,
                original_peak_residual=result['metadata']['residual_norm_max'],field_contract_relative_delta=float(field_contract_delta))
    print("reference",freq,round(secs,2),flush=True)

def evaluate(plan_name,f,pol,U):
    d=systems[f,pol]; A=d["matrix"]; B=d["B"]; X=d["X"]; P=d["P"]
    rows,cols,eqnorm=d['scales']
    start=perf_counter()
    AU=A @ U
    # Same physical trial space. Scaling rows prevents physical units in one
    # interface equation from dominating the reduced least-squares objective.
    Z=la.lstsq(AU/rows[:,None],B/rows[:,None],lapack_driver='gelsy',check_finite=False)[0]
    x=U @ Z
    projection_s=perf_counter()-start
    start=perf_counter()
    R=A@x-B
    rel=np.linalg.norm(R,axis=0)/np.linalg.norm(B,axis=0)
    berr=np.max(abs(R),axis=0)/(np.linalg.norm(A,ord=np.inf)*np.max(abs(x),axis=0)+np.max(abs(B),axis=0))
    scaled=(np.sum(abs(R)/rows[:,None],axis=0)/
            (eqnorm*np.sum(abs(x)*cols[:,None],axis=0)+np.sum(abs(B)/rows[:,None],axis=0)))
    fq=np.einsum('ia,ia->a',P,x[:len(P)])
    fld=np.max(abs(fq-d['reference']))/np.max(abs(d['reference']))
    validation_s=perf_counter()-start
    r=U.shape[1]
    field_data[f'{plan_name}_{f:g}_{pol}_{r}']=fq
    return dict(r=r,n=len(A),r_over_n=r/len(A),relative_residual_max=float(rel.max()),
        physical_backward_max=float(berr.max()),equilibrated_backward_max=float(scaled.max()),
        all_three_checks_pass=bool(np.all((rel<=1e-6)&(berr<=1e-12)&(scaled<=1e-12))),
        passing_columns=int(np.sum((rel<=1e-6)&(berr<=1e-12)&(scaled<=1e-12))),
        worst_relative_current_error=float(np.max(np.linalg.norm(x-X,axis=0)/np.linalg.norm(X,axis=0))),
        peak_normalized_complex_field_error=float(fld),project_lstsq_reconstruct_s=projection_s,
        independent_check_projection_s=validation_s)

plans={"narrow":([2.4,2.6,2.8],[2.45,2.5,2.65,2.7]),"wide":([2.0,7.0,12.0],[4.5,9.5]),
       "narrow5":([2.4,2.5,2.6,2.7,2.8],[2.45,2.65]),
       "local":([2.49,2.50,2.51],[2.495,2.505])}
for f in sorted({v for (s,h) in plans.values() for v in s+h}): public_solve(f)
assert len({v["key"] for v in systems.values()})==1
rows={}
for name,(training,hold) in plans.items():
    for pol in ("VV","HH"):
        train_start=perf_counter()
        blocks=[]
        for f in training:
            X=systems[f,pol]["X"]
            blocks.append(X/np.linalg.norm(X,axis=0,keepdims=True))
        U,s,_=la.svd(np.column_stack(blocks),full_matrices=False,check_finite=False)
        tsvd=perf_counter()-train_start
        n=len(s)
        rank_table={str(tol):max(1,int(np.count_nonzero(s>s[0]*tol))) for tol in (1e-6,1e-10,1e-13,1e-15)}
        ranks=sorted({min(n,r) for r in (24,48,96,128,192,384,n)} | set(rank_table.values()))
        measures={str(f):[evaluate(name,f,pol,U[:,:r]) for r in ranks] for f in hold}
        rows[name+"_"+pol]=dict(training=training,held_out=hold,svd_s=tsvd,rank_singular_threshold=rank_table,tests=measures)
        assert all(ms[-1]["all_three_checks_pass"] for ms in measures.values())
        (a.out/"results.json").write_text(json.dumps(dict(reference=truth,projections=rows),indent=2)+"\n")
        print(name,pol,rank_table,[(f,[t['r'] for t in ms if t['all_three_checks_pass']]) for f,ms in measures.items()],flush=True)
np.savez_compressed(a.out/"heldout-fields.npz",**field_data)
