"""Summarize archived identical-frequency comparisons and check diagnostic records."""
from pathlib import Path
import json
import numpy as np

root=Path(__file__).resolve().parent
rows=[]
for route in ('results','weak','spot','shipping'):
  for f in sorted((root/route).glob('*.json')):
    shape,material,mode,ratio,*_=f.stem.split('_')
    cfg=json.loads(f.read_text());diag=cfg['diagnostics']
    with np.load(f.with_suffix('.npz')) as z,np.load(root/'reference'/('_'.join([shape,material,mode,ratio])+'.npz')) as ref:
        assert np.array_equal(z['angles_deg'],ref['angles_deg']) and len(z['angles_deg'])==180
        field={pol:float(np.max(abs(z[pol]-ref[pol]))/np.max(abs(ref[pol]))) for pol in ('TE','TM')}
        assert all(np.isfinite(list(field.values())))
    if route=='shipping':
        assert cfg['gate'] and len(cfg['observed_couplings'])>=3 and all(abs(complex(*val[2:]))>0 for val in cfg['observed_couplings'])
        assert all(np.isclose(field[p],diag[p]['error'],rtol=1e-13,atol=0) for p in field)
    rows.append(dict(route=route,run=f.stem,shape=shape,material=material,mode=mode,
                     frequency_ghz=cfg['frequency_ghz'],ratio=float(ratio),field_error=field,
                     condition={p:diag[p]['condition'] for p in field},n=cfg['unknowns'] if route=='shipping' else diag['TE']['n'],
                     wall_s=cfg['wall_s'],peak_mib=cfg['peak_mib']))
print(json.dumps(rows,indent=2,allow_nan=False))
