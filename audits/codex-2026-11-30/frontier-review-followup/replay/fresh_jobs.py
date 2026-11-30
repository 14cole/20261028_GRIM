"""Replay two unmodified Claude map jobs in fresh, one-BLAS-thread processes."""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
if __name__ == "__main__":
    p=argparse.ArgumentParser();p.add_argument("survey",type=Path);p.add_argument("main",type=Path);p.add_argument("--out",type=Path,default=HERE/"results/fresh")
    a=p.parse_args();survey=a.survey.resolve();a.out.mkdir(exist_ok=True,parents=True)
    env=dict(os.environ,GRIM_ROOT=str(a.main.resolve()),PYTHONPATH=str(survey.parents[1]/"claude-2026-11-29/discretization-study/vendor"),
             OPENBLAS_NUM_THREADS="1",MKL_NUM_THREADS="1",OMP_NUM_THREADS="1")
    rows=[]
    for c in ("rep3","near"):
        tag=f"tmap_{c}_5_1e-3";o=a.out/tag
        run=subprocess.run([sys.executable,str(survey/"tree.py"),str(o)+".tree.json",sys.executable,str(survey/"t2_job.py"),"tmap",c,"5","1e-3",str(o)],cwd=survey,env=env,text=True,capture_output=True,check=True)
        Path(str(o)+".log").write_text(run.stdout+run.stderr)
        j=json.loads(Path(str(o)+".json").read_text())
        x=np.load(str(o)+".npz");y=np.load(survey/"results/t2"/(tag+".npz"))
        assert x.files==y.files and x.files
        delta={k:float(np.max(abs(x[k]-y[k]))/np.max(abs(y[k]))) for k in x}
        rec=dict(case=c,accepted=j["published"],level=j.get("published_level"),max_delta_by_level=delta)
        rows.append(rec);print(rec,flush=True)
    (a.out/"checks.json").write_text(json.dumps(rows,indent=2)+"\n")
