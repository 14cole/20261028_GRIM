"""Save the single source cluster that fooled the independent holdout check."""
from pathlib import Path
import argparse,json
import numpy as np
from check import examine

p=argparse.ArgumentParser()
p.add_argument('raw',type=Path)
args=p.parse_args()
root=Path(__file__).resolve().parent
case='two_shells-1'; region=[552,828]
original=json.loads((root.parent/'shared/results'/(case+'-manifest.json')).read_text())
fields={}
desc=[]
with np.load(args.raw/(case+'.npz')) as z:
    for row in original['far']:
        i=row['index']
        left=0
        for interval in row['ranges']:
            w=interval[1]-interval[0]
            if interval==region:
                fields[f'U{i}']=z[f'U{i}'];fields[f'V{i}']=z[f'V{i}'][:,left:left+w]
                desc.append(dict(row,ranges=[interval]))
            left+=w
folder=root/'witness';folder.mkdir(exist_ok=True)
np.savez_compressed(folder/(case+'.npz'),**fields)
manifest=folder/(case+'-manifest.json')
manifest.write_text(json.dumps(dict(case='two_shells',target=1,source=region,far=desc),indent=2)+'\n')
study=examine(manifest,folder/(case+'.npz'))
row=next(r for r in study['blocks'] if r['receiver']==[2760,3036] and r['seeds']==2)
assert row['error']>1e-5 and any(q is not None and q<5e-10 for q in row['probes'])
print('full vs sampled',row['error'],row['probes'])
