"""Isolated native measurement entry, launched only from a trusted, local campaign."""
import sys
from pathlib import Path

if __name__=='__main__':
    if sys.stdin.buffer.read(1)!=b'1':
        raise SystemExit('no start barrier')
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    import worker
    sys.path.insert(0,str(Path.cwd().resolve()))
    from ghost_backend.execution.options import execution_scope
    case,freq,threads,out,cap=sys.argv[1:]
    with execution_scope(dict(ram_budget_gib=float(cap)),memory_budget_gib=float(cap)):
        worker.main(Path.cwd().resolve(),case,float(freq),'automatic',int(threads),Path(out))
    import json, hashlib
    from ghost_backend.twod.assembly.native import far,library_path
    before = far._dll.cache_info()
    if far._dll() is None:
        raise RuntimeError('native far library unavailable')
    filename=library_path('far')
    if Path.cwd().resolve() not in filename.resolve().parents:
        raise RuntimeError('unexpected library')
    record=json.loads(Path(out).read_text(encoding='utf-8'))
    record.update(native_sha=hashlib.sha256(filename.read_bytes()).hexdigest(),native_queried=before.currsize>0)
    Path(out).write_text(json.dumps(record,allow_nan=False),encoding='utf-8')
