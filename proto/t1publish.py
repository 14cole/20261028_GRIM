"""Compact printable map and compressed angle data."""
from t1 import c
from pathlib import Path
import csv,gzip,sys,json
from collections import defaultdict,Counter
d=defaultdict(list)
tag='_full' if '--all' in sys.argv else ''
with open('out/angles.csv') as f:
 for r in csv.DictReader(f):
  d[r['body'],r['coat'],r['axis']].append(r)
Path(f'cases/t1_angles{tag}.csv.gz').write_bytes(gzip.compress(Path('out/angles.csv').read_bytes(),mtime=0))
def runs(a):
 seq=[]
 for v in a:
  if not seq or v>seq[-1][-1]+1:seq.append([])
  seq[-1].append(v)
 return ', '.join(str(s[0]) if len(s)==1 else f'{s[0]}–{s[-1]}' for s in seq) or '—'
text=['# 9.37 GHz · monostatic 2-D width', '', 'One-degree sweep. Entries are inclusive look angles. The signs give the direction of IBC bias relative to a full layer. See proto/reproduce.md for the geometries, wave convention, and the empirical mesh screen. The gzipped CSV contains all degree samples including uncertain points. Widths in dB refer to one wavelength. E and H are axial fields. A numeric body is outer radius in wavelengths.', '', '| Body | Coat | Axis | IBC >3 dB higher | IBC >3 dB lower | Unresolved |','|---|---|---|---|---|---|']
counts=defaultdict(Counter)
exact={(str(r['r']),r['name'],r['p']):r for r in json.load(open('cases/t1.json'))['cyl']}
errors=[]
for key,rows in d.items():
 assert len(rows)==360
 text.append('| '+' | '.join([*key,*(runs([i for i,r in enumerate(rows) if r['class']==k]) for k in ['high','low','?'])])+' |')
 counts['cyl' if key in exact else key[0]].update(r['class'] for r in rows)
 if key in exact:
  for r in rows:errors.append(max(abs(float(r['ibc_dB'])-exact[key]['local']),abs(float(r['layer_dB'])-exact[key]['layer'])))
print(counts,'worst cylinder residual vs series',max(errors),'n',len(errors))
Path(f'cases/t1_map{tag}.md').write_text('\n'.join(text)+'\n')
