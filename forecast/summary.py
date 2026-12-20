"""Summarize measured admissions separately from intercepted planner controls."""
from pathlib import Path
import json,csv,collections
def table(d):
    rows=[]
    digests=collections.defaultdict(set)
    for f in sorted(d.glob("*.jsonl")):
        for line in f.read_text().splitlines():
            x=json.loads(line)
            case=x['geometry']
            if isinstance(case,list):case=case[0]
            key=(x['budget'],x['size'],x['n'],x['angles'],case,x['store'])
            k=x['tag']
            result=x['outcome']
            if result=='stopped':
                assert x['steps']==x['n'] and x['calls']==int(x['action']=='guard')
                result='planned'
            if result=='refused':assert x['calls']==0
            if result=='solved':
                assert x['gate'] and x['calls']>=2*x['n'] and len(x['digest'])==64
                digests[key].add(x['digest'])
            if result=='late':assert x['calls']>0
            rows.append(dict(source=f.stem,geometry=case,policy=k,GiB=x['budget'],size=x['size'],n=x['n'],angles=x['angles'],store=x['store'],probe=x['action'],outcome=result,
                        plan_attempts=x['steps'],channel_calls=x['calls'],estimated_prior=x['estimated'],
                        live_prior=sum(x['retained']) if x['retained'] else '',preflight_s=x['pre_s'],wall_s=x['wall'],
                        selected_dense=x['plans'].count('d'),digest=x.get('digest','')))
    assert all(len(v)==1 for v in digests.values())
    with (d/'summary.csv').open('w',newline='') as out:
        writer=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    return rows
if __name__=='__main__':table(Path(__file__).parent/'data')
