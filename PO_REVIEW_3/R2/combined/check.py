"""Run the same strict acceptance suite against stock and five simultaneous process-only trials."""
import json,os,resource,sys,time
from pathlib import Path
from unittest.mock import patch
import subprocess,tempfile,shutil
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
def replay():
    sys.path[:0]=[str(ROOT/d) for d in ['R2','R5','R7','R8']]
    import run
    from trial import trial
    import runpy
    geometry=runpy.run_path(str(ROOT/"R7"/"geometry.py"))
    rb,m,consensus,protected=(geometry[k] for k in ["rb","m","consensus","protected"])
    from replay import adapter
    from GRIM_Backend.po.runs import RunList
    notices=[]
    init=RunList.__init__
    def guarded(self,*args,**kwargs):
        init(self,*args,**kwargs)
        self.set_plotted=adapter(self,notices.append)
    out=Path(sys.argv[-1])
    out.mkdir(exist_ok=True)
    start=time.perf_counter()
    sys.argv=[sys.argv[0],'--write',str(out)]
    with trial(),patch.object(rb,'find_round_body',consensus),patch.object(m.MeshShape,'_straighten',protected),patch.object(RunList,'__init__',guarded):
        rc=run.main()
    report=dict(notices=notices,wall_s=time.perf_counter()-start,
                peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
    (out/'diagnostic.json').write_text(json.dumps(report,indent=2)+'\n')
    # Isolate the source of the unexpected change in the transformation checks.
    import numpy as np
    from scipy.spatial.transform import Rotation
    with patch.object(m.MeshShape,'_straighten',protected):
        t=run.checks.fixture(39)[0]
        az=run.checks.Transform.az
        mirror=(180.-az)%360
        j=np.argsort(mirror)
        R=Rotation.from_euler('z',33,degrees=True).as_matrix()
        a=run.checks.radar(t,az,13.)
        b=run.checks.radar(t@R.T,az+33,13.)
        c=run.checks.radar(t*[-1,1,1],mirror[j],13.)[np.argsort(j)]
        for mode,alt in [('turn',b),('mirror',c)]:
            expected=[q[-4:-2] for q in run.checks.LEVELS if q[0]==mode]
            result=10*np.log10(4*np.pi*abs(np.stack([a,alt],axis=-1).reshape(-1,2))**2)
            np.testing.assert_allclose(result,expected,rtol=0,atol=1e-9)
    if rc!=1:raise RuntimeError('Unexpected acceptance result')
    # Reserve a private exit code for the expected strict failure. Any exception aborts.
    return 17

if __name__=='__main__':
    if '--trial' in sys.argv:sys.exit(replay())
    if 'GRIM_ROOT' in os.environ:raise RuntimeError('Run only against the pinned review checkout')
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
    with tempfile.TemporaryDirectory() as tmp:
        stock=subprocess.run([sys.executable,'-B',str(ROOT/'R2/run.py'),'--baseline','--write',tmp],env=env,check=True)
        out=Path(tmp)/'out'
        result=subprocess.run([sys.executable,'-B',__file__,'--trial',str(out)],env=env)
        if result.returncode!=17:raise RuntimeError('Review changed acceptance results')
        import pandas as pd
        key=['test','az_deg','el_deg','GHz','pol']
        before=pd.read_csv(Path(tmp)/'levels.csv')
        after=pd.read_csv(out/'levels.csv')
        df=before.merge(after,on=key,validate='one_to_one',suffixes=('_stock','_trial'))
        assert len(df)==len(before)==len(after)
        df['base_shift']=df.base_dBsm_trial-df.base_dBsm_stock
        df['alt_shift']=df.test_dBsm_trial-df.test_dBsm_stock
        df.to_csv(out/'paired.csv',index=False)
        print(df.groupby('test')[['base_shift','alt_shift']].agg(lambda x:abs(x).max()))
        x=json.loads((Path(tmp)/'observations.json').read_text())
        y=json.loads((out/'observations.json').read_text())
        print('Status changes',[(k,v,y['status'][k]) for k,v in x['status'].items() if v!=y['status'][k]])

        expected={k:('FAIL' if k in {'Transform.test_turn','Transform.test_diagonals'} else 'PASS') for k in x['status']}
        assert y['status']==expected
        for file in out.iterdir():shutil.copyfile(file,HERE/file.name)
        print('Combined experiment reproduced. Two strict tests still fail.')
