"""Exercise the shipping hierarchical operator, inverse, probes and solves on known matrices."""
import argparse
import json
from pathlib import Path
import numpy as np
from ghost_backend.compressed.hmatrix import HMatrixOperator
from ghost_backend.compressed.hmatrix_factor import HMatrixFactor

class MatrixOracle:
    def __init__(self, matrix):
        self.matrix = matrix
        self.n = len(matrix)

    def get_with_error(self, rows, cols):
        values = self.matrix[np.ix_(rows, cols)]
        return values, np.zeros(values.shape)

class ObservedFactor(HMatrixFactor):
    """Record the actual HMatrixFactor backward error, including its scaled component."""
    def _refine(self, b, trans):
        self.histories.append({"phase": getattr(self, "_solve_phase", None),
                               "trans": int(trans), "errors": []})
        return super()._refine(b, trans)

    def _backward_errors(self, x, b, residual, trans):
        errors, denominator = super()._backward_errors(x, b, residual, trans)
        self.histories[-1]["errors"].append(float(np.max(errors)))
        return errors, denominator

def exercise(exponent, n, shared_leaf=False):
    rng = np.random.default_rng(1003)
    a = np.diag(np.linspace(.8, 1.1, n).astype(complex))
    left, right = n // 4, 3 * n // 4
    a[left, left] = a[right, right] = 10.0 ** (-exponent)
    a[left, right] = .81 + .18j
    a[right, left] = 1.07 - .23j
    # The full matrix is well-conditioned even when either principal half is not.
    xyz = np.column_stack((np.arange(n), np.zeros(n)))
    if shared_leaf:
        # Only the tree coordinates change. Keep A, b and the row indexing identical.
        xyz[[right, left+1]] = xyz[[left+1, right]]
    operator = HMatrixOperator(MatrixOracle(a), xyz, leaf=n//2)
    observed = ObservedFactor.__new__(ObservedFactor)
    observed.histories = []
    diag = {}
    record = dict(exponent=exponent, n=n, shared_leaf=shared_leaf,
                  half_condition=float(np.linalg.cond(a[np.ix_(operator.order[:n//2],operator.order[:n//2])])),
                  dense_condition=float(np.linalg.cond(a)), histories=observed.histories)
    try:
        ObservedFactor.__init__(observed, operator, diagnostics=diag, storage_budget_bytes=256*1024**2)
        b = rng.standard_normal((n,4)) + 1j*rng.standard_normal((n,4))
        x = observed.solve(b)
        exact = np.linalg.solve(a,b)
        record.update(status="solved", max_relative_solution_error=float(np.max(abs(x-exact))/np.max(abs(exact))),
                      exact_backward_error=float(np.max(abs(a@x-b))/(np.linalg.norm(a,np.inf)*np.max(abs(x))+np.max(abs(b)))),
                      condition_estimate=diag["condition_est"], factorizations=observed.event["factorizations"],
                      gmres_columns=observed.event["gmres_columns"], sampled_error=observed.event["max_sampled_backward_error"])
    except Exception as error:
        record.update(status="refused", reason=f"{type(error).__name__}: {error}")
    return record

if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--n",type=int,default=256)
    args=p.parse_args()
    records=[exercise(exponent,args.n) for exponent in (9,10,11,12,13,14,15,16,17)]
    records.extend(exercise(exponent,args.n,True) for exponent in (14,15,16,17))
    args.out.write_text(json.dumps(records,indent=2)+"\n")
    for r in records:
        print(r["exponent"], r["status"], r.get("reason",""), [h["errors"][:3] for h in r["histories"][:2]], r.get("max_relative_solution_error"))
