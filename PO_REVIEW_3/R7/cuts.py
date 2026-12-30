"""Physically identical radar run. Shift only the starting phase of the outline search."""
from geometry import *
from contextlib import ExitStack
from tempfile import TemporaryDirectory
from ghost_backend.execution import options
sys.path.insert(0,str(HERE.parent/'R2'))
from regressions import write_stl
az=np.arange(0,360,12)
el=[0.,15.]
def run(i,trial,offset,d):
    t,_,rot,shift,info=fixture(i)
    t=t@rot.T+shift
    if info['binary32']:t=t.astype('f4').astype(float)
    mesh=d/'control.stl'
    write_stl(mesh,t)
    raw=rb._cut
    old=consensus if trial else rb.find_round_body
    def rotated(c,r,h,w,a):return raw(c,r,h,w,a+np.radians(offset))
    log=[]
    def observe(*args,**kwargs):
        result=old(*args,**kwargs)
        log.append(result.outline[:,0].max()*1000)
        return result
    start=time.perf_counter()
    with ExitStack() as ctx:
        ctx.enter_context(patch.dict(old.__globals__,{'_cut':rotated}))
        ctx.enter_context(patch.object(rb,'find_round_body',observe))
        ctx.enter_context(patch.object(options,'fresh_cpu_budget',return_value=1))
        result=m.estimate_body_from_mesh(mesh,units='meters',output_grim=d/'x.grim',round_body=True,
                  frequencies_ghz=[1.],azimuths_deg=az,elevations_deg=el)
        with np.load(result['output']) as z:
            value=z['rcs_complex'][:,:,0,:2]
    seconds=time.perf_counter()-start
    assert len(log)==1 and np.isfinite(value).all()
    print(i,trial,offset,log,seconds,flush=True)
    return value,log[0],seconds,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
if __name__=='__main__':
    for i in map(int,sys.argv[1:]):
        with TemporaryDirectory() as tmp:
            raw=[run(i,mode,step,Path(tmp)) for mode in (False,True) for step in [0,15]]
            np.savez(HERE/f'cuts_{i}.npz',az=az,el=el,amp=np.stack([row[0] for row in raw]),
                     metadata=np.array([row[1:] for row in raw]))
