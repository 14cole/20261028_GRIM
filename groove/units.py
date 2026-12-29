"""Stress the shallow limit and check scale invariance."""
from independent import *
for pol in ['HH','VV']:
    a=solve_case(HALF,EPS,pol,N=96,M=90000)
    b=solve_case(HALF,EPS,pol,N=96,M=90000,b=1000.*B,r=1000.*R,k=K/1000.)
    print(pol,'mm vs m relative to peak',np.max(abs(a-b))/np.max(abs(a)))
    assert np.max(abs(a-b))/np.max(abs(a))<1.e-10
    depth=1.e-10
    z=shape(HALF,pol)
    a=solve_case(HALF,1.,pol,N=512,M=90000,b=R-depth)
    print(pol,'512 modes, first variation peak %',100*np.max(abs(a/depth-z))/np.max(abs(z)))
