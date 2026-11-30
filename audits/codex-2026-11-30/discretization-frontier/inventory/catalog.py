"""Count native line primitives in distributed examples; a coordinate fit changes the model."""
import argparse
import collections
import hashlib
import json
import sys
from pathlib import Path

p=argparse.ArgumentParser();p.add_argument('repo',type=Path);a=p.parse_args()
a.repo=a.repo.resolve()
sys.path.insert(0,str(a.repo/'tools/GHOST'))
from ghost_backend.runs.inputs import load_geometry_snapshot

out=[]
for path in sorted(a.repo.rglob('*.geo')):
    rel=path.relative_to(a.repo)
    if 'GHOST_release_validation' in rel.parts or 'audits' in rel.parts or path.name=='notch.geo': continue
    data=path.read_bytes()
    row={'path':rel.as_posix(),'sha256':hashlib.sha256(data).hexdigest()}
    if any('bor' in s.lower() for s in rel.parts):
        row['class']='BoR example'
        out.append(row);continue
    snapshot,_=load_geometry_snapshot(str(path),{})
    row['class']='2D input'
    degree=collections.Counter()
    types=collections.Counter()
    for s in snapshot['segments']:
        for line in s['point_pairs']:
            kind=s['seg_type']
            types[kind]+=1
            for i in [1,2]:
                degree[line[f'x{i}'],line[f'y{i}']]+=1
    row.update(segments=len(snapshot['segments']),line_primitives=sum(types.values()),types=dict(types),
               endpoint_degrees=dict(collections.Counter(degree.values())))
    out.append(row)
print(json.dumps(out,indent=2))
