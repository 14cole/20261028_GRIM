"""Shared numerical controls. Solver calculations are external to GRIM."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
HOME=Path(__file__).resolve().parent
ROOT=HOME.parent
OLD=ROOT/'PO_REVIEW_7/R5'
SMALL=ROOT/'PO_REVIEW_6/R5'
sys.path.insert(0,str(ROOT/'PO_REVIEW_6'))
import charting as c
c.AZ=np.arange(0.,360.,5.)
c.EL=np.array([-60.,0.,60.])
db=c.db

def read(path,k='amp'):
    with np.load(path) as z:return z[k]

def reference(shape,f):
    levels=[]
    if shape=='full':
        assert f in [3,5]
        for row in ['5_%s_12_std','4_%s_12_std','6_%s_12_std','5_%s_12_flip','5_%s_12_quad','5_%s_8_std']:
            levels.append(read(OLD/('fields_'+(row%f)+'.npz'))[-1])
        levels.append(read(OLD/f'fields_5_{f}_12_std.npz')[-2])
        levels.append(read(ROOT/f'PO_REVIEW_6/R7/full_4_{f}_24_double.npz')[-1])
    else:
        for n,end in [(4,''),(3,''),(3,'_flip')]:
            levels.extend(read(SMALL/f'ref_{shape}_{n}_{f}{end}.npz'))
    return np.stack(levels)

def frame(shape,f,r):
    a,e,p=np.meshgrid(c.AZ,c.EL,['VV','HH'],indexing='ij')
    span=np.ptp(r,axis=0)
    dep=r[0].max(0)-r[0]
    return pd.DataFrame(dict(shape=shape,GHz=f,az_deg=a.ravel(),el_deg=e.ravel(),pol=p.ravel(),
        ref_dBsm=r[0].ravel(),depth_dB=dep.ravel(),depth_from_dB=10*(dep.ravel()//10),
        range_dB=span.ravel(),screened=span.ravel()<=.5))

def costs(z,group,**meta):
    return dict(group=group,**meta,**{k:np.ravel(z[k])[-1] for k in
        ('cpu_s','wall_s','peak_MiB','triangles','rows','meridian','unique','kernel_bytes',
         'cond','body_cond','residual','mode','band_mm','projection','assembly_cpu_s') if k in z})

def report(folder,frames,names,baseline='po'):
    d=c.report(folder,frames,names,baseline)
    parts=[]
    for name in names:
        x=d.copy()
        err=x[name+'_dB'].abs()
        old=x[baseline+'_dB'].abs()
        part=x[['shape','GHz','el_deg','pol','depth_from_dB','screened']].copy()
        part['method']=name
        part['abs_dB']=err
        part['over3']=err>3
        part['over_half']=err>.5
        part['all_over3']=x[name+'_best_dB']>3
        part['any_over3']=x[name+'_worst_dB']>3
        part['gained']=(old>3)&(err<=3)
        part['lost']=(old<=3)&(err>3)
        part['worse_micro']=err>old+1e-6
        parts.append(part)
    z=pd.concat(parts)
    keys=['shape','GHz','method']
    agg={k:(k,'sum') for k in ['over3','over_half','all_over3','any_over3','gained','lost','worse_micro']}
    data=pd.concat([z.assign(scope='all'),z[z.screened].assign(scope='screened')])
    for report,extra in [('cuts',['pol','el_deg']),('by_run',[]),('bands',['depth_from_dB'])]:
        data.groupby(['scope']+keys+extra).agg(n=('abs_dB','size'),median=('abs_dB','median'),maximum=('abs_dB','max'),
                      **agg).reset_index().to_csv(folder/(report+'.csv'),index=False)
    return d
