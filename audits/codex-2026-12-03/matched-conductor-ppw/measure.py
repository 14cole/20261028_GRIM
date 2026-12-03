"""Counterbalanced same-host comparison, bounded to two hardware cores with local field files."""
import argparse
import itertools
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import time

import numpy as np
from fixtures import write

p=argparse.ArgumentParser()
p.add_argument('repo',type=Path);p.add_argument('out',type=Path);p.add_argument('--ppw',type=int,choices=[20,80],required=True)
args=p.parse_args(); repo=args.repo.resolve(); out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
cpu_top=Path('/sys/devices/system/cpu')
physical={}
for cpu in sorted(os.sched_getaffinity(0)):
    pair=tuple((cpu_top/f'cpu{cpu}'/'topology'/k).read_text().strip() for k in ('physical_package_id','core_id'))
    physical.setdefault(pair,cpu)
assert len(physical)>=2,physical
quota=Path('/sys/fs/cgroup/cpu.max')
cpu_max=quota.read_text().strip() if quota.exists() else None
assert not cpu_max or cpu_max.split()[0]=='max' or int(cpu_max.split()[0])>=2*int(cpu_max.split()[1]),cpu_max
chosen=list(physical.values())[:2]
os.sched_setaffinity(0,set(chosen))
info=next(s.split(':',1)[1].strip() for s in Path('/proc/cpuinfo').read_text().splitlines() if s.startswith('model name'))
host=dict(model=info,kernel=platform.release(),physical_before_affinity=len(physical),cpu_max=cpu_max,pinned_cpus=chosen)
names=('pentagon','comb')
meta={s:write(out/(s+'.geo'),s,args.ppw) for s in names}
assert all(abs(v['mean_ppw']/args.ppw-1)<.01 for v in meta.values())
print('HOST',json.dumps(host),flush=True)
print('GEOMETRY',json.dumps(meta),flush=True)
forward=[('pentagon','dense'),('comb','compressed'),('pentagon','compressed'),('comb','dense')]
runs=[]
for phase,items in enumerate([forward,forward[::-1]],1):
    for shape,mode in items:
        prefix=out/f'{shape}_{mode}_{phase}'
        cmd=[sys.executable,str(Path(__file__).with_name('job.py')),str(repo),str(out/(shape+'.geo')),mode,str(prefix)]
        t=time.monotonic()
        try:
            result=subprocess.run(cmd,timeout=600)
            status=result.returncode
        except subprocess.TimeoutExpired:
            status='timeout'
        seconds=time.monotonic()-t
        record=dict(shape=shape,mode=mode,phase=phase,process_wall_s=seconds,exit_status=status)
        if prefix.with_suffix('.json').exists():
            record.update(json.loads(prefix.with_suffix('.json').read_text()))
        runs.append(record)
        print('JOB',json.dumps(record),flush=True)
        (out/'run-summary.json').write_text(json.dumps(dict(host=host,fixtures=meta,runs=runs),indent=2))
comparisons={}
for name in names:
    rows=[r for r in runs if r['shape']==name]
    if any(r['exit_status']!=0 for r in rows):
        comparisons[name]=dict(outcome='incomplete',statuses=[r['exit_status'] for r in rows])
        continue
    times={mode:[r['process_wall_s'] for r in rows if r['mode']==mode] for mode in ('dense','compressed')}
    ratio=[c/d for c,d in zip(times['compressed'],times['dense'])]
    err={k:0. for k in ('TE','TM')}
    for i,j in itertools.product((1,2), repeat=2):
        with np.load(out/f'{name}_dense_{i}.npz') as dense, np.load(out/f'{name}_compressed_{j}.npz') as compressed:
            for k in err:
                err[k]=max(err[k],float(np.max(abs(dense[k]-compressed[k]))/np.max(abs(dense[k]))))
    comparisons[name]=dict(outcome='complete',ppw=args.ppw,ratio_by_round=ratio,
                           compressed_over_dense=statistics.median(times['compressed'])/statistics.median(times['dense']),
                           peak_normalized_complex_error=err)
    assert max(err.values())<=1e-8
print('COMPARISONS', json.dumps(comparisons), flush=True)
(out/'run-summary.json').write_text(json.dumps(dict(host=host,fixtures=meta,runs=runs,comparisons=comparisons),indent=2))
assert all(r['exit_status']==0 for r in runs)
