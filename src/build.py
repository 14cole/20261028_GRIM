"""Apply one research change to an independently exported source directory."""
from pathlib import Path
import sys
home = Path(__file__).resolve().parent
def insert(path,target,content):
    data=path.read_bytes()
    if data.count(target)!=1:raise ValueError('unexpected patch context')
    tmp=path.with_suffix('.tmp')
    with tmp.open('xb') as out:out.write(data.replace(target,content+target))
    tmp.replace(path)
if __name__=='__main__':
    root=Path(sys.argv[1])
    path=root/'ghost_backend/execution/frequency_sweep.py'
    insert(path,b'def _fund_dense_partners(', (home/'width.txt').read_bytes() + b'\n\n')
    insert(path,b'    workers, available, records = funded', (home/'width_entry.txt').read_bytes())
