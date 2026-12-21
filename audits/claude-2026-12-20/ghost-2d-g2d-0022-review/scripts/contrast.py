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
        if jump<float(os.environ.get('B_JMIN','8')):continue
        for side in ('minus','plus'):
            start,n=layout['dof_map'][i,side]
            gains[start:start+n]=min(float(os.environ.get('B_CAP','6')),jump**float(os.environ.get('B_EXP','.25')))
    return gains[target.order] if gains.max()>1 else None

def install(hm,arm,seed):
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
