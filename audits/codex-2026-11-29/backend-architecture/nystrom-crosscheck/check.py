"""Independent native reference refinement and literal slot-polygon checks."""
import argparse
import json
import sys
from pathlib import Path
from time import perf_counter
import numpy as np
from scipy.linalg import lu_factor, lu_solve

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("checkout", type=Path)
p.add_argument("evidence", type=Path)
p.add_argument("out", type=Path)
args = p.parse_args()
args.out.mkdir(parents=True,exist_ok=False)
sys.path.insert(0,str(args.checkout.resolve()/'tools/GHOST'))
sys.path.insert(0,str(args.evidence.resolve()))
from ghost_backend.execution.options import execution_scope, cpu_allocation_scope
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_single_polarization
from panelized import panel_operators

base = (args.evidence/"slot_p128.geo").read_text()
fine = base.replace("properties: 2 128 0 0 0", "properties: 2 256 0 0 0")
assert fine != base
theta = np.arange(360,dtype=float)
k = 2*np.pi*4e9/299792458.
d = np.column_stack((np.cos(np.deg2rad(theta)),np.sin(np.deg2rad(theta))))
vertices_cw = np.loadtxt(base.splitlines()[3:12])[:,:2]
vertices_ccw = vertices_cw[::-1].copy()
area = np.sum(vertices_cw[:,0]*np.roll(vertices_cw[:,1],-1)-vertices_cw[:,1]*np.roll(vertices_cw[:,0],-1))*.5
assert area < 0
opts = dict(assembly_threads=1,blas_threads=1,mesh_strategy='global',basis_order=1,
            factorization='dense',rhs_compression='off',angle_batch_size=128)
def solve_ghost(txt, angles):
    s = build_geometry_snapshot(*parse_geometry(txt))
    with cpu_allocation_scope(1), execution_scope(opts):
        r=solve_monostatic_rcs_2d_single_polarization(s,[4.],angles.tolist(),'TM',
              geometry_units='meters',compute_condition_number=True,strict_quality_gate=True)
    assert r['metadata']['quality_gate']['passed']
    assert len(r['samples'])==len(angles)
    f=np.array([complex(v['rcs_amp_real'],v['rcs_amp_imag']) for v in r['samples']])
    sig=np.array([v['rcs_linear'] for v in r['samples']])
    assert np.allclose(abs(f)**2/(4*k),sig,rtol=1e-12)
    return f,r['metadata']['panel_count']

def err(test,truth):
    return float(np.max(np.abs(test-truth))/np.max(np.abs(truth)))

with np.load(args.evidence/'sharp_fields.npz') as src:
    native128=src['ghost_128']; native64=src['ghost_64']
    archived={int(n):src[f'p6d{n}q24'] for n in range(5,9)}
t=perf_counter()
new, panels=solve_ghost(fine,theta)
wall=perf_counter()-t
output=dict(native_sub256_panels=panels,native_sub256_wall_s=wall,
            coarse64_vs_128=err(native64,native128),coarse128_vs_fresh256=err(native128,new),
            archived_nystrom_vs_256={depth:err(a,new) for depth,a in archived.items()})
def compute(v, angd, depth=9):
    A,z,w,normal=panel_operators(v,k,6,depth,24)
    inc=np.exp(1j*k*z@angd.T)
    X=lu_solve(lu_factor(A),-inc)
    field=np.sum(-w[:,None]*(1j*k*inc*(1+normal@angd.T))*X,axis=0)
    return field, len(A)
nyst,n=compute(vertices_ccw,d)
output['nystrom_depth9_n']=n
output['nystrom_depth9_vs_native256']=err(nyst,new)
output['nystrom_depth9_vs_native128']=err(nyst,native128)
output['nystrom_depth9_vs_depth8']=err(archived[8],nyst)
# Positive and negative phase controls are sensitive to monostatic convention.
# Test both actual implementations on a 2-D translation; no symmetry assumptions.
shift=np.array([.0123,-.0071])
sample=theta[::20]
ds=d[::20]
phase=np.exp(2j*k*ds@shift)
a=compute(vertices_ccw,ds,depth=3)[0]
b=compute(vertices_ccw+shift,ds,depth=3)[0]
output['ny_translation_correct']=err(b,a*phase)
output['ny_translation_wrong_sign']=err(b,a/phase)
subs=base.replace('properties: 2 128 0 0 0','properties: 2 8 0 0 0')
lines=subs.splitlines()
translated=lines[:3]+[' '.join(f'{c:.17g}' for c in (np.asarray([float(i) for i in line.split()]).reshape(2,2)+shift).ravel()) for line in lines[3:12]]+lines[12:]
a,_=solve_ghost(subs,sample)
b,_=solve_ghost('\n'.join(translated)+'\n',sample)
output['ghost_translation_correct']=err(b,a*phase)
output['ghost_translation_wrong_sign']=err(b,a/phase)
np.savez_compressed(args.out/'fields.npz',angle=theta,native256=new,nystrom_depth9=nyst,translation_angles=sample,phase=phase,ghost=a,ghost_shifted=b)
(args.out/'results.json').write_text(json.dumps(output,indent=2)+'\n')
print(json.dumps(output),flush=True)
