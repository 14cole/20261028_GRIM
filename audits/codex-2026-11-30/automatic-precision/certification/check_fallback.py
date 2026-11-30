"""Control-flow probe: use synthetic solves with the production hp and P1 controller."""
import argparse
import json
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np

from check_policy import rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("--out", default=Path(__file__).resolve().parent, type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(args.repo.resolve() / "tools" / "GHOST"))
    from ghost_backend.execution.options import efficient_defaults, execution_scope, option
    from ghost_backend.runs.quality import accuracy_target_policy
    from ghost_backend.twod.adaptivity import run_certified

    angles = np.arange(180)
    truth = (.7 + .3*np.cos(angles*np.pi/90)) * np.exp(1j*.1*np.sin(angles*np.pi/90))
    geom = dict(segments=[dict(name="A", properties=["", "-10"], point_pairs=[])])
    options = dict(efficient_defaults(), mesh_strategy="adaptive", factorization="dense")
    out = []
    for target in ("standard", "tight", 1e-3, 1e-4):
        requested = accuracy_target_policy(target if isinstance(target, str) else "tight")
        if not isinstance(target, str):
            requested.update(complex_rms_limit=target / 2, complex_max_limit=target,
                             rms_limit_db=20*target, max_abs_limit_db=100*target,
                             phase_rms_limit_deg=200*target, phase_max_limit_deg=1000*target)
        calls = []

        def synth(**kw):
            snapshot = kw["geometry_snapshot"]
            degree = option("basis_order")
            coarsening = snapshot.get("_2d_hp_coarsening")
            if coarsening is None:
                panels = int(96 * snapshot.get("_2d_certification_refinement_factor", 1))
                factor = 1 if panels == 96 else 1.003
            else:
                panels = round(96 / coarsening)
                factor = 1 + (.003 if len(calls) % 2 else 0)
            calls.append(dict(degree=degree, panels=panels, coarsening=coarsening,
                              factor=factor, strict=kw["strict_quality_gate"]))
            return dict(rows(factor * truth), metadata=dict(
                panel_count=panels, polynomial_degree=degree, linear_node_count=degree*panels,
                quadrature_qualification=[dict(qualified=True)]))

        # Bypass geometric eligibility and field assembly only. Run the real controller,
        # fallback pair, comparator, decision and error propagation throughout.
        with execution_scope(options), patch("ghost_backend.twod.preparation.prepare_geometry",
                 return_value=(None, None, None, 1.)), patch(
                 "ghost_backend.twod.adaptive_geometry.eligible_snapshot", return_value=(True, "")):
            try:
                result = run_certified(synth, geom, dict(frequencies_ghz=[4.75],
                    elevations_deg=list(2*angles)), requested, None)
            except ValueError as exc:
                record = dict(target=target, accepted=False, message=str(exc))
            else:
                meta = result["metadata"]
                record = dict(target=target, accepted=True, last_is_fallback=meta["adaptive_mesh"]["fallback"],
                              gate=meta["mesh_convergence"]["limits"],
                              published_complex_max=meta["mesh_convergence"]["complex_max_normalized"])
        record["requested_policy"] = requested
        record["calls"] = calls
        assert [call["degree"] for call in calls] == [2, 3, 3, 3, 1, 1], calls
        assert record["accepted"] == isinstance(target, str)
        if record["accepted"]:
            assert record["last_is_fallback"]
        else:
            assert "Certified 2-D mesh convergence failed:" in record["message"]
        out.append(record)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "fallback-results.json").write_text(json.dumps(out, indent=2, allow_nan=False)+"\n")


if __name__ == "__main__":
    main()
