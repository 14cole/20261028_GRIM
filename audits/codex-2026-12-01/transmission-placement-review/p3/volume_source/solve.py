"""Conforming FEM on the physical subregions coupled to an outgoing cylindrical-wave exterior."""
import argparse
import json
from pathlib import Path
import resource
import time
start=time.perf_counter()
import numpy as np
from scipy import special, linalg
from scipy.sparse.linalg import splu
from skfem import Basis,FacetBasis,ElementTriP2,ElementTriP3,ElementTriP4,asm
from skfem.models.poisson import laplace,mass
from mesh import triangulate

def modes(x,center,k,orders,radius,kind,normal=None):
    v=x-center
    r=np.linalg.norm(v,axis=-1)
    radial=v/r[...,None]
    phase=np.exp(1j*np.arctan2(v[...,1],v[...,0])[...,None]*orders)
    arg=k*r[...,None]
    if kind=='j':
        fn=special.jv
        norm=1.
    else:
        fn=special.hankel2
        norm=special.hankel2(orders,k*radius)
    val=phase*fn(orders,arg)/norm
    if normal is None:return val
    nr=np.sum(radial*normal,axis=-1)[...,None]
    nt=(radial[...,0]*normal[...,1]-radial[...,1]*normal[...,0])[...,None]
    prime=.5*(fn(orders-1,arg)-fn(orders+1,arg))
    return k*phase*prime*nr/norm + 1j*orders*val*nt/r[...,None]

def main():
    p=argparse.ArgumentParser()
    p.add_argument('path',type=Path);p.add_argument('ghz',type=float);p.add_argument('degree',type=int);p.add_argument('ppw',type=float);p.add_argument('depth',type=int);p.add_argument('output',type=Path)
    p.add_argument('--extra-modes',type=int,default=16);p.add_argument('--radius-factor',type=float,default=1.)
    p.add_argument('--inches',action='store_true');p.add_argument('--selective',action='store_true')
    p.add_argument('--start',type=float,default=0.);p.add_argument('--step',type=float,default=2.)
    p.add_argument('--max-dofs',type=int,default=0);p.add_argument('--gap-check',action='store_true')
    p.add_argument('--no-project',action='store_true');args=p.parse_args()
    k=2*np.pi*args.ghz*1e9/299792458.
    m,region,tags,media,center,radius,areas=triangulate(args.path,k,args.ppw,args.depth,args.radius_factor,not args.no_project,.0254 if args.inches else 1.,args.selective)
    nmax=int(np.ceil(k*radius))+args.extra_modes; orders=np.arange(-nmax,nmax+1)
    angles=args.start+args.step*np.arange(180)
    phi=np.deg2rad(angles);direction=np.stack([np.cos(phi),np.sin(phi)])
    elem={2:ElementTriP2,3:ElementTriP3,4:ElementTriP4}[args.degree]()
    basis=Basis(m,elem,intorder=max(2*args.degree,6));outer=np.where(tags==3)[0]
    if args.max_dofs and basis.N>args.max_dofs:
        raise MemoryError(f'pilot DOF budget exceeded: {basis.N} > {args.max_dofs}')
    fb=FacetBasis(m,elem,facets=outer,dofs=basis.dofs,intorder=2*args.degree+8)
    boundary=basis.get_dofs(facets=outer).all()
    metal=basis.get_dofs(facets=np.where(tags==2)[0]).all() if np.any(tags==2) else np.array([],int)
    dof_pos=basis.doflocs.T[boundary]
    trace=np.hstack([modes(dof_pos,center,k,orders,radius,kind) for kind in ('j','h')])
    qp=np.moveaxis(fb.global_coordinates(),0,-1); norm=np.moveaxis(fb.normals,0,-1)
    deriv=np.concatenate([modes(qp,center,k,orders,radius,kind,norm) for kind in ('j','h')],axis=-1)
    flux=np.zeros((len(boundary),len(orders)*2),complex)
    dm=np.zeros(len(boundary))
    compact=np.full(basis.N,-1,dtype=int);compact[boundary]=np.arange(len(boundary))
    for i in range(fb.Nbfun):
        idxs=compact[fb.element_dofs[i]];sel=idxs>=0
        vals=fb.basis[i][0]
        np.add.at(flux,idxs[sel],np.einsum('fq,fqm->fm',(vals*fb.dx)[sel],deriv[sel]))
        np.add.at(dm,idxs[sel],np.sum((vals*vals*fb.dx)[sel],axis=1))
    k0={};m0={}
    for med in media:
        sub=basis.with_elements(np.where(region==med)[0])
        k0[med]=asm(laplace,sub);m0[med]=asm(mass,sub)
    out={};info={}
    outgoing_to_far=-4j*(1j**(orders%4)) / special.hankel2(orders,k*radius)
    regular_to_inc=(1j**(orders%4))[:,None]*np.exp(-1j*np.outer(orders,phi))
    gap_info=None
    if args.gap_check:
        from gapcheck import prepare,evaluate
        local,groups,gap_info=prepare(args.path,m,basis,region,tags,k,.0254 if args.inches else 1.)
    pre=time.perf_counter()-start
    for pol in ('TE','TM'):
        t=time.perf_counter()
        mat=sum(k0[med]/(e if pol=='TE' else u) - k*k*(u if pol=='TE' else e)*m0[med] for med,(e,u) in media.items()).tocsc()
        excluded=boundary if pol=='TE' else np.r_[boundary,metal]
        interior=np.setdiff1d(np.arange(basis.N),excluded)
        bb=mat[boundary][:,boundary];ib=mat[interior][:,boundary];bi=mat[boundary][:,interior]
        factors=splu(mat[interior][:,interior].tocsc(),permc_spec='MMD_AT_PLUS_A')
        # Block solving bounds workspace for the interior modal fields.
        if args.gap_check:
            local_values=np.zeros((len(local),trace.shape[1]),complex)
            _,li,ii=np.intersect1d(local,interior,return_indices=True)
            _,lb,ibnd=np.intersect1d(local,boundary,return_indices=True)
            local_values[lb]=trace[ibnd]
        mismatch=bb@trace-flux
        for s in range(0,trace.shape[1],12):
            sl=slice(s,s+12)
            xinterior=factors.solve(-(ib@trace[:,sl]))
            mismatch[:,sl]+=bi@xinterior
            if args.gap_check:local_values[li,sl]=xinterior[ii]
        mismatch/=np.sqrt(dm[:,None])
        a,b=np.split(mismatch,2,axis=1)
        x,res,rank,sv=linalg.lstsq(b,-a,lapack_driver='gelsd')
        if rank!=len(orders):raise RuntimeError('incomplete exterior modal rank')
        amps=x@regular_to_inc
        far_factor=np.exp(1j*np.outer(orders,phi))*outgoing_to_far[:,None]
        out[pol]=np.einsum('ma,ma->a',far_factor,amps)*np.exp(2j*k*(center@direction))
        info[pol]={'truncated_modal_condition':float(sv[0]/sv[-1]),'mismatch_rel':float(np.linalg.norm(b@x+a)/np.linalg.norm(a)),'seconds':time.perf_counter()-t}
        if args.gap_check:
            jreg,jout=np.split(local_values,2,axis=1)
            info[pol]['local_gap_checks']=evaluate(jreg+jout@x,groups,local,regular_to_inc,media,k,pol)
        del factors
    args.output.parent.mkdir(parents=True,exist_ok=True)
    np.savez_compressed(str(args.output)+'.npz',angles=angles,**out)
    rec=dict(frequency=args.ghz,degree=args.degree,ppw=args.ppw,depth=args.depth,projection=not args.no_project,
             units='inches' if args.inches else 'metres',selective=args.selective,
             mesh_triangles=int(m.nelements),unknowns=int(basis.N),boundary_dofs=len(boundary),nmax=nmax,radius=radius,
             area_m2=areas,gap_geometry=gap_info,pre_s=pre,wall_s=time.perf_counter()-start,peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,details=info)
    Path(str(args.output)+'.json').write_text(json.dumps(rec,indent=2)+'\n')
    print(args.output,rec['unknowns'],rec['wall_s'],rec['peak_MiB'],flush=True)
if __name__=='__main__':main()
