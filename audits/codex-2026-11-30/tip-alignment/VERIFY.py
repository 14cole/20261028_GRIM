"""Verify the stored fields, scored summaries and geometric replay from an unpacked audit."""
import json
from pathlib import Path
import subprocess
import sys
import zipfile
import numpy as np

root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'detector'))
from facing import plan_geometry

archives=members=0
for f in sorted(root.rglob('*.npz')):
    with zipfile.ZipFile(f) as c:
        assert c.testzip() is None, f
    with np.load(f,allow_pickle=False) as data:
        for key in data.files:
            a=data[key];assert a.dtype.kind in 'biufc' and np.isfinite(a).all(),(f,key);members+=1
    archives+=1
for folder,key in [('claude-review','results.json'),('shipping','summary.json'),('solver','summary.json')]:
    data=subprocess.check_output([sys.executable,'score.py'],cwd=root/folder)
    assert json.loads(data)==json.loads((root/folder/key).read_text()),folder
for folder in ['geometry-check','solver']:
    subprocess.run([sys.executable,'verify.py'],cwd=root/folder,check=True)
geo=(root/'shipping/inputs/twin.geo').read_text()
for generated in sorted((root/'shipping/results').glob('*-detected.geo')):
    f=float(generated.name.split('-')[0]); text,info=plan_geometry(geo,f,ppw=12,layers=6,gap_max_m=.001)
    assert text==generated.read_text() and len(info['anchors'])==2,generated
print(f'{archives} numerical archives, {members} arrays, three independent scores and geometry replay passed')
