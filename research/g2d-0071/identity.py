"""Hashes of the source trees and research drivers used for each experiment."""
from pathlib import Path
import hashlib, json, platform
import numpy, scipy
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def snapshot(directory):
    return {p.relative_to(directory).as_posix():sha(p) for p in Path(directory).rglob('*') if p.is_file() and p.suffix in {'.py','.so','.dll','.c','.h'}}
records={}
def digest(s):return hashlib.sha256(json.dumps(s,sort_keys=True).encode()).hexdigest()
for name,base in [('stock','stock'),('shared','stock'),('built','stock'),('repair','shared'),('guard','repair'),('stable','guard'),('refined','stable')]:
    b=snapshot(base+'/ghost_backend')
    t=snapshot(name+'/ghost_backend')
    records[name]=dict(source=digest(t),relative_to=base,delta={p:t.get(p) for p in sorted(set(b)|set(t)) if b.get(p)!=t.get(p)})
expected=json.loads(Path('frozen/results/engines.json').read_text())
for a,b in [('stock','main'),('shared','candidate')]:
    assert records[a]['source']==expected[b]
drivers=snapshot('base/native')
for name in ['extra','challenge']:
    assert drivers==snapshot(name+'/native')
records.update(drivers=drivers,challenge=digest(snapshot('challenge')),python=platform.python_version(),numpy=numpy.__version__,scipy=scipy.__version__)
Path('q/results/identity.json').write_text(json.dumps(records,sort_keys=True,indent=2)+'\n')
