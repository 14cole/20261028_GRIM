"""Exact enumeration of a failure-only trigger using G2D-0050 held-out row observations."""
import hashlib,csv,json,sys,itertools
from pathlib import Path
p=Path(sys.argv[1])
assert hashlib.sha256(p.read_bytes()).hexdigest()=='5f6bf3b17e88cf97391b8032e830e83f54f5c4c737f4cd65c706cb696f4f8843'
errors={}
with p.open() as f:
    for row in csv.DictReader(f):
        errors.setdefault((row['arm'],row['pol']),[]).append((int(row['dof']),float(row['scaled'])))
dofs={tuple(i for i,x in series) for series in errors.values()}
assert len(dofs)==1 and len(next(iter(dofs)))==356
result={}
for arm in ('stock','guard','energy'):
    flags=[[x>1.e-11 for _,x in errors[arm,pol]] for pol in ('TE','TM')]
    both=[a or b for a,b in zip(*flags)]
    first=sum(both[:178])
    second=sum(both[178:])
    count=0
    for a,b in itertools.product(range(178),range(178,356)):
        count+=int(both[a] or both[b])
    assert count==178**2-(178-first)*(178-second)
    result[arm]=dict(bad_rows=[sum(channel) for channel in flags],unique_bad=[first,second],
        detections=count,draws=178**2,probability=count/178**2)
assert result['stock']['bad_rows']==[26,48] and result['guard']['detections']==result['energy']['detections']==0
Path('results/replay.json').write_text(json.dumps(result,indent=2)+'\n')
print(result)
