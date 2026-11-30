"""Equivalent input encodings, physical corners, and preserved small bends."""
from pathlib import Path
import argparse, json, resource, sys, time
import numpy as np
p=argparse.ArgumentParser()
p.add_argument('checkout',type=Path)
p.add_argument('mode',choices=['one','eight','corners1','corners8','all8','ref1','ref2','bend8','bendref'])
p.add_argument('output',type=Path); p.add_argument('--rep',type=int,default=1)
p.add_argument('--ghz',type=float,default=4.); p.add_argument('--division',type=int)
p.add_argument('--degree',type=int); p.add_argument('--layers',type=int,default=3); a=p.parse_args()
sys.path.insert(0,str(a.checkout.resolve()/'tools/GHOST'))
from ghost_backend.geometry.io import build_geometry_snapshot,parse_geometry
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
from ghost_backend.execution.options import cpu_allocation_scope
out=a.output;out.mkdir(exist_ok=True,parents=True)
verts=np.array([(0,0),(.063,0),(.075,.020),(.047,.040),(.019,.031),(-.009,.013)])
def split(v,m):
    return np.asarray([x+(y-x)*i/m for x,y in zip(v,np.roll(v,-1,axis=0)) for i in range(m)])
original=verts.copy()
ref=a.mode.startswith('ref') or a.mode=='bendref'
if a.mode=='one' or ref and a.mode!='bendref':
    source=verts
elif a.mode in ('eight','all8','corners8','bend8','bendref'):
    source=split(verts,8)
else:
    source=verts
if a.mode.startswith('bend'): source[4,1]+=.00008
n_spec={'one':8,'ref1':40,'ref2':64,'bendref':8}.get(a.mode,1)
if a.division and a.mode in ('one','ref1','ref2'): n_spec=a.division
order=a.degree or (3 if ref else 2)
def classify(s):
    e=np.roll(s,-1,axis=0)-s; unit=e/np.linalg.norm(e,axis=1)[:,None]
    angles=np.rad2deg(np.arccos(np.clip(np.einsum('ij,ij->i',unit,np.roll(unit,1,axis=0)),-1,1)))
    return angles>=10
corners=classify(source)
if a.mode=='all8': corners[:]=True
if a.mode in ['corners1','corners8','all8','bend8']:
    points=[]
    n=(a.division or 8) if a.mode=='corners1' else 1
    for i,(x,y) in enumerate(zip(source,np.roll(source,-1,axis=0))):
        ts=list(np.arange(n)/n)
        if corners[i]:ts.extend([.5**j/n for j in range(1,a.layers+1)])
        if corners[(i+1)%len(corners)]: ts.extend([1-.5**j/n for j in range(1,a.layers+1)])
        points.extend(x+t*(y-x) for t in sorted(set(ts)))
    vertices=np.array(points)
else:vertices=source
cw=vertices[::-1]
geo='\n'.join(['Title: segmentation invariance','Segment: conductor',f'properties: 2 {n_spec} 0 0 0',
               *[' '.join(format(t,'.17g') for t in (*x,*y)) for x,y in zip(cw,np.roll(cw,-1,axis=0))],
               'IBCS_Resistances:','','Dielectrics:',''])
name=f'{a.mode}-r{a.rep}'; fp=out/(name+'.geo');fp.write_text(geo)
ang=np.arange(0,360,2)
start=time.perf_counter()
snap=build_geometry_snapshot(*parse_geometry(fp.read_text()))
with cpu_allocation_scope(1):
 r=solve_monostatic_rcs_2d(snap,[a.ghz],ang.tolist(),geometry_units='meters',strict_quality_gate=True,compute_condition_number=True,
    execution_options=dict(factorization='dense',basis_order=order,mesh_strategy='global',assembly_threads=1,blas_threads=1))
fields={}
for pol,ch in [('TE','VV'),('TM','HH')]:
 rows=r['co_solved_samples'][ch]
 fields[pol]=np.asarray([complex(x['rcs_amp_real'],x['rcs_amp_imag']) for x in rows]); assert len(rows)==180
np.savez_compressed(out/(name+'.npz'),angles=ang,**fields)
elapsed=time.perf_counter()-start
m=r['metadata']
res=dict(ghz=a.ghz,mode=a.mode,repeat=a.rep,order=order,source_vertices=len(source),classified=int(sum(corners)),file_vertices=len(vertices),nominal=n_spec*len(vertices),actual_panels=m['panel_count'],unknowns=m.get('dense_largest_system'),gate=m['quality_gate'],wall=elapsed,peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
(out/(name+'.json')).write_text(json.dumps(res,indent=2,default=str)+'\n')
print(name,res['file_vertices'],res['actual_panels'],round(elapsed,2),res['peak_mib'],flush=True)
