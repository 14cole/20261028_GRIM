import argparse,json,os,resource,sys,time
from pathlib import Path
from traceback import format_exc
import numpy as np
from array_geometry import HERE,literal,parse_literal,refined

def get_fields(result):
    return {p:np.array([complex(row['rcs_amp_real'],row['rcs_amp_imag']) for row in result['co_solved_samples'][ch]]) for p,ch in [('TE','VV'),('TM','HH')]}

def err(a,b):
    return {p:float(np.max(abs(a[p]-b[p]))/np.max(abs(b[p]))) for p in ('TE','TM')}

def run(a):
    start=time.perf_counter()
    f=5.; angles=np.arange(0.,360.,2.)
    src=(HERE/'inputs'/(a.case+'.geo')).read_text()
    rec={'method':a.method,'fixture':a.case,'cpu_affinity':sorted(os.sched_getaffinity(0)),'levels':[]}
    rec['threads']=int(os.environ.get('OPENBLAS_NUM_THREADS','1'))
    arrays={'angles':angles}
    polys=parse_literal(src)
    if a.method in ('maps','maps6','maps_no_reuse','maps_ref'):
        lib=Path(os.environ['CLAUDE_REVIEW']).resolve()
        sys.path[:0]=[str(lib),str(lib.parent/'methods-survey'),str(lib.parent/'precision-review'),
                      str(lib.parents[1]/'claude-2026-11-29/discretization-study/vendor')]
        import tmap
        map_solve=tmap.solve
        if a.method=='maps_no_reuse':
            # Change only the local-map cache key. Geometry, quadrature, levels and coupling agree.
            import inspect
            source=inspect.getsource(map_solve)
            key='key = np.round(p - c, 12).tobytes()'
            assert source.count(key)==1
            altered=source.replace(key,'key = (len(keys), np.round(p - c, 12).tobytes())')
            namespace=dict(vars(tmap))
            exec(compile(altered,str(lib/'tmap.py'),'exec'),namespace)
            map_solve=namespace['solve']
        prev=None
        for level in ([(16,10,11)] if a.method=='maps_ref' else [(8,6,5),(12,8,8),(16,10,11)]):
            flds,info=map_solve(polys,f,*level,angles)
            info['settings']=level
            if prev is not None:info['change']=err(prev,flds)
            rec['levels'].append(info)
            arrays.update({f'level{len(rec["levels"])}_{p}':v for p,v in flds.items()})
            if a.method=='maps_ref':
                arrays.update(flds); rec['published']=True;break
            six_pass=True
            if prev is not None and a.method=='maps6':
                from six_metrics import test
                gates=test(prev,flds)
                info['six_limit_comparison']=gates
                six_pass=all(g['passed'] for g in gates.values())
            if prev is not None and max(info['change'].values())<=.0005 and six_pass:
                arrays.update(flds); rec['published']=True;break
            prev=flds
        else:
            rec.update(published=False,reason='The last field change exceeded half the target.')
    else:
        sys.path.insert(0,str(Path(os.environ['GRIM_ROOT']).resolve()/'tools/GHOST'))
        from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
        from ghost_backend.execution.options import cpu_allocation_scope,efficient_defaults
        from ghost_backend.runs.quality import accuracy_target_policy
        from ghost_backend.twod import solver
        opts={**efficient_defaults(),'assembly_threads':1,'blas_threads':1}
        if a.method in ('shipping','shipping20','standard20'):
            target=.001
            pol=accuracy_target_policy('standard')
            if a.method!='standard20': pol.update(complex_max_limit=target,complex_rms_limit=target/2,rms_limit_db=20*target,
                       max_abs_limit_db=100*target,phase_rms_limit_deg=200*target,phase_max_limit_deg=1000*target)
            rec['policy']=pol
            for ppw in ((32,48,64) if a.method=='shipping' else (20,)):
                t=time.perf_counter()
                text=src if ppw==32 else literal(polys,ppw)
                try:
                    snap=build_geometry_snapshot(*parse_geometry(text))
                    with cpu_allocation_scope(1):
                        r=solver.solve_monostatic_rcs_2d_certified(geometry_snapshot=snap,frequencies_ghz=[f],
                             elevations_deg=angles.tolist(),geometry_units='meters',execution_options=opts,mesh_convergence_policy=pol)
                    arrays.update(get_fields(r))
                    rec['levels'].append({'ppw':ppw,'elapsed':time.perf_counter()-t,'status':'published',**{k:r['metadata'].get(k) for k in ('panel_count','polynomial_degree','mesh_convergence_certified','condition_est_max','dense_largest_system')}})
                    rec['published']=True;break
                except (ValueError,RuntimeError) as ex:
                    rec['levels'].append({'ppw':ppw,'elapsed':time.perf_counter()-t,'refusal':str(ex)})
                    a.out.with_suffix('.attempts.json').write_text(json.dumps(rec['levels'],indent=2)+'\n')
            else: rec['published']=False
        else:
            degree,dens,depth={'ref1':(3,4.5,3),'ref2':(3,7.2,6),'ref3':(3,8.8,9),'ref_p2':(2,13,6)}[a.method]
            text=literal(refined(polys,299792458/(5.e9*dens),depth),0)
            a.out.with_suffix('.geo').write_text(text)
            snap=build_geometry_snapshot(*parse_geometry(text))
            opts.update(basis_order=degree,mesh_strategy='global',mesh_grading=False,factorization='dense',rhs_compression='off')
            with cpu_allocation_scope(1):
                r=solver.solve_monostatic_rcs_2d(snap,[f],angles.tolist(),geometry_units='meters',execution_options=opts,compute_condition_number=True,strict_quality_gate=True)
            arrays.update(get_fields(r));rec['published']=True
            rec['levels'].append(dict(degree=degree,density=dens,depth=depth,**{k:r['metadata'].get(k) for k in ('panel_count','quality_gate','condition_est_max','dense_largest_system')}))
        rec['native_loaded']=sorted({Path(l.split()[-1]).name for l in Path('/proc/self/maps').read_text().splitlines() if 'libghost_' in l and '.so' in l})
    np.savez_compressed(a.out.with_suffix('.npz'),**arrays)
    rec.update(elapsed_job_s=time.perf_counter()-start,cpu_s=time.process_time(),peak_process_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
    return rec

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('case',choices=['repeat20','distinct20']);p.add_argument('method',choices=['maps','maps6','maps_no_reuse','maps_ref','shipping','shipping20','standard20','ref1','ref2','ref3','ref_p2']);p.add_argument('out',type=Path)
    a=p.parse_args();a.out.parent.mkdir(exist_ok=True,parents=True)
    try:rec=run(a)
    except Exception:
        rec=dict(published=False,traceback=format_exc(),peak_process_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
    a.out.with_suffix('.json').write_text(json.dumps(rec,indent=2,default=str)+'\n')
    print(a.case,a.method,rec.get('published'),rec.get('traceback','')[-500:],flush=True)
