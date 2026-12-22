"""Explicit cases only. Always start with a new results directory."""
import argparse,os,sys,subprocess,time,json,hashlib
from pathlib import Path
from shapes import CASES
p=argparse.ArgumentParser()
for f in ('base','proxy','out'):p.add_argument(f,type=Path)
p.add_argument('keys',nargs='+')
p.add_argument('--times',type=int,default=0)
p.add_argument('--seed',type=int,default=0)
p.add_argument('--threads',type=int,default=1)
p.add_argument('--method',choices=['compressed','automatic'],default='compressed')
p.add_argument('--time-only', action='store_true')
p.add_argument('--arms',nargs='+',default=['stock','near','far','both'],choices=['stock','near','far','both'])
p.add_argument('--start',type=int,default=0)
a=p.parse_args()
if not __debug__ or len(set(a.arms))!=len(a.arms) or (a.time_only and a.times<1):p.error('check arms and repeats')
if any(k.startswith(('X_','GHOST_')) and k!='GHOST_2D_MIRROR_LU' for k in os.environ):p.error('start in a clean environment')
env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',GHOST_2D_MIRROR_LU='0',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
for n,key in enumerate(a.keys):
    if not key.replace('_','').replace('.','').isalnum() or '..' in key or key.startswith('.'):p.error('bad identifier')
    out=a.out/key
    out.mkdir(parents=True,exist_ok=False)
    def run(arm,tag):
        # Extra local scheduling margin for a busy host, outside child clocks.
        cg=Path('/sys/fs/cgroup')
        if os.name=='posix' and (cg/'memory.current').is_file() and (cg/'memory.max').is_file():
            maxbytes=(cg/'memory.max').read_text().strip()
            reserve=(4.6 if key.startswith('wide') or key in ('cyl768','extreme') else 2.5 if key in ('pebbles','talon','sails','stack') else 1.5)*2**30
            if maxbytes.isdigit():
                stop=time.monotonic()+1800
                while int(maxbytes)-int((cg/'memory.current').read_text())<reserve:
                    if time.monotonic()>stop:raise TimeoutError('host memory margin')
                    time.sleep(5)
        g=a.proxy if arm in ('far','both') else a.base
        start=time.perf_counter()
        subprocess.run([sys.executable,str(Path(__file__).with_name('run.py')),str(g.resolve()),key,arm,str(a.seed),str(out),tag,str(a.threads),a.method],check=True,env=env)
        wall=time.perf_counter()-start
        item=json.loads((out/(tag+'.json')).read_bytes())
        with (out/(tag+'.wall')).open('x') as f: f.write(str(wall))
        return item
    initial={}
    if not a.time_only:
        for arm in a.arms:initial[arm]=run(arm,arm)['fields']
        ref=run('dense','ref')
        assert set(ref['comparisons'])==set(a.arms) and all(set(b['audit'])==set(a.arms) for b in ref['batches'])
        for arm in a.arms:
            for i in range(len(ref['batches'])):(out/f'{arm}-x{i}.npy').unlink()
    for i in range(a.times):
        turn=(i+n+a.start)%len(a.arms)
        for arm in a.arms[turn:]+a.arms[:turn]:
            item=run(arm,f'time{arm}{i}')
            if item['fields']!=initial.setdefault(arm,item['fields']):raise ValueError('field drift')
