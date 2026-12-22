"""Prune this experiment's generated intermediate vectors only after matching the reference."""
import sys,json,hashlib
import numpy as np
from pathlib import Path
d=Path(__file__).resolve().parent/'work'
key,ref=sys.argv[1:]
assert key.isalnum() and ref.isalnum()
p=d/key
assert not p.is_symlink()
doc=json.loads((p/(ref+'.json')).read_bytes())
assert doc['key']==key and doc['backend']=='cpu'
for name in doc['comparisons']:
    assert name.isalnum()
    r=json.loads((p/(name+'.json')).read_bytes())
    for i,b in enumerate(r['batches']):
        f=p/(name+'-x%d.npy'%i)
        assert not f.is_symlink() and name in doc['batches'][i]['audit']
        assert hashlib.sha256(np.load(f,allow_pickle=False).tobytes()).hexdigest()==b['x']
        f.unlink()
