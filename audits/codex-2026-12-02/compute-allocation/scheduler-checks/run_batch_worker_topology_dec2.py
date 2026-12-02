from multiprocessing.pool import ThreadPool
import time,threading
from ghost_backend.hpc.scheduler import MemoryAwareDispatcher,cpu_reservations,assembly_threads_for_unit,detect_cores
from pathlib import Path
from ghost_backend.execution.options import cpu_allocation_scope
from ghost_backend.bor.solver import plan_bor_mode_workers
import os
def overlap(slots,cap=8,cores=8,mem=28):
    lock=threading.Lock()
    spans=[]
    def stub(n):
        t0=time.monotonic()
        time.sleep(.025)
        with lock:spans.append((t0,time.monotonic()))
    def err(_,e): raise e
    with ThreadPool(cap) as pool:
        MemoryAwareDispatcher(pool,mem,cap,cpu_budget=cores,poll_seconds=.001).run(list(slots),lambda n:(n,1.,(stub,(n,))),lambda n,r:None,err,lambda n:(1.,slots[n]))
    return max(sum(a<=t<b for a,b in spans) for t,_ in spans)
print("cpus",os.cpu_count(),detect_cores(),"quota",(Path('/sys/fs/cgroup/cpu.max').read_text().strip() if Path('/sys/fs/cgroup/cpu.max').exists() else 'unavailable'),flush=True)
for n in (2,3,4,8,10):
    pool=min(7,n)
    slots=cpu_reservations([(i,1,1.) for i in range(n)],8,pool,28,cap=8)
    print("2D",n,"jobs",pool,"pool",slots[0],"cpus each; real dispatcher overlap",overlap(slots,pool))
for per in (4,2,1):
    pool=8//per
    req={i:assembly_threads_for_unit(8,pool,28,1.) for i in range(10)}
    print("BoR local",per,"workers per frequency",pool,"pool",req[0],"cpus each; real dispatcher overlap",overlap(req,pool))
