"""Time the research mode-enrichment route and refine the same literal polygon in Galerkin."""
import json,os,subprocess,sys,time
from pathlib import Path
checkout=Path(sys.argv[1]).resolve();root=Path(__file__).resolve().parent;os.chdir(root)
env={**os.environ,'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1'}
records=[('enrich',case,128,5,0) for case in ('ordinary','close','touch','trimer')]+[('enrich','array3',64,15,0)]
records+=[('p3','ordinary',8,5,i) for i in (4,8,16)]+[('p3','ordinary',128,5,i) for i in (1,2)]+[('p3','contrast',n,15,1) for n in (128,256)]+[('p3','contrast',128,15,2)]
from fixtures import geometry
(root/'fixtures/contrast-256.geo').write_text(geometry('contrast',256))
for method,case,n,f,l in records:
    label=f'{case}-{method}-{n}-{f}-{l}'
    t=time.perf_counter()
    args=[sys.executable,'job.py',str(checkout),f'fixtures/{case}-{n}.geo',str(f),method,str(l),'results/'+label]
    completed=subprocess.run(args,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=180)
    row={'elapsed_process_s':time.perf_counter()-t,'exit':completed.returncode,'log':completed.stdout}
    (root/'results'/(label+'.host.json')).write_text(json.dumps(row,indent=2)+'\n')
    print(label,completed.returncode,completed.stdout[-420:],flush=True)
