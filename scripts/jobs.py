"""Generate matched audits in parallel or run time pairs sequentially with 1 worker."""
from concurrent.futures import ThreadPoolExecutor,as_completed
import subprocess,sys,os,tempfile,gzip,json
from pathlib import Path

study=Path(__file__).with_name("study.py").resolve()
def one(key,arm,fold,tmp,trial):
    return json.loads(subprocess.check_output([sys.executable,str(study),key,arm,fold,tmp,str(trial)],text=True))
def work(job):
    key,arms,fold,trial=job
    with tempfile.TemporaryDirectory() as tmp:
        results=[one(key,arm,fold,tmp,trial) for arm in arms]
        if key.endswith("fine") and fold!='time':
            from validate import compare
            import numpy as np
            with tempfile.TemporaryDirectory() as small:
                base=one(key[:-4],"dense","audit",small,trial)
                y=np.load(Path(small)/'dense-output.npy')
                for r in results:
                    r['mesh']=compare(np.load(Path(tmp)/(r['arm']+'-output.npy')),y)
                    r['coarse']=base['digest']
        return results

def main(path,fold,workers,arms,names):
    archive=Path(path)
    arms=arms.split(',')
    if fold=='time':
        assert int(workers)==1
        todo=[(k,[arms[(i+j)%len(arms)] for j in range(len(arms))],fold,i)
              for i in range(len(arms)) for k in names]
    else:
        assert arms[0]=='dense'
        todo=[(k,arms,fold,0) for k in names]
    with archive.open('xb') as f, ThreadPoolExecutor(int(workers)) as pool:
        for t in as_completed([pool.submit(work,job) for job in todo]):
            result=t.result()
            f.write(gzip.compress((''.join(json.dumps(q,separators=(',',':'),allow_nan=False)+'\n' for q in result)).encode(),mtime=0))
            f.flush()
            print(result[0]['case'],[(r['arm'],round(r['wall'],2),r.get('over')) for r in result],flush=True)
if __name__=='__main__':main(*sys.argv[1:5],sys.argv[5:])
