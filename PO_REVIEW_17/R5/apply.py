"""Repeat the 12-group projected solves with all R2 touching corrections."""
from pathlib import Path
import sys,inspect
P=Path(__file__).resolve().parent
OTHER=P.parents[1]/'PO_REVIEW_16'
sys.path[:0]=[str(OTHER/'R1'),str(OTHER/'R6')]
import correct
from solve import solve
from spaces import *

def main(work,case):
    assert case in 'AB'
    blocks=P.parent/'R2'/case
    m=np.load(work/'mesh.npz')
    with np.load(blocks/'mesh.npz') as z:
        for key in ['t','k','far','near','hi']:np.testing.assert_array_equal(z[key],m[key])
    # Keep the same signed incidence assembly. Replace its input path only.
    src=inspect.getsource(correct.convert)
    assert src.count("q=P.parent/'R2'")==1
    ns={**vars(correct),'source':blocks}
    exec(src.replace("q=P.parent/'R2'","q=source"),ns)
    solve(work,P/(case+'.npz'),case,['12'],ns['convert'])
if __name__=='__main__':main(Path(sys.argv[1]),sys.argv[2])
