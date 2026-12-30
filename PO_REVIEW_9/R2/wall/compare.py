"""Ordered diagonal interventions on the three-row 10 GHz drawing."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from records import PREV,load,db,old,new,weight,descriptor,permutation
sys.path.insert(0,str(PREV.parent))
import study
from study import c
main=['original','strips','wall','all']
pairs=[('strips_only','original','strips'),('inner_only','strips','wall'),('fins_only','wall','all'),
       ('wall_total','original','wall'),('total','original','all'),('inner_fins','strips','all'),
       ('wall_cap','wall','lower'),('previous_wall','old_A','old_W'),
       ('previous_fins_after_wall','old_W','old_D'),('previous_fins','old_A','old_F'),
       ('previous_wall_after_fins','old_F','old_D'),('previous_total','old_A','old_D')]

def gather():
    a={k:load(k) for k in list(old)+list(new)}
    with np.load(HERE/'fields_6_10_16_s3_wall.npz') as f:wall=dict(f)
    with np.load(HERE.parent/'strips/fields_6_10_16_s3_strip.npz') as f:strips=dict(f)
    path={'original':a['s3_std'],'strips':strips,'wall':wall,'all':a['s3_reverse'],
          'old_A':a['s1_std'],'old_W':a['s1_wall'],'old_F':a['s1_fins'],'old_D':a['s1_reverse']}
    field={k:f['amp'][-1] for k,f in path.items()}
    field['lower']=wall['amp'][0]
    for k in ('po','option'):field[k]=study.read(PREV/(k+'_3.npz'))[:,:,2]
    fresh=np.concatenate([q['amp'][::-1] for q in (a['s3_std'],a['s3_reverse'],strips,wall,a['s2_std'],a['s2_reverse'])])
    before=[a[k]['amp'][-1] for k in old]+[a['s1_std']['amp'][0]]
    ref=db(np.concatenate([fresh,before]))
    assert ref.shape==(21,72,3,2)
    return field,path,ref

def compare(field,path,ref):
    d=study.frame('full',10,ref)
    d['three_row_range_dB']=np.ptp(ref[:8],axis=0).ravel()
    d['refined_range_dB']=np.ptp(ref[:12],axis=0).ravel()
    v={k:c.record(d,ref,k,x) for k,x in field.items()}
    study.report(HERE,[d],list(v))
    stages=[]
    for tag,i,j in pairs:
        first=v[i]
        second=v[j]
        q=d[['az_deg','el_deg','pol']].copy()
        q['change']=tag
        q['first']=i
        q['second']=j
        q['region']=np.where(q.el_deg==0.,'broadside','oblique')
        q['first_dBsm']=first.ravel()
        q['second_dBsm']=second.ravel()
        q['signed_dB']=(second-first).ravel()
        q['abs_dB']=abs(q.signed_dB)
        q['over3']=q.abs_dB>3
        q['within_half']=q.abs_dB<=.5
        q['depth_dB']=(first.max(0)-first).ravel()
        q['depth_from_dB']=10*(q.depth_dB//10)
        q['field_change_m']=abs(field[j]-field[i]).ravel()
        stages.append(q)
    t=pd.concat(stages,ignore_index=True)
    t.to_csv(HERE/'stages.csv',index=False)
    for file,extra in [('by_stage',['region']),('stage_polar',['region','pol']),('stage_depth',['depth_from_dB'])]:
        t.groupby(['change','first','second']+extra).agg(n=('over3','size'),over3=('over3','sum'),
                 within_half=('within_half','sum'),median_dB=('abs_dB','median'),
                 max_dB=('abs_dB','max')).reset_index().to_csv(HERE/(file+'.csv'),index=False)
    rows=[]
    for label,inds in [('oblique',d.el_deg!=0),('broadside',d.el_deg==0)]:
        for pol,take in [('both',inds),('VV',inds&(d.pol=='VV')),('HH',inds&(d.pol=='HH'))]:
            delta=(field['all']-field['original']).ravel()[take]
            p=np.stack([(field[j]-field[i]).ravel()[take] for _,i,j in pairs[:3]])
            np.testing.assert_allclose(p.sum(0),delta,atol=1.e-13)
            err=[(abs(v[j]-v[i]).ravel()[take]>3) for _,i,j in pairs[:3]]
            total=abs(v['all']-v['original']).ravel()[take]>3
            any_stage=np.any(err,axis=0)
            for (tag,i,j),z,m in zip(pairs[:3],p,err):
                rows.append(dict(region=label,pol=pol,change=tag,n=len(z),over3=m.sum(),
                    total_over3=total.sum(),also_total=(m&total).sum(),
                    total_without_stage=(total&~any_stage).sum(),stage_without_total=(any_stage&~total).sum(),
                    rms_m=np.linalg.norm(z)/np.sqrt(len(z)),total_rms_m=np.linalg.norm(delta)/np.sqrt(len(z)),
                    relative=np.linalg.norm(z)/np.linalg.norm(delta),projection=np.vdot(delta,z).real/np.vdot(delta,delta).real))
    pd.DataFrame(rows).to_csv(HERE/'field.csv',index=False)
    costs=[study.costs(path[k],k) for k in main]
    pd.DataFrame(costs).to_csv(HERE/'cost.csv',index=False)
    x=path['original']['root_xyz']
    datum=pd.read_csv(HERE.parent/'pattern.csv')
    u=datum.real.to_numpy()+1j*datum.imag.to_numpy()
    held=np.repeat(np.arange(18)%2==1,6)
    roots=[]
    for tag,i,j in pairs[:5]:
        for f in (i,j):np.testing.assert_array_equal(path[f]['root_xyz'],x)
        flux=weight(x)[:,None]*(path[j]['root'][-1]-path[i]['root'][-1]).reshape(len(x),-1)
        roots.append(dict(change=tag,**descriptor(flux,permutation(x)),
            old_pattern_share=np.linalg.norm(u.conj()@flux[:,held])**2/np.linalg.norm(flux[:,held])**2))
    pd.DataFrame(roots).to_csv(HERE/'root.csv',index=False)
    # Keep the source and target labels fixed across all charts.
    for tag,i,names in [('overview','original',['strips','wall','all']),('inner','strips',['wall']),
                         ('fins','wall',['all']),('tab','original',['po','option','wall'])]:
        c.chart(HERE,tag,'full',10,np.concatenate([v[i][None],ref]),{k:v[k] for k in names},3,
                ref_name={'original':'Original','strips':'Strips reversed','wall':'Wall reversed'}[i])
if __name__=='__main__':compare(*gather())
