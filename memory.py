"""Disposable pinned-source edit for the shared P1 sheet path only."""
import inspect
from ghost_backend.linalg import sweep
from candidates import record
from ghost_backend.compressed.hmatrix_factor import HMatrixFactor
def shorter(fn,changes):
    text=inspect.getsource(fn)
    for old,new in changes:
        assert text.count(old)==1,old
        text=text.replace(old,new)
    space=dict(vars(sweep))
    exec(compile(text,'<temporary-lifetime experiment>','exec'),space)
    return space[fn.__name__]
def install(mode):
    if mode=='compact':
        import os
        os.environ['GHOST_HMATRIX_COMPACT_SAMPLING']='1'
        return
    if mode in ('early','release','bounded','light'):
        # Explicit arithmetic order and batch checks unchanged. No changes to QR pivots.
        changes=[('remainder = scaled - state.q @ recovery',
            'remainder = scaled - state.q @ recovery\n    scaled = None'),
            ('remainder = scaled.copy()', 'remainder, scaled = scaled.copy(), None')]
        if mode!='release':
            changes.extend([
            ('result = state.x @ recovery + new_solution @ extension',
             'result = state.x @ recovery\n    result += new_solution @ extension'),
            ('residual = factor.a @ result - rhs',
             'residual = factor.a @ result\n    residual -= rhs')])
            sweep._sweep_qr=shorter(sweep._sweep_qr,[('difference = value - candidate @ recovery',
                'difference = candidate @ recovery\n            np.subtract(value, difference, out=difference)')])
        old=sweep.solve
        apply=shorter(old,changes)
        def use(factor,*a,**kw):
            if isinstance(factor,HMatrixFactor) and getattr(factor.a.oracle,'kind',None)=='sheet':
                record(early=1)
                return apply(factor,*a,**kw)
            return old(factor,*a,**kw)
        sweep.solve=use
    if mode=='halves':
        from ghost_backend.twod import fields
        batch=fields.configured_batch_size
        fields.configured_batch_size=lambda:min(181,batch())
    if mode in ('blocked','slim','packed'):
        old=sweep.solve
        changes=[
            ('remainder = scaled - state.q @ recovery',
             'remainder = scaled - state.q @ recovery\n    scaled = None'),
            ('remainder = scaled.copy()', 'remainder, scaled = scaled.copy(), None'),
            ('result = state.x @ recovery + new_solution @ extension',
             'result = state.x @ recovery\n    result += new_solution @ extension'),
            ('residual = factor.a @ result - rhs',
             '''residual = _observation_residual(factor, result, rhs)''')]
        def residual(factor,x,b):
            out=sweep.np.empty_like(x)
            for lo in range(0,x.shape[1],32):
                factor.checkpoint()
                k=slice(lo,lo+32)
                sweep.np.subtract(factor.a @ sweep.np.ascontiguousarray(x[:,k]),b[:,k],out=out[:,k])
            return out
        sweep._observation_residual=residual
        shorter_solve=shorter(old,changes)
        def check(factor,*a,**kw):
            if isinstance(factor,HMatrixFactor) and getattr(factor.a.oracle,'kind',None)=='sheet':
                record(blocked=1)
                return shorter_solve(factor,*a,**kw)
            return old(factor,*a,**kw)
        sweep.solve=check
        if mode in ('slim','packed'):
            rel=HMatrixFactor.relative_errors
            def bounded(self,x,b,r):
                if getattr(self.a.oracle,'kind',None)!='sheet' or x.shape[1]<=32:return rel(self,x,b,r)
                out=sweep.np.empty(x.shape[1])
                for start in range(0,len(out),32):
                    cols=slice(start,start+32)
                    out[cols]=rel(self,x[:,cols],b[:,cols],r[:,cols])
                return out
            HMatrixFactor.relative_errors=bounded
    if mode in ('late','light','packed'):
        from ghost_backend.twod.formulations import sheet
        from ghost_backend.twod.assembly import kernels
        import numpy as np
        rhs=sheet.rhs_many
        get=kernels._cached_loads
        def make(mesh,k0,angles,pol,endpoints):
            if pol!='TE' or kernels._load_cache() is None:
                return rhs(mesh,k0,angles,pol,endpoints)
            # The TE load is also the projection weight except at pinned endpoints.
            _,b=kernels.incident_loads(mesh,k0,angles,want_u=False,want_dn=True,retain_projection=False)
            pins=endpoints.copy()
            cache=kernels._load_cache()
            key=kernels._load_key(mesh,k0,kernels.directions(angles),None)
            cache['latest']=(mesh,key,{'pinned':(b,pins,b[pins].copy())})
            b[pins]=0
            record(deferred=1)
            return b
        def recover(*a,**kw):
            loads=get(*a,**kw)
            if not loads or 'pinned' not in loads:return loads
            b,pins,values=loads['pinned']
            out=b.copy()
            out[pins]=values
            record(restored=1)
            return {'dn':out}
        sheet.rhs_many=make
        kernels._cached_loads=recover
    if mode in ('bounded','light'):
        rel=HMatrixFactor.relative_errors
        def relative(self,x,b,r):
            if getattr(self.a.oracle,'kind',None)!='sheet' or x.ndim!=2 or x.shape[1]<=32:return rel(self,x,b,r)
            out=sweep.np.empty(x.shape[1])
            for start in range(0,len(out),32):
                cols=slice(start,start+32)
                out[cols]=rel(self,x[:,cols],b[:,cols],r[:,cols])
            return out
        HMatrixFactor.relative_errors=relative
