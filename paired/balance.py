"""Complete cost data for the rest of each sweep. Use the same serial workers."""
import timing as t
import json
cases=t.cases|json.loads((t.root/'holdout.json').read_text())
jobs=[(name,f,5) for name,c in cases.items() for f in c[-1] if (name,f,5) not in t.jobs]
if __name__=='__main__':
    for name,f,step in jobs:
        for mode in ('base','graded'):
            # timing.timed resumes completed jobs. Restrict the extra data to
            # the original and proposed production candidates, in that order.
            path=t.out/(t.key(name,f,step,mode)+'.json')
            if path.exists() and 'wall_s' in json.loads(path.read_text()):continue
            start=t.time.perf_counter()
            t.subprocess.run([t.sys.executable,t.__file__,'worker',name,str(f),str(step),mode],check=True)
            wall=t.time.perf_counter()-start
            r=json.loads(path.read_text());r['wall_s']=wall
            path.write_text(json.dumps(r,indent=2)+'\n')
            print('WALL',path.stem,round(wall,3),round(r['process_s'],3),r['status'],r['ok'],flush=True)
