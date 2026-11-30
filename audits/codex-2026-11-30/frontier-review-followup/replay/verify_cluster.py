"""Independent Galerkin reference on all six T2 jobs. Run the native production solver on literal collinear subsegments."""
from pathlib import Path
import argparse,json,os,resource,subprocess,sys,time
import numpy as np
here=Path(__file__).resolve().parent
def mesh(src,ghz,div,layers,ratio):
    maxlen=.299792458/(ghz*div);out=[];active=False
    for line in src.read_text().splitlines():
        words=line.split()
        if line.startswith('properties:'):
            assert words[1]=='2'
            words[2]='1';out.append(' '.join(words));active=True
        elif line.startswith(('IBCS_Resistances:','Dielectrics:','Segment:')):
            active=False;out.append(line)
        elif active and len(words)==4:
            c=np.asarray(words,float);a,b=c[:2],c[2:];N=max(2,int(np.ceil(np.linalg.norm(b-a)/maxlen)))
            t=np.sort(np.r_[np.linspace(0,1,N+1),ratio**np.arange(1,layers+1)/N,1-ratio**np.arange(1,layers+1)/N])
            xy=a+t[:,None]*(b-a);xy[0]=a;xy[-1]=b
            for p,q in zip(xy[:-1],xy[1:]):out.append(' '.join(format(v,'.17g') for v in [*p,*q]))
        else:out.append(line)
    return '\n'.join(out)+'\n'
def solve(args,case,freq,deg,div,layer,ratio):
    sys.path.insert(0,str(args.main.resolve()/'tools/GHOST'))
    from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
    from ghost_backend.execution.options import cpu_allocation_scope
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d
    begin=time.perf_counter(); src=args.survey/'inputs'/f'{case}.geo';stem=args.out/f'{case}-{freq}-p{deg}-n{div}-l{layer}'
    text=mesh(src,freq,div,layer,ratio);stem.with_suffix('.geo').write_text(text)
    r=dict(freq_GHz=freq,case=case,ppw=div,degree=deg,depth=layer,ratio=ratio)
    angles=np.arange(0.,360.,2.)
    try:
        snap=build_geometry_snapshot(*parse_geometry(text))
        with cpu_allocation_scope(1):
            sol=solve_monostatic_rcs_2d(snap,[freq],angles.tolist(),geometry_units='meters',strict_quality_gate=True,compute_condition_number=True,execution_options=dict(basis_order=deg,mesh_strategy='global',mesh_grading=False,rhs_compression='off',factorization='dense',assembly_threads=1,blas_threads=1))
        f={p:np.array([complex(a['rcs_amp_real'],a['rcs_amp_imag']) for a in sol['co_solved_samples'][pol]]) for p,pol in [('TE','VV'),('TM','HH')]}
        np.savez_compressed(stem.with_suffix('.npz'),angles=angles,**f)
        r.update({k:sol['metadata'].get(k) for k in ['panel_count','dense_largest_system','condition_est_max','residual_norm_max']});r['ok']=True
    except ValueError as e:r.update(ok=False,refused=str(e))
    r.update(wall_s=time.perf_counter()-begin,RSS_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
    stem.with_suffix('.json').write_text(json.dumps(r,indent=2)+'\n')
    print(stem.name,r['ok'],r.get('refused',''),round(r['wall_s'],2),flush=True)
def run():
    p=argparse.ArgumentParser();p.add_argument('survey',type=Path);p.add_argument('main',type=Path);p.add_argument('--out',type=Path,default=here/'results/independent');p.add_argument('--worker',nargs=6);p.add_argument('--score',action='store_true')
    a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True)
    if a.worker:
        case,f,d,n,l,r=a.worker;solve(a,case,int(f),int(d),int(n),int(l),float(r));return
    if a.score:
        from score import read,delta
        results={}
        for c,f in [('rep3',5),('uniq3',5),('mix5',5),('near',5),('cluster7',5),('cluster7',10)]:
            stems=[a.out/f'{c}-{f}-p{p}-n{n}-l{l}.npz' for p,n,l in [(2,12,7),(3,10,8),(3,16,11)]]
            arr=[read(x) if x.exists() else None for x in stems];ref=arr[-1];k=f'{c}_{f}';z=a.survey/'results/t2'
            if ref is None:continue
            mref='10_14' if c=='cluster7' else '12_16'
            fr=read(z/f'mono_{k}_{mref}.npz');row=dict(p2_spread=delta(arr[0],ref) if arr[0] else None,p3_spread=delta(arr[1],ref) if arr[1] else None,survey_mono_vs_our=delta(fr,ref),jobs={})
            for method in ('ghost','tmap','group'):
                for target in ('1e-3','1e-4'):
                    path=z/f'{method}_{k}_{target}.npz'
                    if path.exists():
                        with np.load(path) as v:published='TE' in v
                        if published:row['jobs'][f'{method}_{target}']=delta(read(path),ref)
            results[k]=row
        (a.out/'summary.json').write_text(json.dumps(results,indent=2)+'\n');return
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1')
    for c,f in [('rep3',5),('uniq3',5),('mix5',5),('near',5),('cluster7',5),('cluster7',10)]:
        for p,n,l,r in [(2,12,7,.55),(3,10,8,.5),(3,16,11,.54)]:
            cmd=[sys.executable,__file__,str(a.survey),str(a.main),'--out',str(a.out),'--worker',c,*map(str,[f,p,n,l,r])]
            subprocess.run(cmd,env=env,check=True)
    subprocess.run([sys.executable,__file__,str(a.survey),str(a.main),'--out',str(a.out),'--score'],env=env,check=True)
if __name__=='__main__':run()
