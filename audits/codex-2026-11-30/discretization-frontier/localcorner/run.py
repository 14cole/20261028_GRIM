"""Run every configuration in its own process; times include Python startup and field export."""
from pathlib import Path
import argparse
import os
import sys
import json
import subprocess
import time

p=argparse.ArgumentParser()
p.add_argument('checkout',type=Path)
p.add_argument('--subset',default='')
args=p.parse_args()
here=Path(__file__).resolve().parent
os.chdir(here)
env={**os.environ,'OPENBLAS_NUM_THREADS':'1','MKL_NUM_THREADS':'1','OMP_NUM_THREADS':'1','PYTHONDONTWRITEBYTECODE':'1'}
cases=[]
def add(case,m,s,d,q,f,suffix=''):
    tag=f'{case}{f:.14g}-{m}-s{s}-d{d}-q{q}{suffix}'.replace('.', 'p')
    cases.append((tag,[case,m,str(s),str(d),str(q),str(f)]))
for d in [0,3,6,12,18]:
    add('L','rcip',3,d,8,5)
for d in [0,6,12]:
    add('L','full',3,d,8,5)
add('L','rcip',5,18,12,5)
for s in [20,45,80]:
    add('L','ghost',s,0,0,5)
add('L','stock',1,0,0,5)
for m in ['rcip','full']:
    add('L',m,5,6,10,15)
add('L','rcip',5,14,10,15)
add('L','rcip',8,18,12,15)
for s in [28,56]:
    add('L','ghost',s,0,0,15)
add('L','stock',1,0,0,15)
for s in [3,12,32]:
    add('twin','rcip',s,12,8,5)
add('twin','full',3,8,8,5)
add('twin','rcip',40,15,10,5)
for s in [32,64]:
    add('twin','ghost',s,0,0,5)
add('twin','stock',1,0,0,5)
for repeat in [1,2,3]:
    for method in (['full','rcip'] if repeat%2 else ['rcip','full']):
        add('L',method,3,12,8,5,f'-r{repeat}')
add('twin','rcip',3,18,8,5)
add('twin','ghost',112,0,0,5)
add('twin','ghost',160,0,0,5)
fstar=299792458*2**.5/(2*.04)*1e-9
for offset in [0.,1e-4,.01]:
    frequency=fstar*(1+offset)
    for depth in [9,18]:
        add('square','rcip',4,depth,9,frequency)
    add('square','ghost',50,0,0,frequency)
    if offset==0.:add('square','ghost',85,0,0,frequency)
for method in ['rcip','full']:
    add('Lwide',method,3,10,10,15)
add('Lwide','rcip',3,16,10,15)
add('Lwide','rcip',4,18,12,15)
for s in [14,27]:
    add('Lwide','ghost',s,0,0,15)
add('Lwide','stock',1,0,0,15)
for tag, spec in cases:
    if args.subset and args.subset not in tag:
        continue
    stem=here/'results'/tag
    if stem.with_suffix('.time.json').exists():
        continue
    print(tag,flush=True)
    before=time.perf_counter()
    result=subprocess.run([sys.executable,'experiment.py',*spec,str(stem),'--checkout',str(args.checkout.resolve()),*(['--diagnostics'] if spec[0]=='square' else [])],env=env,capture_output=True,text=True)
    stem.with_suffix('.log').write_text(result.stdout+result.stderr)
    stem.with_suffix('.time.json').write_text(json.dumps({'process_wall_s':time.perf_counter()-before,'returncode':result.returncode})+'\n')
