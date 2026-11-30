"""Confirm the public GHOST solver uses the regional combined potentials."""
import argparse,json,resource,sys
from pathlib import Path
from time import perf_counter
import numpy as np
from run import setup,here

p=argparse.ArgumentParser(description=__doc__);p.add_argument('checkout',type=Path)
p.add_argument('shape');p.add_argument('material');p.add_argument('mode');p.add_argument('ratio',type=float)
p.add_argument('--sub',type=int,default=20);p.add_argument('--out',type=Path,default=here/'shipping')
a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True)
sys.path.insert(0,str(a.checkout.resolve()/'tools/GHOST'))
from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
from ghost_backend.execution.options import cpu_allocation_scope
from ghost_backend.twod.formulations import combined_regions
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
raw=combined_regions.couplings
calls=set()
def read_couplings(mesh,layout):
    result=raw(mesh,layout)
    calls.update((int(m),str(r),float(complex(v).real),float(complex(v).imag)) for (m,r),v in result.items())
    return result
combined_regions.couplings=read_couplings
st=perf_counter()
o,c,eps,mu,f=setup(a.shape,a.material,a.mode,a.ratio)
src=['Title: Combined-layer regional Galerkin on closed coating']
for tag,v,ty,n in [('outer',o,3,a.sub),('core',c,4,1 if a.shape=='circle' else a.sub)]:
    src+=['Segment: '+tag,f'properties: {ty} {n} 0 1 0']
    v=v[::-1]
    src+=[' '.join(format(x,'.17g') for x in (*pt,*nxt)) for pt,nxt in zip(v,np.roll(v,-1,axis=0))]
src+=['IBCS_Resistances:','','Dielectrics:',f'1 {eps.real:g} {eps.imag:g} 1.0 0.0','']
geo='\n'.join(src)
snapshot=build_geometry_snapshot(*parse_geometry(geo))
angles=np.arange(0.,360.,2.);key=f'{a.shape}_{a.material}_{a.mode}_{a.ratio:g}'
with cpu_allocation_scope(1):
    r=solve_monostatic_rcs_2d(snapshot,[f],angles.tolist(),geometry_units='meters',strict_quality_gate=True,compute_condition_number=True,
        execution_options=dict(mesh_strategy='global',factorization='dense',basis_order=2,rhs_compression='off',
                               angle_batch_size=128,assembly_threads=1,blas_threads=1))
md=r['metadata'];diag={};fields={}
with np.load(here/'reference'/(key+'.npz')) as ref:
    for pol,ch in [('TE','VV'),('TM','HH')]:
        rows=r['co_solved_samples'][ch]
        assert np.array_equal(angles,[row['theta_inc_deg'] for row in rows])
        fields[pol]=np.array([complex(row['rcs_amp_real'],row['rcs_amp_imag']) for row in rows])
        diag[pol]=dict(error=float(np.max(abs(fields[pol]-ref[pol]))/np.max(abs(ref[pol]))),
                       condition=md['quality_gate']['channels'][ch]['values']['condition_est_max'])
key+=f'_s{a.sub}'
np.savez_compressed(a.out/(key+'.npz'),angles_deg=angles,**fields)
wall=perf_counter()-st
record=dict(wall_s=wall,peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,diagnostics=diag,
            frequency_ghz=f,panels=md['panel_count'],unknowns=md['dense_largest_system'],residual=md['residual_norm_max'],
            gate=md['quality_gate']['passed'],formulation=md.get('formulations'),observed_couplings=sorted(calls))
(a.out/(key+'.geo')).write_text(geo)
(a.out/(key+'.json')).write_text(json.dumps(record,indent=2)+'\n')
print(key,diag,len(calls),flush=True)
