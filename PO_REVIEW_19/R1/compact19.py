"""Independent full physical QR on a compact, still 192-sector conductor."""
import design19,project19,solve19
from design19 import *

def small(case):
    assert case=='A'
    v=mesh.make(2,M,False,compact=True,radial=2)
    v[-1].update(compact=True)
    return v

def run(work):
    start=time.process_time(),time.perf_counter()
    scratch=work/'compact'
    scratch.mkdir(exist_ok=True)
    for name in ('enhanced','inside.so'):
        dest=scratch/name
        if not dest.exists():dest.symlink_to((work/name).resolve())
    save=np.savez_compressed
    def capture(path,**data):
        assert path==HERE/'compact.npz'
        data.update(full_cost=elapsed(*start))
        save(path,**data)
    with patch.object(design19,'draw',small),patch.object(project19,'draw',small),patch.object(solve19,'draw',small):
        design19.wall(scratch)
        project19.assemble(scratch,'A')
        with patch.object(np,'savez_compressed',capture):solve19.solve(scratch,'A',True)
if __name__=='__main__':run(Path(sys.argv[1]))
