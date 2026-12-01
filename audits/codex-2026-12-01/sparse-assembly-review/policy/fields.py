"""Verify completed 12 GHz fields against one another and Claude's independent host."""
from pathlib import Path
import argparse,json
import numpy as np
p=argparse.ArgumentParser();p.add_argument('study',type=Path);study=p.parse_args().study/'results'
base=Path(__file__).resolve().parent/'results'
def load(path):
    with np.load(path) as bank:
        channels={k:bank[k] for k in ('TE','TM')}
        assert all(a.shape==(180,) and np.iscomplexobj(a) and np.isfinite(a).all() for a in channels.values())
        return channels
def err(a,b):
    return {k:float(np.max(abs(a[k]-b[k]))/np.max(abs(b[k]))) for k in b}
a=load(base/'mixed12_shipping.npz');b=load(base/'mixed12_nested.npz')
out=dict(fresh_nested_vs_shipping=err(b,a),shipping_vs_original=err(a,load(study/'e_ship.npz')),nested_vs_original=err(b,load(study/'e_nest.npz')))
(base/'fields.json').write_text(json.dumps(out,indent=2)+'\n');print(out)
