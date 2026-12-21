"""Fresh-process Linux check of the rotated adaptive incident. No solver edits."""
import fcntl
import hashlib
import json
import multiprocessing as mp
import os
from pathlib import Path
import queue
import sys
import threading
import time
import resource

PINS = {
    'main':'71a0351bce4e488db623788a1c6b53f5bd65284bcc527960549f5d13813c8db6',
    'pr':'ea85de5f80dc06435e64b71ee47dc86893a733d96d2b94da9c23e4167d611cd0',
    'fix':'fc5ce819578e7fead66c1dd01bc77a3b3e6aace2120b3cf2fb8f0174f8b9ce35',
    'combo':'9a45c9a75f7df3e52a24fc8a88bea09e35c602cde75132b55c22d0ec24065048'
}
def run(tree,mode,width,dest):
    root=Path(tree,'tools/GHOST').resolve()
    scheduler=root/'ghost_backend/execution/frequency_sweep.py'
    assert hashlib.sha256(scheduler.read_bytes()).hexdigest()==PINS[tree]
    sys.path.insert(0,str(root))
    from ghost_backend.execution import frequency_sweep as fs
    from ghost_backend.execution.options import automatic_options, execution_scope
    from ghost_backend.execution.fresh_sweep import run_fresh
    from ghost_backend.twod import solver
    from ghost_backend.twod.samples import compact_samples
    from scripts.benchmark_twod_asymmetric import geometry
    import numpy as np
    assert Path(fs.__file__).resolve()==scheduler
    original=fs.ProcessPoolExecutor
    old_close=fs._close
    delivered={}
    seen=[]
    finished=threading.Event()
    transport=[]
    stats=dict(tree=tree,listener=mode,requested=width,rescued=0,stalled=False)
    def launch(**kw):
        state=kw['initargs'][1]
        transport.append(state)
        if tree in ('main','pr'):
            stats['transport']='queue'
            assert state._maxsize==256
            fd=state._writer.fileno()
            stats['capacity']=fcntl.fcntl(fd,fcntl.F_SETPIPE_SZ,8192)
            assert stats['capacity']==8192
        elif mode=='off':
            assert state is None
            stats['transport']='none'
        else:
            assert len(state)==kw['max_workers']
            stats['transport']='counters'
        return original(**kw)
    def rescue():
        if finished.wait(8.):return
        stats['stalled']=True
        while not finished.is_set():
            try:
                transport[0].get(timeout=.1)
                stats['rescued']+=1
            except queue.Empty:pass
    def close(ex,stop,failed):
        stats['before_close']=len(delivered)
        stats['failed']=failed
        helper=None
        if stats['transport']=='queue':
            helper=threading.Thread(target=rescue,daemon=True)
            helper.start()
        start=time.perf_counter()
        try:old_close(ex,stop,failed)
        finally:
            stats['close']=time.perf_counter()-start
            finished.set()
            if helper:
                helper.join(1)
                assert not helper.is_alive()
    fs.ProcessPoolExecutor=launch
    fs._close=close
    g,folder,_,units=geometry('rotated80')
    for s in g['segments']:s['properties'][1]='94'
    freq=[.70,1.,1.25,1.45,1.65]
    args=dict(geometry_snapshot=g,geometry_units=units,material_base_dir=folder,
        frequencies_ghz=freq,elevations_deg=list(range(361)),strict_quality_gate=True,compute_condition_number=True)
    def complete(f,r):
        m=r['metadata']
        assert f not in delivered and m['quality_gate']['passed']
        delivered[f]=(m['dense_largest_system'],m['frequency_worker']['cpus'])
    def note(i,n,msg):
        assert 0<=i<=n and n==5000
        seen.append(i)
        if mode=='slow':time.sleep(.025)
    if mode!='off':args['progress_callback']=note
    opts=dict(automatic_options(3.2),mesh_strategy='adaptive',assembly_threads='auto',blas_threads='auto',factorization='automatic')
    with compact_samples(),execution_scope(opts, limit_blas=True, assembly_threads=None):
        start=time.perf_counter()
        out=run_fresh(solver.solve_monostatic_rcs_2d,args,opts,'double',False,
            frequency_workers=2 if width=='two' else 'auto',on_frequency_complete=complete)
        stats['inner']=time.perf_counter()-start
    plan=out['metadata']['frequency_execution']
    assert plan['mode']=='parallel' and plan['maximum_active_workers']>=2
    assert not any(plan[k] for k in ('units_lost_to_worker_failure','units_deferred_for_memory','units_deferred_for_scratch'))
    rows=out['samples']
    assert [(r['frequency_ghz'],r['theta_inc_deg'],r['polarization']) for r in rows]==[(f,i,p) for f in freq for i in range(361) for p in ('VV','HH')]
    fields=np.array([complex(s['rcs_amp_real'],s['rcs_amp_imag']) for s in rows],'<c16')
    assert np.isfinite(fields).all() and len(fields)==3610
    assert set(freq)==set(delivered) and len(transport)==1 and not stats['failed']
    assert (not seen) if mode=='off' else seen[-1]==5000
    if tree in ('combo','fix'):assert stats['close']<8.
    assert not mp.active_children()
    for t in threading.enumerate():
        if t is not threading.main_thread(): t.join(1.)
    assert threading.active_count()==1
    stats.update(events=len(seen),last=seen[-1] if seen else None,digest=hashlib.sha256(fields.tobytes()).hexdigest(),count=len(rows),
       active=plan['maximum_active_workers'],units=[delivered[f] for f in freq],tree_reservation=plan['peak_reserved_gib'],
       parent_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,largest_child_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
    with open(dest,'xb') as h:h.write(fields.tobytes())
    print(json.dumps(stats),flush=True)

if __name__=='__main__':run(*sys.argv[1:])
