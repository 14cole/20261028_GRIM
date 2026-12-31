"""Same rear band as R13. Replace the forward tangent ogive by a cone."""
from pathlib import Path
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]

def cone(long,drawing):
    assert drawing in ['A','B']
    r0=long.radius
    def radius(z):
        z=np.asarray(z)
        return np.where(z>=1.8288,(2.4384-z)/6,r0(z))
    long.radius=long.g.skin=radius
    if drawing=='B':
        long.g.CASES['full']=(4,[(19+90*i,22,3,27,1.25) for i in range(4)])
        long.g.TIP_MM=4/long.factor
    for j in (3,6,16):
        r,z=long.profile(j).T
        ends=z>=1.8288
        np.testing.assert_allclose(r[ends],(2.4384-z[ends])/6,atol=1e-14,rtol=0)
        assert np.isclose(r[ends][0],.1016) and z[-1]==2.4384 and r[-1]==0

def run(drawing,which):
    sys.path.insert(0,str(ROOT/'PO_REVIEW_9/R2'))
    import run
    cone(run.long,drawing)
    tag={'T':'wall','F':'reverse'}[which]
    run.prepare(3,tag)
    run.solve.HERE=HERE
    run.solve.run(6,16,drawing+'_'+which)

if __name__=='__main__':run(*sys.argv[2:4])
