"""Use the unmodified GHOST backend on exactly the stored literal input geometry."""
import argparse
import hashlib
import json
import resource
import sys
from pathlib import Path
from time import perf_counter
import numpy as np

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('checkout',type=Path)
p.add_argument('fixtures',type=Path)
p.add_argument('out',type=Path)
p.add_argument('name',choices=['regular32','asymmetric','near_gap'])
p.add_argument('subdivisions',type=int)
p.add_argument('--order',type=int,default=1)
args=p.parse_args()
args.out.mkdir(exist_ok=True,parents=True)
sys.path.insert(0,str(args.checkout.resolve()/'tools/GHOST'))
from ghost_backend.execution.options import cpu_allocation_scope
from ghost_backend.geometry.io import build_geometry_snapshot,parse_geometry
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
s=args.subdivisions
name=args.name
key=f'{name}_s{s}'+('' if args.order==1 else f'_p{args.order}')
cfg=json.loads((args.fixtures/(name+'.json')).read_text())
source=(args.fixtures/(name+'.geo')).read_text()
assert source.count(' 1 0 1 0\n')==2
source=source.replace(' 1 0 1 0\n',f' {s} 0 1 0\n')
opts=dict(factorization='dense',basis_order=args.order,mesh_strategy='global',assembly_threads=1,blas_threads=1,
          rhs_compression='off',angle_batch_size=64)
t=perf_counter()
snap=build_geometry_snapshot(*parse_geometry(source))
assert [int(v['seg_type']) for v in snap['segments']]==[3,4]
for seg,tag in zip(snap['segments'],['outer_ccw','core_ccw']):
    pairs=seg['point_pairs']
    start=np.array([(v['x1'],v['y1']) for v in pairs])
    stop=np.array([(v['x2'],v['y2']) for v in pairs])
    assert np.array_equal(start[::-1],np.array(cfg[tag]))
    assert np.array_equal(np.roll(start,-1,axis=0),stop)
tparse=perf_counter()-t
with cpu_allocation_scope(1):
    result=solve_monostatic_rcs_2d(snap,[cfg['frequency_ghz']],cfg['angles_deg'],
                                   geometry_units='meters',strict_quality_gate=True,
                                   compute_condition_number=True,execution_options=opts)
elapsed=perf_counter()-t
meta=result['metadata']
assert meta['quality_gate']['passed']
arrays={'angles_deg':np.array(cfg['angles_deg'])}
columns=None
norm=4*(2*np.pi*cfg['frequency_ghz']*1e9/299792458.)
for pol,ch in [('TE','VV'),('TM','HH')]:
    data=result['co_solved_samples'][ch]
    assert len(data)==len(cfg['angles_deg'])
    cols=list(k for k,v in data[0].items() if isinstance(v,(float,int,np.number)))
    if columns is None: columns=cols
    assert columns==cols
    vals=np.array([[v[k] for k in cols] for v in data])
    arrays['table_'+ch]=vals
    amps=np.array([complex(v['rcs_amp_real'],v['rcs_amp_imag']) for v in data])
    assert np.allclose(abs(amps)**2/norm,[v['rcs_linear'] for v in data],rtol=2e-13,atol=1e-22)
    arrays[pol]=amps
np.savez_compressed(args.out/(key+'.npz'),**arrays)
selected={k:v for k,v in meta.items()
          if any(part in k for part in ('cond','quality','polariz','formulation','panel_count','dense_largest',
                                       'mesh_strategy','basis_order','thin_layer','units','region'))}
record=dict(case=name,subdivisions_per_input_edge=s,requested_basis_order=args.order,seconds=elapsed,
            parse_seconds=tparse,peak_rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
            actual_panels=meta['panel_count'],unknowns=meta['dense_largest_system'],
            metadata=selected,shape_sha256=hashlib.sha256(source.encode()).hexdigest(),table_columns=columns,
            solver_options=opts,shared_libs=sorted({Path(q.split()[-1]).name for q in open('/proc/self/maps') if 'libghost' in q}))
(args.out/(key+'.json')).write_text(json.dumps(record,indent=2,default=str)+'\n')
print(key,'s',round(elapsed,3),'panels',meta['panel_count'],'unknowns',meta['dense_largest_system'],flush=True)
