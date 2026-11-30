"""Experimental scalar transmission FDFD for one PEC core inside a convex coating."""
import argparse
import json
from pathlib import Path
import resource
import time

import numpy as np
from scipy import sparse
from scipy.sparse.linalg import splu

from surface import build as build_surface, project as project_surface
from grid import area, fractions, line_fraction, read_coating

HERE=Path(__file__).resolve().parent
p=argparse.ArgumentParser()
p.add_argument('fixture',choices=['asymmetric','near_gap','transparent'])
p.add_argument('ppw', type=int)
p.add_argument('model',choices=['stair','fitted'])
p.add_argument('output',type=Path)
p.add_argument('--rhs',choices=['contrast','surface','surface-svd'],default='contrast')
p.add_argument('--shift',type=float,default=0)
p.add_argument('--absorber',type=float,default=0.7,help='PML thickness in free-space wavelengths')
p.add_argument('--pad',type=float,default=0.4)
a=p.parse_args()
a.output.mkdir(parents=True,exist_ok=False)
start=time.perf_counter()
outer,core,eps,mu=read_coating(HERE/'fixtures'/('asymmetric.geo' if a.fixture=='transparent' else a.fixture+'.geo'))
frequency=2.5e9
k=2*np.pi*frequency/299792458.
wavelength=2*np.pi/k
h=wavelength/a.ppw
center=0.5*(outer.max(0)+outer.min(0))
half=0.5*np.ptp(outer,axis=0)+wavelength*(a.pad+a.absorber)
axes=[center[j]+h*(np.arange(-int(np.ceil(w/h)),int(np.ceil(w/h))+1)+d*a.shift) for j,(w,d) in enumerate(zip(half,[1,0.61]))]
x,y=np.meshgrid(*axes)
ny,nx=x.shape
num=nx*ny
idx=np.arange(num).reshape(ny,nx)
stretches=[]
for j,coords in enumerate(axes):
    ramp=np.clip((np.abs(coords-center[j])-(half[j]-wavelength*a.absorber))/(wavelength*a.absorber),0,1)
    # Integrated one-way damping is exp(-7) in the continuous normal-incidence limit.
    stretches.append(1-1j*28/(2*np.pi*a.absorber)*ramp**3)
sx,sy=np.meshgrid(*stretches)
airmass=(k*h)**2*sx*sy
center_core=line_fraction(x,y,0.,0.,core)>0.5
center_outer=line_fraction(x,y,0.,0.,outer)>0.5
if a.model=='fitted':
    outer_cell,core_cell=[fractions(x,y,h,p) for p in (outer,core)]
    for f,p in [(outer_cell,outer),(core_cell,core)]:
        assert abs(f.sum()*h*h-area(p))<1e-10*area(p)
else:
    outer_cell,core_cell=center_outer*1.,center_core*1.
if a.fixture=='transparent':
    core_cell[:]=0
    center_core[:]=False
    eps=mu=1.
    core=outer+100.
angles=np.arange(0,360,2)
dirs=np.column_stack((np.cos(np.deg2rad(angles)),np.sin(np.deg2rad(angles))))
# The incident lattice wave exactly satisfies the five-point homogeneous equation.
q=np.full(len(angles),k)
for _ in range(6):
    z=q[:,None]*dirs*h
    res=2*np.sum(1-np.cos(z),axis=1)-(k*h)**2
    derivative=np.sum(2*np.sin(z)*h*dirs,axis=1)
    q-=res/derivative
waves=q[:,None]*dirs
waves_cont=k*dirs
angle_data={}
channels={}
preprocess_s=time.perf_counter()-start


def operator(pol, material):
    """Build dimensionless h^2 times the stretched five-point Helmholtz operator."""
    acoat=1/(eps if pol=='TE' else mu)
    bcoat=mu if pol=='TE' else eps
    fv=material and a.model=='fitted' and pol=='TE'
    sw=material and a.model=='fitted' and pol=='TM'
    solid=(core_cell>=1-1e-11) if fv else center_core
    if not material:
        solid=np.zeros_like(center_core)
    active=~solid
    if fv:
        vol_mass=1-outer_cell+bcoat*(outer_cell-core_cell)
    elif material and a.model=='fitted':
        # The Dirichlet closure uses active centers only; cells intersecting the PEC
        # carry shell mass. Smooth air/material interface cells use area averaging.
        vol_mass=1+(bcoat-1)*outer_cell
    elif material:
        vol_mass=np.where(center_outer,bcoat,1)
    else:
        vol_mass=1.
    diag=np.where(active,airmass*vol_mass,1.0+0j)
    r=[]; c=[]; v=[]
    for axis in [0,1]:
        if axis==0:
            sl=(slice(None),slice(None,-1)); sr=(slice(None),slice(1,None))
            dx,dy=h,0.
            pml=sy[sl]/((sx[sl]+sx[sr])/2)
        else:
            sl=(slice(None,-1),slice(None)); sr=(slice(1,None),slice(None))
            dx,dy=0.,h
            pml=sx[sl]/((sy[sl]+sy[sr])/2)
        left,right=active[sl],active[sr]
        both=left & right
        if not material:
            common=pml
        elif fv:
            xp=x[sl]+dx/2-dy/2
            yp=y[sl]+dy/2-dx/2
            fo=line_fraction(xp,yp,dy,dx,outer)
            fc=line_fraction(xp,yp,dy,dx,core)
            common=pml*((1-fo)+acoat*(fo-fc))
        elif sw:
            fo=line_fraction(x[sl],y[sl],dx,dy,outer)
            common=pml/(1+fo*(1/acoat-1))
        else:
            node=np.where(center_outer,acoat,1.)
            common=pml*2/(1/node[sl]+1/node[sr])
        lcoef=common.copy()
        rcoef=common.copy()
        if sw:
            intercept=np.clip(1-line_fraction(x[sl],y[sl],dx,dy,core),1e-8,1)
            # On each row combine adjacent one-sided distances via the
            # Shortley--Weller second derivative. Every crossing exits into shell.
            dplus=np.ones_like(x); dminus=np.ones_like(x)
            dplus[sl]=np.where(left & ~right,intercept,1)
            dminus[sr]=np.where(right & ~left,intercept,1)
            scale=2/(dplus+dminus)
            lcoef=np.where(left & ~right,pml*acoat/intercept,common)*scale[sl]
            rcoef=np.where(right & ~left,pml*acoat/intercept,common)*scale[sr]
        elif pol=='TM' and material:
            lcoef=np.where(left & ~right,2*pml*acoat,common)
            rcoef=np.where(right & ~left,2*pml*acoat,common)
        if pol=='TE':
            lcoef=np.where(both,lcoef,0)
            rcoef=np.where(both,rcoef,0)
        diag[sl]-=np.where(left,lcoef,0)
        diag[sr]-=np.where(right,rcoef,0)
        rr,cc=idx[sl][both],idx[sr][both]
        r.extend([rr,cc]);c.extend([cc,rr]);v.extend([lcoef[both],rcoef[both]])
        outside=(0,-1)
        for end in outside:
            if axis==0: diag[:,end]-=sy[:,end]/sx[:,end]
            else: diag[end,:]-=sx[end,:]/sy[end,:]
    r.append(idx.ravel());c.append(idx.ravel());v.append(diag.ravel())
    return sparse.coo_matrix((np.concatenate(v),(np.concatenate(r),np.concatenate(c))),shape=(num,num)).tocsc()


air=operator('TM',False)
points=np.column_stack((x.ravel(),y.ravel()))
schedule=None
surface_info={}
if a.rhs!='contrast':
    st=time.perf_counter()
    schedule=build_surface(air,x,y,h,outer,points,waves,a.rhs=='surface-svd')
    surface_info=dict(build_s=time.perf_counter()-st,boundary_nodes=len(schedule[0]),
                      solved_columns=schedule[2].shape[1], load_relative_defect=schedule[5])
for pol in ['TE','TM']:
    before=time.perf_counter()
    mat=operator(pol,True)
    delta=(mat-air).tocsr()
    delta.eliminate_zeros()
    rows=np.flatnonzero(np.diff(delta.indptr))
    cols=np.unique(delta.indices)
    small=delta[rows][:,cols].tocsr()
    setup=time.perf_counter()-before
    before=time.perf_counter()
    lu=splu(mat,permc_spec='MMD_AT_PLUS_A')
    factor=time.perf_counter()-before
    out=np.zeros(len(angles),complex); alternate=out.copy()
    residual=0.
    before=time.perf_counter()
    if schedule is not None:
        assert np.all(schedule[-1][cols]==1) and np.all(schedule[-1][rows]==1)
        out,residual=project_surface(mat,lu,schedule)
        angle_data[pol]=out
    else:
        for first in range(0,len(angles),12):
            j=slice(first,first+12)
            inc=np.exp(1j*points[cols]@waves[j].T)
            rhs=np.zeros((num,inc.shape[1]),complex,order='F')
            rhs[rows]=-small@inc
            scattered=lu.solve(rhs)
            residual=max(residual,np.linalg.norm(mat@scattered-rhs)/max(np.linalg.norm(rhs),1e-200))
            source=small@(inc+scattered[cols])
            # GRIM bare B = -4i * coefficient of the outgoing H0 asymptote.
            # The effective continuum source is dimensionlessly integrated in delta.
            out[j]=-np.sum(np.exp(1j*points[rows]@waves[j].T)*source,axis=0)
            alternate[j]=-np.sum(np.exp(1j*points[rows]@waves_cont[j].T)*source,axis=0)
            del scattered,rhs
        angle_data[pol]=out
        angle_data[pol+'_continuum_projection']=alternate
    channels[pol]=dict(assembly_s=setup,factor_s=factor,solves_and_projection_s=time.perf_counter()-before,
        lu_nnz=int(lu.L.nnz+lu.U.nnz),matrix_nnz=mat.nnz,support=len(cols),max_batch_relative_residual=residual)
    del lu,mat
np.savez_compressed(a.output/'fields.npz',angles=angles,**angle_data)
wall=time.perf_counter()-start
record=dict(case=a.fixture, ppw=a.ppw, method=a.model,grid_phase=a.shift,pad=a.pad,absorber=a.absorber,
    grid=[nx,ny], unknowns=num,h_mm=h*1000,channels=channels, preprocessing_s=preprocess_s,
    read_to_fields_s=wall,peak_rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
    frequency_hz=frequency,angles=len(angles),rhs=a.rhs,surface=surface_info)
if a.fixture!='transparent':
    with np.load(HERE/'refs'/(a.fixture+'_s128.npz')) as ref:
        assert np.array_equal(ref['angles_deg'],angles)
        record['error']={p:float(np.max(abs(angle_data[p]-ref[p]))/np.max(abs(ref[p]))) for p in ('TE','TM')}
(a.output/'run.json').write_text(json.dumps(record,indent=2)+'\n')
print(a.fixture,a.ppw,a.model,a.shift,round(wall,3),round(record['peak_rss_mib']),record.get('error'),flush=True)
