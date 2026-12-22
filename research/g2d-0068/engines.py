"""Record solver source identities independently of the review directory names."""
from pathlib import Path
import hashlib, json, platform, sys
import numpy, scipy

def snapshot(directory):
    files = {}
    root=Path(directory)
    for file in sorted(root.rglob('*')):
        if file.suffix in {'.py','.so','.dll','.c','.h'} and file.is_file():
            files[file.relative_to(root).as_posix()] = hashlib.sha256(file.read_bytes()).hexdigest()
    return files

def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True).encode()).hexdigest()

s=snapshot('stock/ghost_backend')
c=snapshot('shared/ghost_backend')
assert len(c)>=len(s)>50
deltas={p:{'main':s.get(p),'candidate':c.get(p)} for p in sorted(set(s)|set(c)) if s.get(p)!=c.get(p)}
assert deltas and all(k.endswith('.py') for k in deltas)
doc=dict(python=platform.python_version(),numpy=numpy.__version__,scipy=scipy.__version__,architecture=platform.machine(),
    main=digest(s),candidate=digest(c),delta=deltas,native=snapshot('extra/native'))
Path('q/results/engines.json').write_text(json.dumps(doc,indent=2)+'\n')
print(len(s),len(c),'source files and libraries,',len(deltas),'differences')
