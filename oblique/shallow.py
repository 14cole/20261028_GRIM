"""PEC cylinder radial first variation versus recession in a narrow axial interval."""
from ring import *

R=12.
w=6.
step=1.e-5
def pec(r):
    return cylinder(K,0,1,1,a=r,bare=True).diagonal()
first=1j*w/(2*np.pi)*(pec(R+step)-pec(R-step))/(2*step)
for d,n in [(0.06,10),(.006,20),(.0006,40)]:
    actual=ring(R,w,1.,1.,N=n,depth=d).diagonal()/d
    print(d,n,actual,first,abs(actual/first-1))
