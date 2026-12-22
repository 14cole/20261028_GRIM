"""Hashes of the source trees and research drivers used for each experiment."""
from pathlib import Path
import hashlib, json, platform
import numpy, scipy
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def snapshot(directory):
    return {p.relative_to(directory).as_posix():sha(p) for p in Path(directory).rglob('*') if p.is_file() and p.suffix in {'.py','.so','.dll','.c','.h'}}
records={}
def digest(s):return hashlib.sha256(json.dumps(s,sort_keys=True).encode()).hexdigest()
for name,base in [('stock','stock'),('refined','stable'),('stable','guard'),('onlycross','stable'),('middle','stable'),('onlytail','stable')]:
    b=snapshot(base+'/ghost_backend')
    t=snapshot(name+'/ghost_backend')
    records[name]=dict(source=digest(t),relative_to=base,delta={p:t.get(p) for p in sorted(set(b)|set(t)) if b.get(p)!=t.get(p)})
expected=json.loads(Path('study71/results/identity.json').read_text())
for name in ('refined','stable','stock'):
    assert records[name]['source']==expected[name]['source']
drivers=snapshot('base/native')
assert drivers==expected['drivers']==snapshot('challenge/native')==snapshot('jury/native')
assert digest(snapshot('challenge'))==expected['challenge']
records.update(drivers=drivers,jury=digest(snapshot('jury')),python=platform.python_version(),numpy=numpy.__version__,scipy=scipy.__version__,
    interval=sha(Path('q/libinterval.so')),generated=snapshot('generated'),platform=platform.machine())
Path('q/results/identity.json').write_text(json.dumps(records,sort_keys=True,indent=2)+'\n')
