"""Run one real GHOST request per process. Import paths select a pinned checkout."""
import os, sys, hashlib, json, tempfile, time, threading, resource, warnings
from pathlib import Path
from functools import partial
import numpy as np
from ghost_backend.execution import frequency_sweep as fs
from ghost_backend.execution.options import automatic_options, execution_scope
from ghost_backend.execution.recovery import RecoveryRun
from ghost_backend.twod import solver
from shapes import geometry
ROOT=Path(fs.__file__).resolve().parents[2]
def probe(case, callback, workers=2, style='mono', side=12, hz=2):
    start=time.perf_counter()
    opts=dict(automatic_options(4.),mesh_strategy='global',basis_order=1,assembly_threads=1,blas_threads=1)
    frequencies=[.35,.53,.28,.44,.31,.48,.33,.37][:hz]
    solve=solver.solve_monostatic_rcs_2d
    if style=='bor':
        from ghost_backend.runs.inputs import load_geometry_snapshot
        from ghost_backend.bor import dispatch,options
        geo,folder=load_geometry_snapshot(str(ROOT/'ghost_backend/geometry/geometries/BOR/pec_cylinder_r4_h10_in.geo'),{})
        solve=dispatch.solve_monostatic_rcs_bor
        args=dict(geometry_units='inches',elevations_deg=[15.,40.,85.],workers=1,n_modes=16)
        opts=options.validate_options({})
        frequencies=[.08,.12]
    else:
        geo,folder,units=geometry(ROOT,case)
        if side:
            for seg in geo['segments']:
                seg['properties'][1]=str(side)
        args=dict(geometry_units=units,compute_condition_number=True,strict_quality_gate=True)
        if style=='bi':
            opts.update(factorization='dense')
            args.update(incidence_angles_deg=[13.,89.],observation_angles_deg=list(range(73)))
            solve=solver.solve_bistatic_rcs_2d
        else:
            args['elevations_deg']=list(range(361))
        if style=='compressed':
            opts.update(factorization='compressed')
        if style=='adaptive':
            opts.update(mesh_strategy='adaptive',assembly_threads='auto',blas_threads='auto')
    args.update(geometry_snapshot=geo,material_base_dir=folder,frequencies_ghz=frequencies)
    received=[]; completed=[]; shutdown=[]; parent=threading.get_ident()
    def report(done,total,msg):
        assert threading.get_ident()==parent and 0<=done<=total and total==1000*len(frequencies)
        received.append(done)
        if callback=='slow':
            time.sleep(.045)
    if callback!='off':
        args['progress_callback']=report
    def finished(f,r):
        assert threading.get_ident()==parent and f not in completed
        assert (r is None)==(style=='recovery')
        completed.append(f)
    close=fs._close
    def clock(*a,**k):
        tic=time.perf_counter()
        try: return close(*a,**k)
        finally: shutdown.append(time.perf_counter()-tic)
    fs._close=clock
    raw=[];status=[]
    with tempfile.TemporaryDirectory() as d:
        rec=RecoveryRun.create(d,args,opts,'double',False) if style=='recovery' else None
        tic=time.perf_counter()
        try:
            data=fs.compute_parallel(solve,rec.arguments(args) if rec else args,None,None,opts,'double',False,workers,8. if style=='bor' else 4.,
                                  recovery_directory=rec.directory if rec else None,on_frequency_complete=finished)
        finally:
            fs._close=close
        elapsed=time.perf_counter()-tic
        assert data and not data['pending'] and data['completed']==frequencies, (data or {}).get('details')
        assert data['details']['maximum_active_workers']>=2 and sorted(completed)==sorted(frequencies)
        assert not fs.mp.active_children() and len(shutdown)==1
        assert not received if callback=='off' else received[-1]==1000*len(frequencies)
        for f in frequencies:
            value=rec.load(f) if rec else data['unsaved'][f]
            quality=value['metadata'].get('quality_gate',{})
            status.append(quality.get('passed'))
            assert quality.get('passed') or style=='bor',str(quality)[:220]
            rows=value['samples']
            if style not in ('bor','bi'):
                assert [(r['frequency_ghz'],r['theta_inc_deg'],r['polarization']) for r in rows]==[
                    (f,i,p) for i in range(361) for p in ('VV','HH')]
            else:
                assert all(r['frequency_ghz']==f for r in rows)
                assert len(rows)==(292 if style=='bi' else 6), len(rows)
            raw.extend(complex(r['rcs_amp_real'],r['rcs_amp_imag']) for r in rows)
    assert np.isfinite(raw).all()
    print(json.dumps(dict(case=case,callback=callback,workers=workers,style=style,side=side,hz=hz,
          seconds=elapsed,close=shutdown[0],rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
          child_rss=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
          n=len(raw),quality=status,digest=hashlib.sha256(np.array(raw,'<c16').tobytes()).hexdigest(),
          events=len(received),active=data['details']['maximum_active_workers'],
          cpu=time.process_time(),total=time.perf_counter()-start)),flush=True)

if __name__=='__main__':
    _,case,cb,workers,style,n,hz=sys.argv
    probe(case,cb,int(workers),style,int(n),int(hz))
