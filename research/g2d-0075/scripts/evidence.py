"""evidence.py SPEC OUT TREE [threads]: ranks, retained bytes, queries and retries of one Compressed request, then a 12 x 12 bistatic reciprocity check."""
import sys;path,out,tree=sys.argv[1:4];threads=int(sys.argv[4]) if len(sys.argv)>4 else 1;sys.argv=['x',path,'compressed','x']
import json,numpy as np
from unittest.mock import patch
from solve import build,request,options,spec,UNITS,solver
from ghost_backend.compressed import hmatrix as H
from ghost_backend.compressed.factor import CompressedFactor as F
from ghost_backend.execution.options import execution_scope
got=[];real=H.HMatrixOperator._evidence
def ev(self,n):real(self,n);got.append({k:self.evidence[k] for k in('unknowns','max_rank','mean_rank','retained_bytes','geometry_queries','geometry_coefficients','near_coefficients','sampled_rows','sampled_row_error','tolerance')})
with patch.object(H.HMatrixOperator,'_evidence',ev):s=build(spec);y,m,_=request(s,spec['ghz'],np.arange(361.),'compressed',threads,8.,spec['degree'],True)
np.save(out+'.npy',y);doc=dict(name=spec['name'],tree=tree,threads=threads,backend=m['linear_backend'],operators=got)
if threads==1:
    a=np.arange(3.,360.,30.);o=(a+180)%360          # receive direction o seen from incidence a; reciprocity swaps incidence i with the reversed observation
    grid=sorted(set(map(float,a))|set(map(float,o)))
    with execution_scope(options('compressed',1,8.,spec['degree']),limit_blas=True):r=solver.solve_bistatic_rcs_2d(s,[spec['ghz']],grid,grid,geometry_units=UNITS['units'],material_base_dir=UNITS['path'],strict_quality_gate=True)
    q=np.array([complex(x['rcs_amp_real'],x['rcs_amp_imag']) for x in r['samples']]);p=np.array([x['polarization'] for x in r['samples']]);n=len(grid);B=np.stack([q[p==c].reshape(n,n) for c in('VV','HH')]);np.save(out+'-b.npy',B)
    doc['bistatic_symmetry']=[float(abs(b-b.T).max()/abs(b).max()) for b in B]
print(json.dumps(doc),file=open(out+'.json','w'))
