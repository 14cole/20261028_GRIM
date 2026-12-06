"""Measure whole-process speed and busy core equivalents using OS CPU deltas (includes native threads)."""
from pathlib import Path
import json, os, platform, subprocess, sys, time
import numpy as np
import psutil

here = Path(__file__).resolve().parents[1]
root, out = map(lambda d:Path(d).resolve(),sys.argv[1:])
out.mkdir(parents=True,exist_ok=True)
info={"cpu_count":os.cpu_count(),"affinity":sorted(os.sched_getaffinity(0)), "cpu_quota":Path("/sys/fs/cgroup/cpu.max").read_text().strip() if Path("/sys/fs/cgroup/cpu.max").exists() else None,"lscpu":subprocess.check_output(["lscpu"],text=True),"runs":[]}
for idx,cores in enumerate((1,2,4,4,2,1)):
    prefix=out/f"{idx}_{cores}"
    t=time.monotonic()
    proc=subprocess.Popen([sys.executable,here/"job.py",root,here/"regional.geo","6",prefix,"--cores",str(cores)],env={**os.environ,**{k:str(cores) for k in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS")}})
    obj=psutil.Process(proc.pid)
    samples=[]
    while proc.poll() is None:
        try:
            stat=obj.cpu_times()
            samples.append([time.monotonic()-t,stat.user+stat.system])
        except psutil.NoSuchProcess:
            break
        time.sleep(.1)
    wall=time.monotonic()-t
    if proc.wait():
        raise RuntimeError("job failed")
    with np.load(prefix.with_suffix(".npz")) as got, np.load(out/"0_1.npz") as ref:
        err={pol:float(np.max(abs(got[pol]-ref[pol]))/np.max(abs(ref[pol]))) for pol in got}
    rec=json.loads(prefix.with_suffix(".json").read_text())
    info["runs"].append({"cores":cores,"process_seconds":wall,"solver_wall":rec["wall"],"solver_cpu":rec["cpu"],"peak_mib":rec["peak_mib"],"field_errors":err,"cpu_samples":samples})
(out/"scaling.json").write_text(json.dumps(info,indent=1)+"\n")
