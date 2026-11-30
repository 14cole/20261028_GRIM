"""Matched two-resolution acceptance experiment on the same literal feature input."""
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import time
from types import SimpleNamespace
import numpy as np
from experiment import solve, file_text

HERE=Path(__file__).resolve().parent
SETTINGS = [('L',5,3,8,12,18),('Lwide',15,3,10,10,16),('twin',5,3,8,18,24)]
def job(case,method,ghz,sub,q,d0,d1,stem):
    import re
    a=SimpleNamespace(case=case,method=method,ghz=float(ghz),sub=int(sub),order=int(q),diagnostics=False,geo=stem.with_suffix('.geo'))
    a.geo.write_text(re.sub(r'properties: 2 [0-9]+ ','properties: 2 0 ',file_text(a.case,a.sub)))
    results=[]; records=[]
    for depth in (d0,d1):
        a.depth=int(depth)
        ang,fields,rec=solve(a)
        records.append(rec)
        results.append(fields)
    changes={key:float(np.max(np.abs(results[0][i]-results[1][i]))/np.max(np.abs(results[1][i])))
             for i,key in enumerate(('TM','TE'))}
    np.savez_compressed(stem.with_suffix('.npz'),angles=ang,TM=results[1][0],TE=results[1][1],TM_first=results[0][0],TE_first=results[0][1])
    record={'changes':changes, 'passed':max(changes.values())<1e-4, 'stages':records,
            'target':1e-4,'peak_mib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024}
    stem.with_suffix('.json').write_text(json.dumps(record,indent=2)+'\n')
if __name__=='__main__':
    if len(sys.argv)>1:
        job(*sys.argv[1:-1],Path(sys.argv[-1]))
    else:
        for case,f,s,q,d0,d1 in SETTINGS:
            for method in (['rcip','full'] if case!='twin' else ['rcip']):
                for rep in range(3 if case=='L' else 1):
                    dest=HERE/'results'/f'pair-{case}-{method}-{rep}'
                    if dest.with_suffix('.time.json').exists():continue
                    t=time.perf_counter()
                    proc=subprocess.run([sys.executable,__file__,case,method,*map(str,(f,s,q,d0,d1,dest))],
                        env=dict(os.environ,OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1'),capture_output=True,text=True)
                    dest.with_suffix('.log').write_text(proc.stdout+proc.stderr)
                    dest.with_suffix('.time.json').write_text(json.dumps(dict(process_wall_s=time.perf_counter()-t,returncode=proc.returncode))+'\n')
                    print(dest.name,proc.returncode,flush=True)
