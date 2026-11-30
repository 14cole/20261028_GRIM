"""New literal polygon controls for the zero-frequency double-layer quadrature amendment."""
from pathlib import Path
import argparse,json,resource,sys,time
import numpy as np
from kress import Curve,solve
here=Path(__file__).resolve().parent
p=argparse.ArgumentParser(description=__doc__);p.add_argument('shape',choices=['notch','gap'])
p.add_argument('method',choices=['cfie','ghost','standard']);p.add_argument('per_edge',type=int)
p.add_argument('--out',type=Path,default=here/'withheld');p.add_argument('--freq',type=float,default=5.);p.add_argument('--grade',type=int,default=2)
p.add_argument('--laplace',action='store_true');p.add_argument('--cross',type=int,default=1);p.add_argument('--repo',type=Path)
args=p.parse_args();out=args.out;out.mkdir(exist_ok=True,parents=True)
# Same literal hexagonal core and outer contour, 3:1 dielectric contrast; simple shift near the lower face.
outer=.001*np.array([[-56,-37],[43,-37],[62,-15],[57,34],[-31,49],[-61,13]])
core=.001*np.array([[-25,-14],[27,-14],[25,14],[3,16],[3,-1],[-24,20]])
if args.shape=='gap':core+=np.array([.005,-.0226])
eps=3.2-.045j;mu=1.06-.01j
angles=np.arange(0.,360.,2.)
def geom(n):
    lines=['Title: '+args.shape]
    for label,kind,points in [('outer',3,outer),('core',4,core)]:
        points=points[::-1];lines+=['Segment: '+label,f'properties: {kind} {n} 0 1 0']
        for a,b in zip(points,np.roll(points,-1,axis=0)):
            lines.append(' '.join(format(x,'.17g') for x in [*a,*b]))
    return '\n'.join(lines+['IBCS_Resistances:','','Dielectrics:',f'1 {eps.real} {eps.imag} {mu.real} {mu.imag}',''])
def poly(points,m,g):
    delta=np.roll(points,-1,axis=0)-points
    h=np.linalg.norm(delta,axis=1);q=(np.arange(m)+.5)/m
    a=q**g;b=(1-q)**g;u=a/(a+b)
    speed=g*(q*(1-q))**(g-1)/(a+b)**2*len(points)/(2*np.pi)
    xy=(points[:,None,:]+u[None,:,None]*delta[:,None,:]).reshape(-1,2)
    nrm=np.column_stack((delta[:,1],-delta[:,0]))/h[:,None]
    return Curve(xy,np.repeat(nrm,m,axis=0),(h[:,None]*speed).ravel(),np.zeros(len(xy)))
def read_points(path):
    val=[]
    for s in path.read_text().splitlines():
        if s.startswith('IBCS'):break
        if s.startswith('Segment:'):val.append([])
        elif val and s.strip() and not s.startswith('properties:'):
            val[-1].append([float(v) for v in s.split()[:2]])
    return [np.array(z)[::-1] for z in val]
if args.method!='cfie':
    sys.path.insert(0,str(args.repo.resolve()/'tools/GHOST'))
    from ghost_backend.io.solver_export import export_solver_result
    from ghost_backend.runs.inputs import load_geometry_snapshot
    from ghost_backend.runs.setup import DEFAULT_QUALITY,two_d_request
    from ghost_backend.runs.quality import accuracy_target_policy
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d,solve_monostatic_rcs_2d_certified
    from ghost_backend.execution.options import cpu_allocation_scope
sub=args.per_edge if args.method=='ghost' else 0
path=out/f'{args.shape}-N{sub}.geo'
if not path.exists():path.write_text(geom(sub))
assert path.read_text()==geom(sub)
s=time.perf_counter();name=f'{args.shape}-{args.method}-{args.freq:g}-{args.per_edge}'
if args.method=='cfie':
    name+=f'-g{args.grade}-x{args.cross}'+('-lap' if args.laplace else '')
    o,c=read_points(path)
    topo=[poly(a,args.per_edge,args.grade) for a in (o,c)]
    fine=[poly(a,args.per_edge*args.cross,args.grade) for a in (o,c)] if args.cross>1 else [None,None]
    fields,diag=solve(*topo,args.freq*1e9,eps,mu,angles,*fine,laplace=args.laplace)
else:
    snap,base=load_geometry_snapshot(str(path),{})
    request=two_d_request([args.freq],angles,'meters',args.method=='standard','standard','monostatic',None)
    opts=dict(request['execution_options'],assembly_threads=1,blas_threads=1)
    kwargs=dict(geometry_units='meters',material_base_dir=base,quality_thresholds=DEFAULT_QUALITY,solver_method=request['solver_method'],execution_options=opts)
    if args.method=='standard':
        call=solve_monostatic_rcs_2d_certified;kwargs['mesh_convergence_policy']=accuracy_target_policy('standard')
    else:
        call=solve_monostatic_rcs_2d;opts.update(factorization='dense',basis_order=3,mesh_strategy='global',mesh_grading=True)
    try:
        with cpu_allocation_scope(1):r=call(snap,[args.freq],angles.tolist(),**kwargs)
    except ValueError as ex:
        (out/(name+'.json')).write_text(json.dumps(dict(refusal=str(ex),seconds=time.perf_counter()-s),indent=2)+'\n')
        print(name,'refused',str(ex),flush=True);sys.exit()
    export_solver_result(r,str(out/(name+'.grim')),source_path=path.name)
    with np.load(out/(name+'.grim')) as z:
        assert z['polarizations'].tolist()==['VV','HH'] and np.array_equal(z['azimuths'],angles)
        fields={p:z['rcs_complex'][:,0,0,j] for j,p in enumerate(('TE','TM'))}
    m=r['metadata'];diag={p:dict(unknowns=m['dense_largest_system'],panels=m['panel_count'],basis=m['polynomial_degree'],
                quality=m['quality_gate']['passed'],mesh=m.get('mesh_convergence_certified',False)) for p in ('TE','TM')}
np.savez_compressed(out/(name+'.npz'),angles_deg=angles,**fields)
stats=dict(shape=args.shape,method=args.method,per_edge=args.per_edge,frequency_ghz=args.freq,grade=args.grade,laplace=args.laplace,cross=args.cross,
           wall_s=time.perf_counter()-s,peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,diag=diag)
(out/(name+'.json')).write_text(json.dumps(stats,indent=2)+'\n')
print(name,round(stats['wall_s'],2),stats['diag']['TE']['unknowns'],flush=True)
