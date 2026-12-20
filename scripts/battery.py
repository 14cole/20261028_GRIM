"""Run each compressed cell in a fresh child. Compare to one new dense solve per panel set."""
import os,subprocess,sys,tempfile,json
from pathlib import Path
src=Path(__file__).resolve().parent
root=Path(os.environ['TRIAL_TREE']).resolve()
label,case,*jobs=sys.argv[1:]
threads=int(os.environ.get('STUDY_THREADS','1'))
if not (label.isalnum() and threads in (1,4) and jobs and len(set(jobs))==len(jobs)):
    raise ValueError('Use a fresh alphanumeric label, unique runs and one or four threads')
for job in jobs:
    kind,seed,val=job.split(',')
    if kind not in {'new','old','guard','move','quarter','pad','extra','eighth'} or not (seed.isdecimal() and val.isdecimal()):
        raise ValueError('bad cell')

dest=Path(label).resolve(); dest.mkdir()
def trial(tag,streams,option='dense',seed='43',val='2245'):
    dense=option=='dense'
    balance,allow=dict(move=(2,.25),pad=(2,.25),extra=(2,.25),dense=(0,1),old=(0,1),guard=(2,1),new=(2,.25),quarter=(0,.25),eighth=(2,.125))[option]
    env=dict(os.environ,STUDY_REPAIR='yes' if option in ('move','extra') else 'no',BALANCE=str(balance),ALLOW=str(allow),TRACES=json.dumps(streams))
    cmd=[sys.executable,'-B',str(src/'run.py'),str(root),case,'dense' if dense else 'weighted',tag,
         'refs=1' if dense else 'save=1','split=1','rhs=off' if dense else 'rhs=auto',f'fitseed={seed}',f'seed={val}']
    if option in ('pad','extra'):cmd.append('floor65=1')
    if threads!=1:cmd.append(f't={threads}')
    if not dense:cmd+=['variant=x2_1','nested_flux=1']
    return subprocess.run(cmd,cwd=dest,env=env)
(dest/'spec.json').write_text(json.dumps(sys.argv[1:])+'\n')
with tempfile.TemporaryDirectory() as tmp:
    traces={}
    for j in jobs:
        option,seed,val=j.split(',')
        tag=label+'-'+option+seed+'v'+val
        loc=str(Path(tmp)/tag)
        r=trial(tag,{tag:loc},option,seed,val)
        if r.returncode==0:traces[tag]=loc
        else:print('failed',tag,r.returncode,flush=True)
    if not traces:sys.exit(2)
    trial(label+'-lu',traces).check_returncode()
subprocess.run([sys.executable,'-B',str(src/'details.py')],cwd=dest,check=True)
if len(traces)!=len(jobs):sys.exit('Incomplete cells')
