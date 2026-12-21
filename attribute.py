"""Untimed profiles of the candidate. Cumulative times overlap."""
from pathlib import Path
import cProfile,sys
from one import perform
from run import emit

def collect(root,case):
    profiler=cProfile.Profile()
    obj=profiler.runcall(perform,root,case,'trial','time',0,root)
    out=[]
    for r in profiler.getstats():
        code=r.code
        if not hasattr(code,'co_filename'):continue
        file=code.co_filename
        if '/ghost_backend/' not in file:continue
        if r.totaltime<0.01:continue
        out.append(dict(file=file.split('/ghost_backend/')[-1],line=code.co_firstlineno,
                        fn=code.co_name,count=r.callcount,seconds=r.totaltime,own=r.inlinetime))
    out.sort(key=lambda x:-x['seconds'])
    return dict(case=case,measurement=obj,profile=out)
if __name__=='__main__':
    with open(sys.argv[2],'xb') as f:
        for case in sys.argv[3:]:
            from multiprocessing import get_context
            with get_context('spawn').Pool(1) as pool:
                rec=pool.apply(collect,(Path(sys.argv[1]),case))
            print(case,rec['measurement']['seconds'],flush=True)
            emit(f,rec)
