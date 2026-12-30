"""Read complex comparisons and the frozen controls. No application imports."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
from models import CASES,AZ,EL,HOLD
HERE=Path(__file__).resolve().parent
R6=HERE.parents[1]/'PO_REVIEW_6/R2'
R7=HERE.parents[1]/'PO_REVIEW_7/R2'
sys.path[:0]=[str(R6),str(R7)]
from targets import CASES as LIPS
from lips7 import EXTRA

METHODS=['base','mid','new','union']
def db(a):
    assert np.isfinite(a).all() and np.all(abs(a)>0)
    return 10*np.log10(4*np.pi*abs(a)**2)
def npz(p):
    with np.load(p) as d:return {k:d[k] for k in d}
def read(key):return pd.read_csv(HERE/(key+'.csv'),float_precision='round_trip')

def group(label,key,f,el,bounce,t,u,fields,ref,hold=False):
    a,p=np.meshgrid(AZ,['VV','HH'],indexing='ij')
    r=np.stack([db(q) for q in ref])
    depth=r[0].max(axis=0)-r[0]
    span=np.ptp(r,axis=0)
    row=dict(group=label,case=key,held=hold,GHz=f,bounce=bounce,
        triangles=t,union_triangles=u,az_deg=a.ravel(),el_deg=el,pol=p.ravel(),
        ref_dBsm=r[0].ravel(),depth_dB=depth.ravel(),depth_from_dB=(10*(depth//10)).ravel(),
        range_dB=span.ravel(),screened=span.ravel()<=.5)
    for name in fields:
        v=db(fields[name])
        row[name+'_dBsm']=v.ravel()
        row[name+'_dB']=(v-r[0]).ravel()
        if name in METHODS:
            row[name+'_min_dB']=abs(v-r).min(0).ravel()
            row[name+'_max_dB']=abs(v-r).max(0).ravel()
    return pd.DataFrame(row)

def legacy():
    z={name:npz(HERE/f'{name}_prior.npz') for name in ['mid','new']}
    for suite,targets,pref in [('original',LIPS,''),('thin',EXTRA,'extra_')]:
        z['base']=npz(R7/f'{pref}new.npz')
        for x in ['union','union_flip']:z[x]=npz(R7/f'{pref}{x}.npz')
        for key,params in targets.items():
            f,el=params[6:8]
            for bounce in ['one','auto']:
                k=f'{key}_{bounce}_'
                v={name:pack[k+'amp'] for name,pack in z.items()}
                for name,pack in z.items():
                    v[name+'_list']=pack[k+'batch']
                yield group(suite,key,f,el,bounce,24,28,v,[v['union'],v['union_flip']])
                if key in ['F','G']:
                    ctrls=[]
                    for i in [0,1] if key=='F' else [1,2]:
                        whole=npz(R6/f'whole_{key}_{i}.npz')
                        ctrls.extend(whole['amp'][:,:,0,:2])
                    yield group('whole',key,f,el,bounce,24,28,v,[ctrls[2],ctrls[0],ctrls[1],ctrls[3]])

def rounds(physical=True):
    data={n:npz(HERE/(n+'_body.npz')) for n in METHODS+(['ghost'] if physical else [])}
    mt=read('new_body').set_index('case')
    ut=read('union_body').query("rep=='union'").set_index('case')
    for key,params in CASES.items():
        for j,el in enumerate(EL):
            args=[key,params[4],el,'one',mt.loc[key].triangles,ut.loc[key].triangles]
            v={k:data[k][key+('_union' if k=='union' else '_assembly')][:,j] for k in METHODS}
            v['flip']=data['union'][key+'_flip'][:,j]
            yield group('round',*args,v,[v['union'],v['flip']],key in HOLD)
            if physical:
                names=['ghost24','ghost18','ghost12']
                ref=[data['ghost'][key+'_'+k][:,j] for k in names]
                yield group('modal',*args,dict(**v,**dict(zip(names,ref))),ref,key in HOLD)

def slants():
    data={n:npz(HERE/(n+'_slants.npz')) for n in METHODS}
    for row in read('new_slants').dropna(subset=['solo_mm']).itertuples():
        key=row.case
        v={k:data[k][key+('_union' if k=='union' else '_assembly')] for k in METHODS}
        v['flip']=data['union'][key+'_flip']
        yield group('slant',key,row.GHz,21.,'one',24,28,v,[v['union'],v['flip']],row.k>=36)

def complete():
    return pd.concat([*legacy(),*rounds(),*slants()],ignore_index=True)
