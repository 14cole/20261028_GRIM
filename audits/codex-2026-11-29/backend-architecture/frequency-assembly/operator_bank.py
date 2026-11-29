"""Frequency-parametric physical matrix assembly on one fixed non-symmetric GHOST mesh.

Exercise both polarizations at 180 monostatic angles. Compare an interpolated
matrix and exact residual refinements with independently assembled Galerkin systems.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
from math import comb
from unittest.mock import patch

import numpy as np
from scipy.linalg import lu_factor, lu_solve

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("tree",type=Path)
parser.add_argument("case", choices=("quarter","narrow","wide","high_index"))
parser.add_argument("output",type=Path)
args=parser.parse_args()
out=args.output.resolve()
out.mkdir(exist_ok=False,parents=True)
sys.path.insert(0,str(args.tree.resolve()/"tools/GHOST"))
from ghost_backend.execution.options import cpu_allocation_scope
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.twod import solver
from ghost_backend.twod.formulations import dielectric
from ghost_backend.linalg.workspace import equilibrated_scaling_and_norm_1

theta=-2*np.pi*np.arange(40)/40
radius=.031*(1+.12*np.cos(2*theta+.4)+.07*np.sin(3*theta-.6))
xy=np.stack([1.18*radius*np.cos(theta),radius*np.sin(theta)],axis=1)
material="1 2.6 -0.18 1.0 0.0" if args.case!="high_index" else "1 16.0 -0.024 1.0 0.0"
subdivisions=3 if args.case!="high_index" else 5
lines=["Title: Asymmetric homogeneous dielectric sample","Segment: perimeter",f"properties: 3 {subdivisions} 0 1 0"]
for p,q in zip(xy,np.roll(xy,-1,axis=0)):
    lines.append(" ".join(f"{v:.17g}" for v in [*p,*q]))
geo="\n".join(lines+["IBCS_Resistances:","","Dielectrics:",material,""])
(out/"fixture.geo").write_text(geo)
snap=build_geometry_snapshot(*parse_geometry(geo))
angles=np.arange(-90,90)
freqs=np.linspace(2.,{"quarter":2.25,"narrow":2.5}.get(args.case,4.),17)
anchors=np.arange(0,17,2)
eps=np.finfo(float).tiny
settings=dict(mesh_strategy="global",basis_order=1,assembly_threads=1,blas_threads=1,
              factorization="dense",rhs_compression="off",angle_batch_size=256)
original=dielectric.assemble_system
original_fields=solver._solve_fields
bank={"TE":{}, "TM":{}}
records=[]; arrays={}; refs={}; node_hash=None
def interpolate(index,pol,steps):
    ids=np.arange(0,17,steps)
    # Barycentric evaluation on the integer index avoids floating-point node matches.
    w=np.array([(-1)**i*comb(len(ids)-1,i) for i in range(len(ids))],float)/(index-ids)
    w/=w.sum()
    matrix=w[0]*bank[pol][int(ids[0])]
    for weight,i in zip(w[1:],ids[1:]):
        matrix+=weight*bank[pol][int(i)]
    return matrix

for fi in [*anchors, *range(1,17,2)]:
    fi=int(fi); captured={}; pol_key=[None]
    def capture_assembly(mesh,infos,pol,k0,*orders,**kw):
        start=time.perf_counter()
        a=original(mesh,infos,pol,k0,*orders,**kw)
        elapsed=time.perf_counter()-start
        layout=hashlib.sha256(np.asarray([n.xy for n in mesh.nodes],dtype="<f8").tobytes()+
                               np.asarray([e.node_ids for e in mesh.elements],dtype="<i8").tobytes()).hexdigest()
        if node_hash is not None:
            assert layout==node_hash
        captured[pol]=dict(mesh=mesh,matrix=a.copy(order="F"),k=k0,assembly_s=elapsed,layout=layout)
        pol_key[0]=pol
        return a
    def capture_fields(mesh,matrix,k,ang,builder,diagnostics,label,**kw):
        c=captured[pol_key[0]];c["rhs"]=builder(ang).copy()
        c["order"]=kw.get("order",8)
        result=original_fields(mesh,matrix,k,ang,builder,diagnostics,label,**kw)
        c["reference_amp"]=result[1].copy()
        return result
    with patch.object(dielectric,"assemble_system",capture_assembly),patch.object(solver,"_solve_fields",capture_fields),cpu_allocation_scope(1):
        res=solver.solve_monostatic_rcs_2d(snap,[float(freqs[fi])],angles.tolist(),geometry_units="meters",
                                          strict_quality_gate=True,execution_options=settings)
    assert res["metadata"]["quality_gate"]["passed"] and set(captured)=={"TE","TM"}
    node_hash=captured["TE"]["layout"]
    assert captured["TM"]["layout"]==node_hash
    for pol,c in captured.items():
        A,B,mesh,k,order=c["matrix"],c["rhs"],c["mesh"],c["k"],c["order"]
        raw=c["reference_amp"];n=len(mesh.nodes)
        p="VV" if pol=="TE" else "HH"
        cols=res["co_solved_samples"][p]
        public=np.array([complex(s["rcs_amp_real"],s["rcs_amp_imag"]) for s in cols])
        # Measure phase-sensitive errors in the native field convention, recording the
        # normalization for comparison with the public exported amplitude at this k.
        constant=np.vdot(raw,public)/np.vdot(raw,raw)
        assert np.max(abs(raw*constant-public))/np.max(abs(public))<1e-12
        def field(X):
            density=X[:n]
            return (solver._farfield_linear_density_many(mesh,density,k,angles,"DLP",order=order,projection="matched")
                +solver._farfield_linear_density_many(mesh,1j*k*density,k,angles,"SLP",order=order,projection="matched"))
        refs[fi,pol]=public
        record=dict(index=fi,ghz=float(freqs[fi]),pol=pol,n=len(A),assembly_s=c["assembly_s"],operator_bytes=A.nbytes)
        if fi%2==0:
            bank[pol][fi]=A
        else:
            base=lu_solve(lu_factor(A),B)
            assert np.max(abs(field(base)-raw))/np.max(abs(raw)) < 1e-10
            Ai=np.linalg.norm(A,np.inf)
            bl=np.linalg.norm(B,axis=0)
            rs,cs,norm1=equilibrated_scaling_and_norm_1(A)
            for step in (4,2):
                t=time.perf_counter();trial=interpolate(fi,pol,step)
                interpolation_s=time.perf_counter()-t
                factor=lu_factor(trial)
                X=lu_solve(factor,B)
                row=dict(anchors=17//step+1,interpolation_s=interpolation_s,
                         matrix_rel_fro=float(np.linalg.norm(A-trial)/np.linalg.norm(A)),refinements=[])
                for corrections in range(4):
                    residual=B-A@X
                    amplitude=field(X)
                    e=np.max(abs(residual),axis=0)/np.maximum(Ai*np.max(abs(X),axis=0)+np.max(abs(B),axis=0),eps)
                    scaled=np.sum(abs(residual)/rs[:,None],axis=0)/np.maximum(
                        norm1*np.sum(abs(X)*cs[:,None],axis=0)+np.sum(abs(B)/rs[:,None],axis=0),eps)
                    row["refinements"].append(dict(corrections=corrections,
                        backward=float(e.max()),equilibrated_backward=float(scaled.max()),
                        rel_residual=float(np.max(np.linalg.norm(residual,axis=0)/bl)),
                        field_error_over_peak=float(np.max(abs(amplitude-raw))/np.max(abs(raw)))))
                    arrays[f"{fi}_{pol}_{step}_{corrections}"]=constant*amplitude
                    if max(e.max(),scaled.max())<=1e-12 and np.max(np.linalg.norm(residual,axis=0)/bl)<=1e-6:
                        break
                    X+=lu_solve(factor,residual)
                record[f"step{step}"]=row
        records.append(record)
    print(args.case,fi,len(A),flush=True)
np.savez_compressed(out/"fields.npz",ghz=freqs,angles=angles,
    **{f"direct_{i}_{p}":a for (i,p),a in refs.items()},**arrays)
(out/"records.json").write_text(json.dumps(dict(case=args.case,mesh_sha=node_hash,
    geometry_sha=hashlib.sha256(geo.encode()).hexdigest(),settings=settings,records=records),indent=2,allow_nan=False)+"\n")
