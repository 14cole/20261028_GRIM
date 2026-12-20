"""Apply only to an isolated scratch export. Preserve source endings."""
from pathlib import Path
import sys,difflib
kit=Path(__file__).resolve().parent
p=Path(sys.argv[1])/'ghost_backend/execution/frequency_sweep.py'
data=p.read_bytes()
out=data
for anchor,part in [(b'def _fund_dense_partners(', 'mixed'),(b'    workers, available, records = funded','insert')]:
    assert out.count(anchor)==1
    fragment=(kit/(part+'.txt')).read_bytes()
    if part=='mixed':fragment+=b'\n'
    if b'\r\n' in data:fragment=fragment.replace(b'\n',b'\r\n')
    out=out.replace(anchor,fragment+anchor)
dest=p.with_suffix('.study')
with dest.open('xb') as stream:stream.write(out)
dest.replace(p)
file=b'tools/GHOST/ghost_backend/execution/frequency_sweep.py'
diff=difflib.diff_bytes(difflib.unified_diff,data.splitlines(True),out.splitlines(True),b'a/'+file,b'b/'+file)
if len(sys.argv)>2:Path(sys.argv[2]).write_bytes(b''.join(diff))
