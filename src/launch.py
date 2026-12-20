"""Build six paired compressed runs, keep solution blocks local, audit in a single new dense process."""
import os,sys,subprocess,tempfile,json,concurrent.futures,time
from pathlib import Path
here=Path(__file__).resolve().parent
root=Path(os.environ['TRIAL_TREE']).resolve()
group=sys.argv[1]
case={'petal':'petal_850_704','split':'split_850_800'}.get(group,'circle_400_2208')
jobs=[x.split(',') for x in sys.argv[2:]]
assert group.isalnum() and jobs and len({j[0] for j in jobs})==len(jobs)
dest=Path(group).resolve()
dest.mkdir()
(dest/'spec.json').write_text(json.dumps(sys.argv[1:])+'\n')
def run(tag,streams,seed=None,variant='base'):
    dense=seed is None
    env=dict(os.environ,OFFSET_TEST='1',SLIM='0',BALANCE='2',ALLOW='0.25',TRACES=json.dumps(streams),STUDY_VARIANT=variant)
    cmd=[sys.executable,'-B',str(here/'run.py'),str(root),case,'dense' if dense else 'weighted',tag,
        'refs=1' if dense else 'save=1','split=1','rhs=off' if dense else 'rhs=auto',f'fitseed={seed or 28}']
    if not dense:cmd+=['variant=x2_1','nested_flux=1']
    return subprocess.run(cmd,cwd=dest,env=env)
with tempfile.TemporaryDirectory() as tmp:
    def trial(job):
        key,seed,variant=job
        name=group+'-'+key
        loc=str(Path(tmp)/name)
        result=run(name,{name:loc},seed,variant)
        result.check_returncode()
        return name,loc
    with concurrent.futures.ThreadPoolExecutor(max_workers=int(os.environ.get('STUDY_WORKERS','1'))) as ex:
        traces=dict(ex.map(trial,jobs))
    run(group+'-lu',traces).check_returncode()
subprocess.run([sys.executable,'-B',str(here/'details.py')],cwd=dest,check=True)
