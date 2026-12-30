"""Co-rotate drawing A and all look angles by 7 degrees without changing any dimensions."""
import sys
import numpy as np
from probe import g,po,mesh,run,patch,m
from trial import squared

if __name__=='__main__':
    name=sys.argv[1]
    method=squared()
    if name=='B_plain':
        tri,_,_=mesh()
        with patch.object(m._Bounces,'_at_joint',method):run(name,tri)
    elif name in ('rotated','rotated_trial'):
        g.CASES['full']=(4,[(19+90*i,18,4,22,0) for i in range(4)])
        g.TIP_MM=5/po.long.factor
        tri=g.exterior('full',3)
        az=g.AZ+2.
        with patch.object(m._Bounces,'_at_joint',method if name.endswith('trial') else m._Bounces._at_joint):
            run(name,tri,az=az)
    else:raise ValueError(name)
