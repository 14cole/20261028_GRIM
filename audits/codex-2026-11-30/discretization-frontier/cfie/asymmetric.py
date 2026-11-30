"""A rotated, offset pair of ellipses and explicit polygonal versions of that input."""
import argparse,json,resource,sys,time
from pathlib import Path
import numpy as np
from kress import Curve,solve

here=Path(__file__).resolve().parent
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('method',choices=['smooth','literal','ship','standard']);p.add_argument('num',type=int)
p.add_argument('degree',type=int,nargs='?',default=1,help='literal collocation points per edge or shipping polynomial order')
p.add_argument('--laplace',action='store_true');p.add_argument('--subdivide',type=int,default=1);p.add_argument('--repo',type=Path);args=p.parse_args()
dest=here/'asymmetric';dest.mkdir(exist_ok=True)
spec=[(.06,.04,.17,np.array([.005,.003])),(.026,.014,.83,np.array([-.005,-.002]))]
eps=3.1-.06j;mu=1.2-.02j;freq=5e9
angle=np.arange(0.,360.,2.)
def param(n,desc,offset=.5):
    a,b,rot,center=desc
    t=2*np.pi*(np.arange(n)+offset)/n
    rot=np.array([[np.cos(rot),-np.sin(rot)],[np.sin(rot),np.cos(rot)]])
    xy=np.column_stack((a*np.cos(t),b*np.sin(t)))@rot.T+center
    v=np.column_stack((-a*np.sin(t),b*np.cos(t)))@rot.T
    s=np.linalg.norm(v,axis=1)
    nrm=np.column_stack((v[:,1],-v[:,0]))/s[:,None]
    return Curve(xy,nrm,s,a*b/s**3)

def polygon(points,order):
    n=len(points)
    v=np.roll(points,-1,axis=0)-points
    h=np.linalg.norm(v,axis=1)
    q=(np.arange(order)+.5)/order
    z=(points[:,None,:]+q[None,:,None]*v[:,None,:]).reshape(-1,2)
    normals=np.column_stack((v[:,1],-v[:,0]))/h[:,None]
    return Curve(z,np.repeat(normals,order,axis=0),np.repeat(h*n/(2*np.pi),order),np.zeros(len(z)))

def geo_spec(points):
    lines=['Title: asymmetric two-loop unknown-medium reference']
    for label,kind,poly in zip(('outer','core'),(3,4),points):
        poly=poly[::-1]
        lines+=['Segment: '+label,f'properties: {kind} {(2 if len(poly)<64 else 1)*args.subdivide} 0 1 0']
        for a,b in zip(poly,np.roll(poly,-1,axis=0)):
            lines.append(' '.join(format(x,'.17g') for x in [*a,*b]))
    return '\n'.join(lines+['IBCS_Resistances:','','Dielectrics:',f'1 {eps.real} {eps.imag} {mu.real} {mu.imag}',''])

if args.method in ('ship','standard'):
    sys.path.insert(0,str(args.repo.resolve()/'tools/GHOST'))
    from ghost_backend.io.solver_export import export_solver_result
    from ghost_backend.runs.inputs import load_geometry_snapshot
    from ghost_backend.runs.setup import DEFAULT_QUALITY,two_d_request
    from ghost_backend.runs.quality import accuracy_target_policy
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d,solve_monostatic_rcs_2d_certified
    from ghost_backend.execution.options import cpu_allocation_scope

name=f'{args.method}-{args.num}-{args.degree}'+('-laplace' if args.laplace else '')
# Record fixture-generator time separately; either solver reads the stored geometry/control points.
points=[param(args.num,d,offset=0.).xy for d in spec]
extra=f'-sub{args.subdivide}' if args.subdivide>1 else ''
name+=extra
path=dest/f'inscribed-{args.num}{extra}.geo'
literal=geo_spec(points)
if not path.exists():path.write_text(literal)
if path.read_text()!=literal:raise ValueError("Fixture differs")
started=time.perf_counter()
if args.method=='smooth':
    outer,core=(param(args.num,d) for d in spec)
    fields,diag=solve(outer,core,freq,eps,mu,angle,laplace=args.laplace)
elif args.method=='literal':
    # Only the two closed CCW polygon boundaries from the same stored input go into this solve.
    contours=[]
    current=None
    for line in path.read_text().splitlines():
        if line.startswith('Segment:'):
            current=[];contours.append(current)
        elif line.startswith('IBCS_'):break
        elif line and current is not None and not line.startswith('properties:'):
            current.append([float(x) for x in line.split()[:2]])
    outer,core=(polygon(np.array(loop)[::-1],args.degree) for loop in contours)
    fields,diag=solve(outer,core,freq,eps,mu,angle,laplace=args.laplace)
else:
    snapshot,base=load_geometry_snapshot(str(path),{})
    request=two_d_request([freq*1e-9],angle.tolist(),'meters',args.method=='standard','standard','monostatic',None)
    opt=dict(request['execution_options'],assembly_threads=1,blas_threads=1)
    kwargs=dict(geometry_units='meters',material_base_dir=base,quality_thresholds=DEFAULT_QUALITY,
                execution_options=opt,solver_method=request['solver_method'])
    if args.method=='ship':
        opt.update(factorization='dense',mesh_strategy='global',basis_order=args.degree,mesh_grading=False)
        call=solve_monostatic_rcs_2d
    else:
        call=solve_monostatic_rcs_2d_certified;kwargs['mesh_convergence_policy']=accuracy_target_policy('standard')
    with cpu_allocation_scope(1):
        r=call(snapshot,[freq*1e-9],angle.tolist(),**kwargs)
    export_solver_result(r,str(dest/(name+'.grim')),source_path=path.name)
    m=r['metadata']
    diag={p:{'unknowns':m['dense_largest_system'],'panels':m['panel_count'],'basis':m['polynomial_degree'],
             'quality':m['quality_gate']['passed'],'mesh':m.get('mesh_convergence_certified',False)} for p in ('TE','TM')}
    with np.load(dest/(name+'.grim')) as z:
        assert np.array_equal(z['azimuths'],angle) and np.array_equal(z['polarizations'],['VV','HH'])
        fields={p:z['rcs_complex'][:,0,0,i] for i,p in enumerate(['TE','TM'])}
np.savez_compressed(dest/(name+'.npz'),angles_deg=angle,**fields)
stats=dict(method=args.method,n=args.num,degree=args.degree,eps=[eps.real,eps.imag],mu=[mu.real,mu.imag],freq_hz=freq,
           wall_s=time.perf_counter()-started,peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,diag=diag)
(dest/(name+'.json')).write_text(json.dumps(stats,indent=2)+'\n')
print(name,round(stats['wall_s'],3),stats['peak_mib'],diag['TE']['unknowns'],flush=True)
