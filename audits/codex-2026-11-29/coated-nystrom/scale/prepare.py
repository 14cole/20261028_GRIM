"""Use the identical physical coated polygon at a greater electrical size."""
from pathlib import Path
import json
import shutil
here=Path(__file__).resolve().parent
inputs=here.parent/'fixtures'
out=here/'inputs'
out.mkdir(exist_ok=True)
for name in ('asymmetric.geo','asymmetric_auto.geo'):
    shutil.copyfile(inputs/name,out/name)
cfg=json.loads((inputs/'asymmetric.json').read_text())
cfg['frequency_ghz']=15.
(out/'asymmetric.json').write_text(json.dumps(cfg,indent=2)+'\n')
