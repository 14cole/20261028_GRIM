"""Alternate probes and stock in fresh processes. Compare geometry-to-file or full process."""
import argparse,json,os,subprocess,sys,time
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('repo',type=Path)
a=p.parse_args()
root=Path(__file__).resolve().parent
out=root/'repeats';out.mkdir(exist_ok=True)
env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
rows=[]
for case,tone in [('square','1'),('square','5'),('L','5')]:
    for repeat in (1,2,3):
        for name in (('stock','pulse') if repeat%2 else ('pulse','stock')):
            suffix='-r'+str(repeat)
            if name=='stock':
                cmd=['shipping.py',str(a.repo.resolve()),case,tone,'0','--suffix='+suffix]
                path=root/'refs'/f'{case}-{tone}-galerkin0{suffix}.json'
            else:
                cmd=['checked.py',case,tone,'0.01','--suffix='+suffix]
                path=root/'check'/f'{case}-{tone}-0.01{suffix}.json'
            t=time.perf_counter()
            resp=subprocess.run([sys.executable,*cmd],env=env,cwd=root,capture_output=True,check=True)
            dur=time.perf_counter()-t
            row=json.loads(path.read_text())
            rows.append({'case':case,'tone':tone,'repeat':repeat,'method':name,'process_wall_s':dur,
                         'file_to_field_s':row['wall_s'],'peak_rss_mib':row['peak_mib'],'record':str(path.relative_to(root))})
            (out/'results.json').write_text(json.dumps(rows,indent=2)+'\n')
            print(case,tone,repeat,name,round(dur,3),flush=True)
