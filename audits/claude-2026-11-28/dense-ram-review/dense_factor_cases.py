"""Dense factor solve on fixed matrices and many right-hand-side layouts; everything returned is saved.

  GRIM_ROOT=<tree> python dense_factor_cases.py <label> <out_prefix>

Run on main and on the candidate, then compare with compare_factor_cases.py (bit for bit).
"""
import hashlib, json, os, sys, tracemalloc
from pathlib import Path
import numpy as np
ROOT = Path(os.environ["GRIM_ROOT"]); sys.path.insert(0, str(ROOT / "tools" / "GHOST"))
import ghost_backend.twod.solver  # noqa: F401  (settles import order)
from ghost_backend.linalg.dense import DenseFactor

label, prefix = sys.argv[1:3]
rng = np.random.default_rng(81128)


def matrix(n, cond=None, row_grading=None):
    a = rng.standard_normal((n, n)) + 1j * rng.standard_normal((n, n))
    if cond is not None:
        u, _, vh = np.linalg.svd(a)
        a = (u * np.logspace(0, -np.log10(cond), n)) @ vh
    if row_grading is not None:
        a = a * np.logspace(0, row_grading, n)[:, None]
    return a


MATRICES = {
    "well_600": matrix(600), "well_3000": matrix(3000), "cond1e10_600": matrix(600, 1e10),
    "cond1e13_600": matrix(600, 1e13), "cond1e15_600": matrix(600, 1e15), "cond1e17_600": matrix(600, 1e17),
    "rows_graded_1e12_600": matrix(600, None, 12), "cond1e12_rows_graded_1e8_600": matrix(600, 1e12, 8),
}
def wilkinson(n):
    """Partial pivoting grows this matrix's entries by 2**(n-1): the first LU solve is inaccurate, and
    refinement must either repair it or the factor must refuse."""
    w = -np.tril(np.ones((n, n)), -1) + np.eye(n); w[:, -1] = 1
    return w * np.exp(2j * np.pi * rng.random((1, n)))
for size in (30, 40, 46, 50, 52, 54, 56, 58, 60, 64, 70, 100, 200, 1100):
    MATRICES[f"growth_{size}"] = wilkinson(size)
singular = matrix(600); singular[:, 7] = singular[:, 3]
MATRICES["singular_600"] = singular


def layouts(n, name):
    base = rng.standard_normal((n, 180)) + 1j * rng.standard_normal((n, 180))
    wide = rng.standard_normal((n, 400)) + 1j * rng.standard_normal((n, 400))
    out = {"c_180": base, "f_180": np.asfortranarray(base), "every_second_of_400": wide[:, ::2], "reversed_columns": base[:, ::-1],
           "reversed_rows": base[::-1], "one_column": base[:, :1], "two_columns": base[:, :2], "three_columns": base[:, :3],
           "vector": base[:, 0].copy(), "complex64": base[:, :40].astype(np.complex64), "real_float": base[:, :40].real.copy(),
           "with_zero_columns": np.where(np.arange(180)[None, :] % 7 == 0, 0, base),
           "scaled_columns": base * np.logspace(-150, 150, 180)[None, :]}
    ro = base.copy(); ro.flags.writeable = False
    out["read_only"] = ro
    width = max(2, (4 * 1024**2) // (2 * 16 * n))          # the candidate's block width for this height
    for extra in (-1, 0, 1, 2):
        cols = 2 * width + extra
        if cols > 0:
            big = rng.standard_normal((n, cols)) + 1j * rng.standard_normal((n, cols))
            out[f"two_blocks{extra:+d}_({cols})"] = big
            out[f"two_blocks{extra:+d}_({cols})_fortran"] = np.asfortranarray(big)
    if name == "well_600":
        bad = base.copy(); bad[5, 9] = np.nan
        out["nonfinite_rhs"] = bad
    return out


records, arrays = {}, {}
for mname, a in MATRICES.items():
    try:
        factor = DenseFactor(a.copy(), label=mname)
    except Exception as exc:
        records[mname] = dict(construction="raised " + type(exc).__name__ + ": " + str(exc)[:160]); continue
    for lname, rhs in layouts(len(a), mname).items():
        key = f"{mname}|{lname}"
        before = np.array(rhs, copy=True)
        tracemalloc.start()
        try:
            x = factor.solve(rhs)
            outcome = "returned"
            arrays[key + "|x"] = np.asarray(x); arrays[key + "|relative_residual"] = np.asarray(factor.relative_residual)
        except Exception as exc:
            outcome = "raised " + type(exc).__name__ + ": " + str(exc)[:200]
        peak = tracemalloc.get_traced_memory()[1]; tracemalloc.stop()
        event = {k: (float(v) if isinstance(v, (int, float, np.floating, np.integer)) else str(v)) for k, v in factor.event.items()
                 if isinstance(v, (int, float, np.floating, np.integer))}
        records[key] = dict(outcome=outcome, event=event, traced_peak_mib=peak / 2**20,
                            rhs_unchanged=bool(np.array_equal(before, np.asarray(rhs), equal_nan=True)),
                            shape=list(np.shape(rhs)))
np.savez_compressed(prefix + ".npz", **arrays)
json.dump(records, open(prefix + ".json", "w"), indent=1)
print(label, len(records), "cases;", sum(r.get("outcome") == "returned" for r in records.values()), "returned;",
      sum(str(r.get("outcome", "")).startswith("raised") for r in records.values()), "raised")
