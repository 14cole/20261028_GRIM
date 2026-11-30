"""One complete fresh-process PEC stress run on a held-out literal polygon."""
import argparse
import json
import os
from pathlib import Path
import resource
import sys
import time

start = time.monotonic()
import numpy as np
p = argparse.ArgumentParser()
p.add_argument('case', choices=['tip','long'])
p.add_argument('method', choices=['ghost','nystrom','stock'])
p.add_argument('resolution', type=int, help='native panels per wavelength for Ghost, order for Nyström')
p.add_argument('depth', type=int)
p.add_argument('--claude', type=Path, default=Path(os.environ.get('CLAUDE_ROOT','../claude')))
p.add_argument('--baseline', type=Path, default=Path(os.environ.get('GRIM_ROOT','../baseline')))
p.add_argument('--output', type=Path, default=Path('results'))
args = p.parse_args()
os.environ['GRIM_ROOT'] = str(args.baseline.resolve())
audits = args.claude.resolve() / 'audits'
survey = audits / 'claude-2026-11-30/methods-survey'
sys.path[:0] = list(map(str,[survey, audits/'claude-2026-11-29/discretization-study/vendor', args.baseline.resolve()/'tools/GHOST']))
v = (np.array([(0,0),(.082,.0016),(.080,.014)]) if args.case=='tip' else np.array([(0,0),(.425,0),(.425,.0187),(0,.0187)])) + np.array([.0132, -.0051])
ghz = 5. if args.case=='tip' else 15.
lam = 299792458/(1e9*ghz)
a = np.arange(0.,360.,2.)
r,d = args.resolution,args.depth
out = args.output / f'{args.case}-{args.method}-{r}-{d}'
out.parent.mkdir(exist_ok=True,parents=True)
rec = dict(case=args.case,method=args.method,resolution=r,depth=d,ghz=ghz,angles=len(a),corners=v.tolist(),threads=1,peak_rss='single-process Linux ru_maxrss MiB')
def geo_text(poly, split):
    lines = ['Title: '+args.case]
    for i,(b,e) in enumerate(zip(poly[::-1],np.roll(poly[::-1],-1,axis=0))):
        if split:
            n = max(2, int(np.ceil(np.linalg.norm(e-b)/lam*r)))
            interior = np.arange(1,n)/n
            end = (.5 ** np.arange(1,d+1))/n
            ts=np.unique(np.r_[0.,end,interior,1-end,1.])
        else: ts=np.array([0.,1.])
        pts = (1-ts)[:,None]*b + ts[:,None]*e
        for j,(s,t) in enumerate(zip(pts,pts[1:])):
            lines += [f'Segment: e{i}_{j}', 'properties: 2 1 0 0 0', ' '.join(f'{x:.17g}' for x in [*s,*t])]
    return '\n'.join(lines+['IBCS_Resistances:','','Dielectrics:',''])
geo = geo_text(v,args.method=='ghost')
if args.method=='stock':
    geo=geo.replace('properties: 2 1 0 0 0','properties: 2 0 0 0 0')
out.with_suffix('.geo').write_text(geo)
fields={}
try:
    if args.method in {'ghost','stock'}:
        from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
        from ghost_backend.execution.options import cpu_allocation_scope
        from ghost_backend.twod.solver import solve_monostatic_rcs_2d, solve_monostatic_rcs_2d_certified
        gr=build_geometry_snapshot(*parse_geometry(geo))
        opts=dict(assembly_threads=1,blas_threads=1,mesh_strategy='global',mesh_grading=False,basis_order=3,factorization='dense',rhs_compression='off',angle_batch_size=256)
        with cpu_allocation_scope(1):
            if args.method=='stock':
                from ghost_backend.runs.setup import two_d_request, DEFAULT_QUALITY
                from ghost_backend.runs.quality import accuracy_target_policy
                request=two_d_request([ghz],a.tolist(),'meters',True,'standard','monostatic',None)
                sol=solve_monostatic_rcs_2d_certified(gr,[ghz],a.tolist(),geometry_units='meters', quality_thresholds=DEFAULT_QUALITY, mesh_convergence_policy=accuracy_target_policy('standard'),solver_method=request['solver_method'],execution_options=dict(request['execution_options'],assembly_threads=1,blas_threads=1))
            else:
                sol=solve_monostatic_rcs_2d(gr,[ghz],a.tolist(),geometry_units='meters',strict_quality_gate=True,execution_options=opts)
        for pol,label in [('TE','VV'),('TM','HH')]:
            fields[pol]=np.array([complex(t['rcs_amp_real'],t['rcs_amp_imag']) for t in sol['co_solved_samples'][label]])
        meta=sol['metadata']
        rec.update(panels=meta['panel_count'],dofs=meta['dense_largest_system'],quality=meta['quality_gate']['passed'],degree=meta['polynomial_degree'])
    else:
        from nystrom_pec import Bodies
        data=Bodies([v],ghz,r,d,0.5)
        rec['dofs']=len(data.z)
        for pol,method in [('TM','cfie'),('TE','chief')]:
            fields[pol],ext,_=data.solve(pol,a,method)
            rec['unaugmented_condition_'+pol]=data.cond
            if pol=='TE': rec['extinction_TE']=float(ext.max())
    np.savez_compressed(out.with_suffix('.npz'),angles=a,**fields)
    rec['ok']=True
except Exception as exc:
    rec.update(ok=False,error=type(exc).__name__+': '+str(exc))
rec.update(wall_internal=time.monotonic()-start, rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024.)
out.with_suffix('.json').write_text(json.dumps(rec,indent=2)+'\n')
print(json.dumps(rec),flush=True)
