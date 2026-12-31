"""Single-dimension comparisons. Every base and variant uses the same four controls."""
from audit19 import *
FOUR={'b':('b',0),'a':('a',0),'fit_b':('b',2),'fit_a':('a',2)}
MASKS=['eligible','fit_eligible','four_eligible','four_stable','cross','four_cross']

def paired(c,x):
    y=rows()
    y['case']=x
    y['GHz']=5.
    y['region']=np.where(y.el_deg==0,'broadside','oblique')
    for t,(g,k) in FOUR.items():
        for label,case in [('D','D'),('X',x)]:
            a=db(c[case+'5'+g]['amp'][k])
            y[t+'_'+label+'_dBsm']=a.ravel()
            y[t+'_'+label+'_depth_dB']=(a.max(0)-a).ravel()
        y[t+'_change_dB']=y[t+'_X_dBsm']-y[t+'_D_dBsm']
        y[t+'_delta_dB']=y[t+'_change_dB']-y.b_change_dB
        y[t+'_miss']=abs(y[t+'_delta_dB'])>3.
        y[t+'_flip']=y[t+'_change_dB']*y.b_change_dB<0.
    y['depth_dB']=y.b_X_depth_dB
    y['depth_bin']=10*(y.depth_dB//10).astype(int)
    def levels(label,keys):return y[[t+'_'+label+'_dBsm' for t in keys]]
    for label,case in [('D','D'),('X',x)]:
        y[label+'_four_range_dB']=np.ptp(levels(label,FOUR).values,axis=1)
        for p in ['','fit_']:
            y[p+label+'_step_dB']=y[p+'b_'+label+'_dBsm']-y[p+'a_'+label+'_dBsm']
        def parts(g):
            z=c[case+'5'+g]
            amp=z['amp'][0]
            bare=tile(z['bare'])
            return amp,bare,amp-bare
        a,b=[np.stack(parts(g)) for g in GRIDS]
        y[label+'_part_level_step']=np.max(abs(db(b)-db(a)),axis=0).ravel()
        y[label+'_part_field_step']=np.max(abs(b/a-1.),axis=0).ravel()
        y[label+'_joint']=y[label+'_part_level_step']<=.5
        y[label+'_complex']=y[label+'_part_field_step']<=1-10**(-.5/20)
    for p in ['','fit_']:
        stable=(abs(y[p+'D_step_dB'])<=.5)&(abs(y[p+'X_step_dB'])<=.5)
        a,b=y[p+'a_change_dB'],y[p+'b_change_dB']
        y[p+'eligible']=stable&(((a>.5)&(b>.5))|((a<-.5)&(b<-.5)))
    def interval(names,p):
        a=levels('D',names)
        b=levels('X',names)
        low=y[p+'low_dB']=b.min(axis=1)-a.max(axis=1)
        high=y[p+'high_dB']=b.max(axis=1)-a.min(axis=1)
        return (low>.5)|(high<-.5)
    clear=interval(['a','b'],'')
    clear4=interval(FOUR,'four_')
    y['cross']=y.eligible&clear&y.D_joint&y.X_joint&y.D_complex&y.X_complex
    y['four_eligible']=y.eligible&y.fit_eligible&~y.fit_b_flip
    y['four_stable']=y.four_eligible&(y.D_four_range_dB<=.5)&(y.X_four_range_dB<=.5)
    y['four_cross']=y.four_eligible&clear4&y.cross
    y['matched_range_dB']=np.ptp(y[[t+'_change_dB' for t in FOUR]].values,axis=1)
    y['all_pairs_range_dB']=y.four_high_dB-y.four_low_dB
    y['all_pairs_dB']=np.maximum(y.four_high_dB-y.b_change_dB,y.b_change_dB-y.four_low_dB)
    y['all_pairs_pass']=y.all_pairs_dB<=3.
    y['all_signs_agree']=(y.four_low_dB>0)|(y.four_high_dB<0)
    y['matched_signs_agree']=~y[[t+'_flip' for t in FOUR]].any(axis=1)
    # Check each range and sign by enumerating all cross-pairings.
    q=np.stack([y[u+'_X_dBsm']-y[v+'_D_dBsm'] for u in FOUR for v in FOUR])
    np.testing.assert_allclose(q.min(0),y.four_low_dB,rtol=0.,atol=1.e-12)
    np.testing.assert_allclose(q.max(0),y.four_high_dB,rtol=0.,atol=1.e-12)
    np.testing.assert_array_equal(y.all_signs_agree,(q*y.b_change_dB.to_numpy()>0).all(0))
    np.testing.assert_array_equal(y.all_pairs_pass,(abs(q-y.b_change_dB.to_numpy())<=3.).all(0))
    assert y.loc[y.four_eligible,'matched_signs_agree'].all()
    assert y.loc[y.four_cross,'all_signs_agree'].all()
    return y

def counts(q,by):
    out=[]
    for sel in ['all']+MASKS:
        g=q if sel=='all' else q[q[sel]]
        for k in FOUR:
            h=g.assign(selection=sel,control=k,flip=g[k+'_flip'],error=abs(g[k+'_delta_dB']),
                       over3=g[k+'_miss'],over_half=abs(g[k+'_delta_dB'])>.5)
            agg=h.groupby(['case','selection','control']+by,sort=False).agg(
                n=('case','size'),flip=('flip','sum'),over3=('over3','sum'),over_half=('over_half','sum'),
                median_error=('error','median'),max_error=('error','max'),max_all_pairs=('all_pairs_dB','max'),
                all_pairs_pass=('all_pairs_pass','sum'),all_signs_agree=('all_signs_agree','sum'),
                matched_signs_agree=('matched_signs_agree','sum')).reset_index()
            out.append(agg)
    return pd.concat(out,ignore_index=True)
