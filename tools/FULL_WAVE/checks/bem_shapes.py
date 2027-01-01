"""Independent planar-faced fixtures, geometry and reference directions for Bempp."""
from pathlib import Path

import numpy as np

GHZ = 1.04
K = 2*np.pi*(GHZ*1.e9/299792458.)
ETA = 376.730313668
EPS,MU = 2.46-.065j,1.27-.034j
WALL,RESISTANCE = 89.+35.j,123.-19.j
KINDS = ('metal','fold','film','wall','bulk')
AZ = 7.+15*np.arange(24)
EL = np.array([23.,-11.])
STORE = Path('scratch/bem')


def shape(kind,level=0):
    """Open folded rectangle or closed skew brick. Units are meters."""
    if kind not in KINDS:
        raise ValueError('Unknown Bempp fixture')
    if kind in ('fold','film'):
        xz = [(-61.,31.),(-22.,0.),(25.,4.),(58.,-23.)]
        v = np.array([[x+.16*y,y,z-.12*y] for x,z in xz for y in [-37.,37.]])
        quads = [(i,i+2,i+3,i+1) for i in [0,2,4]]
    else:
        corner = np.array([[0.,0.,0.],[1.,0.,0.],[1.,1.,0.],[0.,1.,0.]])
        v = (np.vstack([corner,corner+[0.,0.,1.]])-.5)@np.array(
            [[106.,9.,-11.],[-12.,73.,4.],[17.,5.,58.]])
        quads = [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    triangles = []
    for a,b,c,d in quads:
        triangles.extend([(a,b,c),(c,d,a)])
    t = (v+[8.,-19.,14.])[np.asarray(triangles)]*.001
    for _ in range(level):
        a,b,c = t.transpose(1,0,2)
        u,v,w = (a+b)*.5,(b+c)*.5,(c+a)*.5
        t = np.vstack([np.stack(group,axis=1) for group in
                       [(a,u,w),(b,v,u),(c,w,v),(u,v,w)]])
    return t


def directions():
    # Derive the V and H vectors explicitly, in azimuth-major order.
    a = np.deg2rad(AZ.repeat(len(EL)))
    e = np.deg2rad(np.tile(EL,len(AZ)))
    ca,sa,ce,se = np.cos(a),np.sin(a),np.cos(e),np.sin(e)
    d = np.column_stack((ca*ce,sa*ce,se))
    p = np.stack([np.column_stack((ca*se,sa*se,-ce)),
                  np.column_stack((-sa,ca,np.zeros_like(ca)))],axis=1)
    return d,p


def channels(value):
    if value.shape!=(len(AZ)*len(EL),2,2):
        raise ValueError('Expected receive and transmit columns for every look')
    return value[:,[0,1,0,1],[0,1,1,0]]


def requests(kind):
    def z(a):
        return [a.real,a.imag]
    if kind=='bulk':
        return dict(materials={'solid':dict(eps=z(EPS),mu=z(MU))},
                    blocks={'*':dict(minus='solid',plus='air')})
    if kind=='wall':
        return dict(blocks={'*':dict(minus='pec',plus='air',impedance=z(WALL))})
    if kind in ('fold','film'):
        return dict(blocks={'*':dict(sheet=0. if kind=='fold' else z(RESISTANCE))})
    return {}
