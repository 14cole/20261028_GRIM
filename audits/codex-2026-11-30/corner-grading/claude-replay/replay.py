"""Bounded replay of Claude's fixture and worker with explicit child state observability."""
from pathlib import Path
import argparse, ast, json, multiprocessing as mp, os, resource, sys, time
import numpy as np
import psutil

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('source_dir', type=Path)
p.add_argument('checkout', type=Path)
p.add_argument('ghz',type=float)
p.add_argument('order',type=int)
p.add_argument('ratio',type=float)
p.add_argument('out',type=Path)
p.add_argument('--method',choices=['spawn','fork'],default='fork')
p.add_argument('--wall',type=float,default=14)
p.add_argument('--rss',type=float,default=450)
def run(args):
    sys.path.insert(0,str(args.source_dir.resolve()))
    os.environ['GRIM_ROOT']=str(args.checkout.resolve())
    import fixtures,methods
    text=fixtures.geo_text('wedge',pieces=dict.fromkeys(('outer','core'),fixtures.graded_breaks(fixtures.C0/(args.ghz*1e9)/np.sqrt(3.2)/5,2,args.ratio)))
    args.out.mkdir(exist_ok=True,parents=True)
    tag=f'{args.ghz:g}-p{args.order}-r{args.ratio}-{args.method}'
    (args.out/(tag+'.geo')).write_text(text)
    ctx=mp.get_context(args.method);q=ctx.Queue()
    t0=time.perf_counter();child=ctx.Process(target=worker,args=(q,args,text,tag));child.start()
    sample=[];last=0.;ps=psutil.Process(child.pid);reason=None;peak=0.
    while child.is_alive():
        try:
            rss=ps.memory_info().rss/2**20; c=ps.cpu_times();cpu=c.user+c.system
            peak=max(peak,rss);dt=time.perf_counter()-t0
            if dt-last>.4:sample.append([dt,cpu,rss]);last=dt
            if rss>args.rss:reason='diagnostic RSS limit';break
            if dt>args.wall:reason='diagnostic time limit';break
        except psutil.NoSuchProcess: break
        time.sleep(.04)
    if reason:child.terminate()
    child.join(4)
    if child.is_alive():child.kill();child.join()
    try:msg=q.get(timeout=.3)
    except Exception:msg=None
    r=dict(ghz=args.ghz,basis=args.order,ratio=args.ratio,start_method=args.method,exit=child.exitcode,
           diagnostic_stop=reason,result=msg,samples=sample,wall=time.perf_counter()-t0,peak_sampled_mib=peak)
    (args.out/(tag+'.json')).write_text(json.dumps(r,indent=2)+'\n')
    print(tag,reason or msg,round(r['wall'],1),round(peak),flush=True)

def worker(q,args,text,tag):
    sys.path.insert(0,str(args.source_dir.resolve()))
    import methods
    try:
        ang=np.arange(0,360,2)
        fields=methods.ghost(text,args.ghz,ang,threads=2,factorization='dense',basis_order=args.order)
        np.savez_compressed(args.out/(tag+'.npz'),angles=ang,TE=fields['TE'],TM=fields['TM'])
        q.put(dict(info=fields['info'],peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024))
    except Exception as e:q.put(dict(error=repr(e)))

if __name__=='__main__':
    run(p.parse_args())
