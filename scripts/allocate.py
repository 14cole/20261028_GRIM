"""Research interventions for paired, nested, penetrable interfaces only."""
import numpy as np
import os
from ghost_backend.compressed.hmatrix_factor import HMatrixFactor as HF
from ghost_backend.linalg.workspace import equilibrated_backward_errors as err

def buried(layout):
    props=layout['region_props']
    return [i for i,s in enumerate(layout['ifaces'])
            if min(s['r_m'],s['r_p'])>=0 and not any(props[s[side]]['has_incident'] for side in ('r_m','r_p'))]

def change(hm,arm):
    assert arm in ('N','Nq','Wq','Sq')
    os.environ['GHOST_HMATRIX_EXPERIMENT']='weighted' if arm.startswith('W') else 'standard'
    events=[]
    if arm.startswith('N'):
        old=hm._fit_scales
        def fit(t):
            r,c=old(t)
            m=t.oracle.layout
            ids=buried(m)
            if not ids:return r,c
            gains=np.ones(t.n)
            for i in ids:
                start,n=m['dof_map'][i,'minus']
                gains[start:start+n]=32.
            return r,c*gains[t.order]
        hm._fit_scales=fit
    if not arm.endswith('q'):return events
    inverse,check=HF.inverse,HF.reconstruction_errors
    def polish(self,x,b,residual,label):
        if not buried(self.a.oracle.layout):return
        if getattr(self,'study_scale',None) is None or self.study_scale[0]!=self.a.tolerance:
            self.study_scale=self.a.tolerance,self.a.equilibrate()
        scaling=self.study_scale[1]
        before=err(x,b,residual,scaling)
        assert np.isfinite(before).all()
        sel=np.flatnonzero(before>2.5e-13)
        count=0
        for k in range(0,len(sel),64):
            self.checkpoint()
            ids=sel[k:k+64]
            # residual is H x - b. One application of the existing inverse.
            u=x[:,ids]-self.factor.apply(residual[:,ids],solve=True,trans=0)
            rhs=b[:,ids]
            v=self.a.matmul(u)-rhs
            after=err(u,rhs,v,scaling)
            checked,_=check(self,u,rhs,v)
            ok=(after<before[ids]) & (checked<=1.e-12)
            x[:,ids[ok]]=u[:,ok]
            residual[:,ids[ok]]=v[:,ok]
            count+=int(ok.sum())
        events.append([self.a.oracle.pol,label,len(before),len(sel),count,float(max(before))])
    def inv(self,rhs,trans=0,return_residual=False,limit=1.e-12):
        out=inverse(self,rhs,trans,return_residual,limit)
        if trans==0 and return_residual and rhs.ndim==2 and limit==1.e-12:
            polish(self,out[0],rhs,out[1],'inverse')
        return out
    def restored(self,x,b,residual):
        polish(self,x,b,residual,'angular')
        return check(self,x,b,residual)
    HF.inverse=inv
    HF.reconstruction_errors=restored
    return events
