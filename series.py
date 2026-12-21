"""Linux only, one fresh process at a time in an isolated directory."""
import json, os, signal, subprocess, sys, time
from pathlib import Path
cases=[]
for width in ('auto','two'):
    for tree in ('main','pr'):
        cases.append((tree,'off' if width=='auto' else 'on',width))
    for i,listener in enumerate(('off','on','slow','on','off')):
        for tree in (('fix','combo') if i%2==0 else ('combo','fix')):
            cases.append((tree,listener,width))

if __name__=='__main__':
    Path('raw').mkdir(exist_ok=True)
    with Path('runs.jsonl').open('x') as log:
        for n,(tree,listener,width) in enumerate(cases,1):
            start=time.monotonic()
            cmd=[sys.executable,'-I','-B','incident.py',tree,listener,width,f'raw/t{n:02}.bin']
            p=subprocess.Popen(cmd,start_new_session=True,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
            try:
                out,err=p.communicate(timeout=105)
            except subprocess.TimeoutExpired:
                os.killpg(p.pid,signal.SIGKILL)
                p.communicate()
                raise
            if p.returncode or err:
                print(err[-1000:],flush=True)
                if p.returncode:raise SystemExit(p.returncode)
            row=json.loads(out)
            row.update(id=n,wall=time.monotonic()-start)
            print(json.dumps(row),file=log,flush=True)
            print(n,tree,listener,width,round(row['inner'],2),round(row['close'],3),row['rescued'],row['digest'][:16],flush=True)
