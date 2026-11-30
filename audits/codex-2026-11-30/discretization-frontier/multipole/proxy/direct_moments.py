"""Per-body modal transfer via Galerkin boundary densities, using scaled Bessel test and trial waves."""
import argparse,json,resource,sys,time
from pathlib import Path
from unittest.mock import patch
import numpy as np
from scipy import special,linalg
p=argparse.ArgumentParser();p.add_argument('repo',type=Path);p.add_argument('case');p.add_argument('L',type=int);p.add_argument('sub',type=int);p.add_argument('freq',type=float);p.add_argument('--quadrature',type=int,default=32)
a=p.parse_args();here=Path(__file__).resolve().parent
sys.path.insert(0,str(a.repo.resolve()/'tools/GHOST'));sys.path.insert(0,str(here.parent/'local'))
from shapes import decompose
from ghost_backend.twod import solver
from ghost_backend.twod.assembly import kernels
from ghost_backend.execution.options import cpu_allocation_scope
from ghost_backend.runs.inputs import load_geometry_snapshot
N=np.arange(-a.L,a.L+1)
class Captured(Exception):
    pass
def projection(mesh,radius,k):
    q,w=np.polynomial.legendre.leggauss(a.quadrature); q=(q+1)/2;w=w/2
    h=abs(special.hankel2(N,k*radius))
    lengths=np.array([e.length for e in mesh.elements])
    ids=np.array([e.node_ids for e in mesh.elements])
    if ids.shape[1]!=2:raise ValueError('prototype uses the actual linear bistatic mesh')
    normals=np.array([e.normal for e in mesh.elements])
    starts=np.array([e.p0 for e in mesh.elements]);ends=np.array([e.p1 for e in mesh.elements]);pt=starts[:,None,:]+q[None,:,None]*(ends-starts)[:,None,:]
    x,y=pt[:,:,0],pt[:,:,1];r=np.hypot(x,y);ct=x/r;st=y/r;theta=np.arctan2(y,x)
    jr=special.jv(N,k*r[:,:,None]);jrp=special.jvp(N,k*r[:,:,None])
    radial=ct*normals[:,0,None]+st*normals[:,1,None]
    angular=-st*normals[:,0,None]+ct*normals[:,1,None]
    e=np.exp(1j*N*theta[:,:,None])*h
    values=jr*e
    derivs=e*(k*jrp*radial[:,:,None]+1j*N*jr*angular[:,:,None]/r[:,:,None])
    phi=np.column_stack([1-q,q])
    v=np.einsum('eqn,qa,q,e->ean',values,phi,w,lengths)
    dn=np.einsum('eqn,qa,q,e->ean',derivs,phi,w,lengths)
    def assemble(arr,mask=None):
        if mask is None:mask=np.ones(len(ids),bool)
        z=np.zeros((len(mesh.nodes),len(N)),complex)
        np.add.at(z,ids[mask].ravel(),arr[mask].reshape(-1,len(N)))
        return z
    def incoming(mesh,k,angles,bu=None,bdn=None,want_u=True,want_dn=True,element_mask=None,observation_coefficients=None,**kwargs):
        if want_u:
            u=assemble(v,element_mask)
            if bu is None:bu=u
            else:bu[:]+=u
        if want_dn:
            dv=dn if observation_coefficients is None else dn+np.asarray(observation_coefficients)[:,None,None]*v
            der=assemble(dv,element_mask)
            if bdn is None:bdn=der
            else:bdn[:]+=der
        return bu,bdn
    def outgoing(pot,density,mask):
        weights=assemble(v if pot=='SLP' else dn,mask)
        return weights.conj().T@density/(-4j)
    return incoming,outgoing
def compute_local(snap,radius,k,pol,base):
    def intercept(mesh,matrix,k,angles,rhs_builder,diag,label,**kw):
        load,emit=projection(mesh,radius,k)
        with patch.object(kernels,'incident_loads',load): rhs=rhs_builder(np.arange(len(N)))
        rho=linalg.solve(matrix,rhs)
        rel=np.max(abs(matrix@rho-rhs))/np.max(abs(rhs))
        main_density=kw['density_builder'](rho) if kw.get('density_builder') is not None else rho[:len(mesh.nodes)]
        ts=emit(kw.get('potential','SLP'),main_density,kw.get('element_mask'))
        if kw.get('second_potential') is not None:
            f=kw.get('second_density_builder'); density=f(rho) if f is not None else rho[len(mesh.nodes):]
            ts+=emit(kw['second_potential'],density,kw.get('second_element_mask'))
        raise Captured(ts,rel,len(mesh.nodes),label)
    try:
        with patch.object(solver,'_solve_fields',intercept):
            solver.solve_bistatic_rcs_2d_single_polarization(snap,[a.freq],[0],[0],pol,geometry_units='meters',material_base_dir=base,compute_condition_number=False)
    except Captured as result:
        return result.args
    raise RuntimeError('solver did not enter expected boundary formulation')
def combine(bodies,local,k):
    w=len(N);full=w*len(bodies);th=np.deg2rad(np.arange(0,360,2)); d=np.array([np.cos(th),np.sin(th)])
    phases=[np.exp(1j*k*b[0]@d) for b in bodies]
    inc=(1j)**N[:,None]*np.exp(-1j*N[:,None]*th)
    far=(1j)**N[:,None]*np.exp(+1j*N[:,None]*th)
    hs=[abs(special.hankel2(N,k*b[1])) for b in bodies];orders=np.arange(-2*a.L,2*a.L+1)
    cond={};field={}
    for ch in ('TE','TM'):
        sysmat=np.eye(full,dtype=complex);rhs=np.empty((full,len(th)),complex)
        for i,(c,r,key,model) in enumerate(bodies):
            si=slice(i*w,(i+1)*w);t=local[key][ch][0];rhs[si]=t@(inc*phases[i]/hs[i][:,None])
            for j,b in enumerate(bodies):
                if i==j:continue
                dx,dy=c-b[0];h=special.hankel2(orders,k*np.hypot(dx,dy))*np.exp(1j*orders*np.arctan2(dy,dx))
                translation=(h[N[None,:]-N[:,None]+2*a.L]/hs[i][:,None])/hs[j][None,:]
                sysmat[si,j*w:(j+1)*w]-=t@translation
        cond[ch]=float(np.linalg.cond(sysmat));sol=linalg.solve(sysmat,rhs)
        field[ch]=-4j*sum(phases[i]*(far*sol[i*w:(i+1)*w]/hs[i][:,None]).sum(axis=0) for i in range(len(bodies)))
    return field,cond
with cpu_allocation_scope(1):
    tic=time.perf_counter();cpu=time.process_time();snap,base=load_geometry_snapshot(str(here.parent/'local'/(a.case+'.geo')),{})
    for seg in snap['segments']:seg['properties'][1]=str(a.sub)
    bodies=decompose(snap);local={};k=2*np.pi*a.freq*1e9/299792458.
    for center,radius,key,model in bodies:
        if key not in local:
            local[key]={pol:compute_local(model,radius,k,pol,base) for pol in ('TE','TM')}
    tl=time.perf_counter();field,cond=combine(bodies,local,k)
    dest=here/'results'/f'{a.case}-{a.freq:g}-l{a.L}-s{a.sub}-q{a.quadrature}';dest.parent.mkdir(exist_ok=True)
    np.savez_compressed(dest.with_suffix('.npz'),angles=np.arange(0,360,2),**field)
    meta=dict(file_to_field_s=time.perf_counter()-tic,local_s=tl-tic,cpu_s=time.process_time()-cpu,peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
              cond=cond,local_diagnostics=[{p:res[1:] for p,res in data.items()} for data in local.values()])
    dest.with_suffix('.json').write_text(json.dumps(meta,indent=2)+'\n');print(meta)
