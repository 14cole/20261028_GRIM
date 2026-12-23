"""dissect.py SPEC OUT [fmm_tolerance:leaf ...]: split the FMM's error on every row and column, in one process.

A   exact matrix, every entry from stock Dense's assembler, checked against the coefficient oracle on 24 rows
B   the FMM operator applied to the identity
x   refined, equilibrated LU solution of A   (reference)
y   refined, equilibrated LU solution of B   (operator error alone)
w   the study's own solution                 (operator and solve)
Right-hand sides are all 361 angles without compression. Fields use the production projection."""
import sys,json,time,os
from unittest.mock import patch
import numpy as np,scipy.linalg as la
spec_path,out=sys.argv[1:3];tols=[(float(t.split(':')[0]),int((t+':150').split(':')[1])) for t in sys.argv[3:]];sys.argv=[sys.argv[0],spec_path,'fmm','x']
import solve
from solve import solver,build,options,execution_scope
import backend
from ghost_backend.compressed import runtime
from ghost_backend.compressed import hmatrix
class Done(Exception):pass
def capture(scene,ghz,pol,degree,then=None):
    """The system GHOST would solve. `then` runs inside the live solve, so exact coefficients use its kernel tables, as in a real request."""
    f={}
    def hold(oracle,xy):
        mesh=oracle.oracles[0].mesh if hasattr(oracle,'oracles') else oracle.mesh
        class M:compressed_operator=True;reserved_partner_bytes=0;evidence={};shape=(oracle.n,oracle.n);__len__=lambda s:oracle.n;load=lambda s:s
        f.update(oracle=oracle,xy=xy,radius=hmatrix.support_radius(mesh,xy));return M(),None
    def stop(mesh,matrix,k0,angles,rhs,diagnostics,label,**kw):
        f.update(mesh=mesh,k0=float(k0),rhs=rhs,kw=kw)
        if then:then(f)
        raise Done
    with patch.object(runtime,'hierarchical',hold),patch.object(solver,'_solve_fields',stop):
        try:solver.solve_monostatic_rcs_2d_single_polarization(scene,[ghz],[0.],pol,material_base_dir='.',geometry_units='meters',max_panels=200000)
        except Done:pass
    return f
def assembled(scene,ghz,pol,degree):
    """The matrix stock Dense factors, straight from its assembler, and its right-hand side."""
    got={}
    def stop(mesh,matrix,k0,angles,rhs,*a,**kw):got.update(A=np.array(matrix,complex,order='F'),rhs=rhs);raise Done
    with execution_scope(options('dense',1,8.,degree),limit_blas=True),patch.object(solver,'_solve_fields',stop):
        try:solver.solve_monostatic_rcs_2d_single_polarization(scene,[ghz],[0.],pol,material_base_dir='.',geometry_units='meters',max_panels=200000)
        except Done:pass
    return got['A'],got['rhs']
def project(f,x,ang):
    kw,mesh=f['kw'],f['mesh'];t=0
    for v,b,m in(('potential','density_builder','element_mask'),('second_potential','second_density_builder','second_element_mask')):
        if v=='second_potential' and kw.get(v) is None:continue
        d=kw.get(b);part=(x[:len(mesh.nodes)] if v=='potential' else x[len(mesh.nodes):]) if d is None else d(x)
        t=t+solver._farfield_linear_density_many(mesh,part,f['k0'],ang,kw.get(v,'SLP'),element_mask=kw.get(m),projection='matched',order=kw.get('order',8))
    return np.asarray(t)
def scaling(A):
    r=abs(A).max(1);c=(abs(A)/r[:,None]).max(0);return r,c
def direct(A,b):
    r,c=scaling(A);S=np.asfortranarray(A/r[:,None]);S/=c;lu=la.lu_factor(S,overwrite_a=True,check_finite=False);go=lambda q:la.lu_solve(lu,q/r[:,None],check_finite=False)/c[:,None]
    x=go(b);first=x.copy()
    for _ in range(2):x+=go(b-A@x)
    return x,first
def errors(A,x,b):
    r,c=scaling(A);R=abs(b-A@x);nA=abs(A).sum(1).max();E=((abs(A)/r[:,None])/c).sum(1).max()
    return dict(physical=float((R.max(0)/(nA*abs(x).max(0)+abs(b).max(0))).max()),equilibrated=float(((R/r[:,None]).max(0)/(E*(abs(x)*c[:,None]).max(0)+(abs(b)/r[:,None]).max(0))).max()))
def difference(A,B):
    r,c=scaling(A);D=abs(B-A);return dict(inf=float(D.sum(1).max()/abs(A).sum(1).max()),scaled_inf=float((D/r[:,None]/c).sum(1).max()/(abs(A)/r[:,None]/c).sum(1).max()),largest_scaled_entry=float((D/r[:,None]/c).max()),finite=bool(np.isfinite(B).all()))
if __name__=='__main__':
    spec=json.load(open(spec_path));scene=build(spec);ang=np.arange(361.);doc=dict(name=spec['name'],ghz=spec['ghz'],channels={});fields={}
    with execution_scope(dict(options('fmm',1,8.,spec.get('degree',1)),rhs_compression='off'),limit_blas=True):
        for pol,ch in(('TE','VV'),('TM','HH')):
            A,rhs_dense=assembled(scene,spec['ghz'],pol,spec.get('degree',1));
            def work(f):
                o=f['oracle'];n=o.n
                pick=np.sort(np.random.default_rng(5).choice(n,24,replace=False));E=np.concatenate([o.get(pick,np.arange(q,min(n,q+4096))) for q in range(0,n,4096)],axis=1)
                agree=float((abs(A[pick]-E).sum(1)/abs(E).sum(1)).max());assert agree<1e-10,agree
                b=np.asarray(f['rhs'](ang),complex);x,first=direct(A,b);X=project(f,x,ang);peak=abs(X).max();rel=lambda v:float(abs(v-X).max()/peak)
                d=dict(n=n,assembler_against_oracle=agree,rhs_against_dense=float(abs(rhs_dense(ang)-b).max()/abs(b).max()),reference_first_pass=rel(project(f,first,ang)),reference_errors=errors(A,x,b),runs=[]);fields[ch+'_reference']=X
                for tol,leaf in tols or [(1e-12,150)]:
                    e=dict(fmm_tolerance=tol,leaf=leaf)
                    try:
                        op=backend.FMMOperator(o,f['xy'],f['radius'],dict(backend.PROFILES['compact'],fmm_tolerance=tol,leaf=leaf),[],1);B=np.empty((n,n),complex,order='F')
                        for s in range(0,n,256):
                            I=np.zeros((n,min(n,s+256)-s),complex);I[np.arange(s,s+I.shape[1]),np.arange(I.shape[1])]=1;B[:,s:s+256]=op@I
                        e.update(operator=difference(A,B),ranks=op.ranks(),levels=len(op.levels),far_pairs=len(op.m2l),quadrature=op.quadrature)
                        if e['operator']['finite']:
                            e['operator_field']=rel(project(f,direct(B,b)[0],ang))
                        fac=backend.FMMFactor(op);w=fac.solve(b);W=project(f,w,ang);e.update(total_field=rel(W),solve_errors=errors(A,w,b),gmres_columns=fac.event['gmres_columns'],reported=fac.event['max_backward_error']);fields[ch+'_%g_%d'%(tol,leaf)]=W
                        del fac
                    except Exception as ex:e['failure']=type(ex).__name__+': '+str(ex)[:300]
                    d['runs'].append(e)
                doc['channels'][ch]=d
            capture(scene,spec['ghz'],pol,spec.get('degree',1),work)
    np.savez(out+'.npz',**fields);json.dump(doc,open(out+'.json','w'));print(json.dumps(doc))
