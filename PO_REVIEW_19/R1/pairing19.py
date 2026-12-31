"""Compare C minus A under matched and independent control choices."""
from compare19 import *
CONTROLS={'F871':('F871',0),'S24':('S24',0),'fit16':('F871',2),'fit24':('S24',2),
          'Q192':('Q192',0),'fit192':('Q192',2)}
MASK=['eligible','four_eligible','four_stable','cross','four_cross']
def old_levels():
    t=pd.read_csv(R18/'R2/paired.csv.gz')
    np.testing.assert_array_equal(t[KEY],rows()[KEY])
    return t

def design(x,y):
    return (db(y)-db(x)).ravel()

def labels(d):
    result={'all':np.ones(len(d),bool)}
    for k in MASK:result[k]=d[k].values
    return result
def designs(g):
    prior=old_levels()
    baseline=prior.F871_change_dB.to_numpy()
    v=angles()
    v[MASK]=prior[MASK]
    v['A_depth_dB']=prior.A_depth_dB
    v['C_depth_dB']=prior.C_depth_dB
    v['depth_bin']=10*(v.C_depth_dB//10).astype(int)
    mats={c:{} for c in 'AC'}
    for name,(grid,k) in CONTROLS.items():
        for c in 'AC':
            z=g[c][grid]['amp'][k]
            f=name+'_'+c+'_dBsm'
            v[f]=db(z).ravel()
            if f in prior:np.testing.assert_allclose(v[f],prior[f],rtol=1.e-10,atol=1.e-10)
            mats[c][name]=v[f].to_numpy()
        d=v[name+'_C_dBsm']-v[name+'_A_dBsm']
        v[name+'_change_dB']=d
        v[name+'_delta_dB']=d-baseline
        v[name+'_flip']=d*baseline<=0
        v[name+'_miss']=abs(d-baseline)>3.
    for c in 'AC':
        v[c+'_six_range_dB']=np.ptp(np.stack(list(mats[c].values())),axis=0)
        v[c+'_Q192_range_dB']=np.ptp(db(g[c]['Q192']['amp']),axis=0).ravel()
    v['six_close']=(v.A_six_range_dB<=.5)&(v.C_six_range_dB<=.5)
    v['matched_range_dB']=np.ptp(v[[k+'_change_dB' for k in CONTROLS]].to_numpy(),axis=1)
    v['matched_sign']=~v[[k+'_flip' for k in CONTROLS]].any(axis=1)
    v['matched_pass']=~v[[k+'_miss' for k in CONTROLS]].any(axis=1)
    cross=[]
    for a,x in mats['A'].items():
        for b,y in mats['C'].items():
            u=angles()
            u['A_control']=a;u['C_control']=b
            u['A_dBsm']=x;u['C_dBsm']=y
            u['A_depth_dB']=u.groupby(['el_deg','pol']).A_dBsm.transform('max')-x
            u['C_depth_dB']=u.groupby(['el_deg','pol']).C_dBsm.transform('max')-y
            u['change_dB']=y-x;u['signed_dB']=u.change_dB-baseline
            u['flip']=u.change_dB*baseline<=0
            u['over_half']=u.signed_dB.abs()>.5
            u['over_3']=u.signed_dB.abs()>3.
            u['old_pair']=a not in ['Q192','fit192'] and b not in ['Q192','fit192']
            u['new_pair']=a in ['Q192','fit192'] and b in ['Q192','fit192']
            cross.append(u)
    x=pd.concat(cross,ignore_index=True)
    for label,d,n in [('old',x[x.old_pair],16),('new',x[x.new_pair],4),('all',x,36)]:
        z=d.change_dB.to_numpy().reshape(n,432)
        v[label+'_min_dB']=z.min(0)
        v[label+'_max_dB']=z.max(0)
        v[label+'_max_abs_delta_dB']=abs(z-baseline).max(0)
        v[label+'_flip']=(z*baseline<=0).any(0)
        v[label+'_over3']=v[label+'_max_abs_delta_dB']>3.
        v[label+'_clear']=((z>.5).all(0)|(z<-.5).all(0))
    for a,b in [('old_min_dB','four_low_dB'),('old_max_dB','four_high_dB')]:
        np.testing.assert_allclose(v[a],prior[b],atol=2.e-10)
    for a,fn,b,fn2,label in [('A',np.max,'C',np.min,'min'),('A',np.min,'C',np.max,'max')]:
        expected=fn2(np.stack(list(mats[b].values())),axis=0)-fn(np.stack(list(mats[a].values())),axis=0)
        np.testing.assert_allclose(expected,v['all_'+label+'_dB'],atol=1.e-12)
    v['strongest']=v.four_stable&v.six_close&v.all_clear
    return v,x

def complex_design(g):
    u=old_levels()
    out=[]
    for grid in ['F871','S24','Q192']:
        a=g['A'][grid];c=g['C'][grid]
        for k,key in CHOICES.items():
            q=angles()
            q['grid']=grid;q['method']=key
            q[MASK]=u[MASK]
            q['depth_bin']=10*(u.C_depth_dB//10).astype(int)
            x,y=a['amp'][k],c['amp'][k]
            for case,w in [('A',x),('C',y)]:
                q[case+'_real_m']=w.real.ravel()
                q[case+'_imag_m']=w.imag.ravel()
                q[case+'_dBsm']=db(w).ravel()
                q[case+'_depth_dB']=(db(w).max(0)-db(w)).ravel()
            q['C_minus_A_real_m']=(y-x).real.ravel()
            q['C_minus_A_imag_m']=(y-x).imag.ravel()
            q['C_minus_A_norm_mm']=1.e3*abs(y-x).ravel()
            q['C_over_A_phase_deg']=np.angle(y/x,deg=True).ravel()
            q['change_dB']=design(x,y)
            q['signed_dB']=q.change_dB-u.F871_change_dB
            q['matched_step_dB']=q.change_dB-design(g['A']['F871']['amp'][k],g['C']['F871']['amp'][k])
            q['baseline_dB']=design(a['amp'][0],c['amp'][0])-u.F871_change_dB
            if grid=='F871':q['baseline_dB']=0.
            q['flip']=q.change_dB*u.F871_change_dB<=0
            if grid=='F871' and k==0:q['signed_dB']=0.
            flags(q)
            np.testing.assert_allclose(q.change_dB,q.C_dBsm-q.A_dBsm)
            out.append(q)
    return pd.concat(out,ignore_index=True)

def complex_steps(g):
    out=[];prior=old_levels()
    for test,(a,b) in PAIRS.items():
        for k,name in CHOICES.items():
            q=angles()
            q[MASK]=prior[MASK];q['depth_bin']=10*(prior.C_depth_dB//10).astype(int)
            q['test']=test;q['method']=name
            x,y=[g['C'][z]['amp'][k]-g['A'][z]['amp'][k] for z in (a,b)]
            complex_step(q,x,y)
            for l,z in [('first',a),('second',b)]:
                q[l+'_change_dB']=design(g['A'][z]['amp'][k],g['C'][z]['amp'][k])
            q['flip']=q.first_change_dB*q.second_change_dB<=0
            q['signed_dB']=q.second_change_dB-q.first_change_dB
            q['baseline_dB']=design(g['A'][b]['amp'][0],g['C'][b]['amp'][0])-design(g['A'][a]['amp'][0],g['C'][a]['amp'][0])
            flags(q)
            out.append(q)
    return pd.concat(out,ignore_index=True)

def rank_counts(q,by):
    columns=['six_close','matched_sign','matched_pass','strongest']
    columns+=[f'{prefix}_{key}' for prefix in ['old','new','all'] for key in ['flip','over3','clear']]
    columns+=[f'{c}_{key}' for c in CONTROLS for key in ['flip','miss']]
    agg={k:(k,'sum') for k in columns}
    for k in ['old','new','all']:agg[k+'_max_dB']=(k+'_max_abs_delta_dB','max')
    return pd.concat([q[v].assign(selection=s).groupby(['selection']+by,sort=False).agg(
        n=('pol','size'),**agg).reset_index() for s,v in labels(q).items()],ignore_index=True)

def count(q,by):
    keys=['test' if 'test' in q else 'grid','method']+by
    f={k:(k,'sum') for k in ['flip','over_half','gain_half','loss_half','over_3','gain_3','loss_3']}
    if 'test' in q:
        f.update(max_mm=('difference_mm','max'),max_phase_deg=('phase_deg',lambda x:x.abs().max()))
    return pd.concat([q[v].assign(selection=s).groupby(['selection']+keys,sort=False).agg(
        n=('pol','size'),**f,median_dB=('signed_dB',lambda x:x.abs().median()),
        max_dB=('signed_dB',lambda x:x.abs().max())).reset_index() for s,v in labels(q).items()],ignore_index=True)
