"""Unmodified and independently lifted fields. Everything is imported from scratch."""
import time,resource,sys,csv
from contextlib import nullcontext
from rigs import *

def clock():return time.process_time(),time.perf_counter()
def elapsed(start):return [a-b for a,b in zip(clock(),start)]+[resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024]
def field(body,el,f,e):
    d,p=radar_frame_basis(AZ,[el],90.)
    y=body.fields(d,f,workers=1,edges=e)
    H=y[:,:,[0,2,2,1]].reshape(len(AZ),len(f),2,2)
    return np.einsum('nai,nfab,nbi->nfi',p,H,p)

def prepare(t,bounce=1):
    s=m.MeshShape(m.to_axis_frame(t))
    assert not s.open_part_count
    return m.MeshBody(s,bounces=bounce)

def solve(mode):
    assert mode in ('stock','trial')
    results={}
    with (HERE/f'{mode}_timing.csv').open('w') as fp,(independent() if mode=='trial' else nullcontext()):
        log=csv.writer(fp,lineterminator='\n')
        log.writerow('suite case triangles el_deg GHz bounces list_GHz lifts_mm weights cpu_s wall_s peak_MiB'.split())
        for suite,name,t,el,f,batch,bounce in jobs():
            fields=[]
            for ff in ([f],batch):
                start=clock()
                body=prepare(t,bounce)
                e=body.edges_at(ff)
                k=ff.index(f)
                x=field(body,el,ff,e)[:,k]
                cost=elapsed(start)
                weights=e.low.share@e.rungs[:,k]
                def values(arr):return '/'.join(map(str,arr))
                log.writerow([suite,name,len(t),el,f,bounce or 'auto',values(ff),values(e.low.height*1e3),values(weights),*cost])
                fields.append(x)
            results[f'{suite}_{name}']=np.stack(fields)
            delta=db(fields[1])-db(fields[0])
            print(mode,suite,name,len(t),abs(delta).max(),(abs(delta)>1.e-6).sum(),(abs(delta)>3).sum(),flush=True)
            fp.flush()
    np.savez_compressed(HERE/f'{mode}.npz',**results)
    origin()
if __name__=='__main__':solve(sys.argv[1])
