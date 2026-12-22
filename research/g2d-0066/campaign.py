"""Run from the isolated working folder. Never share output with other sessions."""
import os,sys,subprocess,json,concurrent.futures,time
from pathlib import Path
panel='notch fin shield lip ramp strips prism magnet foil backed offset insert gap islands bridge loose'.split()
transfer='offsetP2 finP3 talon pebbles sails stack ecc loss cyl192 cyl384 cyl768 extreme'.split()
variants=['parent','solo','half','combo']
arms={a:'parent' for a in variants}
arms['ref']='stock'
arms['lean']='lean'
def run(d,k,a,tag,rep=0,threads=1,backend='compressed',kit='lab'):
    d.mkdir(parents=True,exist_ok=True)
    j=d/(tag+'.json')
    if j.exists():
        assert json.loads(j.read_bytes())['key']==k
        return
    with (d/(tag+'.log')).open('ab') as log:
        start=time.perf_counter()
        code=subprocess.call([sys.executable,kit+'/run.py',arms[a],k,{'ref':'dense','stock':'stock'}.get(a,'both'),str(rep),str(d),tag,str(threads),backend],stdout=log,stderr=log)
    (d/(tag+'.wall')).write_text(str(time.perf_counter()-start)+'\n')
    if code or not j.is_file():
        raise RuntimeError((str(d),tag,code))
    r=json.loads(j.read_bytes())
    print(d,tag,round(r['seconds'],2),round(r['peak']),flush=True)
def audit(path,k,variants,rep=0,threads=1,backend='compressed',kit='lab'):
    d=Path(path)/k
    for a in variants+['ref']:
        run(d,k,a,a,rep,threads,backend,kit)
    j=json.loads((d/'ref.json').read_bytes())
    assert sorted(j['comparisons'])==sorted(variants)
    for a in variants:
        for i in range(4):
            (d/f'{a}-x{i}.npy').unlink(missing_ok=True)
def timepair(path,k,rounds,variants=('old','new'),threads=1,kit='lab'):
    d=Path(path)/k
    for i in range(rounds):
        for a in (variants if (i+panel.index(k) if k in panel else i)%2==0 else variants[::-1]):
            run(d,k,a,f'time{i}{a}',threads=threads,kit=kit)
def many(fn,keys,n):
    with concurrent.futures.ThreadPoolExecutor(n) as workers:
        jobs=[workers.submit(fn,key) for key in keys]
        for j in concurrent.futures.as_completed(jobs):
            if j.exception(): print('FAIL',j.exception(),flush=True)
        for j in jobs:j.result()
if __name__=='__main__':
    job=sys.argv[1]
    keys=sys.argv[2:] or panel+transfer
    if job=='audit':
        many(lambda k:audit('audits',k,variants),keys,3)
    if job=='time':
        many(lambda k:timepair('times',k,3,variants),keys,4)
