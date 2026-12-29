from interruption import *
from crashed_worker import solve_then_exit
def once(deny):
    rec,args=capture()
    real=tempfile.mkstemp
    def create(*a,**kw):
        if kw.get('prefix')=='digest-' and rec.store._path(1.).with_suffix('.json').exists():
            if deny: raise OSError(errno.ENOSPC,'disk full when opening second digest')
        return real(*a,**kw)
    original=RecoveryRun.save
    def observed(self,f,r):
        if f==1.0:
            print('verified before parent rewrite',self.completed())
            if f in self.completed():
                print('previously saved',field(self.load(f),'HH'))
        return original(self,f,r)
    with patch.object(sweep,'_compute',solve_then_exit),patch.object(tempfile,'mkstemp',create),patch.object(RecoveryRun,'save',observed):
        try:
            r=run_fresh(mono,args,options,'double',False,frequency_workers=2,recovery=rec)
            print('parent result',r['metadata']['frequency_execution'].get('units_lost_to_worker_failure'))
        except OSError as exc: print(exc)
    rec=RecoveryRun.open(rec.directory)
    print('ENOSPC',deny,'verified after retry',rec.completed())
    print('1 GHz export remains',len(list((rec.directory/'completed').glob('frequency_000001*.grim'))))
if __name__=='__main__':
    once(True)
    once(False)
