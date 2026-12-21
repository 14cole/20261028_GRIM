"""Measure last-worker time on the previously published mixed sweeps. No solver."""
from pathlib import Path
import csv,hashlib,sys,io
from score import require
def main(root):
    digests={'jobs':'de45053c39fbc894c79e5e53877451057c9d9fe2edcf83e86692d95168357e56',
             'sweeps':'96984e215628adc2966e2e5e0fa51c19b7a90b7a81fabc4fc2ac8f76751d1f9a',
             'fields':'4bd7499d620f22fdffb2fbc0ffb7a4af0f53e0a81023045a73237971c9d0038d'}
    def read(key):
        d=(root/'tables'/(key+'.csv')).read_bytes()
        require(hashlib.sha256(d).hexdigest()==digests[key],'changed source '+key)
        return list(csv.DictReader(io.StringIO(d.decode())))
    jobs,sw,fields=map(read,digests)
    out=[]
    for s in sw:
        name=s['tag']
        q=[j for j in jobs if j['tag']==name]
        f=[j for j in fields if j['tag']==name]
        require({j['ghz'] for j in q}=={a['ghz'] for a in f} and len(q)==len(f)==int(s['finished']),'coverage')
        require(all(j['gate']=='True' for j in q)==(s['gate']=='True'),'gate')
        times=sorted(float(j['done']) for j in q)
        spans=[(float(j['start']),float(j['end']),int(j['cpus'])) for j in q]
        cuts=sorted(set(t for start,end,c in spans for t in (start,end)))
        solo=0.
        for a,b in zip(cuts,cuts[1:]):
            active=[c for start,end,c in spans if start<=a and b<=end]
            require(sum(active)<=4,'overlap')
            if len(active)==1:solo+=b-a
        wall=float(s['seconds'])
        last=max(q,key=lambda j:float(j['done']))
        out.append(dict(tag=name,gate=s['gate'],wall=wall,peak=s['rss'],cpu=last['cpus'],last_GHz=last['ghz'],
            last_backend=last['backend'],first_start=min(cuts),first_return=times[0],solo=solo,solo_pct=100*solo/wall,
            end_gap=times[-1]-times[-2],drain=wall-times[-1],reserved_core_s=sum((b-a)*c for a,b,c in spans),
            lost_worker_s=sum(float(j['lost_seconds']) for j in q),attempts=s['attempts'],parent=s['parent'],
            worst=max(max(float(a[k]) for k in ('VV','HH')) for a in f)))
    text=io.StringIO()
    w=csv.DictWriter(text,fieldnames=list(out[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(out)
    if sys.argv[2:]==['--write']:
        with open('history.csv','x',newline='') as f:f.write(text.getvalue())
    else:require(Path('history.csv').read_text()==text.getvalue(),'history')
if __name__=='__main__':main(Path(sys.argv[1]))
