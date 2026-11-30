"""Run Claude's own unchanged job, auditing isolated NumPy calls and optional prototype substitutions."""
import argparse
from pathlib import Path
import json, os, subprocess, sys, time

def worker(args):
    import numpy as np
    import runpy
    from scipy import linalg
    from unittest.mock import patch
    timers = {}
    def track(name, function):
        def measured(*params, **kwargs):
            start = time.perf_counter()
            start_cpu = time.process_time()
            result = function(*params, **kwargs)
            timers.setdefault(name, []).append(time.perf_counter()-start)
            timers.setdefault(name+'_cpu',[]).append(time.process_time()-start_cpu)
            return result
        return measured
    def gelsy(a,b,rcond=None):
        # Match NumPy's cutoff for a tall matrix when rcond=None.
        cond = np.finfo(a.real.dtype).eps * max(a.shape) if rcond is None else rcond
        sol, residuals, rank, sv = linalg.lstsq(a,b,cond=cond,lapack_driver='gelsy')
        return sol, residuals, rank, sv
    def dropped(*args, **kwargs):
        return float('nan')
    base = args.studies / 'audits/claude-2026-11-30/methods-survey'
    sys.path.insert(0,str(base))
    sys.path.insert(0,str(args.studies/'audits/claude-2026-11-29/discretization-study/vendor'))
    import nystrom_pec
    job_dir=str(args.out.resolve())
    sys.argv = ['job.py','nystrom',str(args.order),str(args.depth),'twin','15',job_dir]
    with patch.object(np.linalg,'cond',track('unaugmented_condition_svd',np.linalg.cond if args.mode=='original' else dropped)), \
         patch.object(np.linalg,'solve',track('square_solve',np.linalg.solve)), \
         patch.object(np.linalg,'lstsq',track('least_squares',gelsy if args.mode=='qr' else np.linalg.lstsq)), \
         patch.object(nystrom_pec.Bodies,'__init__',track('assembly',nystrom_pec.Bodies.__init__)):
        runpy.run_path(str(base/'job.py'),run_name='__main__')
    Path(job_dir+'.profile.json').write_text(json.dumps(timers,indent=2)+'\n')

if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('studies',type=Path)
    parser.add_argument('baseline',type=Path)
    parser.add_argument('order',type=int)
    parser.add_argument('depth',type=int)
    parser.add_argument('mode',choices=['original','no-cond','qr'])
    parser.add_argument('out',type=Path)
    parser.add_argument('--worker',action='store_true')
    args=parser.parse_args()
    args.studies=args.studies.resolve()
    args.out.parent.mkdir(parents=True,exist_ok=True)
    if args.worker:
        worker(args)
    else:
        env={**os.environ,'GRIM_ROOT':str(args.baseline.resolve()),'OPENBLAS_NUM_THREADS':'1','MKL_NUM_THREADS':'1','OMP_NUM_THREADS':'1'}
        start=time.perf_counter()
        subprocess.run([sys.executable,__file__,*sys.argv[1:],'--worker'],env=env,check=True)
        elapsed=time.perf_counter()-start
        path=Path(str(args.out)+'.process.json')
        path.write_text(json.dumps({'launch_to_exit_seconds':elapsed,'order':args.order,'depth':args.depth,'mode':args.mode},indent=2)+'\n')
