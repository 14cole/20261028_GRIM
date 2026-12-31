"""Check whether the two reference drawings support the same decision."""
from controls18 import *

FOUR={'F871':('center',0),'S24':('S24',0),'fit16':('center',2),'fit24':('S24',2)}

def paired(a,c):
    q=rows()
    q['GHz']=10.
    q['region']=np.where(q.el_deg==0,'broadside','oblique')
    for k,(tag,j) in FOUR.items():
        for case,v in [('A',a),('C',c)]:
            x=db(v[tag]['amp'][j])
            q[k+'_'+case+'_dBsm']=x.ravel()
            if k=='F871':
                q[case+'_depth_dB']=(x.max(0)-x).ravel()
        q[k+'_change_dB']=q[k+'_C_dBsm']-q[k+'_A_dBsm']
        q[k+'_delta_dB']=q[k+'_change_dB']-q.F871_change_dB
        q[k+'_miss']=abs(q[k+'_delta_dB'])>3.
        q[k+'_flip']=q[k+'_change_dB']*q.F871_change_dB<0
    q['depth_dB']=q.C_depth_dB
    q['depth_bin']=10*(q.depth_dB//10).astype(int)
    def values(case,choices):return q[[k+'_'+case+'_dBsm' for k in choices]]
    for case,v in [('A',a),('C',c)]:
        q[case+'_four_range_dB']=np.ptp(values(case,FOUR).to_numpy(),axis=1)
        for prefix,components in [('',['F871','S24']),('fit_',['fit16','fit24'])]:
            q[prefix+case+'_span_dB']=values(case,components[1:]).iloc[:,0]-values(case,components[:1]).iloc[:,0]
        level=np.ones(432,bool);complex_ok=level.copy()
        def parts(tag):
            amp=v[tag]['amp'][0];bare=tile(v[tag]['bare'])
            return amp,bare,amp-bare
        for fine,coarse in zip(parts('S24'),parts('center')):
            level&=(abs(db(fine)-db(coarse)).ravel()<=.5)
            complex_ok&=(abs(fine/coarse-1).ravel()<=1.-10.**(-.5/20))
        q[case+'_joint']=level
        q[case+'_complex']=complex_ok
    def interval(names,prefix):
        x=values('A',names);y=values('C',names)
        lo=y.min(axis=1)-x.max(axis=1)
        hi=y.max(axis=1)-x.min(axis=1)
        q[prefix+'low_dB']=lo
        q[prefix+'high_dB']=hi
        return (lo>.5)|(hi<-.5)
    for prefix,names in [('', ['F871','S24']),('fit_',['fit16','fit24'])]:
        stable=(q[prefix+'A_span_dB'].abs()<=.5)&(q[prefix+'C_span_dB'].abs()<=.5)
        u,v=[q[k+'_change_dB'] for k in names]
        q[prefix+'eligible']=stable&(((u>.5)&(v>.5))|((u<-.5)&(v<-.5)))
    clear=interval(['F871','S24'],'')
    clear_all=interval(list(FOUR),'four_')
    q['cross']=q.eligible&clear&q.A_joint&q.C_joint&q.A_complex&q.C_complex
    q['four_eligible']=q.eligible&q.fit_eligible&~q.fit16_flip
    q['four_stable']=q.four_eligible&(q.A_four_range_dB<=.5)&(q.C_four_range_dB<=.5)
    q['four_cross']=q.four_eligible&q.cross&clear_all
    q['matched_range_dB']=np.ptp(q[[k+'_change_dB' for k in FOUR]].to_numpy(),axis=1)
    q['all_pairs_range_dB']=q.four_high_dB-q.four_low_dB
    q['all_pairs_dB']=np.maximum(q.four_high_dB-q.F871_change_dB,q.F871_change_dB-q.four_low_dB)
    q['all_pairs_pass']=q.all_pairs_dB<=3.
    # Explicitly enumerate all 16 cross-pairings as a check on the ranges.
    m=np.stack([q[u+'_C_dBsm']-q[v+'_A_dBsm'] for u in FOUR for v in FOUR])
    np.testing.assert_allclose(m.min(0),q.four_low_dB,atol=1.e-11)
    np.testing.assert_allclose(m.max(0),q.four_high_dB,atol=1.e-11)
    np.testing.assert_array_equal((abs(m-q.F871_change_dB.to_numpy())<=3.).all(0),q.all_pairs_pass)
    flags=q.four_eligible
    assert not q.loc[flags,[k+'_flip' for k in FOUR]].any().any()
    return q

def counts(q,by):
    selections=['all','eligible','fit_eligible','cross','four_eligible','four_stable','four_cross']
    r=[]
    for sel in selections:
        d=q if sel=='all' else q[q[sel]]
        for k in FOUR:
            x=d.assign(selection=sel,trial=k,error=d[k+'_delta_dB'].abs(),flip=d[k+'_flip'],
                       over3=d[k+'_miss'],over_half=d[k+'_delta_dB'].abs()>.5)
            g=x.groupby(['selection','trial']+by,sort=False).agg(n=('az_deg','size'),
                flip=('flip','sum'),over3=('over3','sum'),over_half=('over_half','sum'),
                median_error=('error','median'),max_error=('error','max'),
                all_pairs_pass=('all_pairs_pass','sum'),
                max_all_pairs=('all_pairs_dB','max')).reset_index()
            r.append(g)
    return pd.concat(r,ignore_index=True)

def neighbor(a,c,p):
    """Carry center masks unchanged to paired checks at neighboring frequencies."""
    allrows=[]
    for i,label in [(0,'plain'),(2,'w1')]:
        v=p[KEY+['region','eligible','fit_eligible','four_eligible','four_stable','cross','four_cross']].copy()
        v['method']=label
        for tag in ['low','center','high']:
            for name,vehicle in [('A',a),('C',c)]:
                b=db(vehicle[tag]['amp'][i])
                v[tag+'_'+name+'_dBsm']=b.ravel()
                v[tag+'_'+name+'_depth_dB']=(b.max(0)-b).ravel()
            v[tag+'_change_dB']=v[tag+'_C_dBsm']-v[tag+'_A_dBsm']
        ref='F871' if label=='plain' else 'fit16'
        np.testing.assert_allclose(v.center_change_dB,p[ref+'_change_dB'],atol=1.e-11,rtol=0.)
        v['depth_bin']=10*(v.center_C_depth_dB//10).astype(int)
        for tag in ['low','high']:
            v[tag+'_step_dB']=v[tag+'_change_dB']-v.center_change_dB
            v[tag+'_flip']=v[tag+'_change_dB']*v.center_change_dB<0.
        y=v[['low_change_dB','center_change_dB','high_change_dB']].values
        v['change_range_dB']=np.ptp(y,axis=1)
        v['flip']=v.low_flip|v.high_flip
        v['same_clear']=(y.min(1)>.5)|(y.max(1)<-.5)
        v['max_step_dB']=np.maximum(abs(v.low_step_dB),abs(v.high_step_dB))
        v['over_half']=v.max_step_dB>.5
        v['over3']=v.max_step_dB>3.
        allrows.append(v)
    return pd.concat(allrows,ignore_index=True)

def neighbor_counts(v,by):
    choices=['all','eligible','four_eligible','four_cross']
    out=[]
    for k in choices:
        q=v if k=='all' else v[v[k]]
        d=q.groupby(['method']+by,sort=False).agg(n=('az_deg','size'),flip=('flip','sum'),
            same_clear=('same_clear','sum'),over_half=('over_half','sum'),over3=('over3','sum'),
            max_step=('max_step_dB','max'),max_range=('change_range_dB','max')).reset_index()
        out.append(d.assign(selection=k))
    return pd.concat(out,ignore_index=True)
