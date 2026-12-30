"""Run each benchmark in a fresh Linux process, each after a warm-up."""
import resource
import subprocess
import sys
import time
from pathlib import Path


def worker(name, changed):
    from experiments import boundary_fields, checks, coated, carried, mixed, trial, F, GRAZE, np
    if name == 'joint':
        t = checks.boxes(.008835)
        az = np.arange(0., 360., 2.)
        job = lambda: checks.saved(t, az, 40., [1., 3.4])
    elif name == 'split':
        z = np.full(501,100.+80j)
        z[0] = 0.
        job = lambda: boundary_fields(z)
    else:
        t, skin, z = coated("taper")
        if name == 'taper_mixed':
            z = mixed(z)
        job = lambda: carried(t,GRAZE,16.,F,z,skin)[0]
    with trial(changed,changed):
        warm = job()
        for i in range(5):
            cpu, start = time.process_time(), time.perf_counter()
            result = job()
            wall, elapsed = time.perf_counter()-start, time.process_time()-cpu
            rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024.
            np.testing.assert_allclose(warm,result,rtol=1e-10,atol=1e-12)
            print(f"{name},{int(changed)},{i+1},{elapsed:.6f},{wall:.6f},{rss:.4f}",flush=True)


if __name__=="__main__":
    if len(sys.argv)>1:
        worker(sys.argv[1],bool(int(sys.argv[2])))
    else:
        p = Path(__file__).resolve()
        with (p.parent/"evidence/timing.csv").open('w') as out:
            print("case,trial,run,cpu_s,wall_s,peak_MiB",file=out,flush=True)
            for i,name in enumerate(["joint","taper_mixed","taper_fixed","split"]):
                for changed in (i%2,1-i%2):
                    print(name,changed,flush=True)
                    subprocess.run([sys.executable,"-B",str(p),name,str(changed)],stdout=out,check=True)
