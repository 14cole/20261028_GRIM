"""Only disposable run-owned files. Simulate ENOSPC on the digest after a replacement."""
from interruption import *
rec,args=capture()
def twice(rec,failure):
    stop=threading.Event()
    args.update(abort_event=stop)
    real=os.replace
    def rename(a,b):
        if failure and str(b).endswith(failure): raise OSError(errno.ENOSPC,'disk full')
        return real(a,b)
    with patch.object(os,'replace',rename):
        try:
            run_fresh(mono,args,options,'double',False,frequency_workers=1,recovery=rec,
                      on_frequency_complete=lambda *_:stop.set())
        except (OSError,InterruptedError) as e: print(str(e))
    rec=RecoveryRun.open(rec.directory)
    print('reopened frequencies',rec.completed(),'exports',len(list((rec.directory/'completed').glob('*.grim'))))
    if rec.completed():
        print('HH',field(rec.load(rec.completed()[0]),'HH'))
    else:
        try: rec.result()
        except Exception as e: print(type(e).__name__,str(e)[:150])
for suffix in ['.npz','.json']:
    rec,args=capture()
    twice(rec,None)
    twice(RecoveryRun.open(rec.directory),suffix)
