"""Like Round 3 R5, warm once and measure five repeats in a fresh Linux process per mode."""
import subprocess
import sys
import resource
import time
from pathlib import Path


def worker(mode):
    from candidate import checks, trial
    from experiments import trial as earlier, np
    t = checks.boxes(.008835)
    az = np.arange(0., 360., 2.)
    def solve():
        return checks.saved(t, az, 40., [1., 3.4])
    with (earlier(True,False) if mode=='round3' else trial(mode=='candidate')):
        warm = solve()
        for i in range(5):
            cpu, start = time.process_time(), time.perf_counter()
            result = solve()
            wall, elapsed = time.perf_counter()-start, time.process_time()-cpu
            rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024.
            np.testing.assert_allclose(warm,result,rtol=1e-10,atol=1e-12)
            print(f"{mode},{i+1},{elapsed:.6f},{wall:.6f},{rss:.4f}",flush=True)


if __name__=='__main__':
    if len(sys.argv)>1:
        worker(sys.argv[1])
    else:
        p = Path(__file__).resolve()
        with (p.parent/"evidence/timing.csv").open('w') as out:
            print("mode,run,cpu_s,wall_s,peak_MiB",file=out,flush=True)
            for mode in ('stock','candidate','round3'):
                subprocess.run([sys.executable,'-B',str(p),mode],stdout=out,check=True)
