"""Synchronized paired comparisons with the two variants swapping physical cores."""
from campaign import arms, Path
from meter import trial
import multiprocessing as mp
import os
import sys

def one(case,arm,round_no,cpu,barrier):
    os.sched_setaffinity(0,{cpu})
    arms['shared']='shared'
    barrier.wait(timeout=30)
    trial('cross',case,arm,round_no,backend='automatic')

if __name__=='__main__':
    cpus=list(map(int,sys.argv[1:]))
    assert len(set(cpus))==len(cpus)==2
    ctx=mp.get_context('spawn')
    for k in ('wideinsert_16_2.5','wideember_8.2_2'):
        for r in [0,1]:
            latch=ctx.Barrier(2)
            jobs=[ctx.Process(target=one,args=(k,arm,r,cpus[i^r],latch)) for i,arm in enumerate(['parent','shared'])]
            for job in jobs:job.start()
            for job in jobs:job.join()
            assert not any(job.exitcode for job in jobs)
