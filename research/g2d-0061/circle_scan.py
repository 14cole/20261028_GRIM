"""Coverage and gating problem only. Deliberately stop before any fallback or factor."""
import sys,math,json,os
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parent
sys.path.insert(0,sys.argv[1])
from ghost_backend.compressed import hmatrix as h
from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
from ghost_backend.twod import solver
from ghost_backend.execution.options import execution_scope
from ghost_backend.twod.samples import compact_samples
class EndScan(BaseException):pass
n=int(sys.argv[2])
R=.05*math.sqrt((2*math.pi/n)/math.sin(2*math.pi/n))
p=[(R*math.cos(-2*math.pi*i/n),R*math.sin(-2*math.pi*i/n)) for i in range(n)]
lines=['Title: c','Segment: a 3','properties: 3 2 0 1 0']+[' '.join('%.15g'%v for v in (*a,*b)) for a,b in zip(p,p[1:]+p[:1])]+['','IBCS_Resistances:','','Dielectrics:','1 3.4 0 1 0','']
geo=build_geometry_snapshot(*parse_geometry('\n'.join(lines)))
prior=h.HMatrixOperator._validate
h.secrets=__import__('types').SimpleNamespace(randbits=lambda bits:4100500)
def inspect(self):
    ids=self.order[self.sample_rows]
    result=dict(n=self.n,nn=self.oracle.nn,coverage=np.bincount(ids//self.oracle.nn,minlength=2).tolist(),
        norm=self.compression_norm,arm='proxy' if hasattr(self,'nested') else 'stock',passed=True)
    try: prior(self)
    except h.HMatrixRejected as e: result.update(passed=False,message=str(e))
    result.update(physical=self.sampled_row_error,scaled=self.scaled_sampled_row_error)
    print(json.dumps(result),flush=True)
    if not result['passed'] or len(set(result['coverage']))==1 or min(result['coverage'])>0:raise EndScan
h.HMatrixOperator._validate=inspect
try:
    with execution_scope(dict(basis_order=1,mesh_strategy='global',assembly_threads=1,blas_threads=1,factorization='compressed',angle_batch_size=256),limit_blas=True,memory_budget_gib=4.),compact_samples():
        solver.solve_monostatic_rcs_2d(geo,[3.],[0.,37.,90.,180.],geometry_units='meters',material_base_dir=sys.argv[1],strict_quality_gate=True,compute_condition_number=True)
except EndScan:pass
else:raise AssertionError('calibration not reached')
