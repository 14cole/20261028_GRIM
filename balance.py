"""Diagnostic only. Preserve the size of the initial sample. Do not touch the solver tree."""
import numpy as np
import threading
import os
import hashlib, json
from pathlib import Path
mode=os.environ.get('STRATA','observe')
assert mode in ('observe','strata','local')
log=[]
lock=threading.Lock()

def groups(ids,layout):
    starts=sorted((int(a),int(n)) for a,n in (layout or {}).get('dof_map',{}).values() if n>0)
    if len(starts)<2:return None
    offsets,lengths=np.asarray(starts).T
    if offsets[0]!=0 or not np.all(offsets[:-1]+lengths[:-1]==offsets[1:]):return None
    if np.max(ids)>=offsets[-1]+lengths[-1]:return None
    return np.searchsorted(offsets[1:],ids,side='right')

def balanced(first,widths,g,style):
    # Inspect each partner separately. Avoid skipping a long part of one trace.
    n=len(g)
    step=n/len(first)
    adjusted=first.copy()
    affected=0
    for a,b in zip(np.cumsum([0]+list(widths))[:-1],np.cumsum(widths)):
        labels=g[a:b]
        if np.all(labels==labels[0]):continue
        lo,hi=np.searchsorted(first,[a,b])
        if hi-lo<2:continue
        z=first[lo:hi]-a
        if style=='local':
            bad=False
            for lab in np.unique(labels):
                cls=np.flatnonzero(labels==lab)
                chosen=np.searchsorted(cls,z[labels[z]==lab])
                gap=np.diff(np.r_[-1,chosen,len(cls)]).max()-1
                if gap>2*step:
                    bad=True
                    break
            if not bad:continue
        # Preserve within-family spatial order while sampling across the families.
        sorted_ids=np.argsort(labels,kind='stable')
        adjusted[lo:hi]=np.sort(sorted_ids[z])+a
        affected+=1
    assert len(adjusted)==len(first) and adjusted[0]>=0 and adjusted[-1]<n and np.all(np.diff(adjusted)>0)
    return adjusted,affected

def install(h):
    # Research instrumentation in a single fresh Python process. Only this
    # pinned assembly function is eligible for the substitution below.
    import inspect
    path=Path(h.__file__)
    assert hashlib.sha256(path.read_bytes()).hexdigest()=='33174230a303396074bddde4b4a7f4f691f356f454b784706c5a6e483c29c50b'
    src=inspect.getsource(h._assemble)
    anchor='            factors, _ = cross_approximation('
    assert src.count(anchor)==1
    ins="""            if initial is None:
                with _cross_allocation(256*w+65536):
                    initial = stratify(k, guess, order[columns], ranges, getattr(first.oracle,'layout',None), _spread(_initial_count(w,guess),w))
"""
    def stratify(k,guess,ids,ranges,layout,regular):
        widths=[int(j-i) for i,j in ranges]
        g=groups(ids,layout)
        changed=0
        out=regular
        if g is not None and mode!='observe':
            out,changed=balanced(regular,widths,g,mode)
        row=dict(node=int(k),rank_guess=int(guess),columns=len(ids),count=len(out),changed=int(np.sum(out!=regular)),
                 affected=changed,groups=0 if g is None else len(np.unique(g)))
        if len(ids)==1069 and int(k)==140:
            row.update(widths=widths,ids_hash=hashlib.sha256(ids.tobytes()).hexdigest(),selected=out.tolist())
        with lock:log.append(row)
        return None if mode=='observe' else out
    namespace=dict(vars(h),stratify=stratify)
    exec(src.replace(anchor,ins+anchor),namespace)
    h._assemble=namespace['_assemble']

def save(filename):
    Path(filename).write_text(json.dumps(dict(mode=mode,log=sorted(log,key=lambda r:r['node'])))+'\n')
