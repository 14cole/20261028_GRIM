"""Dense GHOST experiment: solve Fourier modes of incident loads, check physical currents."""
import argparse
import copy
import hashlib
import json
import sys
from pathlib import Path
from time import perf_counter as clock
from unittest.mock import patch

import numpy as np

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("repo", type=Path)
parser.add_argument("--case", choices=["small_full","large_full","small_sector","large_sector","wide_sector","wide_full"], required=True)
parser.add_argument("--route", choices=["off","auto","on","modal","modal9"], required=True)
parser.add_argument("--repeat", default=0, type=int)
parser.add_argument("--inspect-cutoffs", action="store_true", help="Offline RHS truncation diagnostic; excluded from benchmark repetitions.")
args = parser.parse_args()
root = Path(__file__).resolve().parent
sys.path.insert(0,str(args.repo.resolve()/"tools/GHOST"))
from ghost_backend.execution.options import execution_scope, cpu_allocation_scope
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.linalg import sweep
from ghost_backend.twod import fields, solver
from ghost_backend.twod.assembly.session import current_session
from ghost_backend.twod.samples import compact_samples

wide = args.case.startswith("wide")
large = args.case.startswith("large") or wide
full = args.case.endswith("full")
ghz = 15. if wide else (10. if large else 2.)
angles = np.arange(360.,dtype=float) if full else np.arange(-90.,91.)
gfile = root / ("sample768_wide.geo" if wide else ("sample576.geo" if large else "sample192.geo"))
opts = dict(assembly_threads=1, blas_threads=1, basis_order=1, mesh_strategy="global",
            rhs_compression=args.route if args.route in ("auto","on","off") else "off",
            factorization="dense", dense_residual_storage="memory")
old_fields, old_sweep = fields.solve_fields, sweep.solve
stats, evidence = [], {}
worst = lambda a: float(np.max(a))
rhs_tol, rel_tol, be_tol = 1e-12, 1e-8, solver.DENSE_LINEAR_BACKWARD_ERROR_MAX


def metrics(factor, x, rhs):
    residual = factor.a @ x - rhs
    relative = np.linalg.norm(residual,axis=0) / np.maximum(np.linalg.norm(rhs,axis=0),1e-300)
    physical = sweep._physical_errors(factor, x, rhs, residual)
    rows, cols, one_norm = factor._condition_scaling
    scaled = np.sum(abs(residual)/rows[:,None],axis=0) / np.maximum(
        one_norm*np.sum(abs(x)*cols[:,None],axis=0)+np.sum(abs(rhs)/rows[:,None],axis=0),1e-300)
    return relative, physical, scaled


def prepare(factor, raw_rhs, k_radius, record):
    t = clock()
    # Heuristic oversampling. The tail and full original-RHS checks are numerical.
    M = 9 if args.route == "modal9" else 2*int(np.ceil(k_radius+8*max(1,k_radius)**(1/3)+16))+1
    load_slot = current_session().plane_wave_loads
    saved = dict(load_slot)
    try:
        values = raw_rhs(360*np.arange(M)/M)
    finally:
        load_slot.clear()
        load_slot.update(saved)
    t1 = clock()
    indices = np.rint(np.fft.fftfreq(M,d=1/M)).astype(int)
    coeff = np.fft.fft(values,axis=1)/M
    scaled_coeff = coeff/np.maximum(np.max(abs(values),axis=1)[:,None],1e-300)
    energy = np.linalg.norm(scaled_coeff,axis=0)
    K = next(k for k in range(M//2+1) if np.linalg.norm(energy[abs(indices)>k]) <= 2e-15*np.linalg.norm(energy))
    keep = abs(indices)<=K
    indices, coeff = indices[keep], coeff[:,keep]
    t2 = clock()
    norms = np.maximum(np.max(abs(coeff),axis=0),1e-300)
    x = factor.solve(coeff/norms)*norms
    end = clock()
    record.update(training_angles=M, kept_cutoff=K, kept_columns=len(indices), training_rhs_s=t1-t,
                  dft_and_selection_s=t2-t1, modal_solve_s=end-t2, setup_s=end-t,
                  retained_array_bytes=x.nbytes+coeff.nbytes+indices.nbytes)
    return indices, coeff, x


def capture(mesh, matrix, k0, all_angles, raw_rhs, diagnostics, label, **kwargs):
    pol = len(stats)
    channel = ("VV","HH")[pol]
    kr = k0*max(np.linalg.norm(node.xy) for node in mesh.nodes)
    rec = dict(channel=channel, k_radius=float(kr), n=len(matrix), batches=[], requested_rhs_s=0., sweep_s=0.)
    stats.append(rec)
    state = {}
    def rhs_builder(angular_batch):
        state["angles"] = np.array(angular_batch)
        t = clock()
        b = raw_rhs(angular_batch)
        rec["requested_rhs_s"] += clock()-t
        return b
    def solve(factor,rhs,basis_state=None,setting=None,hint=None):
        t = clock()
        if not args.route.startswith("modal"):
            data = old_sweep(factor,rhs,basis_state,setting,hint)
            rec["sweep_s"] += clock()-t
            rec["production"] = copy.deepcopy(factor.event["sweep_compression"])
            return data
        if "prepared" not in state:
            state["prepared"] = prepare(factor,raw_rhs,kr,rec)
        indices,coeff,modal_x = state["prepared"]
        t1 = clock()
        a = state["angles"]
        weights = np.exp(1j*indices[:,None]*np.deg2rad(a))
        x = modal_x @ weights
        t2 = clock()
        rhs_error = np.linalg.norm(coeff@weights-rhs,axis=0)/np.maximum(np.linalg.norm(rhs,axis=0),1e-300)
        rel, physical, scaled = metrics(factor,x,rhs)
        t3 = clock()
        ok = ((rhs_error<=rhs_tol)&(rel<=rel_tol)&(physical<=be_tol)&(scaled<=be_tol))
        batch = dict(count=len(a), failed=int((~ok).sum()), reconstruction_s=t2-t1, checks_s=t3-t2,
                     max_proposed_relative=worst(rel), max_relative_rhs_error=worst(rhs_error),
                     max_proposed_physical=worst(physical), max_proposed_scaled=worst(scaled))
        key = channel+str(len(rec["batches"]))
        if args.inspect_cutoffs:
            diagnostic = {}
            for K in (70,90,110,120,130,135,140,145,150,156):
                keep = abs(indices)<=K
                delta = np.linalg.norm(coeff[:,keep]@weights[keep]-rhs,axis=0)/np.maximum(np.linalg.norm(rhs,axis=0),1e-300)
                diagnostic[str(K)] = dict(max_relative=worst(delta),failed=int((delta>rhs_tol).sum()))
                evidence[key+"_cutoff_"+str(K)] = delta
            batch["tested_RHS_cutoffs"] = diagnostic
        evidence[key+"_degrees"] = a
        evidence[key+"_proposed_relative"] = rel.copy()
        evidence[key+"_proposed_physical"] = physical.copy()
        evidence[key+"_proposed_scaled"] = scaled.copy()
        evidence[key+"_rhs_error"] = rhs_error
        evidence[key+"_accepted"] = ok
        if not np.all(ok):
            x[:,~ok] = factor.solve(rhs[:,~ok])
            rel[~ok],physical[~ok],scaled[~ok] = metrics(factor,x[:,~ok],rhs[:,~ok])
        batch["fallback_s"]=clock()-t3
        assert np.all((rel<=rel_tol)&(physical<=be_tol)&(scaled<=be_tol))
        evidence[key+"_delivered_relative"] = rel
        factor.relative_residual = rel
        for name, value in (("max_backward_error",physical),("max_equilibrated_backward_error",scaled),
                            ("max_relative_residual",rel)):
            factor.event[name] = max(factor.event.get(name,0.),worst(value))
        if factor.diagnostics is not None:
            factor.diagnostics["linear_backward_error"]=factor.event["max_backward_error"]
        rec["batches"].append(batch)
        rec["sweep_s"] += clock()-t
        return x
    with patch.object(sweep,"solve",solve):
        return old_fields(mesh,matrix,k0,all_angles,rhs_builder,diagnostics,label,**kwargs)


with cpu_allocation_scope(1),execution_scope(opts,limit_blas=True),compact_samples(),patch.object(fields,"solve_fields",capture):
    launch = clock()
    model = build_geometry_snapshot(*parse_geometry(gfile.read_text()))
    result = solver.solve_monostatic_rcs_2d(model,[ghz],angles.tolist(),geometry_units="meters",
        compute_condition_number=True,strict_quality_gate=True)
    wall = clock()-launch
assert result["metadata"]["quality_gate"]["passed"] and len(stats)==2
for pol, table in zip(("VV","HH"),(result["samples"].first,result["samples"].second)):
    sample = table.data[:len(table)]
    np.testing.assert_allclose(sample[:,1]%360,angles%360)
    np.testing.assert_allclose(sample[:,2]%360,angles%360)
    evidence[pol+"_table"] = sample
out = root/"results"/f"{args.case}_{args.route}_{args.repeat}"
summ = dict(case=args.case, route=args.route, repeat=args.repeat, ghz=ghz, angles=len(angles),
            geo_sha256=hashlib.sha256(gfile.read_bytes()).hexdigest(), mesh_panels=result["metadata"]["panel_count"],
            gate=result["metadata"]["quality_gate"]["passed"], wall_s=wall, channels=stats,
            relative_limit=rel_tol, backward_limit=be_tol, rhs_relative_limit=rhs_tol)
np.savez_compressed(out.with_suffix(".npz"), **evidence)
out.with_suffix(".json").write_text(json.dumps(summ,indent=2)+"\n")
print(out.name, round(wall,3), [(round(r["sweep_s"],3),r.get("kept_columns",r.get("production",{}).get("solved_columns")),sum(b["failed"] for b in r["batches"])) for r in stats], flush=True)
