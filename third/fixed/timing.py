"""Run on one otherwise quiet CPU, e.g. taskset -c 4 python timing.py."""
import json,sys,time,subprocess,resource
from pathlib import Path
here=Path(__file__).resolve().parent
out=here/'cost'
out.mkdir(exist_ok=True)
jobs=[('E',3),('A',3),('D',3.02)]
if __name__=='__main__':
    if sys.argv[1:2]==['worker']:
        from run import run
        t,f,method=sys.argv[2],float(sys.argv[3]),sys.argv[4]
        cpu=time.process_time();start=time.perf_counter()
        m=run(t,f,mode=method,output='cost',redo=True)
        row=dict(case=t,GHz=f,method=method,seconds=time.perf_counter()-start,cpu=time.process_time()-cpu,
                 MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,status=m['status'])
        (out/f'{t}_{method}_time.json').write_text(json.dumps(row,indent=1)+'\n')
        assert m['status']=='ok'
    else:
        for t,f in jobs:
            if sys.argv[1:] and t not in sys.argv[1:]:continue
            for method in ('fixed','lip32'):
                start=time.perf_counter()
                subprocess.run([sys.executable,__file__,'worker',t,str(f),method],check=True)
                wall=time.perf_counter()-start
                path=out/f'{t}_{method}_time.json'
                row=json.loads(path.read_text());row['wall']=wall
                path.write_text(json.dumps(row,indent=1)+'\n')
                print(row,flush=True)
