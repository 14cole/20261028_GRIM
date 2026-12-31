"""Profile the interval between checks during a tall conductor factor."""
from argparse import ArgumentParser
from time import perf_counter,process_time
import numpy as np
from scipy.linalg import qr
from fullwave.blocked import thin_qr
from .metrics import report


def run(size,panel):
    rng = np.random.default_rng(801)
    shape = (size+36,size)
    a = rng.normal(size=shape)+1j*rng.normal(size=shape)
    times = []
    def measure():
        times.append(perf_counter())
        return False
    start = perf_counter()
    cpu = process_time()
    measure()
    if panel:
        q,r = thin_qr(a,measure,panel=panel)
    else:
        q,r = qr(a,mode='economic',check_finite=False)
    measure()
    proc = process_time()-cpu
    interval = np.diff(times)
    rng = np.random.default_rng(18)
    v = rng.normal(size=(size,16))+1j*rng.normal(size=(size,16))
    t = a@v
    residual = np.linalg.norm(q@(r@v)-t)/np.linalg.norm(t)
    unit = np.linalg.norm(q.conj().T@(q@v)-v)/np.linalg.norm(v)
    report('thin_qr',start,shape=shape,panel=panel,wall_s=times[-1]-times[0],cpu_s=proc,
           checks=len(times)-2,maximum_gap_s=float(interval.max()),
           reconstruction=float(residual),unitary=float(unit))


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--size',type=int,default=1581)
    p.add_argument('--panel',type=int,default=96)
    run(**vars(p.parse_args()))
