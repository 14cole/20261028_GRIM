"""Compare unmodified automatic dispatch and bounded widths. One whole sweep at a time."""
import gzip,json,os,time,sys,tempfile,subprocess,hashlib
from pathlib import Path
import numpy as np
from work import FIRST,SECOND,grid
from panel import errors

HERE=Path(__file__).resolve().parent

def save(out,row):
    out.write(gzip.compress((json.dumps(row,allow_nan=False,separators=(',',':'))+'\n').encode(),mtime=0))
    out.flush()

def run_case(root,key,method):
    with tempfile.TemporaryDirectory() as folder:
        base=Path(folder)
        (base/'raw').mkdir()
        env=dict(os.environ,G=str(root),PYTHONPATH=os.pathsep.join([str(root),str(base),str(HERE),
                  os.environ['U'],os.environ['K']+'/src']))
        # Retain launch, force strict gating and exclude per-frequency status file writes.
        source=(Path(os.environ['K'])/'src/run.py').read_text()
        assert source.count('strict_quality_gate=False')==1
        source=source.replace('strict_quality_gate=False','strict_quality_gate=True')
        source='\n'.join(line for line in source.splitlines() if 'status.tmp' not in line)
        (base/'run.py').write_text(source)
        start=time.perf_counter()
        proc=subprocess.run([sys.executable,'-B',str(HERE/'work.py'),key,'probe',method],
                     cwd=base,env=env,capture_output=True,text=True)
        cold=time.perf_counter()-start
        if proc.returncode:
            print(proc.stderr[-1200:],file=sys.stderr)
            raise RuntimeError((key,method,proc.returncode))
        j=json.loads((base/'raw/probe.json').read_bytes())
        x=np.load(base/'raw/probe.npy',allow_pickle=False)
        assert x.shape==(len(grid(key)),361,2) and np.isfinite(x).all()
        assert j['digest']==hashlib.sha256(x.tobytes()).hexdigest() and j['gates']
        p=j['exec']
        jobs=j['jobs']
        deferred={m['frequency_ghz']:m['message'] for m in p.get('memory_deferrals',[])}
        assert {r['f'] for r in jobs if not r.get('ok')}==set(deferred)
        if deferred: print("Recovered",key,method,len(deferred),flush=True)
        assert p['computed_frequencies']==len(j['f'])
        assert p.get('peak_reserved_gib',0)<=j['budget']+1e-7
        assert p.get('cpu_budget',4)<=4
        finished=sorted(j['finished'],key=lambda v:v['f'])
        assert [r['f'] for r in finished]==j['f']==grid(key)
        phases=[]
        for info in finished:
            row={k:info[k] for k in ('f','n','backend','gate','cond','wall','t')}
            row['failed']=len(info['attempts'])
            row['stages']={k:info['stages'].get(k,0.) for k in
                           ('operators','hmatrix_assembly','factorization','linear_solve','rhs_compression')}
            phases.append(row)
        done=sorted(t['t'] for t in phases)
        row=dict(case=key,arm=method,scene=j['snapshot'],digest=j['digest'],wall=j['wall'],cold=cold,
                 width=p.get('workers',1),active=p.get('maximum_active_workers',1),rss=j['peak_mib'][0],
                 pss=j['peak_mib'][1],private=j['peak_mib'][2],samples=j['samples'],
                 reserved=p.get('peak_reserved_gib'),budget=j['budget'],end_gap=done[-1]-done[-2],
                 first=done[0],drain=j['wall']-done[-1],points=phases,
                 workers=[dict(deferred=deferred.get(t['f']),**{k:t[k] for k in ('f','grant','cpus','start','end','hwm')}) for t in jobs],
                 cost=sum(t['cost'] for t in j['plans'][0]['jobs']) if j['plans'] else None)
        print(key,method,row['width'],round(row['wall'],2),round(row['rss']),flush=True)
        return row,x

def main(target,start=0):
    assert __debug__
    root=Path(os.environ['G'])
    with Path(target).open('xb') as out:
        for i,key in enumerate(FIRST+SECOND):
            if i<start: continue
            ref=None
            for r in range(3 if key in FIRST else 1):
                order=['auto','2','4']
                k=(i+r)%3
                rows=[]
                for arm in order[k:]+order[:k]:
                    row,x=run_case(root,key,arm)
                    rows.append((row,x))
                    if arm=='auto' and ref is None:ref=x
                if next(v['width'] for v,_ in rows if v['arm']=='auto')!=1:
                    rows.append(run_case(root,key,'1'))
                for z,x in rows:
                    z.update(repeat=r,vs_auto=[errors(t,u) for t,u in zip(x,ref)])
                    save(out,z)
                if r==0 and os.environ.get('KEEP'):
                    np.save(Path(os.environ['KEEP'])/(key+'.npy'),ref,allow_pickle=False)
if __name__=='__main__':main(sys.argv[1],int(sys.argv[2]) if len(sys.argv)>2 else 0)
