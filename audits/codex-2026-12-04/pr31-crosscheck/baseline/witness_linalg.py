"""Does a LinAlgError on the first admitted backend still fall back to the next one?

  python witness_linalg.py <export root containing tools/GHOST>

Synthetic controller test, same harness as tests/test_certified_dense_retry.py: the first backend (Compressed) raises
numpy.linalg.LinAlgError, and Dense is already in the admitted retry order. numpy.linalg.LinAlgError is a ValueError.
"""
import sys
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(sys.argv[1]) / "tools/GHOST"))
import numpy as np
from ghost_backend.execution import options, selection
from ghost_backend.twod import adaptivity, solver

def forecast(degree):
    return dict(requested="adaptive", automatic_policy=True, selected="compressed", retry_order=["dense"], dense_peak_gib=3., admission_budget_gib=6., angle_batch_size=16,
                candidates={"compressed": dict(cost=1., peak_gb=2.), "dense": dict(cost=2., peak_gb=3.)},
                meshes=[dict(unknowns=degree * 5000, polarization=p, backend_memory_plans={"dense": {"residual_storage": "disk"}}) for p in ("TE", "TM")])
attempts = []
def solve(**kwargs):
    o = options.current_options(); attempts.append((o["basis_order"], o["factorization"]))
    if o["factorization"] == "compressed": raise np.linalg.LinAlgError("synthetic singular block")
    return {"metadata": {}}
kwargs = dict(frequencies_ghz=[3.], elevations_deg=[0., 90.])
with ExitStack() as st:
    st.enter_context(patch("ghost_backend.twod.preparation.prepare_geometry", return_value=(None, None, {}, 1.)))
    st.enter_context(patch("ghost_backend.twod.adaptive_geometry.eligible_snapshot", return_value=(True, "")))
    st.enter_context(patch.object(solver, "_finish_certified_2d_pair", side_effect=lambda base, fine, policy: fine))
    st.enter_context(options.execution_scope(dict(options.EFFICIENT_DEFAULTS, factorization="automatic")))
    st.enter_context(options.execution_scope(dict(options.current_options(), factorization="compressed")))
    st.enter_context(options._AUTOMATIC_REQUEST.override(True))
    st.enter_context(patch.object(selection, "select_backend", side_effect=lambda k, o, certified: forecast(o["basis_order"])))
    try:
        adaptivity._run_certified(solve, {}, kwargs, None, None, initial_coarsening=4.); outcome = "completed"
    except Exception as exc:
        outcome = "raised %s: %s" % (type(exc).__name__, str(exc)[:80])
print(sys.argv[1].rstrip("/").split("/")[-1], "|", outcome, "| attempts", attempts)
