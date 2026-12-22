from pathlib import Path
import sys,json
def read(f):return json.loads(f.read_bytes())
def records(ref):
 d=read(ref)
 for tag,field in d["comparisons"].items():
    t=read(ref.with_name(tag+'.json'))
    p=t['parts']
    checks=[b['audit'][tag] for b in d['batches']]
    yield dict(case=d['key'],tag=tag,n=d['n'],physical=max(i[0] for i in checks),equil=max(i[1] for i in checks),peq=sum(i[2] for i in checks),qeq=sum(i[3] for i in checks),**field,time=t['seconds'],peakmem=t['peak'],stored=sum(e['retained_bytes'] for e in p)/2**20,rank=max(e['max_rank'] for e in p),queries=sum(e['geometry_coefficients'] for e in p)//p[0]['shared_query_targets'],condition=t['condition'])
if __name__=='__main__':
 for arg in sys.argv[1:]:
    for t in records(Path(arg)):print('{case:11s} {tag:14s} {equil:.2g} {vv:.3g}/{hh:.3g} {qeq:4} {misses:4} {stored:.1f} MiB {rank} {queries} {time:.2f}'.format(**t))
