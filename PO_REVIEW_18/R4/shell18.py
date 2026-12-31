"""Complete the four coupled sectors from a raw physical band at the same frequency."""
import sys,inspect
from pathlib import Path
import numpy as np
from band18 import setup,sites,P,band
from band import ds,run,assemble,FREQ

def complete(work,tag,case):
    # Bound peak memory while running neighboring frequencies concurrently.
    # h accesses |h|, |h-1|, |h+1| with either sign. Retain the two
    # overlapping orders and validate every lookup against full tabulation.
    import windows
    original=inspect.getsource(windows.Windows)
    target="left,end=(0,self.mid+1) if self.data is None else (self.mid-1,M+2)"
    assert original.count(target)==1
    exec(original.replace(target,"left,end=(0,12) if self.data is None else (m-2,min(m+10,M+2))"),vars(windows))
    setup(case)
    # Use identical frequencies and meridian modes on both test drawings.
    # fixed.solve gets the nominal 10 GHz to request the full mode cap.
    # band.setup then passes the selected physical frequency to ds.solve.
    previous=run.solve.fixed.compress.run
    def select(*args,**kwargs):
        band.disk('read',work)
        return previous(*args,**kwargs)
    run.solve.fixed.compress.run=select
    sys.path.insert(0,str(P.parent/'R1'))
    from probe18 import Probe
    ds.sites18=sites(case)
    ds.Probe=Probe
    ds.work17=work
    ds.frequency17=FREQ[tag]
    ds.export17=assemble.export
    src=inspect.getsource(ds.solve)
    needle="    mixed=[Table(o,pos,M) for o in ss]"
    extra="""
    assert M==40 and f==frequency17 and accurate and N==19752
    assert abs(ss[0].k-2*np.pi*f/.299792458)<1.e-10
    assert abs(ss[1].k-ss[0].k)<1.e-10
    probe=Probe(work17,ss,t,ed,U,upper,center,width,R,ends,az,el,sites18)
"""
    assert src.count(needle)==1
    src=src.replace(needle,extra+needle)
    needle='        X=lu_solve(lu,V)'
    assert src.count(needle)==1
    src=src.replace(needle,needle+'''
        probe.add(h,Q,V,C,Vt,Ct,phase,phase_t,lu)''')
    src=src[:src.index('        if h not in {M,cap2}:continue')]+'''
        if h%8==0:log('mode',h)
    audits=np.array(Table.audits)
    del mixed
    for o in ss+[cross]:o.close_streaming()
    log("export")
    probe.save(work17/'interior.npz')
    raw=np.load(work17/'raw_info.npz')['cost']
    result=export17(work17,ed,N,U,split,bands,drives,fixed,root,xyz,log)
    result.update(audit=audits,body_cond=bc,assembly=assembly+raw[0],projected_error=err_t,
         cpu_s=time.process_time()-cpu+raw[0],wall_s=time.perf_counter()-start+raw[1],
         peak_MiB=max(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,raw[2]),
         window_check=window_check,GHz=f,raw=raw)
    np.savez_compressed(work17/'operator.npz',**result)
    log('finished')
    raise SystemExit
'''
    exec(src,vars(ds))
    run.solve.run(6,16,'cross')
if __name__=='__main__':complete(Path(sys.argv[1]),sys.argv[2],sys.argv[3])
