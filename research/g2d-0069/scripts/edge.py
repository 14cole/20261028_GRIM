"""edge.py ENGINE CASE: gate decisions one float either side of the estimate, cancellation inside the merged pass, tampering, repeatability."""
import sys,json,os
sys.path.insert(0,'extra');sys.path.insert(0,'q');eng,case=sys.argv[1:3];sys.argv=['x',eng]
import run,numpy as np,types,copy
from run import solver,h,automatic_options,execution_scope,compact_samples
from ghost_backend.compressed import hmatrix_factor as HF,hmatrix as H
s,path,u,f,deg=run.specimen(case);h_draw=[]
def go(limit=None,threads=1,strict=True):
    h_draw.clear();h.secrets=types.SimpleNamespace(randbits=lambda b:(h_draw.append(0),4100500+len(h_draw))[1])
    o=dict(automatic_options(7.),basis_order=deg,mesh_strategy='global',angle_batch_size=256,assembly_threads=threads,blas_threads=threads,factorization='compressed')
    kw={} if limit is None else dict(quality_thresholds={'condition_est_max':limit})
    with execution_scope(o,limit_blas=True),compact_samples():
        r=solver.solve_monostatic_rcs_2d(s,[f],[0.,33.,120.],geometry_units=u,material_base_dir=path,strict_quality_gate=strict,compute_condition_number=True,**kw)
    return r['metadata'],np.array([complex(x['rcs_amp_real'],x['rcs_amp_imag']) for x in r['samples']])
D={'engine':eng,'case':case};m,F=go();c=m['condition_est_max'];D['cond']=c;D['backend']=m['linear_backend']
m2,F2=go();D['repeat_identical']=bool(m2['condition_est_max']==c and np.array_equal(F,F2))
m4,F4=go(threads=4);D['four_threads']=[m4['condition_est_max']==c,abs(m4['condition_est_max']/c-1),float(abs(F4-F).max()/abs(F).max())]
def verdict(l):
    try:go(l);return 'accept'
    except ValueError as e:return 'reject' if 'condition' in str(e) else 'other '+str(e)[:80]
D['limit_above']=verdict(float(np.nextafter(c,np.inf)));D['limit_equal']=verdict(c);D['limit_below']=verdict(float(np.nextafter(c,0)))
# cancel inside condition scaling, then solve again in the same process
if hasattr(H.HMatrixOperator,'_column_scaling'):
    o=H.HMatrixOperator._column_scaling;hit=[]
    def cancel(self,*a,**k):
        keep=self.checkpoint;n=[0]
        def ck():
            n[0]+=1
            if n[0]==5:hit.append(1);raise InterruptedError('cancelled in scaling')
            return keep()
        self.checkpoint=ck
        try:return o(self,*a,**k)
        finally:self.checkpoint=keep
    H.HMatrixOperator._column_scaling=cancel
    try:go();D['cancel']='not raised'
    except InterruptedError as e:D['cancel']='propagated'
    except Exception as e:D['cancel']=type(e).__name__
    H.HMatrixOperator._column_scaling=o;D['cancel_hits']=len(hit)
    m3,F3=go();D['clean_after_cancel']=bool(m3['condition_est_max']==c and np.array_equal(F,F3))
    # change one retained coefficient inside the pass: the release check must refuse the result
    def tamper(self,*a,**k):
        r=o(self,*a,**k)
        x=self.near[0].u
        if x.flags.writeable:x[0,0]+=1e-3
        else:
            y=x.copy();y[0,0]+=1e-3;self.near[0].u=y
        return r
    H.HMatrixOperator._column_scaling=tamper
    try:mt,Ft=go();D['tamper']='replayed cleanly' if np.array_equal(Ft,F) else 'NOT CAUGHT'
    except Exception as e:D['tamper']=type(e).__name__
print(json.dumps(D))
