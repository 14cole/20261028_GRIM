from compare import *
from ghost_backend.execution.recovery import RecoveryRun
from ghost_backend.execution.fresh_sweep import run_fresh
from ghost_backend.execution import frequency_sweep as sweep
from unittest.mock import patch
import errno,threading,tempfile,os,shutil
Path('scratch').mkdir(exist_ok=True)
root=Path(tempfile.mkdtemp(dir='scratch'))
options=dict(factorization='dense')
def capture(name='box'):
    args=dict(geometry_snapshot=build_geometry_snapshot(*parse_geometry(geo(models[name],-45))),
              frequencies_ghz=[1.,1.01,1.02,1.03,1.04,1.05],
              elevations_deg=inc.tolist(),geometry_units='meters',material_base_dir='.')
    return RecoveryRun.create(root,args,options,'double',False),args
def exercise(mode):
    rec,args=capture()
    done=[]
    stop=threading.Event()
    args.update(abort_event=stop)
    original=sweep.ProcessPoolExecutor
    def pool(**kw):
        nonlocal worker
        worker=original(**kw)
        return worker
    worker=None
    def completed(f,result):
        if not done:
            if 'kill' in mode and worker is not None:
                next(iter(worker._processes.values())).kill()
                print('killed worker')
            if 'cancel' in mode: stop.set()
        done.append(f)
    with patch.object(sweep,'ProcessPoolExecutor',pool):
        try:
            r=run_fresh(mono,args,options,'double',False,frequency_workers=2,recovery=rec,on_frequency_complete=completed)
            print('execution',r['metadata']['frequency_execution'])
        except Exception as e: print('ended',type(e).__name__,str(e).replace(str(root.resolve()),'.')[:220])
    reopened=RecoveryRun.open(rec.directory)
    print(mode,'acknowledged',done,'readable',reopened.completed())
    for f in reopened.completed():
        r=reopened.load(f)
        reference=mono(**dict(args,abort_event=None,frequencies_ghz=[f]))
        print(mode,f,'field error',max(abs(field(r,p)-field(reference,p)).max() for p in ('HH','VV')))
        save('restart'+mode+str(f),dict(samples=[dict(t) for t in r['samples']],reference=reference['samples']))
    assert set(done)<=set(reopened.completed())
def disk():
    for step in ['digest','payload','export']:
        rec,args=capture()
        rec.save(1.,read('freq1.0'))
        real=os.replace
        def replace(a,b):
            ext={'digest':'.json','payload':'.npz','export':'.grim'}[step]
            if str(b).endswith(ext): raise OSError(errno.ENOSPC,'No space left on device')
            return real(a,b)
        with patch.object(os,'replace',replace):
            try: rec.save(1.03,read('freq1.03'))
            except Exception as e: print(step,type(e).__name__,str(e).replace(str(root.resolve()),'.')[:150])
        print('after ENOSPC',step,rec.completed(),[p.suffix for p in rec.store.directory.glob('frequency_000004*')])
        assert rec.load(1.)
    other,_=capture('random7')
    for path in rec.store.directory.glob('frequency_000001*'):
        shutil.copy2(path,other.store.directory)
    print('cross-geometry copy',other.completed())
    print('complete before retry',rec.completed())
    with patch.object(os,'replace',replace):
        step='digest'
        try: rec.save(1.,read('mbox')['result'])
        except OSError: pass
    print('after interrupted overwrite',rec.completed())
if __name__=='__main__':
    for mode in ['kill','cancel','killcancel']: exercise(mode)
    disk()
