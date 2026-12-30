"""Rebuild all summary tables and figures from stored geometry and fields."""
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from constants import *
HERE=Path(__file__).resolve().parent
OLD=HERE.parents[1]/'PO_REVIEW_2/R11'
TRIAL=(39,78,1043,1089)
HELD=(1057,1074,1107)
def db(x):
    assert np.isfinite(x).all() and (abs(x)>0).all()
    return 10*np.log10(4*np.pi*abs(x)**2)

def geometry():
    old=pd.read_csv(OLD/'shapes.csv').set_index('case')
    new=pd.read_csv(HERE/'shapes.csv').set_index('case').sort_index()
    assert len(new)==1000 and not new.exception.notna().any()
    for key in ('triangles','radius_m','length_m','solids','irregular','family'):
        np.testing.assert_array_equal(old[key],new[key])
    d=new[new.outline_checked==1].copy()
    d['prior_error_pct']=old.radius_error_pct
    d['before_over1']=abs(d.prior_error_pct)>1.
    d['now_over1']=abs(d.radius_error_pct)>1.
    d['old_mm']=1000*d.radius_m*(1+d.prior_error_pct/100)
    d['now_mm']=1000*d.radius_m*(1+d.radius_error_pct/100)
    d.to_csv(HERE/'outlines.csv')
    new.groupby(['family','irregular']).agg(n=('triangles','size'),tips=('tips','sum'),
           missing=('missed_tip','sum'),extras=('unexpected_smooth','sum'),
           open_parts=('open_parts','sum'),checked=('outline_checked','sum'),found=('found','sum'),
           cpu_s=('cpu_s','sum'),wall_s=('wall_s','sum'),peak_MiB=('peak_MiB','max')).to_csv(HERE/'mesh_summary.csv')
    print('Checked',len(d),'old misses',d.before_over1.sum(),'current',d.now_over1.sum(),
          'max now',d.radius_error_pct.abs().max(),'missed tips',new.missed_tip.sum(),
          'cost',new.cpu_s.sum(),new.wall_s.sum(),new.peak_MiB.max())

def collect():
    frames=[]
    compare=[]
    stock=dict(np.load(HERE/'stock.npz'))
    for method in ('stock','diameter','separate','both','quartered','validation'):
        q=dict(np.load(HERE/f'{method}.npz'))
        costs=pd.read_csv(HERE/f'{method}_cost.csv')
        for x in costs[costs.direction=='base'].itertuples():
            i=x.case
            a=q[f'{i}_base']
            def save(test,changed,ref=a,az=AZ,f=F,peak=None,mode=method):
                t,h,p=np.meshgrid(az,f,['VV','HH'],indexing='ij')
                base,other=db(ref),db(changed)
                if peak is None:peak=base.max(axis=0)
                d=pd.DataFrame(dict(case=i,family=x.family,nose=x.nose,triangles=x.triangles,
                    solids=x.solids,irregular=x.irregular,original=i in ORIGINAL,method=mode,test=test,
                    az_deg=t.ravel(),el_deg=EL,GHz=h.ravel(),pol=p.ravel(),
                    ref_dBsm=base.ravel(),trial_dBsm=other.ravel(),delta_dB=(other-base).ravel(),
                    depth_dB=(peak-base).ravel()))
                frames.append(d)
            for test in ('turn','mirror'):
                save(test,q[f'{i}_{test}'])
            if method=='stock':
                save('scale',q[f'{i}_scale']/2)
                save('duality',q[f'{i}_inv'][:,:,::-1],q[f'{i}_z'])
                save('angle',a[1:2],a[:1],AZ[:1],F,db(a).max(axis=0))
                save('frequency',a[:,2:3],a[:,1:2],AZ,F[1:2],db(a[:,1:2]).max(axis=0))
                for test in ('turn','mirror'):
                    save(test,q[f'{i}_{test}_one'],q[f'{i}_base_one'],mode='one')
            else:
                save('base_shift',a,stock[f'{i}_base'])
    d=pd.concat(frames,ignore_index=True)
    d['absolute_dB']=d.delta_dB.abs()
    d['miss']=d.absolute_dB>3
    d['depth_from_dB']=10*(d.depth_dB//10)
    d.to_csv(HERE/'levels.csv',index=False)
    for name,keys in [('totals',[]),('summary',['case','pol']),('depth',['depth_from_dB','pol']),('by_set',['original'])]:
        a=d.groupby(['method','test']+keys).agg(n=('miss','size'),over3=('miss','sum'),
           max_abs_dB=('absolute_dB','max'),median_abs_dB=('absolute_dB','median'))
        a.to_csv(HERE/(name+'.csv'))
        if name=='totals':print(a.to_string())
    old=pd.read_csv(OLD/'laws.csv').rename(columns=dict(base_az_deg='az_deg',base_el_deg='el_deg',
                            base_GHz='GHz',base_pol='pol',base_dBsm='old_ref_dBsm',difference_dB='old_delta_dB'))
    key=['case','test','az_deg','el_deg','GHz','pol']
    overlap=d[d.original&(d.method=='stock')].merge(old,on=key,validate='one_to_one')
    assert len(overlap)==len(old)
    overlap['reference_shift_dB']=overlap.ref_dBsm-overlap.old_ref_dBsm
    overlap.to_csv(HERE/'prior.csv',index=False)
    for method in ('one','diameter','separate','both','quartered','validation'):
        a=d[(d.method==method)&d.test.isin(['mirror','turn'])]
        b=d[d.method=='stock'][key+['ref_dBsm','trial_dBsm','depth_dB','delta_dB','miss']]
        u=a.merge(b,on=key,suffixes=['','_stock'],validate='one_to_one')
        u['gained']=u.miss_stock&~u.miss
        u['lost']=u.miss&~u.miss_stock
        compare.append(u)
    trial=pd.concat(compare,ignore_index=True)
    trial.to_csv(HERE/'paired.csv',index=False)
    trial.groupby(['method','test','original']).agg(n=('miss','size'),stock=('miss_stock','sum'),
           trial=('miss','sum'),gained=('gained','sum'),lost=('lost','sum'),
           max_abs_dB=('absolute_dB','max')).to_csv(HERE/'movement.csv')
    return d

def costs():
    stats=[]
    for label,items in [('quartered',TRIAL),('validation',HELD)]:
        z=dict(np.load(HERE/(label+'.npz')))
        for i in items:
            for key in ('base','turn','mirror'):
                counts=z[f'{i}_{key}_counts']
                for name,(tied,out) in zip(('surface','tubes','finer'),counts):
                    stats.append(dict(case=i,direction=key,phase=name,tied=tied,output=out))
    pd.DataFrame(stats).to_csv(HERE/'tied_edges.csv',index=False)
    all=[]
    for method in ('stock','diameter','separate','both','quartered','validation'):
        costs=pd.read_csv(HERE/f'{method}_cost.csv')
        if method=='stock':
            h=costs[costs.case.isin(HELD)&(costs.direction!='scale')]
            all.append(dict(method='stock_validation',calls=len(h),cpu_s=h.cpu_s.sum(),wall_s=h.wall_s.sum(),
                  peak_MiB=h.peak_MiB.max()))
        x=costs[costs.case.isin(HELD if method=='validation' else TRIAL)&(costs.direction!='scale')]
        col=dict(np.load(HERE/f'{method}_run.npz'))
        all.append(dict(method=method,calls=len(x),cpu_s=x.cpu_s.sum(),wall_s=x.wall_s.sum(),
                  peak_MiB=x.peak_MiB.max(),total_cpu_s=float(col['cpu_s']),total_wall_s=float(col['wall_s']),
                  total_peak_MiB=float(col['peak_MiB'])))
    pd.DataFrame(all).to_csv(HERE/'timing.csv',index=False)

if __name__=='__main__':
    geometry()
    data=collect()
    costs()
    from charts6 import charts
    charts(data)
