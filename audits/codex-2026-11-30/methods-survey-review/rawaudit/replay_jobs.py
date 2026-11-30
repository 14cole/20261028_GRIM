"""Rerun all four (6,6) jobs independently in fresh processes; compare all archived angles."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from study_paths import RECORDS, SURVEY, OUT
from rescore import CASES, errs, read

env={**os.environ,"OMP_NUM_THREADS":"1","OPENBLAS_NUM_THREADS":"1","MKL_NUM_THREADS":"1"}
rows=[]
for name, ghz in CASES:
    stem=f"nystrom_{name}_{ghz}_6_6"
    prefix=OUT/stem
    begin=time.perf_counter()
    run=subprocess.run([sys.executable,str(SURVEY/"job.py"),"nystrom","6","6",name,ghz,str(prefix)],
                       stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,env=env,check=True)
    total=time.perf_counter()-begin
    rec=json.loads(Path(str(prefix)+".json").read_text())
    if not rec["published"]:
        raise RuntimeError(run.stdout)
    fields=read(Path(str(prefix)+".npz"))
    prior=read(RECORDS/"jobs"/(stem+".npz"))
    rows.append(dict(job=stem,external_wall_s=total,reported_wall_s=rec["wall_s"],
                     peak_rss_mib=rec["peak_rss_mib"],difference=errs(fields,prior)))
(OUT/"fresh_jobs.json").write_text(json.dumps(rows,indent=2)+"\n")
print(json.dumps(rows,indent=2))
