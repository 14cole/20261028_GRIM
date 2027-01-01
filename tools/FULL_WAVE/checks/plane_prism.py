"""Orthogonal and oblique tests on a periodic pair of Maxwell prisms.

Use the exp(+jwt) convention. A metal substrate terminates the stack at
z=0. The order of layers is from the metal toward the exterior. This
admits a one-dimensional calculation with no curvature or edge fields.
"""
from argparse import ArgumentParser
from time import perf_counter

import numpy as np

from fullwave.materials import C0
from .metrics import report
from .prisms import element

WALL = 2.72-.08j,1.15-.02j
STACKS = {
    'thin':[(.002*1.5e9/C0,*WALL)],
    'middle':[(.002*4.e9/C0,*WALL)],
    'thick':[(.002*1.e10/C0,*WALL)],
    'air':[(.07,1.,1.)],
    'magnetic':[(.05,4.3-.08j,1.8-.07j)],
    'resonant':[(.0625,16.-.004j,1.)],
    'absorber':[(.057,6.-2.7j,1.6-.8j)],
    'matched':[(.036,2.7-1.4j,1.4-.5j),(.012,1.8-.08j,1.)],
    'cutoff':[(.043,.5-.001j,1.)],
}


def reflection(k,layers,degrees,depth=0):
    """TE and TM tangential reflection, exact or with depth equal intervals.

    Propagate (E_t, A E_t'/k) from the PEC, where A = 1/mu for TE
    and A = eps/(eps mu - sin(theta)^2) for TM. Never divide by the
    axial wavenumber, which may vanish at a critical angle.
    """
    angle = np.deg2rad(np.asarray(degrees,float).reshape(-1))
    y = np.stack([np.cos(angle),1./np.cos(angle)],axis=1)
    q2 = np.sin(angle)**2
    field = np.zeros(y.shape,complex)
    derivative = np.ones_like(field)
    for d,eps,mu in layers:
        kh = k*d/max(depth,1)
        u = kh*np.stack([mu+0.*q2,mu-q2/eps],axis=1)
        v = kh*np.stack([eps-q2/mu,eps+0.*q2],axis=1)
        arg = u*v
        if depth:
            # Condensed transfer of a linear interval. Its denominator
            # 1+arg/6 is common to E and D and cancels in reflection.
            a,b,c = 1.-arg/3.,u,-v*(1.-arg/12.)
        else:
            z = np.sqrt(arg.astype(complex))
            # Scale out exp(abs(Im z)) to avoid overflow in thick absorbers.
            p = np.exp(1j*z-abs(z.imag))
            m = np.exp(-1j*z-abs(z.imag))
            s = np.ones_like(z)
            np.divide(p-m,2j*z,where=abs(z)>1.e-9,out=s)
            a,b,c = .5*(p+m),u*s,-v*s
        for _ in range(max(1,depth)):
            field,derivative = a*field+b*derivative,c*field+a*derivative
            scale = np.maximum(abs(field),abs(derivative))
            field /= scale
            derivative /= scale
    return (1j*y*field-derivative)/(1j*y*field+derivative)


def symbols(k,h,theta,phi):
    """Bloch coefficients, plus exact line integrals of unit-power exterior waves."""
    a,p = np.deg2rad(theta),np.deg2rad(phi)
    direction = np.stack([np.cos(p),np.sin(p)],axis=1)
    basis = np.stack([direction[:,::-1]*[-1.,1.],direction],axis=2)
    y = np.stack([np.cos(a),1./np.cos(a)],axis=1)
    edges = h*np.array([[1.,0.],[0.,1.],[1.,1.]])
    phase = k*np.sin(a)[:,None]*(direction@edges.T)
    wave = np.exp(-.5j*phase)*np.sinc(.5*phase/np.pi)
    trace = (edges@basis)*wave[:,:,None]/np.sqrt(y[:,None,:])
    vertex = np.exp(-1j*phase[:,[0,1,2]])
    x,y,d = vertex.T
    one = np.ones_like(x)
    wall = np.zeros((2,len(x),3,3),complex)
    wall[0,:,0,1],wall[0,:,1,2],wall[0,:,2,0] = x,-one,one
    wall[1,:,0,0],wall[1,:,1,1],wall[1,:,2,2] = -y,-one,one
    vertical = np.stack([np.stack([one,x,d],axis=1),np.stack([one,d,y],axis=1)])
    return trace,wall,vertical


def cell(k,layers,theta,phi,h,depth):
    """One Bloch-periodic cell. Restrict the top trace to two incident plane waves.

    The interior is the same linear edge element as in the curved shell.
    Identify vertical and tangential edges across translated copies and
    remove the lower tangential traces. All internal tangential edges,
    including diagonals, are free. Two radiation admittances close the
    tested problem. No additional Floquet orders are attached to the top.
    """
    trace,wall,vertical = symbols(k,h,theta,phi)
    count = len(theta)
    n = depth*len(layers)
    width = 4*n-1
    if depth<1 or width>100 or not 0<h:
        raise ValueError('Use a small positive cell with 1 to 25 intervals in total')
    matrix = np.zeros((count,width,width),complex)
    mesh = h*np.array([[0,0,0],[1,0,0],[1,1,0],[0,1,0]],float)
    lower = mesh[[[0,1,2],[0,2,3]]]
    for i,(d,eps,mu) in enumerate(layers):
        upper = lower+[0.,0.,d/depth]
        local,volume,_ = element(lower,upper,k,eps,mu,3)
        np.testing.assert_allclose(volume,h*h*d/depth,rtol=1.e-13,atol=0.)
        for level in range(i*depth,(i+1)*depth):
            for tri in range(2):
                form = np.zeros((count,9,width),complex)
                t = wall[tri]
                if level:
                    form[:,:3,2+3*(level-1):2+3*level] = t
                if level==n-1:
                    form[:,3:6,:2] = t@trace
                else:
                    form[:,3:6,2+3*level:5+3*level] = t
                form[:,6:,2+3*(n-1)+level] = vertical[tri]
                matrix += form.conj().transpose(0,2,1)@(local[tri]@form)
    matrix /= k*h*h
    identity = np.eye(2)
    matrix[:,:2,:2] += 1j*identity
    rhs = np.zeros((count,width,2),complex)
    rhs[:,:2] = 2j*identity
    amplitudes = np.linalg.solve(matrix,rhs)
    residual = float(np.max(abs(matrix@amplitudes-rhs)))
    return amplitudes[:,:2]-identity,residual


def evaluate(name,depth,side):
    start = perf_counter()
    layers = STACKS[name]
    k = 2.*np.pi
    theta,phi = np.meshgrid(np.arange(0.,86.,5.),np.arange(0.,180.,15.))
    theta,phi = theta.ravel(),phi.ravel()
    exact = reflection(k,layers,theta)
    line = reflection(k,layers,theta,depth)
    matrix,residual = cell(k,layers,theta,phi,side/np.sqrt(2.),depth)
    co = matrix.diagonal(axis1=1,axis2=2)
    delta = abs(co-exact)
    above = abs(exact)>=.01
    db = 20.*abs(np.log10(np.maximum(abs(co),1.e-15)/np.maximum(abs(exact),1.e-15)))
    r,s = np.unravel_index(int(np.argmax(delta)),delta.shape)
    singular = np.linalg.svd(matrix,compute_uv=False)
    if not residual<1.e-7 or singular.max()>1.+1.e-8:
        raise ValueError('Periodic prism control violated passivity or the residual test')
    if not np.max(abs(co[theta==0]-line[theta==0]))<1.e-9:
        raise ValueError('Normal incidence must match the independent thickness model')
    shape = [[d,eps.real,eps.imag,mu.real,mu.imag] for d,eps,mu in layers]
    report('plane_prism',start,name=name,layers=shape,depth=depth,side=side,
           looks=len(co),samples=int(co.size),trace_error=float(delta.max()),
           through_error=float(np.max(abs(line-exact))),
           polar_error=float(np.max(abs(co-line))),
           cross=float(np.max(abs(matrix[:,[0,1],[1,0]]))),residual=residual,
           through_at_zero=float(np.max(abs(line[theta==0]-exact[theta==0]))),
           normal=float(np.max(abs(co[theta==0]-line[theta==0]))),
           bearing=float(phi[r]),theta=float(theta[r]),pol=['TE','TM'][s],
           maximum=float(singular.max()),minimum=float(singular.min()),
           band=int(above.sum()),over3=int(np.count_nonzero(above & (db>3.))),
           worst_dB=float(db[above].max(initial=0.)),weak_dB=float(db[~above].max(initial=0.)))


if __name__=='__main__':
    p = ArgumentParser(description=__doc__)
    p.add_argument('--stacks',nargs='+',default=list(STACKS),choices=list(STACKS))
    p.add_argument('--sides',nargs='+',type=float,default=[.16,.08,.04])
    p.add_argument('--depths',nargs='+',type=int,default=[1,2,4,8])
    opts = p.parse_args()
    for name in opts.stacks:
        for depth in opts.depths:
            for side in opts.sides:
                evaluate(name,depth,side)
