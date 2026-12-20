"""Public API benchmark. Real polarizations and real Automatic retry candidates."""
import os,sys,json,time,resource,hashlib
from pathlib import Path
from unittest.mock import patch
G = Path.cwd()
sys.path.insert(0, str(G))
os.environ['GHOST_2D_MIRROR_LU'] = '0'
import numpy as np
from ghost_backend.execution.options import automatic_options
from ghost_backend.twod.samples import compact_samples
from ghost_backend.runs.inputs import load_geometry_snapshot
def setup(name):
    units='meters'
    if name in ('blob3','trap2','kite3'):
        from scripts.benchmark_twod_asymmetric import geometry
        s,d,_,unit=geometry(name)
        return s,d,unit
    if name=='foil':
        path=G/'ghost_backend/airfoil.geo';units='inches'
    elif name.startswith('type'):
        path=G/'ghost_backend/geometry/geometries/material_examples'/(name+'.geo')
    else:path=G/'scripts/benchmark_geometries'/(name+'.geo')
    s,d=load_geometry_snapshot(str(path),{})
    return s,d,units

from ghost_backend.twod import solver
from ghost_backend.execution.options import option
from ghost_backend.linalg import sweep

name = sys.argv[1]
if name not in ('rotated80','bridge60','sheet40','trap2','foil','coat128','coat256'):
    raise ValueError('Unknown control')
operation='check2'

audit=operation.startswith('check')
freq=[1.,.82,1.26,1.1,1.5]
angles=list(range(0,360,15))
size=18
if audit:
    freq=[1.,.82,1.26]
    angles=list(range(361))
if name.startswith('coat'):
    sys.path.insert(0,str(G/'tests'))
    from test_twod_coating_potential import cylinder
    s,d,u=cylinder(int(name[4:])),None,'meters'
else:
    s,d,u=setup(name)
    if name in ('rotated80','bridge60','sheet40'):
        if name=='sheet40':size=14
        for seg in s['segments']:seg['properties'][1]=str(size)
    if name=='trap2':freq=[3.,2.,4.]
    if name=='foil':freq=[.24,.15,.32]
options=dict(automatic_options(3.),mesh_strategy='global',assembly_threads=1,blas_threads=1,angle_batch_size=256)
args=dict(geometry_snapshot=s,frequencies_ghz=freq,elevations_deg=angles,geometry_units=u,material_base_dir=d,compute_condition_number=True,strict_quality_gate=True)
visits=[];fired=[];batches={};errors=[];channel=solver.solve_monostatic_rcs_2d_single_polarization
target=None if operation.endswith('clean') else freq[int(operation[-1])]
def intercept(**kw):
    global key
    f=kw['frequencies_ghz'][0];pol=kw['polarization']
    key=(f,pol)
    visits.append([f,pol,option('factorization')])
    if target==f and pol=='TM' and not fired:
        fired.append(f)
        raise np.linalg.LinAlgError('retry probe before second polarization')
    batches[key]=[]
    return channel(**kw)
solve=sweep.solve
def capture(factor,rhs,*a,**kw):
    value=solve(factor,rhs,*a,**kw)
    if audit:batches[key].append((rhs.copy(),value.copy()))
    return value
def verify(factor,rhs,*a,**kw):
    b,x=todo.pop(0)
    np.testing.assert_allclose(b,rhs,atol=0.,rtol=1e-13)
    physical,eq=factor.backward_errors_by_column(x,rhs,rhs-factor.a@x)
    errors.append([len(b),b.shape[1],float(physical.max()),float(eq.max())])
    return solve(factor,rhs,*a,**kw)
def fields(r):
    assert r['metadata']['quality_gate']['passed']
    assert [(v['frequency_ghz'],v['theta_inc_deg'],v['polarization']) for v in r['samples']]==[(f,x,p) for f in freq for x in angles for p in ('VV','HH')]
    z=np.array([complex(v['rcs_amp_real'],v['rcs_amp_imag']) for v in r['samples']]).reshape(len(freq),len(angles),2)
    assert np.isfinite(z).all()
    return z
with compact_samples(),patch.object(solver,'solve_monostatic_rcs_2d_single_polarization',intercept),patch.object(sweep,'solve',capture):
    start=time.perf_counter()
    result=solver.solve_monostatic_rcs_2d(**args,execution_options=options)
    wall=time.perf_counter()-start
assert bool(fired)==(target is not None)
x=fields(result);m=result['metadata']
r=dict(name=name,operation=operation,frequencies=freq,angles=len(angles),trigger=fired,visits=visits,wall=wall,n=m['dense_largest_system'],peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,gate=m['quality_gate']['passed'],execution=m.get('frequency_execution'),hashes=[hashlib.sha256(z.tobytes()).hexdigest() for z in x])
if audit:
    todo=[v for f in freq for pol in ('TE','TM') for v in batches[f,pol]]
    with compact_samples(),patch.object(sweep,'solve',verify):
        ref=fields(solver.solve_monostatic_rcs_2d(**args,execution_options=dict(options,factorization='dense',rhs_compression='off')))
    assert not todo and sum(v[1] for v in errors)==x.size
    peak=np.abs(ref).max(axis=1,keepdims=True); mask=abs(ref)>=peak*1e-4
    rel=x[mask]/ref[mask]; delta=abs(x-ref)/peak
    r.update(checks=errors,physical=max(z[2] for z in errors),equilibrated=max(z[3] for z in errors),maxfield=float(delta.max()),
        db=float(np.max(abs(20*np.log10(abs(rel))))),phase=float(np.max(abs(np.angle(rel,deg=True)))),
        nulls=int((~mask).sum()),below=float(delta[~mask].max(initial=0)))
    if name.startswith('coat'):
        exact=np.array([-1.4286561839269392-1.047686009112851j,1.3934849794583211+.5407927643847365j])
        r.update(series=np.max(abs(x[0]/exact-1),axis=0).tolist(),series_dense=np.max(abs(ref[0]/exact-1),axis=0).tolist())
    assert len(visits)==8 and fired==[freq[-1]]
    print(json.dumps(r))
    assert max(r['physical'],r['equilibrated'])<=1e-12 and r['maxfield']<=1e-10
