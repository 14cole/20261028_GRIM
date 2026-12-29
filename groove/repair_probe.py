"""In-memory proof of cause for integer orders in this test. No project writes."""
from unittest.mock import patch
from tests import test_twod_small_bodies as helper
from compare import assess,owner
from independent import *

power=helper.power_series

def replacement(order,x):
    v=1.-order
    bad=(v>=1)&(v<=39)&(v==np.rint(v))
    u=np.empty(len(order),complex)
    du=np.empty_like(u)
    u[~bad],du[~bad]=power(order[~bad],x)
    # Y supplies the second radial solution at the degenerate exponent.
    p=v[bad]
    u[bad]=x**p*sp.yv(p,x)
    du[bad]=p*u[bad]+x**(p+1)*sp.yvp(p,x)
    return u,du

if __name__=='__main__':
    with patch.object(helper,'power_series',replacement):
        for pol in ['HH','VV']:
            for eps in [1.,EPS]:
                a=owner(INTEGER,eps,pol)
                b=solve_case(INTEGER,eps,pol,N=192,M=180000)
                pct,db=assess(a,b)
                print(pol,eps,a[3],b[3],pct,db)
                assert pct<.1 and db<.1
