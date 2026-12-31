"""Validate the changed fin generator and constraints against dense physical QR."""
from solve18 import *
import time

def run(work):
    # The compact test is a different body. Simplify the forward profile
    # and use just two patches on each of the broad-face coordinates.
    t,w=time.process_time(),time.perf_counter()
    keep=np.savez_compressed
    def write(dest,**data):
        assert dest==R15/'R2/compact.npz'
        data['case']='C'
        data['all_cost']=model.elapsed(t,w)
        keep(HERE/'compact.npz',**data)
    with patch.object(model.mesh,'make',generator()):
        model.build(work,'compact')
        with patch.object(np,'savez_compressed',write):
            connected.run(work,'compact')
if __name__=='__main__':run(Path(sys.argv[1]))
