"""Approach the one-sided magnetic trace across nonmatching thin faces.

For parallel triangles, as h tends to zero from positive z, the source
gradient at the lower triangle approaches +2π z-hat times a 2-D delta.
The exact weak limit is a rotated mass on the polygon of common area.
"""
import argparse
from time import perf_counter
import numpy as np
from scipy.sparse import eye

from fullwave.assembly import Operator
from fullwave.topology import index
from .reference import rules
from .metrics import report


def clip(a,b):
    p = a.copy()
    for x,y in zip(b,np.roll(b,-1,axis=0)):
        outward = np.cross(y-x,[0.,0.,1.])
        output = []
        for u,v in zip(p,np.roll(p,-1,axis=0)):
            s,t = np.dot(outward,u-x),np.dot(outward,v-x)
            if s<=0.:
                output.append(u)
            if s*t<0:
                output.append(u+(v-u)*s/(s-t))
        p = np.asarray(output)
        if not len(p):
            return p
    return p


def area2(t):
    a,b,c = t
    return np.linalg.norm(np.cross(b-a,c-a))


def exact_limit(a,b):
    p = clip(a,b)
    q,w = rules(3)
    result = np.zeros((3,3))
    for i in range(2,len(p)):
        tri = p[[0,i-1,i]]
        points = (q@tri)[:,None]
        left = (points-a)/area2(a)
        right = np.cross([0.,0.,1.],points-b)/area2(b)
        result += .25*area2(tri)*np.einsum('n,nid,njd->ij',w,left,right)
    return result


def pair(height,shifted,rule,unsplit=False):
    a = np.array([[0.,0.,0.],[1.,0.,0.],[.15,.8,0.]])
    b = np.array([[.13,.15,0.],[.96,-.12,0.],[.47,1.,0.]]) if shifted else a.copy()
    exact = exact_limit(a,b)
    m = index(np.stack([a,b+[0.,0.,height]]))
    op = Operator(m,eye(12),1.22,both=True,high=rule=='fine')
    if unsplit:
        op.par[14] = 0.
    if isinstance(rule,float):
        op.control_near(rule)
    # Test lower electric halves against upper magnetic halves.
    z = op.submatrix([0,1,2],[9,10,11])
    return dict(relative_to_limit=float(np.linalg.norm(z-exact)/np.linalg.norm(exact)),
                **op.near_report())


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--unsplit',action='store_true')
    args = p.parse_args()
    for shifted in (False,True):
        for height in (.02,1.e-4,1.e-8):
            for rule in ('fixed','fine',.001,.00001,1.e-8):
                if args.unsplit and isinstance(rule,float):
                    continue
                start = perf_counter()
                report('trace',start,shifted=shifted,height=height,rule=rule,
                       unsplit=args.unsplit,native_threads=1,**pair(height,shifted,rule,args.unsplit))
