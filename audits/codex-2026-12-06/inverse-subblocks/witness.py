"""Small independent algebraic checks of child pivoting and the proposed 1e-4 cut."""
import json
from types import SimpleNamespace

import numpy as np
from scipy.linalg import block_diag, lu_factor, lu_solve
from ghost_backend.compressed.factor import CompressedFactor

rng = np.random.default_rng(97024)
y = rng.standard_normal((4, 2)) + 1j * rng.standard_normal((4, 2))
a = np.eye(4)*1e-15
a[:2,2:] = np.eye(2)
a[2:,:2] = np.eye(2)
b = a @ y

def woodbury(matrix, rhs):
    size = len(matrix)//2
    diagonal = block_diag(matrix[:size,:size], matrix[size:,size:])
    inverse_diag = np.linalg.inv(diagonal)
    coupling = matrix - diagonal
    # This is exactly (D + U V)^-1 with U = coupling, V = I.
    x0 = inverse_diag @ rhs
    w = inverse_diag @ coupling
    return x0 - w @ np.linalg.solve(np.eye(len(matrix)) + w, x0)

def accuracy(x):
    return float(np.max(abs(x-y))/np.max(abs(y)))

perm = [0, 2, 1, 3]
xp = woodbury(a[np.ix_(perm,perm)], b[perm])[np.argsort(perm)]
split = dict(full_cond2=float(np.linalg.cond(a)), global_LU_error=accuracy(np.linalg.solve(a,b)),
             spatial_split_error=accuracy(woodbury(a,b)), coupled_pair_split_error=accuracy(xp),
             child_inverse_2norm=float(np.linalg.norm(np.linalg.inv(a[:2,:2]),2)),
             relative_child_smin=float(np.linalg.svd(a[:2,:2],compute_uv=False)[-1]/np.linalg.norm(a,2)))

# Use GHOST's actual per-column production update, stopping criterion and GMRES
# if required. Simulate an imperfect yet contractive inverse, with upgrades
# unavailable. This is an algebraic counterexample, not a physical failure.
m = np.diag(np.linspace(2,4,64)) + np.diag(np.full(63,-.25),1) + np.diag(np.full(63,-.25),-1)
rhs = rng.standard_normal((64, 2))+1j*rng.standard_normal((64,2))
lu = lu_factor(m)
instance = object.__new__(CompressedFactor)
instance.a = SimpleNamespace(matmul=lambda x,trans: m@x, row_norm=np.sum(abs(m),axis=1), column_norm=np.sum(abs(m),axis=0))
instance.factor = SimpleNamespace(apply=lambda v, solve, trans: .967*lu_solve(lu,v))
instance._upgrade_preconditioner = lambda: False
instance.checkpoint = lambda: None
instance.event = dict(max_refinements=0, refinement_steps=0, gmres_columns=0)
trace = []
def observe(x,b,r,t):
    out = CompressedFactor._backward_errors(instance,x,b,r,t)
    trace.append(float(np.max(out[0])))
    return out
instance._backward_errors=observe
xx,_=instance._refine(rhs,0)
true=lu_solve(lu,rhs)
print(json.dumps(dict(block_split=split, refinement=dict(errors=trace, event=instance.event,
                  max_solution_error=float(np.max(abs(xx-true))/np.max(abs(true))))),indent=2))
