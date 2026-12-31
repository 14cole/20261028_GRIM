"""Check the memory-backed solver against a physical dense QR on a compact D fin mesh."""
import time
from reference19 import *

def make():
    src=inspect.getsource(mesh.make)
    old='(12.,.018,.004,.022,0.,.005)'
    assert src.count(old)==1
    scope={}
    exec(src.replace(old,repr(DRAWINGS['D'])),vars(mesh),scope)
    with patch.object(mesh,'make',scope['make']):
        return stream.make(2,2,2,True)

def run(folder):
    work=Work(folder)
    t,w=time.process_time(),time.perf_counter()
    writer=np.savez_compressed
    def save(dest,**z):
        assert dest==model.HERE/'compact.npz'
        z.update(case='D',all_cost=model.elapsed(t,w))
        writer(HERE/'compact.npz',**z)
    with ExitStack() as stack:
        stack.enter_context(patch.dict(model.sets,compact=('A',5000.,RULE,2)))
        stack.enter_context(patch.object(stream,'slab',Work.slab))
        for target in [model,connected]:
            stack.enter_context(patch.object(target,'vehicle',lambda _:make()))
        stack.enter_context(patch.object(np,'savez_compressed',save))
        model.build(work,'compact')
        solve=ram_solver()
        solve(work,'compact')

if __name__=='__main__':run(Path(sys.argv[1]))
