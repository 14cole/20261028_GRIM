"""Read-path benchmark. Large sample grid is a storage fixture only, not a computation."""
from workflow_cases import *
from GRIM_Backend.po import runs
from GRIM_Backend.datasets.grid import RcsGrid
import inspect, textwrap, gc, tracemalloc

def prepare(d):
    p=d/'one.stl'
    plate(p)
    seed=d/'one.grim'
    solve(**args(p,seed))
    with np.load(seed) as g: params=dict(g)
    shape=(360,15,101,3)
    a,e,f,h=shape
    params.update(azimuths=np.arange(a,dtype=float),elevations=np.arange(e,dtype=float),
                  frequencies=np.linspace(1,10,f))
    rng=np.random.default_rng(375)
    part=rng.standard_normal((a,e,f,h))+1j*rng.standard_normal((a,e,f,h))
    part[...,2]*=1e-6
    part[::4,:,:,2]=0
    params['rcs_complex']=part
    # Only the array representation and axis order are under test.
    archive=d/'storage-only.grim'
    with archive.open('wb') as stream:np.savez_compressed(stream,**params)
    return archive

def blocked(grid):
    shape=grid.power.shape
    levels=np.empty(shape,float)
    for i in range(0,shape[0],12):
        part=levels[i:i+12]
        np.log10(grid.power_slice(slice(i,i+12)),out=part)
        part*=10
    return levels
def alternative():
    fn=textwrap.dedent(inspect.getsource(Run.read))
    expr='10.0 * np.log10(np.asarray(grid.rcs_power, float))'
    assert expr in fn
    ns=dict(vars(runs),blocked=blocked)
    exec(fn.replace(expr,'blocked(grid)'),ns)
    return ns['read']
def bench(archive):
    readers=[Run.read,alternative()]
    def call(i):
        r=Run(archive)
        readers[i](r)
        return r.levels
    old,new=call(0),call(1)
    print('levels bytes',sum(a.nbytes for a in old.values()),'max error')
    for name in old:
        print(name,np.max(abs(old[name][np.isfinite(old[name])]-new[name][np.isfinite(old[name])])))
        assert np.array_equal(old[name],new[name],equal_nan=True)
    del old,new
    rows=[]
    for repeat in range(3):
        for i in [0,1,1,0]:
            gc.collect()
            t=time.process_time()
            view=call(i)
            rows.append((i,time.process_time()-t))
            del view
    for i in [0,1]:
        cpu=[v for k,v in rows if i==k]
        gc.collect()
        tracemalloc.start()
        view=call(i)
        hold,peak=tracemalloc.get_traced_memory()
        tracemalloc.stop()
        del view
        print('prototype',bool(i),'CPU seconds',cpu,'median',np.median(cpu),'held',hold,'peak',peak)
if __name__=='__main__':
    with TemporaryDirectory(dir='.') as tmp:
        path=prepare(Path(tmp).resolve())
        print('archive bytes',path.stat().st_size)
        bench(path)
