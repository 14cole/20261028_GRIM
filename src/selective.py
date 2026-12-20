"""Research hook in a temporary copy only. Choose lists from geometry metadata, never from references."""
import numpy as np
mode='base'
events=[]

def identify(t):
    if mode in ('te','coarse','leaf','pure','mixte') and getattr(t.oracle,'pol',None)!='TE':return None
    layout=getattr(t.oracle,'layout',None)
    if not layout or not t.tree.weighted or len(layout['ifaces'])<2:return None
    reg=layout['region_props']
    mask=np.zeros(t.n,dtype=bool)
    for i,f in enumerate(layout['ifaces']):
        sides=(f['r_m'],f['r_p'])
        if min(sides)<0: return None
        props=[reg[r] for r in sides]
        if any(p['has_incident'] for p in props):continue
        key='mu' if mode=='interface' and t.oracle.pol=='TM' else 'eps'
        amp=[abs(p[key]) for p in props]
        if min(amp)<=0 or max(amp)<8*min(amp):continue
        for side in ('minus','plus'):
            start,n=layout['dof_map'][i,side]
            mask[start:start+n]=True
    return mask[t.order] if mask.any() else None

def factor(mask,a,b,cols):
    if mode=='base':return 1.
    if mode=='half':return .5
    if mask is None:return 1.
    row=bool(mask[a:b].any());col=bool(mask[cols].any())
    if mode=='row':pick=row
    elif mode=='source':pick=col
    elif mode=='cross':pick=(row and not mask[cols].all()) or (col and not mask[a:b].all())
    elif mode=='core':pick=row and col
    elif mode=='outer':pick=not row
    elif mode=='either':pick=row or col
    elif mode=='mixed':pick=row and not mask[a:b].all()
    elif mode=='mixedsource':pick=col and not mask[cols].all()
    else:raise ValueError(mode)
    return .5 if pick else 1.

def record(mask,k,rows,rank,queries):
    if mask is None:return
    a,b=rows[0].start,rows[0].stop
    cols=rows[0].columns
    events.append([int(k),int(b-a),len(cols),int(mask[a:b].sum()),int(mask[cols].sum()),
                   list(scale(mask,a,b,cols)),int(queries[1]),[0 if x.v is None else int(x.rank) for x in rows]])

def scale(mask,a,b,cols):
    if mode=='interface':
        return (.5 if mask is not None and mask[a:b].any() else 1.),1.
    if mode in ('te','coarse','leaf','pure','mixte'):
        if mask is None or not mask[a:b].any():return 1.,1.
        pick={'te':True,'coarse':b-a>256,'leaf':b-a<=256,'pure':mask[a:b].all(),'mixte':not mask[a:b].all()}[mode]
        return (.5 if pick else 1.),1.
    if mode in ('sample','discard','narrow','sample75','narrow75'):
        if mask is None:return 1.,1.
        if mode=='discard':return 1.,.5
        if mode.startswith('narrow') and not mask[a:b].any():return 1.,1.
        return (.75 if mode.endswith('75') else .5),1.
    t=factor(mask,a,b,cols)
    return t,t
