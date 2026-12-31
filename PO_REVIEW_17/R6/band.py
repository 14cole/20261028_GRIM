"""Evaluate each new frequency with the full quadrature on the unchanged drawing."""
from pathlib import Path
import inspect,sys,time,resource
import numpy as np
P=Path(__file__).resolve().parent
R16=P.parents[1]/'PO_REVIEW_16'
sys.path.insert(0,str(R16/'R1'))
import assemble
from assemble import ds,run,trial
sys.path.insert(0,str(R16/'R2'))
import finer
SOURCE=inspect.getsource(ds.fundamental)
FREQ={'low':9.9999,'center':10.,'high':10.0001}

def setup():
    trial.span12()
    ds.split=trial.adapt('A','T')
    import windows
    ds.window_check=windows.verify(ds.rings)
    windows.install(run.solve.fixed.compress)
    base=run.solve.fixed.compress.run
    def change(n,f,M,**kwargs):
        assert (n,f,M)==(6,10,40) and kwargs['accurate']
        return base(n,FREQ[sys.argv[2]],M,**kwargs)
    run.solve.fixed.compress.run=change

def disk(stage,work):
    s=SOURCE
    ds.path17=work/'raw.npy'
    ds.far17=finer.far_rule()
    a=s.index('    far,near,hi=')
    b=s.index('    bands=[]')
    save="""
    assert accurate and (N,count)==(19752,4938)
    far,near,hi=far17,fw.quad(6),fw.quad(16)
    k=2*np.pi*f/.299792458
    assert t.dtype==float and ed.dtype==np.int32 and t.flags.c_contiguous and ed.flags.c_contiguous
    z=np.lib.format.open_memmap(path17,mode='w+',shape=(count,4,count),dtype=complex)
    print('assembling',f,k,z.shape,flush=True)
    orbit(t.ctypes.data,len(t),N,ed.ctypes.data,far.ctypes.data,len(far),near.ctypes.data,len(near),
          hi.ctypes.data,len(hi),k,z.ctypes.data,perm.ctypes.data,count)
    z.flush()
    return k,perm
"""
    read="""
    assert accurate
    k=2*np.pi*f/.299792458
    with np.load(path17.parent/'raw_info.npz') as y:
        assert float(y['k'])==k
        for key,data in [('perm',perm),('ed',ed),('t',t)]:np.testing.assert_array_equal(y[key],data)
    z=np.load(path17,mmap_mode='r')
"""
    src=s[:a]+(save if stage=='build' else read+s[b:])
    exec(src,vars(ds))

def build(work):
    setup()
    def band_only(n,f,M,**kw):
        start,cpu=time.perf_counter(),time.process_time()
        disk('build',work)
        t,ed,_,N=ds.s.band('full',n,1,False,False)
        U=ds.s.transformation(t,ed,N)
        control=np.load(R16/'R2/mesh.npz')
        np.testing.assert_array_equal(t,control['t'])
        for name,q in [('far',ds.far17),('near',ds.fw.quad(6)),('hi',ds.fw.quad(16))]:
            np.testing.assert_array_equal(control[name],q)
        k,perm=ds.fundamental(t,ed,N,FREQ[sys.argv[2]],U,ds.geo.AZ[:18],ds.geo.EL,True)
        cost=[time.process_time()-cpu,time.perf_counter()-start,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024]
        np.savez_compressed(work/'raw_info.npz',k=k,perm=perm,ed=ed,t=t,cost=cost)
        print('full band ready',cost,flush=True)
        raise SystemExit
    run.solve.fixed.compress.run=band_only
    run.solve.run(6,16,'cross')
if __name__=='__main__':build(Path(sys.argv[1]))
