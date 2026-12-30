"""Audit the independent 5 GHz quadrilateral controls on both 96 inch hulls."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd

HERE=Path(__file__).resolve().parent
R9=HERE.parents[1]/'PO_REVIEW_9'
sys.path.insert(0,str(R9))
from assess import c,db,frame,data

CASES={'full':'R1','swept':'R4'}
METHODS=['po','option','reduced','coupled']
# The first grid remains nominal throughout. No agreement filter uses a candidate.
GROUPS={
    'r9_fine':['D','C','Q20','Z20'],
    'fixed96':['D','G20','Q20','H24'],
    'graded':['D','G20','Q20','H24','Z20'],
    'extended':['D','C','Q20','Z20','G20','H24'],
    'all_ten':['D','C','Q20','Z20','G20','H24','B15','E15','Q15','Z15'],
}
STEPS=[('C','G20','grading'),('G20','Q20','order20'),('D','H24','order24'),
       ('G20','D','mesh_base'),('Q20','H24','mesh_high'),('G20','Z20','angle20')]

def load(case):
    root=R9/CASES[case]
    paths={k:root/f'{case}_5_{tag}.npz' for k,tag in
           zip(['D','C','B15','E15','Q15','Z15'],['d','c','b','e','q','z'])}
    paths.update(Q20=root/f'refined/{case}_5_fine.npz',Z20=root/f'refined/{case}_5_az.npz',
                 G20=HERE/f'{case}_5_graded.npz',H24=HERE/f'{case}_5_order.npz')
    whole={};bare={};cost=[]
    for name in GROUPS['all_ten']:
        with np.load(paths[name]) as q:
            assert q['case'].item()==case and q['GHz']==5
            n=24 if name in ('D','H24') else 15 if name.endswith('15') else 20
            assert q['n']==n and q['M']==(192 if name.startswith('Z') else 96)
            assert q['drive_order']==4 and 2*q['panels']-q['M']==q['unknowns']
            np.testing.assert_equal(q['rule'],[3,5,8] if name in ('Q20','Q15','H24') else [2,4,6])
            np.testing.assert_equal(q['az'],c.AZ)
            np.testing.assert_equal(q['el'],c.EL)
            assert q['diag'][:,1].max()<1e-7 and q['symmetry'].max()<1e-7
            whole[name],bare[name]=q['amp'],q['bare']
            np.testing.assert_allclose(q['amp']-q['bare'],
                np.tile(q['sector'].sum(0).reshape(18,3,2),(4,1,1)),atol=1e-11)
            cost.append(dict(case=case,grid=name,new=name in ('G20','H24'),
                **{k:q[k].item() for k in ['M','intervals','n','span_cells','root_edges','panels',
                    'unknowns','cpu_s','wall_s','peak_MiB','max_step_mm']},
                cond=q['diag'][:,0].max(),residual=q['diag'][:,1].max(),symmetry=q['symmetry'].max()))
    _,trial,_=data(case,5)
    return whole,bare,{m:trial[m] for m in METHODS},cost

def add_screens(t,ref):
    for group,names in GROUPS.items():
        x=np.stack([ref[k] for k in names])
        t[group+'_spread_dB']=np.ptp(x,axis=0).ravel()
        t[group+'_pass']=t[group+'_spread_dB']<=.5
    assert (t.extended_pass==t.screened).all()
    assert (~t.extended_pass|t.r9_fine_pass).all()
    assert (~t.extended_pass|t.graded_pass).all()
    assert (~t.graded_pass|t.fixed96_pass).all()
    assert (~t.all_ten_pass|t.extended_pass).all()

def calculate(case,plots):
    a,b,y,timing=load(case)
    z={k:db(v) for k,v in a.items()}
    r=np.stack([z[k] for k in GROUPS['extended']])
    t=frame(case,5,r)
    add_screens(t,z)
    old=pd.read_csv(R9/CASES[case]/'refined/levels.csv')
    np.testing.assert_allclose(t.r9_fine_spread_dB,old.range_dB,atol=1.e-9)
    np.testing.assert_allclose(t.ref_dBsm,old.ref_dBsm,atol=1.e-9)
    for k,v in z.items():t[k+'_dBsm']=v.ravel()
    # Filled hull plus the net field change, including all interactions.
    ref_bare=b['D']
    net=a['D']-ref_bare
    t['bare_dBsm']=db(ref_bare).ravel()
    t['net_dBsm']=db(net).ravel()
    t['relative_phase_deg']=np.angle(ref_bare/net,deg=True).ravel()
    ratio=(abs(ref_bare)+abs(net))/abs(a['D'])
    assert ratio.min()>1-1e-12
    t['cancellation']=ratio.ravel()
    t['rank_unique']=t.cancellation.rank(method='min',ascending=False).sub(1).floordiv(4).add(1).astype(int)
    for m,v in y.items():
        c.record(t,r,m,v)
        t[m+'_phase_deg']=np.angle(v/a['D'],deg=True).ravel()
        t[m+'_vs_H24_dB']=(db(v)-z['H24']).ravel()
        np.testing.assert_allclose(t[m+'_dB'],old[m+'_dB'],atol=1.e-9)
    effects=[]
    for u,v,name in STEPS:
        w=t[['shape','GHz','az_deg','el_deg','pol','screened','depth_dB']].copy()
        w['step']=name;w['first']=u;w['second']=v
        w['first_dBsm']=z[u].ravel()
        w['second_dBsm']=z[v].ravel()
        w['delta_dB']=(z[v]-z[u]).ravel()
        w['phase_deg']=np.angle(a[v]/a[u],deg=True).ravel()
        diff=a[v]-a[u]
        bare_diff=b[v]-b[u]
        w['total_mm']=1000*abs(diff).ravel()
        w['bare_mm']=1000*abs(bare_diff).ravel()
        w['remaining_mm']=1000*abs(diff-bare_diff).ravel()
        # Split the dB shift by replacing the bare and remaining complex
        # fields in both orders and taking the mean of the two paths.
        bare_first=db(a[u]+bare_diff)-z[u]
        bare_last=z[v]-db(a[v]-bare_diff)
        net_first=db(a[v]-bare_diff)-z[u]
        net_last=z[v]-db(a[u]+bare_diff)
        w['bare_effect_dB']=(.5*(bare_first+bare_last)).ravel()
        w['net_effect_dB']=(.5*(net_first+net_last)).ravel()
        w['path_gap_dB']=(bare_first-bare_last).ravel()
        np.testing.assert_allclose(w.bare_effect_dB+w.net_effect_dB,w.delta_dB,atol=1.e-10)
        effects.append(w)
        t[name+'_dB']=w.delta_dB
    t['interaction_dB']=t.order24_dB-t.order20_dB
    np.testing.assert_allclose(t.interaction_dB,t.mesh_high_dB-t.mesh_base_dB,atol=1e-10)
    if plots:
        for tag,methods,threshold in [
             ('resolution',['G20','Q20','H24'],.5),
             ('angle',['C','G20','Z20'],.5),
             ('tab',['po','option','reduced'],3.),
             ('coupling',['reduced','coupled','H24'],.5)]:
            lines={k:z[k] if k in z else db(y[k]) for k in methods}
            c.chart(HERE,tag,case,5,r,lines,threshold,ref_name='Whole D')
    return t,pd.concat(effects,ignore_index=True),pd.DataFrame(timing)

def scores(levels):
    records=[]
    for case,t in levels.groupby('shape'):
        for scope in ['all',*GROUPS,'excluded']:
            sub=t if scope=='all' else t[~t.screened] if scope=='excluded' else t[t[scope+'_pass']]
            keys=GROUPS.get(scope,GROUPS['extended'])
            refs=sub[[k+'_dBsm' for k in keys]].to_numpy()
            for m in METHODS:
                d=abs(sub[m+'_dB'])
                prev=abs(sub.po_dB)
                err=abs(refs-sub[m+'_dBsm'].to_numpy()[:,None])
                records.append(dict(case=case,scope=scope,method=m,n=len(sub),over3=(d>3).sum(),
                        any_over3=(err.max(1)>3).sum(),every_over3=(err.min(1)>3).sum(),
                        over_half=(d>.5).sum(),H24_over3=(sub[m+'_vs_H24_dB'].abs()>3).sum(),
                        max_dB=d.max(),median_dB=d.median(),
                        gained=((d<=3)&(prev>3)).sum(),lost=((d>3)&(prev<=3)).sum(),
                        worse=(d>prev+1e-6).sum()))
    return pd.DataFrame(records)

def details(t,groups):
    records=[]
    for m in METHODS:
        for scope,x in [('all',t),('extended',t[t.screened])]:
            for key,w in x.groupby(groups):
                d=abs(w[m+'_dB'])
                records.append(dict(zip(groups,key),method=m,scope=scope,n=len(w),over3=(d>3).sum(),
                     over_half=(d>.5).sum(),any_over3=(w[m+'_worst_dB']>3).sum(),
                     every_over3=(w[m+'_best_dB']>3).sum(),max_dB=d.max()))
    return pd.DataFrame(records)

def sensitivity(t):
    records=[]
    for (case,step),w in t.groupby(['shape','step']):
        d=abs(w.delta_dB)
        rms=lambda v:np.sqrt(np.mean(v**2))
        records.append(dict(case=case,step=step,n=len(w),over3=(d>3).sum(),over_half=(d>.5).sum(),
           max_dB=d.max(),median_dB=d.median(),max_phase_deg=abs(w.phase_deg).max(),
           total_rms_mm=rms(w.total_mm),bare_rms_mm=rms(w.bare_mm),remaining_rms_mm=rms(w.remaining_mm)))
    return pd.DataFrame(records)

def pairs(a,b):
    loc=['GHz','az_deg','el_deg','pol']
    pd.testing.assert_frame_equal(a[loc],b[loc])
    t=a[loc].copy()
    for k,x in [('A',a),('B',b)]:
        for col in ['ref_dBsm','depth_dB','range_dB']:
            t[k+'_'+col]=x[col]
    keys=GROUPS['extended']
    aa=a[[k+'_dBsm' for k in keys]].to_numpy()
    bb=b[[k+'_dBsm' for k in keys]].to_numpy()
    for i,k in enumerate(keys):
        t[k+'_change_dB']=bb[:,i]-aa[:,i]
    t['paired_min_dB']=(bb-aa).min(1);t['paired_max_dB']=(bb-aa).max(1)
    t['all_min_dB']=bb.min(1)-aa.max(1);t['all_max_dB']=bb.max(1)-aa.min(1)
    t['eligible']=a.screened&b.screened&(t.paired_min_dB*t.paired_max_dB>0)
    t['disjoint']=a.screened&b.screened&(t.all_min_dB*t.all_max_dB>0)
    assert (~t.disjoint|t.eligible).all()
    for m in METHODS:
        t[m+'_change_dB']=b[m+'_dBsm']-a[m+'_dBsm']
        t[m+'_error_dB']=t[m+'_change_dB']-t.D_change_dB
        t[m+'_right']=t[m+'_change_dB']*t.D_change_dB>0
    return t

def main(generate=False):
    case=[calculate(k,generate) for k in CASES]
    t,steps,timing=[pd.concat(values,ignore_index=True) for values in zip(*case)]
    assert len(t)==864 and len(steps)==5184
    outputs={'levels.csv':t,'controls.csv.gz':steps,'timing.csv':timing,
             'sensitivity.csv':sensitivity(steps),'scores.csv':scores(t),
             'depth.csv':details(t,['shape','depth_from_dB','pol']),
             'cuts.csv':details(t,['shape','el_deg','pol']),
             'pairs.csv':pairs(case[0][0],case[1][0])}
    if generate:
        from focus import plot
        plot(HERE,t,outputs['pairs.csv'])
    for name,table in outputs.items():
        if generate:table.to_csv(HERE/name,index=False)
        pd.testing.assert_frame_equal(table,pd.read_csv(HERE/name),check_dtype=False,atol=1.e-9,rtol=1.e-9)
    assert all((HERE/f'{kind}_{case}_5.png').exists() for case in CASES
               for kind in ('resolution','angle','tab','coupling'))
    assert (HERE/'focus.png').exists()
    print('R3 verified 20 field archives, 864 samples, 5,184 matched comparisons and 432 paired changes.')
if __name__=='__main__':main('generate' in sys.argv)
