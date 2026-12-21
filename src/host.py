"""Record portable identifiers only. No network access, machine name, environment dump or directory names."""
from pathlib import Path
import platform,os,sys,hashlib,json
import numpy,scipy,scipy.linalg
import numpy.linalg
def files(folder,patterns):
    return {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for pattern in patterns for p in Path(folder).rglob(pattern)if p.is_file()}
print(json.dumps(dict(os=platform.system(),arch=platform.machine(),libc=platform.libc_ver(),
    python=platform.python_version(),numpy=numpy.__version__,scipy=scipy.__version__,
    blas_files=sorted({s.rstrip().split('/')[-1] for s in Path('/proc/self/maps').read_text().splitlines() if 'blas' in s.lower()}),
    available_kernels=files(os.environ['G'],['libghost*.so']),fixtures=files('fixtures',['*.geo','*.json'])),indent=1,sort_keys=True))
