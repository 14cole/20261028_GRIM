"""Linux-only injected worker lifecycle cases. Call run() from a fresh process under an outer timeout."""
import fcntl, tempfile, os, time, threading, multiprocessing, queue, json, hashlib
from functools import partial
from unittest.mock import patch
from pathlib import Path
import numpy as np
from ghost_backend.execution import frequency_sweep as fs
from ghost_backend.execution.options import automatic_options, execution_scope
from ghost_backend.execution.recovery import RecoveryRun
from ghost_backend.execution.fresh_sweep import run_fresh
from ghost_backend.twod import solver,checkpoints
from shapes import geometry

# Parent wraps actual initialization. Only the test progress feeder is gated.
def setup(stop,progress,*,gate,mode):
    fs._initialize(stop,progress)
    if mode in ('burst','lag') and hasattr(progress,'_send_bytes'):
        original=progress._send_bytes
        def hold(b):
            if not gate.wait(20):raise TimeoutError('barrier')
            original(b)
        progress._send_bytes=hold
    solve=solver.solve_monostatic_rcs_2d
    def test_unit(*a,**kw):
        f=kw['frequencies_ghz'][0]
        report=kw['progress_callback']
        if f==.53:
            if mode=='die':os._exit(31)
            if mode=='memory':raise MemoryError('pressure')
            if mode=='throw':raise ValueError('unit failure')
            if mode in ('cancel','badprogress','badfinish','interrupt'):time.sleep(4)
        if mode=='burst' and report:
            for i in range(20000):
                report(1,1,'x'*1024)
        return solve(*a,**kw)
    solver.solve_monostatic_rcs_2d=test_unit

def run(mode,cb='on',capacity=8192):
    ctx=fs.mp.get_context('spawn')
    gate=ctx.Event()
    stats=dict(mode=mode,callback=cb,capacity=capacity)
    controls=[];closed=threading.Event()
    real_pool=fs.ProcessPoolExecutor
    real_close=fs._close
    def install(**kwargs):
        progress=kwargs['initargs'][1]
        controls.append(progress)
        if hasattr(progress,'_writer'):
            fcntl.fcntl(progress._writer.fileno(),fcntl.F_SETPIPE_SZ,capacity)
            stats['transport']='queue'
        elif progress is not None:
            assert cb!='off' and len(progress)==2
            stats['transport']='counters'
        else:
            assert cb=='off'
            stats['transport']='none'
        kwargs['initializer']=partial(setup,gate=gate,mode=mode)
        return real_pool(**kwargs)
    def close(executor,stop,failed):
        progress=controls[-1]
        stats['failed']=failed
        stats['rescued']=0
        def drain():
            if closed.wait(1.):return
            while not closed.is_set():
                try:
                    progress.get(timeout=.02)
                    stats['rescued']+=1
                except queue.Empty: pass
        helper=None
        if mode in ('burst','lag') and hasattr(progress,'get'):
            stats['queued']=progress.qsize()
            stats['visible']=progress._reader.poll()
            helper=threading.Thread(target=drain,daemon=True)
            helper.start()
        before=time.monotonic()
        gate.set()
        try: real_close(executor,stop,failed)
        finally:
            stats['close_s']=time.monotonic()-before
            closed.set()
            if helper: helper.join(1)
    root=Path(fs.__file__).resolve().parents[2]
    g,folder,units=geometry(root,'notch')
    for s in g['segments']:s['properties'][1]='12'
    fr=[.35,.53]
    abort=threading.Event()
    events=[]; completed=[]
    def listener(i,n,msg):
        assert 0<=i<=n and n==2000
        events.append(i)
        if cb=='slow':time.sleep(.08)
        if mode=='badprogress':raise RuntimeError('progress failure')
        if mode=='interrupt':raise KeyboardInterrupt()
    def complete(f,r):
        assert f not in completed
        completed.append(f)
        if mode=='cancel':abort.set()
        if mode=='badfinish':raise RuntimeError('completion failure')
    args=dict(geometry_snapshot=g,material_base_dir=folder,geometry_units=units,abort_event=abort,
              elevations_deg=list(range(361)),frequencies_ghz=fr,
              compute_condition_number=True,strict_quality_gate=True)
    if cb!='off':args['progress_callback']=listener
    opts=dict(automatic_options(3.),mesh_strategy='global',basis_order=1,assembly_threads=1,blas_threads=1)
    expected={'cancel':(InterruptedError,'cancel'),'badfinish':(RuntimeError,'completion failure'),
              'throw':(ValueError,'unit failure'),'badprogress':(RuntimeError,'progress failure'),
              'interrupt':(KeyboardInterrupt,'')}
    start=time.monotonic()
    with tempfile.TemporaryDirectory() as directory, patch.object(fs,'ProcessPoolExecutor',install), \
         patch.object(fs,'_close',close), execution_scope(opts,limit_blas=True):
        solve=solver.solve_monostatic_rcs_2d
        rec=RecoveryRun.create(directory,args,opts,'double',False) if mode in ('cancel','badfinish','throw','disk') else None
        try:
            if mode=='checkpoint':
                result=checkpoints.run_checkpointed(solve,args,directory,opts,'double',False,frequency_workers=2)
                again=checkpoints.run_checkpointed(solve,args,directory,opts,'double',False,frequency_workers=2)
                assert len(controls)==1
                assert list(result['samples'])==list(again['samples'])
            else:
                result=run_fresh(solve,args,opts,'double',False,frequency_workers=2,recovery=rec,on_frequency_complete=complete)
        except BaseException as e:
            if mode not in expected:raise
            typ,desc=expected[mode]
            assert isinstance(e,typ) and desc in str(e),repr(e)
            stats['exception']=type(e).__name__
        else:
            assert mode not in expected
            if mode!='checkpoint':
                assert sorted(completed)==sorted(fr)
                det=result['metadata']['frequency_execution']
                if mode=='die': assert det['units_lost_to_worker_failure']>0
                if mode=='memory':assert det['units_deferred_for_memory']==1
            if cb!='off':assert events[-1]==2000,events[-4:]
            rows=result['samples']
            assert [(r['frequency_ghz'],r['theta_inc_deg'],r['polarization']) for r in rows]==[
                (f,i,p) for f in fr for i in range(361) for p in ('VV','HH')]
            x=np.array([complex(r['rcs_amp_real'],r['rcs_amp_imag']) for r in rows],'<c16')
            stats['digest']=hashlib.sha256(x.tobytes()).hexdigest()
            if mode=='reference':
                np.save('parallel.npy',x)
            ref=np.load('parallel.npy',allow_pickle=False)
            er=np.abs((x-ref).reshape(2,361,2)).max(axis=1)/np.abs(ref.reshape(2,361,2)).max(axis=1)
            stats['error']=float(er.max())
            assert stats['error']<=1.e-10 and (mode in ('die','memory') or np.array_equal(x,ref)),stats
        if rec:
            opened=RecoveryRun.open(rec.directory)
            stats['saved']=opened.completed()
            stats['state']=opened.manifest['state']
            if mode=='disk':assert opened.completed()==fr and stats['state']=='completed'
            if mode in ('cancel','badfinish'):
                assert opened.completed()==[.35] and len(opened.load(.35)['samples'])==722
            if mode in expected:assert stats['state']==('interrupted' if mode=='cancel' else 'failed')
        assert len(controls)==1 and stats['failed']==(mode in expected)
    stats.update(seconds=time.monotonic()-start,events=len(events),delivered=completed)
    assert not multiprocessing.active_children()
    for th in threading.enumerate():
        if th is not threading.main_thread(): th.join(1)
    assert len(threading.enumerate())==1,threading.enumerate()
    print(json.dumps(stats),flush=True)
