"""Common whole-body validation, independent of the candidate selection."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
REPO=HERE.parent
R8=REPO/'PO_REVIEW_8'
R7=REPO/'PO_REVIEW_7/R5'
sys.path.insert(0,str(R8))
from study import c,db,frame,report,read,costs,reference

controls=['d','c','b','e','q','z']
def candidates(shape,f):
    if shape=='full':
        yield 'reduced',HERE/'R3/fields_4_3_8_reduced.npz' if f==3 else R8/'R4/fields_4_5_8_M16.npz'
        yield 'coupled',R7/f'fields_5_{f}_12_std.npz'
        yield 'larger',R7/f'fields_6_{f}_12_std.npz'
        yield 'medium',R8/f'R4/fields_3_{f}_8_reduced.npz'
        for m in ('po','option'):yield m,R8/f'R4/{m}_3.npz'
    else:
        base=HERE/'R4' if f==3 else R8/'R4/swept'
        yield 'reduced',base/f'fields_4_{f}_8_reduced.npz'
        yield 'coupled',base/f'fields_5_{f}_12_std.npz'
        for m in ('po','option'):yield m,base/f'{m}_3.npz'

def data(shape,f):
    directory=HERE/('R1' if shape=='full' else 'R4')
    values={};times=[];raw={}
    for tag in controls:
        with np.load(directory/f'{shape}_{f}_{tag}.npz') as q:
            raw[tag]=q['amp']
            times.append(dict(group='whole_'+tag,GHz=f,panels=int(q['panels']),rows=int(q['unknowns']),
                axial=int(q['intervals']),around=int(q['M']),root=int(q['root_edges']),cpu_s=float(q['cpu_s']),
                wall_s=float(q['wall_s']),peak_MiB=float(q['peak_MiB']),residual=q['diag'][:,1].max(),
                cond=q['diag'][:,0].max(),reciprocity=q['symmetry'].max(),max_step_mm=float(q['max_step_mm'])))
    for m,path in candidates(shape,f):
        with np.load(path) as z:
            tab=m in ('po','option')
            values[m]=z['amp'][:,:,int(f==5 and shape=='full')] if tab else z['amp'][-1]
            if not (tab and f==5 and shape=='full'):
                times.append(costs(z,m,GHz='3+5' if tab and shape=='full' else f))
    # This trial is a separate coherent substitution on the coupled calculation.
    bare=HERE/'R3'/f'fields_4_{f}_8_trial.npz'
    if shape=='full' or f==5:
        if shape=='swept':bare=HERE/'R3/fields_4_5_8_swept.npz'
        with np.load(bare) as q:
            times.append(costs(q,'bare',GHz=f))
            with np.load(HERE/'R3'/f'ghost_{f}.npz') as x:
                values['corrected']=values['reduced']+x['amp'][-1]-q['amp'][-1]
                times.append(costs(x,'smooth',GHz=f))
    return raw,values,times

def run(shape):
    folder=HERE/('R1' if shape=='full' else 'R4')
    frames=[];timing=[];tests=[];screening=[]
    common=['po','option','reduced','coupled']+(['larger','medium','corrected'] if shape=='full' else [])
    for f in [3,5]:
        raw,v,t=data(shape,f)
        timing.extend(t)
        nominal=raw['d']
        r=db(np.stack(list(raw.values())))
        d=frame(shape,f,r)
        if shape=='full':
            old=db(reference('full',f))
        elif f==5:
            base=R8/'R4/swept'
            old=db(np.concatenate([read(base/f'fields_{k}.npz') for k in ('6_5_12_std','5_5_12_std','5_5_12_flip')]))
        else:old=None
        d['previous_screen']=np.ptp(old,axis=0).ravel()<=.5 if old is not None else False
        d['fine_pair_dB']=abs(r[0]-r[1]).ravel()
        d['uniform_to_graded_dB']=(r[3]-r[2]).ravel()
        d['angle_mesh_dB']=(r[5]-r[2]).ravel()
        d['order_dB']=(r[4]-r[2]).ravel()
        levels={}
        for m,a in v.items():
            levels[m]=c.record(d,r,m,a)
            d[m+'_phase_deg']=np.degrees(np.angle(a/nominal)).ravel()
            d[m+'_diff_m']=abs(a-nominal).ravel()
        for key in controls:d['whole_'+key+'_dBsm']=db(raw[key]).ravel()
        masks={'all':np.ones(len(d),bool),'screened':d.screened,'excluded':~d.screened,
               'last_pair':d.fine_pair_dB<=.5}
        if old is not None:masks.update(previous=d.previous_screen,both=d.previous_screen&d.screened)
        for scope,select in masks.items():
            if not select.any():continue
            x=d[select]
            for m in v:
                delta=x[m+'_dB'].abs()
                for base in ['po','option','reduced']:
                    other=x[base+'_dB'].abs()
                    screening.append(dict(GHz=f,scope=scope,method=m,baseline=base,n=len(x),
                        over3=(delta>3).sum(),over_half=(delta>.5).sum(),over3_all=(x[m+'_best_dB']>3).sum(),
                        over3_any=(x[m+'_worst_dB']>3).sum(),median=delta.median(),maximum=delta.max(),
                        gained=((other>3)&(delta<=3)).sum(),lost=((other<=3)&(delta>3)).sum(),
                        worse=(delta>other+1e-6).sum(),phase90_deg=np.percentile(abs(x[m+'_phase_deg']),90)))
        for a,b in [('b','c'),('c','d'),('b','e'),('b','q'),('b','z')]:
            x=abs(db(raw[b])-db(raw[a]))
            tests.append(dict(GHz=f,first=a,second=b,median=np.median(x),maximum=x.max(),
                over_half=(x>.5).sum(),over3=(x>3).sum()))
        frames.append(d)
        for name,methods in [('tab',['po','option','reduced']),('solve',['reduced','coupled','larger']),
                             ('trial',['reduced','corrected','medium'])]:
            lines={m:levels[m] for m in methods if m in levels}
            if len(lines)>=2:c.chart(folder,name,shape,f,r,lines,3 if name=='tab' else .5,ref_name='Whole quadrilaterals')
        for name,methods in [('mesh','cbz'),('order','beq')]:
            c.chart(folder,name,shape,f,r,{'Grid '+k:db(raw[k]) for k in methods},.5,ref_name='Whole D')
    report(folder,frames,common)
    pd.DataFrame(timing).to_csv(folder/'timing.csv',index=False)
    pd.DataFrame(tests).to_csv(folder/'sensitivity.csv',index=False)
    pd.DataFrame(screening).to_csv(folder/'comparisons.csv',index=False)
if __name__=='__main__':run(sys.argv[1])
