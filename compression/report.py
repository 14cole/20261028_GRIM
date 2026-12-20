"""Produce tables from compact trace events, with failed runs preserved."""
from pathlib import Path
import json,csv,collections
def events(path):
    return [json.loads(s) for s in path.read_text().splitlines() if s]
def save(path,rows):
    assert rows
    with path.open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
def join(seq):return "/".join(map(str,seq))
def one(p):
    r=events(p)
    if not r or "p" not in r[0]: return
    cal=[x for x in r if x['p']=='cal']
    if len(cal)!=2: return
    calls=[x for x in r if x['p']=='cross']
    exact=[x for x in r if x['p']=='exact']
    if r[-1]['p'] not in ('rejected','end','cal'):return
    assert all(y['site']==cal[0]['site'] for y in cal)
    assert len(exact)%2==0
    assert all(x['k']==y['k'] and x['q']==y['q'] for x,y in zip(exact[::2],exact[1::2]))
    xc=sum(x['q'] for x in calls)
    xf=sum(x['q'] for x in exact[::2])
    return dict(name=p.stem,n=cal[0]['n'],occupancy=join(cal[0]['site']),scale1=cal[0]['calibration'],scale2=cal[1]['calibration'],cross=len(calls),exact=len(exact)//2,guess_max=max((x['guess'] for x in calls+exact),default=0),max_attempts=max((len(x['passes']) for x in calls),default=0),cross_queries=xc,exact_queries=xf,total=r[-1].get('q',''),phase=r[-1]['p'],scaled_max=max((x['scaled'] for x in r if 'scaled' in x),default=''),cpu_to_last_event=r[-1]['cpu'])
def table(d):
    rows=[]
    for p in sorted(d.glob("L*.jsonl")):
        r=events(p)
        if not r or r[-1]['p']!='layout':continue
        x=r[-1]
        use=x['alt'] if x['changed'] else x['old']
        assert sum(x['old'])==sum(x['alt'])==x['leaves'] and sum(i>0 for i in use)>=sum(i>0 for i in x['old'])
        rows.append(dict(sides=x['n']//4,leaves=x['leaves'],old=join(x['old']),blind_shift=join(x['alt']),chosen=join(use),shift=x['changed']))
    save(d/'coverage.csv',rows)
    out=[]
    for p in sorted(d.rglob('*.jsonl')):
        if p.name.startswith(('L','sc')):continue
        row=one(p)
        if row:out.append(row)
    save(d/'traces.csv',out)
if __name__=='__main__':
    import sys
    table(Path(sys.argv[1] if len(sys.argv)>1 else '.'))
