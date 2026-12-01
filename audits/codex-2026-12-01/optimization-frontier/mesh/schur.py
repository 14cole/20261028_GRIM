"""Compare independent dense LU with bordered P2/P3 elimination on an actual captured regional matrix."""
import argparse
import json
from pathlib import Path
from time import perf_counter, process_time

import numpy as np
import scipy.linalg as la
from scipy.sparse import load_npz

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("capture", type=Path)
parser.add_argument("output", type=Path)
args=parser.parse_args()
a=np.load(args.capture/"fine.npy")
rhs=np.load(args.capture/"rhs.npy")
p=load_npz(args.capture/"embed.npz").tocsc()
pt=p.T.tocsr()
c=np.asfortranarray(pt@(pt@a.T).T)
b_coarse=np.load(args.capture/"coarse_rhs.npy")
b_projected=pt@rhs
pivots=[]
for col in range(p.shape[1]):
    lo,hi=p.indptr[col:col+2]
    pivots.append(p.indices[lo:hi][np.argmax(abs(p.data[lo:hi]))])
assert len(set(pivots)) == len(pivots)
rem=np.setdiff1d(np.arange(len(a)),pivots)
# Distinct rows are not alone sufficient to prove nonsingularity.
# The restricted interpolation matrix is sparse; check its factorization.
from scipy.sparse.linalg import splu
splu(p[pivots,:].tocsc())

def direct():
    coarse_factor=la.lu_factor(c,check_finite=False)
    fine_factor=la.lu_factor(a,check_finite=False)
    coarse_sol=la.lu_solve(coarse_factor,b_coarse,check_finite=False)
    fine_sol=la.lu_solve(fine_factor,rhs,check_finite=False)
    return coarse_sol,fine_sol

def schur(reuse_rhs=True):
    c_factor=la.lu_factor(c,check_finite=False)
    top_right=pt@a[:,rem]
    bottom_left=(pt@a[rem,:].T).T
    correction=la.lu_solve(c_factor,top_right,check_finite=False)
    schur_matrix=a[np.ix_(rem,rem)]-bottom_left@correction
    schur_factor=la.lu_factor(schur_matrix,check_finite=False)
    coarse_sol=la.lu_solve(c_factor,b_coarse,check_finite=False)
    leading=coarse_sol if reuse_rhs else la.lu_solve(c_factor,b_projected,check_finite=False)
    enriched=la.lu_solve(schur_factor,rhs[rem,:]-bottom_left@leading,check_finite=False)
    fine_sol=p@(leading-correction@enriched)
    fine_sol[rem,:]+=enriched
    return coarse_sol,fine_sol

def rel(a,b): return float(np.max(abs(a-b))/np.max(abs(b)))
records={name:[] for name in ("direct","schur","independent_rhs_schur")}
cpu_seconds={name:[] for name in records}
answers={}
for repeat in range(5):
    methods=[("direct",direct),("schur",schur),("independent_rhs_schur",lambda:schur(False))]
    for name,call in methods[repeat%3:]+methods[:repeat%3]:
        cpu=process_time(); t=perf_counter(); answers[name]=call(); delta=perf_counter()-t
        cpu_seconds[name].append(process_time()-cpu)
        records[name].append(delta)
x=answers["schur"][1]
record=dict(shape=list(a.shape),rhs=list(rhs.shape),coarse=len(c),seconds=records,process_cpu_seconds=cpu_seconds,
            same_instance=True,projection_shared_and_untimed=True,
            rhs_projection_disagreement=rel(b_coarse,b_projected),
            relative_fine_solution=rel(x,answers["direct"][1]),
            relative_fine_solution_independent_coarse_rhs=rel(answers["independent_rhs_schur"][1],answers["direct"][1]),
            relative_coarse_solution=rel(answers["schur"][0],answers["direct"][0]),
            per_column_residual=float(np.max(np.linalg.norm(a@x-rhs,axis=0)/np.linalg.norm(rhs,axis=0))))
args.output.write_text(json.dumps(record,indent=2)+"\n")
print(record)
