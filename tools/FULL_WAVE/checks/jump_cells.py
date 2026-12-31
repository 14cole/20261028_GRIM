"""Planar subcell jump correction trial in a homogeneous host.

The covariance of a step across a cell of fill f is f (1-f) times
the squared jump. Integrating over translation through a unit cell
gives 1/6 for an axis-normal plane and an isotropic host. Restore
the unresolved E-normal and H-tangent terms in the reaction.
"""
from argparse import ArgumentParser
from unittest.mock import patch
import numpy as np
from scipy.sparse import bsr_matrix

from fullwave import sheet_cells
from fullwave.assembly import quadrature
from fullwave.topology import norm
from fullwave.trace_law import mass,tangent
from . import sheet_volumes
from .metrics import report


def local(s,d,eps,mu,factor):
    t = s.mesh.triangles
    j,k = s.current,s.k
    area = .5*norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]))
    gram = mass(t,tangent(t),quadrature('three'),np.eye(2))
    term = k*(mu-1.)*gram+(1.-1./eps)/(k*area[:,None,None])
    n = len(t)
    correction = bsr_matrix((1j*factor*d*term,np.arange(n),np.arange(n+1)),shape=(3*n,3*n))
    s.operator.load = s.operator.load+j.T@(correction@j)


def run(eps,mu,z,ghz,cells,factor,looks=1,order=None):
    build = sheet_cells.build
    def change(mesh,specs,k,ghz,root,opts,cancel,cell):
        s = build(mesh,specs,k,ghz,root,opts,cancel,cell)
        if order is not None:
            s.order = order
        if factor:
            local(s,cell,eps,mu,factor)
        return s
    def write(case,t,**data):
        report(case,t,factor=factor,order=order,**data)
    with patch.object(sheet_cells,'build',change),patch.object(sheet_cells,'validate',lambda *a:None), \
            patch.object(sheet_cells,'check_contrast',lambda *a:None), \
            patch.object(sheet_volumes,'report',write):
        sheet_volumes.run('embedded',z,ghz,eps,mu,cells=cells,looks=looks)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--factors',nargs='+',type=float,default=[0.,1./6.,1./12.,.25])
    p.add_argument('--kinds',nargs='+',default=['ordinary','inductive','absorber'])
    p.add_argument('--cells',type=int)
    p.add_argument('--order',type=int)
    p.add_argument('--looks',type=int,default=1)
    args = p.parse_args()
    params = dict(ordinary=(1.7-.03j,1.1,80.+30j,.53,6),
                  inductive=(2.35-.08j,1.15-.04j,270j,.68,8),
                  absorber=(5.3-.52j,1.18-.2j,300.+25j,.7,10))
    for kind in args.kinds:
        eps,mu,z,ghz,cells = params[kind]
        for factor in args.factors:
            run(eps,mu,z,ghz,args.cells or cells,factor,args.looks,args.order)
