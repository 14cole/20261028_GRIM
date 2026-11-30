"""Import only the candidate and refined fields used from the previous Codex two-conductor gap experiment."""
import json
import os
from pathlib import Path
import numpy as np
from suite_cases import cases
from gap_fixtures import ANG,loops,geo
here=Path(__file__).resolve().parent;source=Path(os.environ['GAP_STUDY'])
for kind,g,f in cases:
 key=f'{kind}-{g:g}-{f:g}'
 prior=here/'prior'/key;prior.mkdir(parents=True,exist_ok=True)
 (prior/'input.geo').write_text(geo(loops(kind,g),-20))
 catalog={};fields={}
 fine=f'{kind}_{g}_{f:g}'
 if kind=='twin' and f!=4:
  refs=[source/f'scan/check_{f:g}_{tag}' for tag in ('G20','G14','N10','N8')]
  inputs=[source/f'scan/B{f:g}']
 else:
  refs=[source/'references'/f'{fine}_{tag}' for tag in ('G38d8','G26d8','N13','N10')]
  inputs=sorted(source.glob(f'runs/{fine}_w*_1e-3'))
  if kind=='twin':inputs+=sorted((source/'ablate').glob('*'))
 for num,ref in enumerate(refs):
  arr=np.load(ref/'fields.npz'); assert np.array_equal(arr['angles'],ANG)
  tag=['R','Rgal','Rny','Rny_coarse'][num]
  for pol in ('TE','TM'):fields[tag+'_'+pol]=arr[pol]
  catalog[tag]=str(ref.relative_to(source))
 for folder in inputs:
  arr=np.load(folder/'fields.npz');rec=json.loads((folder/'record.json').read_text())
  for i,part in enumerate(['base','fine']):
   tag=f'G-P{2+i}-w{rec["ppw"]}'
   if rec['h']:tag+=f'-h{rec["h"]}d{rec["l"]}-{rec["kind"]}'
   prefix=f'0_{part}_'
   if prefix+'TE' not in arr:continue
   for pol in ('TE','TM'): fields[tag+'_'+pol]=arr[prefix+pol]
   catalog[tag]={'source':str(folder.relative_to(source)), 'route':rec['route'],'ppw':rec['ppw'],'pair_published':rec['published'],'wall':rec['wall_s'],'peak_mib':rec['peak_mib']}
 (prior/'provenance.json').write_text(json.dumps(catalog,indent=2)+'\n')
 np.savez_compressed(prior/'fields.npz',angles=ANG,**fields)
