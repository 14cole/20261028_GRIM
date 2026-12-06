"""Measure the effect of rounding low-rank far factors on exact sampled coefficient rows."""
import argparse
import json
from pathlib import Path
import numpy as np
from ghost_backend.compressed.hmatrix import HMatrixOperator, HMatrixRejected, OPERATOR_ERROR_LIMIT
from ghost_backend.execution import options
from ghost_backend.execution.fresh_sweep import run_fresh
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_survey

def main():
    p = argparse.ArgumentParser()
    p.add_argument("geometry",type=Path)
    p.add_argument("out",type=Path)
    p.add_argument("--ghz",type=float,default=12)
    args = p.parse_args()
    records = []
    validate = HMatrixOperator._validate
    def check(op):
        validate(op)
        row = dict(unknowns=op.n, polarization=getattr(op.oracle,"pol",None),
                   sampled_rows=len(op.sample_rows), low_rank_lists=len(op.far),
                   reference_raw=op.sampled_row_error, reference_scaled=op.scaled_sampled_row_error)
        originals = [(block,block.u,block.v) for block in op.far if block.v is not None]
        row["full_precision_factor_bytes"] = sum(u.nbytes+v.nbytes for block,u,v in originals)
        try:
            for block,u,v in originals:
                # Separate storage rounding from arithmetic precision. Multiply in complex128.
                block.u = u.astype(np.complex64).astype(np.complex128)
                block.v = v.astype(np.complex64).astype(np.complex128)
            try:
                validate(op)
                row["would_pass"]=True
            except HMatrixRejected as exc:
                row.update(would_pass=False,reason=str(exc))
            row.update(rounded_raw=op.sampled_row_error, rounded_scaled=op.scaled_sampled_row_error)
        finally:
            for block,u,v in originals:
                block.u,block.v=u,v
            validate(op)
        records.append(row)
    HMatrixOperator._validate = check
    opts=options.validate_options(dict(options.EFFICIENT_DEFAULTS,factorization="compressed",
        mesh_strategy="global",basis_order=1,mesh_grading=False,ram_budget_gib=3.))
    arguments=dict(geometry_snapshot=build_geometry_snapshot(*parse_geometry(args.geometry.read_text())),
                   frequencies_ghz=[args.ghz], elevations_deg=list(range(0,360,2)), geometry_units="meters")
    try:
        with options.cpu_allocation_scope(1), options.execution_scope(opts,limit_blas=True):
            result=run_fresh(solve_monostatic_rcs_2d_survey,arguments,opts,"double",False,frequency_workers=1)
        status="published stock factors"
        panels=result["metadata"].get("panel_count")
    finally:
        HMatrixOperator._validate=validate
        args.out.write_text(json.dumps(dict(frequency_ghz=args.ghz, release_limit=OPERATOR_ERROR_LIMIT,
            stock_status=locals().get("status","incomplete"),panels=locals().get("panels"), operators=records),indent=2)+"\n")
if __name__ == "__main__":
    main()
