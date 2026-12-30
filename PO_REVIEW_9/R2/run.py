"""Round 8 high integration, unchanged shell and modes. Insert axial subdivisions."""
import sys
from pathlib import Path
import numpy as np
from mesh import split
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'PO_REVIEW_8/R2'))
import solve
long=solve.ds.long
base=long.original_exterior

def prepare(pieces,tag):
    assert tag in ['std','reverse','wall','fins','strip']
    def exterior(key,n,flip=False,**kw):
        assert not flip
        t=base(key,n,False,**kw)
        fin=long.g._fins.copy()
        if tag!='std':
            twin=base(key,n,True,**kw)
            np.testing.assert_array_equal(fin,long.g._fins)
            if tag=='strip':
                normal,part=split(t,fin,long.factor,pieces)
                other,part2=split(twin,fin,long.factor,pieces,True)
                np.testing.assert_array_equal(part,part2)
                z=normal[:,:,2]*long.factor
                strips=(~part)&((z.max(1)<.05080001)|(z.min(1)>.20319999))
                assert strips.sum()==384*pieces
                normal[strips]=other[strips]
                long.g._fins=part
                return normal
            choice=fin if tag=='fins' else ~fin if tag=='wall' else np.ones(len(fin),bool)
            t[choice]=twin[choice]
        t,long.g._fins=split(t,fin,long.factor,pieces,tag in ['reverse','wall'])
        return t
    long.original_exterior=exterior
    solve.HERE=HERE

if __name__=='__main__':
    pieces=int(sys.argv[2])
    tag=sys.argv[3]
    prepare(pieces,tag)
    solve.run(6,16,f's{pieces}_{tag}')
