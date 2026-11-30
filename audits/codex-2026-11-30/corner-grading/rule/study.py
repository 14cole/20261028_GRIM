"""Independent closed PEC wedge fixture and one fresh two-polarization GHOST run."""
from pathlib import Path
import argparse, hashlib, json, resource, sys, time
import numpy as np

ROOT = Path(__file__).resolve().parent

def proposed_levels(nu, order, panel_over_lambda, target, ratio):
    modes=np.arange(order)
    gram=1./(2 + modes[:,None]+modes[None,:])
    rhs=nu/(nu+modes+1)
    relative_energy=max(0,1-rhs@np.linalg.solve(gram,rhs)/(nu/2))
    for count in range(4):
        if relative_energy*(panel_over_lambda*ratio**count)**(2*nu) <= target:return count
    return 4


def geometry(angle, cutoff, ratio, layers, selection, extra, freq, order=2, target=None):
    phi=np.deg2rad(angle/2)
    vertices=np.array([(0.,0.),(.06*np.cos(phi),.06*np.sin(phi)),(.11,.004),(.06*np.cos(phi),-.06*np.sin(phi))])
    previous=np.roll(vertices,1,axis=0)-vertices
    following=np.roll(vertices,-1,axis=0)-vertices
    alpha=np.rad2deg(np.arccos(np.sum(previous*following,axis=1)/np.linalg.norm(previous,axis=1)/np.linalg.norm(following,axis=1)))
    assert abs(alpha[0]-angle)<1e-10
    assert np.sum(vertices[:,0]*np.roll(vertices[:,1],-1)-vertices[:,1]*np.roll(vertices[:,0],-1))<0
    split=[];minimum=[];counts=[];layer_pairs=[]
    for i,(x,y) in enumerate(zip(vertices,np.roll(vertices,-1,axis=0))):
        length=np.linalg.norm(y-x)
        # Local endpoint intervals start one ordinary panel from the true vertex.
        base=max(2,int(np.ceil(length/(299792458./(freq*1e9)/cutoff))))
        fractions=np.arange(base+1,dtype=float)/base
        left=layers if selection in ('all','equal') or (selection=='tip' and i==0) else 0
        right=layers if selection in ('all','equal') or (selection=='tip' and (i+1)%4==0) else 0
        if selection=='predict':
            h=length/base/(299792458./(freq*1e9))
            left=proposed_levels(180/(360-alpha[i]),order,h,target,ratio)
            right=proposed_levels(180/(360-alpha[(i+1)%4]),order,h,target,ratio)
        layer_pairs.append([left,right])
        if selection=='equal': fractions=np.linspace(0.,1.,base+left+right+extra+1)
        else:
            fractions=np.unique(np.r_[fractions,ratio**np.arange(1,left+1)/base,1-ratio**np.arange(1,right+1)/base])
        counts.append(len(fractions)-1)
        points=x+fractions[:,None]*(y-x);points[0]=x;points[-1]=y
        split.extend((a,b) for a,b in zip(points,points[1:]))
        minimum.extend(np.diff(fractions)*length)
    return split,vertices,dict(shape_angles_deg=alpha.tolist(),lambda_local=(180/(360-alpha)).tolist(),
        input_edge_panel_counts=counts,explicit_layer_counts=layer_pairs,input_max_min_panel=float(max(minimum)/min(minimum)),min_length=float(min(minimum)))

def run():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('checkout',type=Path);p.add_argument('angle',type=int);p.add_argument('order',type=int)
    p.add_argument('label');p.add_argument('--cutoff',type=int,default=8);p.add_argument('--ratio',type=float,default=.45)
    p.add_argument('--layers',type=int,default=2);p.add_argument('--selection',choices=['all','tip','equal','uniform','predict'],default='all')
    p.add_argument('--target',type=float,default=None);p.add_argument('--no-native-grading',action='store_true');p.add_argument('--ref',type=int,default=0);p.add_argument('--freq',type=float,default=4.2)
    a=p.parse_args()
    sys.path.insert(0,str(a.checkout.resolve()/'tools/GHOST'))
    from ghost_backend.execution.options import cpu_allocation_scope
    from ghost_backend.geometry.io import build_geometry_snapshot,parse_geometry
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d
    from ghost_backend.io.solver_export import export_solver_result
    results=ROOT/'results';results.mkdir(exist_ok=True)
    geos=ROOT/'fixtures';geos.mkdir(exist_ok=True)
    name=f'w{a.angle}_{a.freq:g}_p{a.order}_{a.label}'
    fields=results/(name+'.grim')
    options=dict(factorization='dense',basis_order=a.order,mesh_strategy='global',assembly_threads=1,blas_threads=1,rhs_compression='off',angle_batch_size=180)
    if a.no_native_grading: options['mesh_grading']=False
    clock=time.perf_counter()
    lines,verts,details=geometry(a.angle,a.cutoff,a.ratio,a.layers,a.selection,0,a.freq,a.order,a.target)
    n=1
    if a.ref:
        lines=list(zip(verts,np.roll(verts,-1,axis=0)));n=a.ref
        details['input_edge_panel_counts']=[n]*4
        lens=np.linalg.norm(np.roll(verts,-1,axis=0)-verts,axis=1)
        details['input_max_min_panel']=float(lens.max()/lens.min());details['min_length']=float(lens.min()/n)
    text=[f'Title: independent wedge {name}','Segment: PEC','properties: 2 %d 0 0 0'%n]
    text+=[' '.join(f'{v:.17g}' for v in (*x,*y)) for x,y in lines]
    text+=['IBCS_Resistances:','','Dielectrics:','']
    geo=geos/(name+'.geo');geo.write_text('\n'.join(text));start=time.perf_counter();cpu0=time.process_time()
    snap=build_geometry_snapshot(*parse_geometry(geo.read_text()))
    opts=dict(policy_target=a.target,native_grading=not a.no_native_grading,angle=a.angle,order=a.order,label=a.label,ratio=a.ratio,levels=a.layers,selection=a.selection,ppw=a.cutoff,reference_subdiv=a.ref,frequency_ghz=a.freq,**details)
    try:
        with cpu_allocation_scope(1):
            res=solve_monostatic_rcs_2d(snap,[a.freq],list(range(0,360,2)),geometry_units='meters',
                   strict_quality_gate=True,compute_condition_number=True,execution_options=options)
        export_solver_result(res,str(fields),source_path=geo.name)
        elapsed=time.perf_counter()-start
        meta=res['metadata']
        with np.load(fields,allow_pickle=False) as frame:
            assert list(frame['polarizations'])==['VV','HH'] and np.array_equal(frame['azimuths'],np.arange(0,360,2))
            assert np.isfinite(frame['rcs_complex']).all()
        cond={k:v for k,v in meta.items() if ('cond' in k or k in ('panel_count','dense_largest_system','quality_gate','mesh_strategy_used'))}
        opts.update(status='pass',seconds=elapsed,metadata=cond)
    except Exception as e:
        opts.update(status='error',error=str(e),seconds=time.perf_counter()-start)
    opts['cpu_seconds_through_export_and_validation']=time.process_time()-cpu0
    opts['fresh_peak_mib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
    opts['geometry_sha256']=hashlib.sha256(geo.read_bytes()).hexdigest()
    (results/(name+'.json')).write_text(json.dumps(opts,indent=2,default=str)+'\n')
    print(name,opts['status'],round(opts['seconds'],3),opts.get('metadata',{}).get('panel_count'),round(opts['fresh_peak_mib'],1),opts.get('error','')[:120],flush=True)

if __name__=='__main__':run()
