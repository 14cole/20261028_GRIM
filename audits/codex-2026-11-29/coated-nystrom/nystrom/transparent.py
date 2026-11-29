"""Control with an electromagnetically transparent interface around a PEC polygon."""
import argparse
import json
import sys
from pathlib import Path
import numpy as np
from coated import solve

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('study',type=Path)
p.add_argument('checkout',type=Path)
p.add_argument('--output',type=Path,default=Path(__file__).resolve().parent)
args=p.parse_args()
sys.path.insert(0,str((args.checkout/'tools/GHOST').resolve()))
from ghost_backend.geometry.io import build_geometry_snapshot,parse_geometry
from ghost_backend.execution.options import cpu_allocation_scope,execution_scope
from ghost_backend.twod import solver

cfg=json.loads((args.study/'fixtures/asymmetric.json').read_text())
outer,core=map(np.array,(cfg['outer_ccw'],cfg['core_ccw']))
a=np.array(cfg['angles_deg']); freq=cfg['frequency_ghz']
opts=dict(mesh_strategy='global',basis_order=1,assembly_threads=1,blas_threads=1,
          factorization='dense',rhs_compression='off',angle_batch_size=128)
fields={'angles_deg':a};meta={}
for sub in (32,64):
    cw=core[::-1]
    lines=['Title: Only PEC core from asymmetric fixture','Segment: PEC',f'properties: 2 {sub} 0 0 0']
    lines+=[' '.join(f'{v:.17g}' for v in (*pt,*qt)) for pt,qt in zip(cw,np.roll(cw,-1,axis=0))]
    geo='\n'.join(lines+['IBCS_Resistances:','','Dielectrics:',''])
    (args.output/f'bare_core_s{sub}.geo').write_text(geo)
    snap=build_geometry_snapshot(*parse_geometry(geo))
    for pol in ['TM','TE']:
        with cpu_allocation_scope(1),execution_scope(opts):
            g=solver.solve_monostatic_rcs_2d_single_polarization(snap,[freq],a.tolist(),pol,geometry_units='meters',
                compute_condition_number=True,strict_quality_gate=True)
        assert g['metadata']['quality_gate']['passed']
        fields[f'ghost_{sub}_{pol}']=np.array([complex(s['rcs_amp_real'],s['rcs_amp_imag']) for s in g['samples']])
        meta[f'ghost_{sub}_{pol}']={'panels':g['metadata']['panel_count']}
rel=lambda x,r:float(np.max(abs(x-r))/max(abs(r)))
for pol in ['TM','TE']:
    meta[f'ghost_64_{pol}']['last_refinement']=rel(fields[f'ghost_32_{pol}'],fields[f'ghost_64_{pol}'])
for label,o in [('supplied',outer),('expanded',np.mean(outer,axis=0)+1.36*(outer-np.mean(outer,axis=0)))]:
    for depth in [1,3]:
        res=solve(o,core,freq,1,1,a,order=6,depth=depth)
        for pol,b in res['fields'].items():
            key=f'{label}_d{depth}_{pol}';fields[key]=b
            meta[key]=dict(error_against_bare_pec=rel(b,fields[f'ghost_64_{pol}']),**res['diagnostics'][pol])
for pol in ['TM','TE']:
    meta[f'outer_shape_effect_{pol}']=rel(fields[f'supplied_d3_{pol}'],fields[f'expanded_d3_{pol}'])
(args.output/'transparent.json').write_text(json.dumps(meta,indent=2))
np.savez_compressed(args.output/'transparent_fields.npz',**fields)
