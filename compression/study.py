"""Run fresh children, then audit every stored coefficient against one dense mesh."""
import os,sys,tempfile,subprocess,json
from pathlib import Path
driver=Path(__file__).resolve().parent
root=Path(os.getenv('TRIAL_TREE',str(driver/'trial'))).resolve()
label,n,eps,*jobs=sys.argv[1:]
dest=Path(label);dest.mkdir()
def trial(tag,streams,method='dense',seed='28',balance='0',allow='1'):
    dense=method=='dense'
    env=dict(os.environ,OFFSET_TEST=str(int(not label.startswith('ring'))),SLIM=str(int('slim' in label)),BALANCE=balance,ALLOW=allow,TRACES=json.dumps(streams))
    cmd=[sys.executable,str(driver/'run.py'),str(root),f'circle_{eps}_{n}','dense' if dense else 'weighted',tag,'refs=1' if dense else 'save=1','split=1','rhs=off' if dense else 'rhs=auto',f'fitseed={seed}']
    if not dense:cmd.append('variant=x2_1')
    if method=='C':cmd.append('nested_flux=1')
    return subprocess.run(cmd,cwd=dest,env=env)
with tempfile.TemporaryDirectory() as tmp:
    traces={}
    for j in jobs:
        key,method,seed,balance,allow=j.split(',')
        tag=label+'-'+key
        loc=str(Path(tmp)/tag)
        r=trial(tag,{tag:loc},method,seed,balance,allow)
        if r.returncode==0:traces[tag]=loc
        else:print('failed',tag,r.returncode,flush=True)
    if not traces:sys.exit(2)
    trial(label+'-lu',traces).check_returncode()
subprocess.run([sys.executable,str(driver/'details.py')],cwd=dest,check=True)
