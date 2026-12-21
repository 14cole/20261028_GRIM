"""Run lifecycle checks on exported copies. Bound each whole process group."""
import subprocess, sys, os, json, signal
from pathlib import Path
roots={'main':'base','fix':'tools/GHOST','pr79':'p79/tools/GHOST','both':'combo/tools/GHOST'}
def check(tree,mode,cb='on',size=8192):
    from verify_sources import verify
    verify(roots[tree])
    env=dict(os.environ,PYTHONPATH=str(Path(roots[tree]).resolve())+os.pathsep+os.environ['PYTHONPATH'])
    args=[sys.executable,'-c',f'import stress;stress.run({mode!r},{cb!r},{size})']
    proc=subprocess.Popen(args,env=env,start_new_session=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    try:out,err=proc.communicate(timeout=36)
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid,signal.SIGKILL)
        out,err=proc.communicate()
    if proc.returncode or err:
        print('detail',tree,mode,cb,size,proc.returncode,out[-260:],err[-570:],flush=True)
    row=dict(tree=tree,mode=mode,callback=cb,capacity=size,exit=proc.returncode)
    if not proc.returncode:
        row.update(json.loads(out.strip().splitlines()[-1]))
        assert row['transport']==('queue' if tree in ('main','pr79') else 'none' if cb=='off' else 'counters')
    with open('stress.jsonl','a') as dest:print(json.dumps(row),file=dest)
    print(tree,mode,cb,size,row.get('rescued'),row.get('close_s'),row.get('error'),flush=True)
if __name__=='__main__':
    if sys.argv[1]=='pressure':
        check('main','reference')
        for mode,cb,size in [('lag','on',4096),('lag','off',8192),('burst','slow',65536),('burst','off',65536)]:
            for tree in ('main','fix','pr79','both'):
                check(tree,mode,cb,size)
    elif sys.argv[1]=='exception':
        for mode in ('badprogress','badfinish','throw','cancel','memory','interrupt','die','disk','checkpoint'):
            for tree in ('fix','both'):
                check(tree,mode)
        for mode in ('die','memory'):
            check('main',mode)
    else:
        check(*sys.argv[1:])
