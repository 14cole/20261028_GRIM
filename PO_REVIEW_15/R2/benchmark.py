"""Time the unmodified Round 12 solve on the *same* assembled offset blocks."""
from model import *
from unittest.mock import patch

def run(out):
    name='offset'
    build=np.load(out/'built.npz')
    assert build['name']==name
    case,MHz,rule,span=sets[name]
    files=iter([out/'wall',out/'cross'])
    # The original algorithm treats both files as read-only after assembly.
    with patch.object(stream.tempfile,'TemporaryFile',lambda:next(files).open('rb')), \
         patch.object(stream,'build_wall',lambda *x:None),patch.object(stream,'build_cross',lambda *x:None):
        old=stream.run(out/'enhanced',32,span,56,rule=rule,f=MHz/1000)
    assert old['disk_bytes']==build['disk']
    np.savez_compressed(HERE/'benchmark.npz',**old)
if __name__=='__main__':run(Path(sys.argv[1]))
