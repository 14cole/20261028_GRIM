"""Measure per-body scattering maps built with literal polygon boundaries in a fresh job.
Uses the production P1 bistatic boundary operator to get isolated-body responses.
No local numerical information is shared across jobs.
"""
import argparse, copy, json, os, resource, sys, time
from pathlib import Path
import numpy as np
from scipy import linalg,special
p=argparse.ArgumentParser();p.add_argument('checkout',type=Path);p.add_argument('case');p.add_argument('route',choices=['map','direct','fine','bi','standard','checked'])
p.add_argument('L',type=int);p.add_argument('sub',type=int);p.add_argument('frequency',type=float);p.add_argument('--q',type=int,default=40)
a=p.parse_args();repo=a.checkout.resolve(); root=Path(__file__).resolve().parent
sys.path.insert(0,str(repo/'tools/GHOST'))
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.execution.options import cpu_allocation_scope
from ghost_backend.twod.solver import solve_bistatic_rcs_2d,solve_monostatic_rcs_2d,solve_monostatic_rcs_2d_certified
from ghost_backend.twod.samples import compact_samples
def table(result,ninc,nobs=None):
    fields={}
    for channel,tab in zip(('TE','TM'),(result['samples'].first,result['samples'].second)):
        arr=tab.data[:len(tab)]; field=arr[:,5]+1j*arr[:,6]
        if nobs is not None:
            assert np.allclose(arr[:,1],np.repeat(np.arange(ninc)*360/ninc,nobs))
            assert np.allclose(arr[:,2],np.tile(np.arange(nobs)*360/nobs,ninc))
            fields[channel]=field.reshape(ninc,nobs).T.copy()
        else:
            np.testing.assert_array_equal(arr[:,1],np.arange(0,360,2)); fields[channel]=field.copy()
    return fields
from shapes import decompose
def make_maps(bodies,base):
    local={};q=a.q
    assert q>=2*a.L+1
    angles=np.arange(q)*360/q
    for center,r,key,snapshot in bodies:
        if key in local:continue
        local_result=solve_bistatic_rcs_2d(snapshot,[a.frequency],angles.tolist(),angles.tolist(),geometry_units='meters',
                                           material_base_dir=base,strict_quality_gate=True,compute_condition_number=True)
        local[key]=table(local_result,q,q)
    return local
def coupled(bodies,local):
    k=2*np.pi*a.frequency*1e9/299792458.
    n=np.arange(-a.L,a.L+1); width=len(n); q=a.q
    beta=2*np.pi*np.arange(q)/q
    i_pow=(1j)**n
    incoming=i_pow[:,None]*np.exp(-1j*n[:,None]*beta)
    outgoing=np.exp(1j*beta[:,None]*n)*i_pow
    maps={key:{ch:(outgoing.conj().T@val@incoming.conj().T)/(-4j*q*q) for ch,val in pols.items()} for key,pols in local.items()}
    theta=np.deg2rad(np.arange(0,360,2)); d=np.array([np.cos(theta),np.sin(theta)])
    phases=[np.exp(1j*k*(center@d)) for center,*_ in bodies]
    incoming_mono=i_pow[:,None]*np.exp(-1j*n[:,None]*theta)
    outgoing_mono=i_pow[:,None]*np.exp(1j*n[:,None]*theta)
    hs=[np.abs(special.hankel2(n,k*b[1])) for b in bodies]
    orders=np.arange(-2*a.L,2*a.L+1); delta=n[None,:]-n[:,None]; u=len(bodies)*width
    results={};cond={}
    for ch in ('TE','TM'):
        mat=np.eye(u,dtype=complex); rhs=np.empty((u,len(theta)),complex)
        for i,(center,r,key,_) in enumerate(bodies):
            sl=slice(i*width,(i+1)*width)
            row=hs[i][:,None]*maps[key][ch]
            rhs[sl]=row@(phases[i]*incoming_mono)
            for j,b in enumerate(bodies):
                if i==j:continue
                dx,dy=center-b[0];dist=np.hypot(dx,dy); arg=np.arctan2(dy,dx)
                look=special.hankel2(orders,k*dist)*np.exp(1j*orders*arg)
                mat[sl,j*width:(j+1)*width] -= row@(look[delta+2*a.L]/hs[j])
        coeff=linalg.solve(mat,rhs);cond[ch]=float(np.linalg.cond(mat));total=0j
        for i in range(len(bodies)):
            sl=slice(i*width,(i+1)*width)
            total+=phases[i]*np.sum(outgoing_mono*coeff[sl]/hs[i][:,None],axis=0)
        results[ch]=-4j*total
    return results,cond
with cpu_allocation_scope(1),compact_samples():
    t0=time.perf_counter(); cpu=time.process_time();snap,base=load_geometry_snapshot(str(root/(a.case+'.geo')),{})
    for seg in snap['segments']:seg['properties'][1]=str(a.sub)
    if a.route=='checked':
        changes={};last=None; requested_L=a.L; stats=[]
        def discrepancy(x,y):
            return {pol:float(max(abs(x[pol]-y[pol]))/max(abs(y[pol]))) for pol in ('TE','TM')}
        for sub in (a.sub,a.sub*2):
            for seg in snap['segments']: seg['properties'][1]=str(sub)
            bodies=decompose(snap);tb=time.perf_counter();local=make_maps(bodies,base);tm=time.perf_counter()
            a.L=requested_L-2;low,_=coupled(bodies,local)
            a.L=requested_L;field,condition=coupled(bodies,local)
            stats.append({'sub':sub,'local_build_s':tm-tb,'global_s':time.perf_counter()-tm,'condition':condition})
            changes['angular_at_'+str(sub)]=discrepancy(low,field)
            if last is not None: changes['local_mesh']=discrepancy(last,field)
            last=field
        passed=max(v for item in changes.values() for v in item.values())<=1e-3 and max(condition.values())<1e6
        if not passed: raise RuntimeError('research check refused '+str(changes)+' '+str(condition))
        extra=dict(local_maps=len(local),history=stats,changes=changes,research_change_check=passed)
    elif a.route=='map':
        bodies=decompose(snap);tb=time.perf_counter(); local=make_maps(bodies,base);tm=time.perf_counter()
        field,condition=coupled(bodies,local)
        extra=dict(local_maps=len(local),bodies=len(bodies),local_build_s=tm-tb,global_s=time.perf_counter()-tm,condition=condition,global_unknowns=(2*a.L+1)*len(bodies))
    elif a.route=='standard':
        from ghost_backend.runs.setup import DEFAULT_QUALITY,two_d_request
        from ghost_backend.runs.quality import accuracy_target_policy
        angles=np.arange(0,360,2).tolist()
        req=two_d_request([a.frequency],angles,'meters',True,'standard','monostatic',None)
        req['execution_options'].update(assembly_threads=1,blas_threads=1)
        res=solve_monostatic_rcs_2d_certified(snap,[a.frequency],angles,geometry_units='meters',material_base_dir=base,
            mesh_convergence_policy=accuracy_target_policy('standard'),solver_method=req['solver_method'],execution_options=req['execution_options'],quality_thresholds=DEFAULT_QUALITY)
        field=table(res,180);extra={k:res['metadata'].get(k) for k in ('panel_count_max','dense_largest_system','polynomial_degree','condition_est_max','mesh_convergence_certified')}
    elif a.route=='bi':
        angles=np.arange(0,360,2).tolist()
        res=solve_bistatic_rcs_2d(snap,[a.frequency],angles,angles,geometry_units='meters',material_base_dir=base,compute_condition_number=True)
        full=table(res,len(angles),len(angles))
        field={key:np.diag(arr).copy() for key,arr in full.items()}
        extra={'panel_count':res['metadata'].get('panel_count_max')}
    else:
        opts=dict(factorization='dense',basis_order=1 if a.route=='direct' else 3,mesh_strategy='global',mesh_grading=False,assembly_threads=1,blas_threads=1)
        res=solve_monostatic_rcs_2d(snap,[a.frequency],np.arange(0,360,2).tolist(),geometry_units='meters',
                                    material_base_dir=base,strict_quality_gate=True,compute_condition_number=True,execution_options=opts)
        field=table(res,180);extra={k:res['metadata'].get(k) for k in ('panel_count_max','dense_largest_system','condition_est_max')}
    dest=root/'results'/f'{a.case}-{a.frequency:g}-{a.route}-l{a.L}-s{a.sub}-q{a.q}'
    dest.parent.mkdir(exist_ok=True);np.savez_compressed(dest.with_suffix('.npz'),angles=np.arange(0,360,2),**field)
    row=dict(read_to_export_s=time.perf_counter()-t0,cpu_s=time.process_time()-cpu,peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,**extra)
    dest.with_suffix('.json').write_text(json.dumps(row,indent=2)+'\n');print(json.dumps(row),flush=True)
