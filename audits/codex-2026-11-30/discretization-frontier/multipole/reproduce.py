"""Run one Linux process per job and preserve the outer wall time along with its fields."""
import argparse, json, os, subprocess, sys, time
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('checkout',type=Path);p.add_argument('--section',choices=('short','comparison','all'),default='all')
a=p.parse_args(); root=Path(__file__).resolve().parent
os.chdir(root);out=Path('results');out.mkdir(exist_ok=True)
subprocess.run([sys.executable,'fixtures.py'],check=True)
env={**os.environ,'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1'}
def run(case,n,f,method,L,label,expect_fail=False):
    args=[sys.executable,'job.py',str(a.checkout.resolve()),f'fixtures/{case}-{n}.geo',str(f),method,str(L),'results/'+label]
    t=time.perf_counter()
    sp=subprocess.run(args,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=180,text=True)
    row={'elapsed_process_s':time.perf_counter()-t,'exit':sp.returncode,'log':sp.stdout}
    (out/(label+'.host.json')).write_text(json.dumps(row,indent=2)+'\n')
    print(label,round(row['elapsed_process_s'],3),sp.returncode,flush=True)
    if bool(sp.returncode)!=bool(expect_fail):print(sp.stdout,flush=True)
if a.section in ('short','all'):
    for case in ('ordinary','close','touch'):
        for L in (6,12,24,36,48,64,80):
            run(case,128,5,'modes',L,f'{case}-5-l{L}')
    for case in ('contrast','trimer'):
        for f in (5,15):
            for L in (6,12,24,36,48):run(case,128,f,'modes',L,f'{case}-{f}-l{L}')
    for case in ('pec','dielectric','coated'):run(case,128,5,'modes',24,f'{case}-5-l24')
    run('dent',64,5,'modes',24,'dent-5-l24',True)
if a.section in ('comparison','all'):
    for case,n,f in [('ordinary',n,5) for n in (8,16,32,64,128,256)]+[('close',64,5),('close',128,5),('close',256,5),('trimer',64,5),('trimer',128,5),('contrast',128,15)]:
        run(case,n,f,'production',0,f'{case}{f}-prod{n}')
    for i in (1,2,3):
        for scheme,L in (('modes',24),('production',0),('modes',24)):
            if scheme=='modes' and i%2==0: continue
            label=f'repeat-{i}-{scheme}'
            if (out/(label+'.json')).exists():continue
            run('ordinary',128,5,scheme,L,label)
