"""Independent closed PEC Galerkin input and reference generator."""
import argparse,json,resource,sys,time
from pathlib import Path
import numpy as np
from candidate import ANGLE,polygons

p=argparse.ArgumentParser();p.add_argument('claude',type=Path);p.add_argument('main',type=Path);p.add_argument('case');p.add_argument('frequency',type=float);p.add_argument('perwave',type=int);p.add_argument('depth',type=int)
a=p.parse_args();start=time.monotonic()
base=Path(__file__).resolve().parent/'native'/f'{a.case}_{a.frequency:g}_h{a.perwave}_d{a.depth}'
base.mkdir(parents=True,exist_ok=True)
source=a.claude/'audits/claude-2026-11-30/frontier-review/inputs'/f'{a.case}.geo'
geometry=['Title: independent graded P3 reference']
for i,v in enumerate(polygons(source)):
    geometry += [f'Segment: part{i} 2','properties: 2 1 0 0 0']
    verts=v[::-1]
    for b,e in zip(verts,np.roll(verts,-1,axis=0)):
        m=max(2,int(np.ceil(np.linalg.norm(e-b)*a.perwave*a.frequency*1.e9/299792458.)))
        fine=0.5**np.arange(1,a.depth+1)/m
        breaks=sorted(np.r_[np.linspace(0,1,m+1),fine,1.-fine])
        pts=[b+(e-b)*t for t in breaks]
        for x,y in zip(pts,pts[1:]):
            geometry.append(' '.join(f'{v:.17g}' for v in [*x,*y]))
geometry+='IBCS_Resistances:','','Dielectrics:',''
text='\n'.join(geometry)
(base/'input.geo').write_text(text)
sys.path.insert(0,str(a.main.resolve()/'tools/GHOST'))
from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
from ghost_backend.execution.options import cpu_allocation_scope
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
snap=build_geometry_snapshot(*parse_geometry(text))
record={'input':source.name,'frequency':a.frequency,'h':a.perwave,'depth':a.depth}
try:
    with cpu_allocation_scope(1):
        result=solve_monostatic_rcs_2d(snap,[a.frequency],ANGLE.tolist(),geometry_units='meters',compute_condition_number=True,strict_quality_gate=True,
                execution_options=dict(mesh_strategy='global',basis_order=3,factorization='dense',mesh_grading=False,assembly_threads=1,blas_threads=1,rhs_compression='off',angle_batch_size=256))
    field={'angles':ANGLE}
    for s,l in [('TE','VV'),('TM','HH')]:
        field[s]=[complex(o['rcs_amp_real'],o['rcs_amp_imag']) for o in result['co_solved_samples'][l]]
    np.savez_compressed(base/'fields.npz',**field)
    record.update(ok=True,**{k:result['metadata'].get(k) for k in ('condition_est_max','dense_largest_system','panel_count')})
except ValueError as ex:
    record.update(ok=False,reason=str(ex))
record.update(wall_after_import_s=time.monotonic()-start,peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
(base/'record.json').write_text(json.dumps(record,indent=2)+'\n')
print(base.name,record,flush=True)
