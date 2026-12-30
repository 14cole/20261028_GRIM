"""Repeat local integration checks using the library built for the field runs."""
import ctypes as ct
from pathlib import Path
import sys

import numpy as np

v, i = ct.c_void_p, ct.c_int
def load(folder):
    library = ct.CDLL(str(Path(folder).resolve() / 'panels.so'))
    panels = library.panels
    panels.argtypes = [v,i,v,v,i,v,i,i,ct.c_double,i,i,i,v]
    panels.restype = None
    return panels

panels = load(sys.argv[1])

def interaction(a,b,k=90.,far=4,near=6,singular=7,rows=None,cols=None,start=0):
    a,b = [np.ascontiguousarray(x, np.float64).reshape(-1,4,3) for x in (a,b)]
    x,y = [np.arange(1,4*len(t)+1,dtype=np.int32) if p is None
           else np.ascontiguousarray(p, np.int32) for p,t in [(rows,a),(cols,b)]]
    m,n = np.abs(x).max(),np.abs(y).max()
    z = np.full((m,n), start, complex)
    assert x.size == 4*len(a) and y.size == 4*len(b)
    panels(a.ctypes.data,len(a),x.ctypes.data,b.ctypes.data,len(b),y.ctypes.data,
           m,n,k,far,near,singular,z.ctypes.data)
    return z

def rectangle(a,b):
    # Integral of 1/R over pairs of points on an a by b rectangle.
    # Integrate 4(a-x)(b-y)/hypot(x,y) on [0,a] x [0,b].
    r = np.hypot(a,b)
    x,y = np.arcsinh(a/b),np.arcsinh(b/a)
    return 4*(a*b*(b*x+a*y) - b*(b*r+a*a*y-b*b)/2
              -a*(a*r+b*b*x-a*a)/2 + (r**3-a**3-b**3)/3)

def checks():
    a = np.array([[0,0,0],[1,0,0],[1,1,0],[0,1,0]], float)
    b,c = a+[1,0,0], a+[1,1,0]
    d = b[[3,2,1,0]].copy()
    d[2] += np.array([0,0,.6])
    e = a+[.05,.01,.8]
    f = a.copy()
    f[0] = f[1] = np.array([0,-.2,0])
    g = f.copy()
    g[3],g[2] = f[2],[1,0,1]
    h = f.copy()
    h[3],h[2] = [-1,0,-1],[0,0,-1]
    worst = 0.
    for case in [[a,b,c,e],[f,g,h],[a,d,e]]:
        t = np.asarray(case)*.01
        z = interaction(t,t)
        worst = max(worst, np.max(abs(z-z.T))/np.max(abs(z)))
    assert worst < 1.e-12
    print('Maximum relative asymmetry',worst)
    for y in (a,b,c,d,e):
        z = interaction(a*.01,y*.01)
        actual = interaction(a*.01,y*.01,rows=[-2,0,1,1],cols=[0,1,-1,2],start=1)
        expected = np.array([[0,0,1,1],[-1,0,0,0]])@z@np.array([[0,1,-1,0],[0,0,0,1]]).T
        np.testing.assert_allclose(actual,1+expected,rtol=1.e-13)
    # At small k, -4*pi*k^2 times each real entry tends to the scalar
    # integral, since each divergence is +1 on the reference square.
    self_term = rectangle(1,1)
    side = rectangle(2,1)/2 - self_term
    diag = rectangle(2,2)/4 - self_term - 2*side
    k = 1.e-6
    for y,label,exact in [(a,'self',self_term),(b,'edge',side),(c,'corner',diag)]:
        z = interaction(a,y,k,12,12,12)
        error = abs(-4*np.pi*k*k*z.real - exact).max()
        print('Unit square',label,'static integral',exact,'maximum absolute error',error)
        assert error < 1.e-10
    print('Local symmetry, signs, accumulation and square integral checks passed.')


def skinny(uniform,enhanced):
    # Local integration sensitivity on actual nose cells. Do not interpret
    # these relative matrix changes as an uncertainty on the scattered field.
    from mesh import profile,strip
    global panels
    line,_ = profile(15)
    k = 2*np.pi*5/.299792458
    for m in (96,192):
        shell,_ = strip(line,m,0.)
        for row,offset in ((1,0),(1,1),(2,2)):
            a,b = shell[0,-row],shell[offset,-row]
            ix = [1,2,3,0 if row==1 else 4]
            panels = uniform
            old = interaction(a,b,k,2,4,6,ix,ix)
            panels = enhanced
            new = interaction(a,b,k,2,4,6,ix,ix)
            medium = interaction(a,b,k,4,10,12,ix,ix)
            fine = interaction(a,b,k,4,16,18,ix,ix)
            def error(z):
                return np.linalg.norm(z-fine)/np.linalg.norm(fine)
            print('5 GHz, sectors, row from nose, angular offset',m,row,offset,
                  'relative differences (original, graded, finer)',error(old),error(new),error(medium))
            assert error(medium)<1.e-5 and error(new)<1.e-3 and error(new)<error(old)

if __name__=='__main__':
    checks()
    if len(sys.argv)>2:
        first=panels
        panels=load(sys.argv[2])
        checks()
        skinny(first,panels)
