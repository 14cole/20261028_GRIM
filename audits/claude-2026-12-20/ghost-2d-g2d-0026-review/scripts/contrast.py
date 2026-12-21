"""Research only. All weights change far-list fitting in a fresh process. No oracle or reference in the rule."""
import os
import numpy as np

def boosts(target,variant):
    """Per-interface weight from material jumps on buried, penetrable boundaries."""
    layout=getattr(target.oracle,'layout',None) or {}
    ifaces=layout.get('ifaces',())
    if len(ifaces)<2 or not all(min(i['r_m'],i['r_p'])>=0 for i in ifaces):return None
    regions=layout['region_props']
    gains=np.ones(target.n)
    for i,iface in enumerate(ifaces):
        props=[regions[iface[k]] for k in ['r_m','r_p']]
        if any(p['has_incident'] for p in props):continue
        jumps=[]
        for key in ('eps','mu'):
            v=[abs(p[key]) for p in props]
            if min(v)<=0 or not np.all(np.isfinite(v)):return None
            jumps.append(max(v)/min(v))
        jump=max(jumps)
        if variant in ('P','Q'):
            # Weight only the flux channel that carries the material contrast.
            if target.oracle.pol not in ('TE','TM'):return None
            jump=jumps[0 if target.oracle.pol=='TE' else 1]
        if jump<8:continue
        for side in ('minus','plus'):
            start,n=layout['dof_map'][i,side]
            gains[start:start+n]=min(6.,jump**.25)
    return gains[target.order] if gains.max()>1 else None

def install(hm,arm,seed):
    if arm=="Z":
        hm.fit_tolerance=lambda oracle:1.e-13
        arm="I"
    assert arm in ('dense','stock','W','R','I','J','T','P','Q')
    os.environ['GHOST_HMATRIX_EXPERIMENT']='standard' if arm in ('stock','dense') else 'weighted'
    if seed:
        init=hm.HMatrixOperator.__init__
        def seeded(self,*a,**kw):
            kw['seed']=seed
            init(self,*a,**kw)
        hm.HMatrixOperator.__init__=seeded
    events=[]
    if arm=='T':hm.fit_tolerance=lambda oracle:1.e-13
    if arm in ('R','I','J','P','Q'):
        original=hm._fit_scales
        def scale(t):
            r,c=original(t)
            if arm=='R':return r*(r/t.compression_rows),c
            boost=boosts(t,arm)
            if boost is None:return r,c
            events.append([str(t.oracle.pol),int((boost>1).sum()),float(boost.max())])
            if arm=='P':return r*boost,c
            if arm in ('I','Q'):return r*boost,c*boost
            return r*(r/t.compression_rows)*boost,c*boost
        hm._fit_scales=scale
    return events

def refinement(arm):
    """Change the correction trigger alone. Keep the original post-correction gates."""
    if arm not in ('E','F','L','A'):return arm
    cutoff = float(os.environ['CUTOFF']) if 'CUTOFF' in os.environ else (0. if arm=='A' else 1.e-13)
    from ghost_backend.compressed.factor import SOLVE_BACKWARD_ERROR_LIMIT
    from ghost_backend.compressed.hmatrix_factor import HMatrixFactor
    def _checked_refine(self, x, b, residual, *, sheet):
        """Correct one whole incident batch in place, preserving the accepted operator."""
        key = 'sheet_' if sheet else 'retained_'
        reject = self._sheet_correction_rejection if sheet else self._correction_rejection
        before = float(np.max(self._sheet_errors(x, b, residual)))
        if not np.isfinite(before):
            raise self._sheet_rejection('Nonfinite equilibrated solve residual.')
        self.event[key + 'before'] = max(self.event.get(key + 'before', 0.), before)
        after = before
        if before > SOLVE_BACKWARD_ERROR_LIMIT or (not sheet and before > cutoff):
            # The retained and exact operators can straddle the limit for
            # adjacent incident angles. Correct the complete batch once.
            # inverse() returns A x - b, so subtract the approximate solve.
            self.checkpoint()
            x -= self.factor.apply(residual, solve=True, trans=0)
            np.subtract(self.a.matmul(x), b, out=residual)
            checked, sampled = self.reconstruction_errors(x, b, residual)
            after = float(np.max(checked))
            if not np.isfinite(after):
                raise self._sheet_rejection('Nonfinite corrected retained residual.')
            if after > SOLVE_BACKWARD_ERROR_LIMIT:
                raise reject('Retained correction failed its backward error checks.')
            if sampled is not None:
                self.event['max_sampled_backward_error'] = max(
                    self.event.get('max_sampled_backward_error', 0.), float(np.max(sampled)))
            self.event[key + 'corrected_columns'] = self.event.get(key + 'corrected_columns', 0) + x.shape[1]
            self.event[key + 'corrected_batches'] = self.event.get(key + 'corrected_batches', 0) + 1
        self.event[key + 'checked_error'] = max(self.event.get(key + 'checked_error', 0.), after)
        self.event['max_backward_error'] = max(self.event['max_backward_error'], after)
        return before > SOLVE_BACKWARD_ERROR_LIMIT or (not sheet and before > cutoff)
    HMatrixFactor._checked_refine=_checked_refine
    return dict(E='R',F='I',L='W',A='I')[arm]
