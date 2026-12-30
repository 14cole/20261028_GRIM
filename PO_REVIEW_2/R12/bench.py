from study import *
import ctypes as ct
import subprocess,tempfile,time,resource,csv
from GRIM_Backend.po.calculation import mesh_estimate as m

def native(folder):
    path=folder/'phase.so'
    subprocess.run(['cc','-O3','-fPIC','-shared',str(HERE/'phase.c'),'-lm','-o',str(path)],check=True)
    fn=ct.CDLL(str(path)).phase
    fn.argtypes=[ct.c_size_t]+[ct.c_void_p]*4
    fn.restype=None
    def apply(a,b,c):
        a,b,c=[np.ascontiguousarray(x,dtype=np.float64) for x in (a,b,c)]
        assert a.shape==b.shape==c.shape
        z=np.empty(a.shape,complex)
        fn(a.size,a.ctypes.data,b.ctypes.data,c.ctypes.data,z.ctypes.data)
        return z
    return apply

def trial(folder,method,base):
    if method=='native':
        fn=native(folder)
        rng=np.random.default_rng(234)
        a,b,c=rng.normal(size=(3,100000))*200
        b[:10000]=a[:10000]
        c[:2000]=a[:2000]
        c[2000:5000]=a[2000:5000]+.00099
        print('phase max',abs(fn(a,b,c)-m._phase_integral(a,b,c)).max(),flush=True)
        m._phase_integral=fn
    lookup={}
    original=m._phase_integral
    hits=0
    def cached(*args):
        nonlocal hits
        key=(args[0].shape,*(q.tobytes() for q in args))
        if key in lookup:
            hits+=1
            return lookup[key]
        z=lookup[key]=original(*args)
        return z
    if method in ['coats','shapes']:m._phase_integral=cached
    pairs=list(fixtures(folder))
    rows=[]
    start=time.perf_counter(),time.process_time()
    for i,(mesh,coat) in enumerate(pairs):
        if i%2==0 and method=='coats':lookup.clear()
        info=m.estimate_body_from_mesh(mesh,units='meters',output_grim=folder/f'{i}.grim',
             frequencies_ghz=FREQ,azimuths_deg=AZ,elevations_deg=EL,coating=coat)
        with np.load(info['output']) as file:
            x=file['rcs_complex']
        path=base/f'{i}.npy'
        if method=='stock':np.save(path,x)
        y=np.load(path)
        assert y.shape==x.shape==(360,4,50,3)
        diff=abs(x-y).max()
        assert diff<1e-10
        delta=abs(10*np.log10(4*np.pi*abs(x)**2+1e-100)-10*np.log10(4*np.pi*abs(y)**2+1e-100))
        rows.append([method,mesh.stem,coat.stem,time.perf_counter()-start[0],time.process_time()-start[1],
                     resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,hits,len(lookup),
                     diff,delta.max(),np.count_nonzero(delta>3),np.count_nonzero(x!=y)])
        print(rows[-1],flush=True)
    with (HERE/os.environ.get('REVIEW_TRIAL','')/(method+'.csv')).open('w') as out:
        w=csv.writer(out,lineterminator='\n')
        w.writerow('trial mesh coating cumulative_wall_s cumulative_cpu_s max_MiB cumulative_hits entries max_abs_m max_abs_dB changed_over3 unequal'.split())
        w.writerows(rows)
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as d:
        trial(Path(d),sys.argv[1],Path(sys.argv[2]))
