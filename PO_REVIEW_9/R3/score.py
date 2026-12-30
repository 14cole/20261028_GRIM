"""Signed level and phase checks. Control and candidate fields use a common aft origin."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
R8=HERE.parents[1]/'PO_REVIEW_8'
sys.path.insert(0,str(R8))
from study import c,db,read,frame,reference

def entries():
    got=[]
    for f in (3,5):
        for p in (8,12,16):got.append((f,f'smooth{p}',HERE/f'smooth_{f}_{p}.npz'))
        for n in (4,5):
            for form in ['efie','cfie']:
                got.append((f,f'ring{n}_{form}',HERE/f'ring_{n}_{f}_{form}.npz'))
        for label,n,p,t in [('medium',3,8,'trial'),('band4',4,8,'trial'),('band5',5,12,'std'),('reverse',5,12,'flip')]:
            got.append((f,label,HERE/f'fields_{n}_{f}_{p}_{t}.npz'))
        for d in (3,5):got.append((f,f'outline{d}',HERE/f'detected_{f}_{d}.npz'))
    got.append((5,'band4_cap24',HERE/'fields_4_5_8_cap.npz'))
    got.append((5,'rotated',HERE/'fields_4_5_8_swept.npz'))
    return got

def timings():
    rows=[]
    for f,name,path in entries():
        with np.load(path) as z:
            fields=['cpu_s','wall_s','peak_MiB','triangles','rows','ends','meridian','intervals','alpha','p','residual',
                    'cond','body_cond','mode','modes','unknowns','converged','warning','primitives','cap']
            rows.append(dict(GHz=f,method=name,source=path.name,**{k:z[k].ravel()[-1] for k in fields if k in z}))
    return pd.DataFrame(rows)
def bare(f):
    reference=read(HERE/f'ghost_{f}.npz')[::-1]
    with np.load(R8/'R2/parts.npz') as q:
        vals={'PO':q['alone'][:,:,[3,5].index(f)],'extracted':q['ghost'][:,:,[3,5].index(f)]}
    vals.update(smooth8=reference[2],smooth12=reference[1])
    for n in (4,5):
        for form in ['efie','cfie']:
            vals[f'ring{n}_{form}']=read(HERE/f'ring_{n}_{f}_{form}.npz')
    for label,n,p,t in [('medium',3,8,'trial'),('band4',4,8,'trial'),('band5',5,12,'std'),('reverse',5,12,'flip')]:
        a=read(HERE/f'fields_{n}_{f}_{p}_{t}.npz')
        vals[label]=a[-1]
        if n in (4,5) and label!='reverse':vals[label+'_low']=a[0]
    if f==5:vals['band4_cap24']=read(HERE/'fields_4_5_8_cap.npz')[-1]
    for d in (3,5):vals[f'outline{d}']=read(HERE/f'detected_{f}_{d}.npz')
    return reference,vals

def original(f,n):
    stub=R8/'R4'
    if n==3:return stub/f'fields_{n}_{f}_8_reduced.npz'
    if f==3:return HERE/'fields_4_3_8_reduced.npz'
    return stub/'fields_4_5_8_M16.npz'

def thesis(shape,f,n):
    if shape=='full':
        r=reference('full',f)
        field=original(f,n)
        common=HERE/f'fields_{n}_{f}_8_trial.npz'
    else:
        folder=R8/'R4/swept'
        r=np.concatenate([read(folder/f'fields_{k}.npz')[::-1] for k in ('6_5_12_std','5_5_12_std','5_5_12_flip')])
        field=folder/'fields_4_5_8_reduced.npz'
        common=HERE/'fields_4_5_8_swept.npz'
    raw=read(field)[-1]
    bare=read(common)[-1]
    exact=read(HERE/f'ghost_{f}.npz')
    vals={'base':raw,'corrected':raw+exact[-1]-bare,
          'low':raw+exact[0]-bare,'middle':raw+exact[1]-bare}
    return r,vals,field,common

def add(kind,f,ref,z,base):
    r=db(ref)
    out=frame(kind,f,r)
    all_depth=(r[0].max((0,1))-r[0]).ravel()
    out['depth_all_dB']=all_depth
    out['all_from_dB']=10*(all_depth//10)
    compare=abs(db(z[base])-r[0]).ravel()
    out['ref_phase_deg']=np.angle(ref[0],deg=True).ravel()
    out['phase_spread_deg']=np.ptp(np.angle(ref/ref[0],deg=True),axis=0).ravel()
    out['control_change_m']=abs(ref-ref[0]).max(0).ravel()
    data=[]
    for name,a in z.items():
        x=out.copy()
        x['method']=name
        precise=db(a)
        x['level_dBsm']=precise.ravel()
        x['delta_dB']=(precise-r[0]).ravel()
        x['abs_dB']=x.delta_dB.abs()
        x['phase_deg']=np.angle(a,deg=True).ravel()
        x['shift_deg']=np.angle(a/ref[0],deg=True).ravel()
        x['abs_deg']=x.shift_deg.abs()
        x['delta_m']=abs(a-ref[0]).ravel()
        x['rel_pct']=100*abs(a/ref[0]-1).ravel()
        x['over3']=x.abs_dB>3
        x['over_half']=x.abs_dB>.5
        x['all_over3']=(abs(precise-r).min(0)>3).ravel()
        x['any_over3']=(abs(precise-r).max(0)>3).ravel()
        x['gained']=(compare>3)&~x.over3
        x['lost']=(compare<=3)&x.over3
        x['worse']=x.abs_dB>compare+1e-6
        x['gained_half']=(compare>.5)&~x.over_half
        x['lost_half']=(compare<=.5)&x.over_half
        data.append(x)
    return pd.concat(data,ignore_index=True)

def report(x,label):
    x.to_csv(HERE/f'{label}_levels.csv.gz',index=False,float_format='%.12g',
             compression={'method':'gzip','compresslevel':5,'mtime':0})
    s=pd.concat([x.assign(scope='all'),x[x.screened].assign(scope='screened')])
    keys=['scope','shape','GHz','method']
    count={k:(k,'sum') for k in ['over3','over_half','all_over3','any_over3','gained','lost',
                                   'worse','gained_half','lost_half']}
    for name,extra in [('totals',[]),('cuts',['el_deg','pol']),('depth',['pol','depth_from_dB']),
                       ('all_depth',['pol','all_from_dB'])]:
        s.groupby(keys+extra).agg(n=('pol','size'),median=('abs_dB','median'),maximum=('abs_dB','max'),
            max_phase_deg=('abs_deg','max'),max_pct=('rel_pct','max'),max_m=('delta_m','max'),
            **count).reset_index().to_csv(HERE/f'{label}_{name}.csv',index=False)

def score():
    t=timings()
    t.to_csv(HERE/'timing.csv',index=False)
    rows=[];segments=[]
    for f in (3,5):
        r,z=bare(f)
        rows.append(add('bare',f,r,z,'PO'))
        charts={'estimates':['PO','extracted','band4'],'density':['medium','band4','band5'],
           'ends':['band5','reverse','ring5_efie'],'round':['ring4_cfie','ring4_efie','band4'],
           'outline':['outline3','outline5','smooth12']}
        for label,names in charts.items():
            c.chart(HERE,label,'bare',f,db(r),{name:db(z[name]) for name in names},
                    3 if label=='estimates' else .5,ref_name='Smooth CFIE')
        for n in (4,5):
            matched=z.get('band'+str(n)+'_cap24',z['band'+str(n)])
            pairs=[('cap',z['band'+str(n)],matched),
                   ('triangles',matched,z[f'ring{n}_efie']),
                   ('equation',z[f'ring{n}_efie'],z[f'ring{n}_cfie']),
                   ('meridian',z[f'ring{n}_cfie'],r[0]),
                   ('total',z['band'+str(n)],r[0])]
            for part,a,b in pairs:
                q=frame('bare',f,db(r))
                q['grid']=n
                q['step']=part
                q['from_dBsm']=db(b).ravel()
                q['to_dBsm']=db(a).ravel()
                q['step_dB']=(db(a)-db(b)).ravel()
                q['shift_deg']=np.angle(a/b,deg=True).ravel()
                q['step_m']=abs(a-b).ravel()
                q['rel_pct']=100*abs(a/b-1).ravel()
                segments.append(q)
    report(pd.concat(rows),'bare')
    pd.concat(segments).to_csv(HERE/'decompose.csv.gz',index=False,float_format='%.12g',
                               compression={'method':'gzip','compresslevel':5,'mtime':0})
    rows=[];cost=[]
    for shape,f,n in [('full',3,3),('full',5,3),('full',3,4),('full',5,4),('swept',5,4)]:
        r,z,field,common=thesis(shape,f,n)
        code=shape+str(n)
        rows.append(add(code,f,r,z,'base'))
        c.chart(HERE,'trial',code,f,db(r),{key:db(z[key]) for key in ['base','corrected']},.5,
                ref_name='Screen reference')
        for method,extra in [('base',[]),('corrected',[common,HERE/f'smooth_{f}_16.npz'])]:
            vals=[]
            for path in [field,*extra]:
                with np.load(path) as a:vals.append([np.ravel(a[k])[-1] for k in ['cpu_s','wall_s','peak_MiB','triangles','meridian'] if k in a])
            cost.append(dict(shape=code,GHz=f,method=method,triangles=vals[0][3],meridian=vals[0][4],
                   cpu_s=sum(y[0] for y in vals),wall_s=sum(y[1] for y in vals),peak_MiB=max(y[2] for y in vals)))
    report(pd.concat(rows),'trial')
    pd.DataFrame(cost).to_csv(HERE/'trial_timing.csv',index=False)
if __name__=='__main__':score()
