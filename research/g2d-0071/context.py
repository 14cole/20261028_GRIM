"""Transcribed desktop metadata (91462597) vs per-frequency clocks from 9ea0919b."""
from pathlib import Path
import csv,statistics
out=Path("q/results")
def rows(p):return list(csv.DictReader(open(p)))
win=[2940,5730,8608,11392,14282,17060,19946,22730,25612,28402]
meshes={(int(r['GHz']),int(r['graded'])):int(r['unknowns'])for r in rows(out/'mesh.csv')}
d=[r for r in rows('frozen/results/clocks.csv')if r['group']=='range' and r['case']=='airfoil']
assert len(d)==20
with (out/'airfoil.csv').open('w') as f:
    writer=csv.writer(f,lineterminator='\n')
    writer.writerow('GHz,arm,desktop_63_unknowns,ungraded_check,linux_68_unknowns,graded_check,linux_backend,linux_wall,linux_solve,linux_cpu,linux_assembly,linux_estimate,linux_peak_MiB'.split(','))
    for r in sorted(d,key=lambda r: (int(float(r['ghz'])),r['arm'])):
        k=int(float(r['ghz']))
        assert win[k-1]==meshes[k,0] and int(r['n'])==meshes[k,1]
        writer.writerow([k,r['arm'],win[k-1],meshes[k,0],r['n'],meshes[k,1]]+[r[field]for field in ['backend','wall','solve','cpu','assembly','estimate','rss']])
for a in ['stock','shared']:
    print(a,[sum(float(r[field])for r in d if r['arm']==a)for field in ('wall','solve','cpu','assembly','estimate')])
print('historical Windows mean',statistics.mean([416.47,413.13]),statistics.mean([396.12,407.95]))
