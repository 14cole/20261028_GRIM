"""Use the same seam, end operators and diagonal pair as the prior A trials."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'PO_REVIEW_9/R2'))
import run

def trial(tag):
    assert tag in ('wall','reverse')
    g=run.solve.ds.geo
    g.CASES['full']=(4,[(19+90*i,22,3,27,1.25) for i in range(4)])
    g.TIP_MM=4/run.solve.ds.long.factor
    run.prepare(3,tag)
    run.solve.HERE=HERE
    run.solve.run(6,16,'B_'+tag)
if __name__=='__main__':trial(sys.argv[2])
