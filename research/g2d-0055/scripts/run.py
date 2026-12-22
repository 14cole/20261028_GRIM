import sys,os,json,time,cProfile,pstats,io
S=os.path.dirname(os.path.abspath(__file__))
sys.path[:0]=[os.environ.get('GHOST_ROOT',S+'/base'),S+'/board']
import numpy as np
from shapes import geometry,FREQ
import unseen as U
from ghost_backend.twod import solver
from ghost_backend.twod.samples import compact_samples
from ghost_backend.execution.options import execution_scope
def call(name,scale,mode,threads=1,fscale=1.,budget=12.,angles=None):
    if name in U.SHAPES:
        from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
        s,folder,units=build_geometry_snapshot(*parse_geometry(U.text(name))),S+'/base','meters'
        FREQ[name]=U.SHAPES[name][0]
    else:s,folder,units=geometry(S+'/base',name)
    for seg in s['segments']:
        k=int(seg['properties'][1])
        if k>0:seg['properties'][1]=str(max(8,round(k*scale)))
    f=(FREQ[name] if name!='foil' else .31*scale)*fscale
    angles=list(np.arange(361.)) if angles is None else angles
    opt=dict(basis_order=1,mesh_strategy='global',assembly_threads=threads,blas_threads=threads,
        factorization=mode,angle_batch_size=256)
    t=time.perf_counter()
    with execution_scope(opt,limit_blas=True,memory_budget_gib=budget),compact_samples():
        r=solver.solve_monostatic_rcs_2d(s,[f],angles,geometry_units=units,material_base_dir=folder,strict_quality_gate=True,compute_condition_number=True)
    w=time.perf_counter()-t
    z=r['samples']
    F=np.array([complex(a['rcs_amp_real'],a['rcs_amp_imag']) for a in z]).reshape(len(angles),2)
    return F,r['metadata'],w
if __name__=='__main__':
    name,scale,mode,th=sys.argv[1],float(sys.argv[2]),sys.argv[3],int(sys.argv[4])
    fs=float(sys.argv[5]) if len(sys.argv)>5 else 1.
    prof=os.environ.get('PROF')
    if prof:p=cProfile.Profile();p.enable()
    F,m,w=call(name,scale,mode,th,fs)
    if prof:
        p.disable();o=io.StringIO();pstats.Stats(p,stream=o).sort_stats('tottime').print_stats(28);print(o.getvalue())
    import resource
    print(json.dumps(dict(name=name,scale=scale,mode=mode,th=th,wall=round(w,2),backend=m['linear_backend'],peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//1024,cond=m['condition_est_max'])))
    json.dump(m,open(S+f'/meta-{name}-{scale}-{mode}-{th}.json','w'),default=str)
    np.save(S+f'/F-{name}-{scale}-{mode}-{th}.npy',F)
