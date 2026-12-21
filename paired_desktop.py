"""One timed request at a time, alternating order under an outer watchdog."""
import os,sys,subprocess,json,signal,time
from pathlib import Path
jobs=[
    ("notch off 2 mono 12 2",3),
    ("magnet on 2 adaptive 16 3",3),
    ("prism slow 2 recovery 16 5",3),
    ("offset on 2 compressed 14 3",3),
    ("backed on 3 mono 20 6",3),
    ("ramp off 2 mono 45 4",2),
    ("shield on 2 mono 24 3",2),
    ("islands off 2 mono 15 3",2),
    ("bridge on 2 mono 24 2",2),
    ("notch on 2 bi 15 2",2),
    ("notch on 2 mono 12 2",2),
    ("fin off 4 mono 45 8",2),
    ("gap off 2 adaptive 14 3",2)]
if __name__=='__main__':
    prefix=sys.argv[1]
    items=[('shield on 2 mono 24 3',2),('notch on 2 bi 15 2',2),('gap off 2 adaptive 14 3',2),('offset on auto recovery 48 4',3),('backed off auto adaptive 48 4',3),('cyl on 2 bor 0 2',2)]
    paths=['base','tools/GHOST'] if prefix=='main' else ['p79/tools/GHOST','combo/tools/GHOST']
    if len(sys.argv)>2: items=[(s,2) for s in sys.argv[2:]]
    npairs=0
    for j,(job,n) in enumerate(items):
        for i in range(n):
            npairs+=1
            pair=[]
            for version in ([0,1] if npairs%2 else [1,0]):
                from verify_sources import verify
                verify(paths[version])
                env=dict(os.environ,PYTHONPATH=str(Path(paths[version]).resolve())+os.pathsep+os.environ['PYTHONPATH'])
                start=time.monotonic()
                proc=subprocess.Popen([sys.executable,'bor.py' if ' bor ' in job else 'desktop.py',*job.split()],env=env,start_new_session=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
                try:out,err=proc.communicate(timeout=70)
                except subprocess.TimeoutExpired:
                    os.killpg(proc.pid,signal.SIGKILL)
                    out,err=proc.communicate()
                wall=time.monotonic()-start
                row=dict(tree=prefix,job=job,pair=npairs,version=version,wall=wall,exit=proc.returncode)
                if proc.returncode or err:
                    print(row,err[-900:],flush=True)
                    with open(prefix+'.stderr','a') as log:print(row,err,file=log)
                if not proc.returncode: row.update(json.loads(out.strip().splitlines()[-1]))
                print(json.dumps(row),file=open(prefix+'.jsonl','a'))
                pair.append(row)
            if all('digest' in r for r in pair):assert pair[0]['digest']==pair[1]['digest']
            print(npairs,job, [round(r['wall'],2) for r in pair],flush=True)
