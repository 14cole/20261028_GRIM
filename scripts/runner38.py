"""Write append-only gzip JSON lines. Keep complex arrays only for the primary comparison."""
from pathlib import Path
import sys,subprocess,json,base64,gzip,tempfile,os
from concurrent.futures import ThreadPoolExecutor,as_completed
import numpy as np

root=Path(__file__).resolve().parent
def run(args):
    with tempfile.TemporaryDirectory() as tmp:
        fn=Path(tmp)/'res.npy'
        rec=json.loads(subprocess.check_output([sys.executable,str(root/'ghost38.py'),str(fn),json.dumps(args)],text=True))
        return rec,np.load(fn)
def encode(x):return base64.b64encode(x.astype('<c16').tobytes()).decode()
def decode(r):return np.frombuffer(base64.b64decode(r['array']),dtype='<c16').reshape(361,2)
def stream(out,rows):
    with open(out,'xb') as f:
        for r in rows:
            f.write(gzip.compress((json.dumps(r,separators=(',',':'),allow_nan=False)+'\n').encode(),mtime=0))
            f.flush()
def load(path):
    return [json.loads(l) for l in gzip.open(path)]
def parallel(tasks,workers,fn):
    with ThreadPoolExecutor(workers) as pool:
        for j in as_completed([pool.submit(fn,params) for params in tasks]):
            yield j.result()
def metric(x,y):
    peak=abs(y).max(axis=0)
    e=abs(x-y)/peak
    keep=abs(y)>1.e-4*peak
    z=x[keep]/y[keep]
    return dict(rel=e.max(axis=0).tolist(),angle=e.argmax(axis=0).tolist(),miss=int((e>1.e-10).sum()),
                db=float(abs(20*np.log10(abs(z))).max()),phase=float(abs(np.angle(z,deg=True)).max()),
                low=int((~keep).sum()),absolute=float(e[~keep].max(initial=0.)))
def job(pair):
    name,args=pair
    rec,x=run(args)
    print(name,round(rec['wall'],2),'%.3g'%rec['condition'],flush=True)
    return dict(name=name,array=encode(x),**rec)
def jobs():
    for family,n,c,f in [('skew',328,400,1.48),('lobes',324,9,.72)]:
        for tag,size,p,v in [('p1',1,1,'sample'),('p2',1,2,'sample'),('fixed',2,1,'fixed'),('double',2,1,'sample'),
               ('mean',1,1,'mean'),('mean2',2,1,'mean'),('p2mean',1,2,'mean'),('p1half',.5,1,'sample'),('meanhalf',.5,1,'mean')]:
            yield family+tag,dict(family=family,n=int(n*size),p=p,core=c,f=f,variant=v)
        if family=='skew':
            for v in ('inner','outer'):
                yield family+v,dict(family=family,n=n*2,variant=v)
            for tag,size,p,v in [('p3',1,3,'sample'),('fine',4,1,'sample'),('p2double',2,2,'sample'),('p2fixed',2,2,'fixed')]:
                yield family+tag,dict(family=family,n=n*size,p=p,variant=v)
    for form in ['core','shell','both','corex0.25','corex4','shellx0.25','shellx4']:
        yield form,dict(family='skew',n=328,form=form)
if __name__=='__main__':
    stream(sys.argv[1],parallel(list(jobs()),3,job))
