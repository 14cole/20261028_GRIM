"""Whole-vehicle levels, rank decisions and interpolation between two earlier hulls."""
from controls import *

HULLS=('half','fit','taper','cylinder')
METHODS=('half','fit','taper','cylinder','level_mean','field_mean','known_bare','known_increment')
TOTAL_ONLY=('fit','known_bare','known_increment')
def base():
    d=rows()
    d['GHz']=10
    d['region']=np.where(d.el_deg==0,'broadside','oblique')
    return d

def levels(v):
    tables=[]
    for case in 'AB':
        current=[]
        for component in ['amp','increment','bare']:
            d=base()
            d['case']=case
            d['field']=component
            ref=v[case,'F871']['half'][component]
            d['depth_dB']=(db(ref).max(0)-db(ref)).ravel()
            d['depth_bin']=10*np.floor(d.depth_dB/10).astype(int)
            for g in GRIDS:
                u=v[case,g]
                ref=u['half'][component]
                def midpoint(field):
                    return (u['taper'][field]+u['cylinder'][field])/2
                if component=='amp':
                    estimates={'known_bare':u['half']['bare']+midpoint('increment'),
                               'known_increment':midpoint('bare')+u['half']['increment']}
                    np.testing.assert_allclose(sum(estimates.values())-ref,midpoint('amp'),rtol=1.e-12,atol=1.e-14)
                for h in METHODS:
                    if h in TOTAL_ONLY and component!='amp':continue
                    k=h+'_'+g
                    if h=='level_mean':
                        y=(db(u['taper'][component])+db(u['cylinder'][component]))/2
                    else:
                        if h=='field_mean':a=midpoint(component)
                        elif h in ('known_bare','known_increment'):a=estimates[h]
                        else:a=u[h][component]
                        d[k+'_mm']=(1000*abs(a-ref)).ravel()
                        d[k+'_phase_deg']=np.angle(a/ref,deg=True).ravel()
                        y=db(a)
                    d[k+'_dBsm']=y.ravel()
                    d[k+'_dB']=(y-db(ref)).ravel()
            for h in METHODS:
                if h in TOTAL_ONLY and component!='amp':continue
                delta=d[h+'_S24_dBsm']-d[h+'_F871_dBsm']
                d[h+'_span_dB']=delta
                d[h+'_stable']=abs(delta)<=.5
                if h in HULLS:
                    r=v[case,'S24'][h][component]/v[case,'F871'][h][component]
                    d[h+'_span_relative']=abs(r-1).ravel()
                    d[h+'_span_phase_deg']=np.angle(r,deg=True).ravel()
            if component=='amp':
                four=d[[h+'_'+g+'_dBsm' for h in ['half','fit'] for g in GRIDS]]
                d['four_range_dB']=four.max(axis=1)-four.min(axis=1)
                d['four_stable']=d.four_range_dB<=.5
                d['fixed_dB']=d.fit_F871_dBsm-d.half_S24_dBsm
                d['fixed_above3']=d.fixed_dB.abs()>3
            current.append(d.copy())
        for h in ('half','taper','cylinder'):
            joint=np.logical_and.reduce([q[h+'_stable'] for q in current])
            compl=np.logical_and.reduce([q[h+'_span_relative']<=1-10**(-.5/20) for q in current])
            for d in current:
                d[h+'_joint']=joint
                d[h+'_complex']=compl
        tables.extend(current)
    result=pd.concat(tables,ignore_index=True)
    prior=pd.read_csv(R15/'R3/levels.csv.gz')
    for key in KEY+['case','field']:np.testing.assert_array_equal(prior[key],result[key])
    for h in ['taper','cylinder']:
        for g in GRIDS:
            col=h+'_'+g+'_dBsm'
            np.testing.assert_allclose(prior[col],result[col],atol=1.e-9,rtol=0)
    return result

def detail(d,by):
    result=[]
    group=['case','field']+by
    for idx,q in d.groupby(group,sort=False):
        for h in METHODS:
            if h in TOTAL_ONLY and q.field.iloc[0]!='amp':continue
            r=dict(zip(group,idx))
            r.update(method=h,n=len(q))
            x=q[h+'_F871_dB'].abs()
            y=q[h+'_S24_dB'].abs()
            z=q[h+'_span_dB'].abs()
            first=q.half_span_dB.abs()
            r.update(over3=(x>3).sum(),over3_S24=(y>3).sum(),over3_both=((x>3)&(y>3)).sum(),
                max_dB=x.max(),median_dB=x.median(),span_over_half=(z>.5).sum(),
                span_over3=(z>3).sum(),span_max_dB=z.max(),span_over_half_gained=((first>.5)&(z<=.5)).sum(),
                span_over_half_lost=((first<=.5)&(z>.5)).sum(),span_gained=((first>3)&(z<=3)).sum(),
                span_lost=((first<=3)&(z>3)).sum())
            if h in HULLS:
                r['max_relative']=q[h+'_span_relative'].max()
                r['max_phase_deg']=q[h+'_span_phase_deg'].abs().max()
            if h=='fit':
                fixed=q.fixed_dB.abs()
                r.update(fixed_over3=(fixed>3).sum(),fixed_over_half=(fixed>.5).sum(),
                         fixed_gained=((first>3)&(fixed<=3)).sum(),fixed_lost=((first<=3)&(fixed>3)).sum(),
                         four_over3=(q.four_range_dB>3).sum(),four_over_half=(q.four_range_dB>.5).sum())
            if h in ('known_bare','known_increment','level_mean','field_mean'):
                base=q.field_mean_F871_dB.abs()
                r['mean_gained']=((base>3)&(x<=3)).sum()
                r['mean_lost']=((base<=3)&(x>3)).sum()
            result.append(r)
    return pd.DataFrame(result)

def paired(d):
    a,b=[d[(d.case==c)&(d.field=='amp')].reset_index(drop=True) for c in 'AB']
    pd.testing.assert_frame_equal(a[KEY],b[KEY])
    q=b[KEY+['GHz','region','depth_dB','depth_bin']].copy()
    q['A_depth_dB']=a.depth_dB
    for h in METHODS:
        if h=='level_mean':q=q.copy()
        for g in GRIDS:
            k=h+'_'+g
            q[k+'_A_dBsm']=a[k+'_dBsm']
            q[k+'_B_dBsm']=b[k+'_dBsm']
            q[k+'_change_dB']=q[k+'_B_dBsm']-q[k+'_A_dBsm']
            q[k+'_departure_dB']=q[k+'_change_dB']-q['half_'+g+'_change_dB']
        x=q[h+'_F871_change_dB'];y=q[h+'_S24_change_dB']
        q[h+'_span_dB']=y-x
        q[h+'_eligible']=a[h+'_stable']&b[h+'_stable']&((x>.5)&(y>.5)|(x<-.5)&(y<-.5))
        q[h+'_opposite']=x*q.half_F871_change_dB<0
        A=q[[h+'_'+g+'_A_dBsm' for g in GRIDS]]
        B=q[[h+'_'+g+'_B_dBsm' for g in GRIDS]]
        q[h+'_low_dB']=B.min(axis=1)-A.max(axis=1)
        q[h+'_high_dB']=B.max(axis=1)-A.min(axis=1)
        if h in ('half','taper','cylinder'):
            clear=(q[h+'_low_dB']>.5)|(q[h+'_high_dB']<-.5)
            q[h+'_robust']=q[h+'_eligible']&clear&a[h+'_joint']&b[h+'_joint']&a[h+'_complex']&b[h+'_complex']
    q=q.copy()
    for c in 'AB':
        q[c+'_four_range_dB']=(a if c=='A' else b).four_range_dB
    y=[h+'_'+g for h in ('half','fit') for g in GRIDS]
    A=q[[k+'_A_dBsm' for k in y]];B=q[[k+'_B_dBsm' for k in y]]
    q['four_low_dB']=B.min(axis=1)-A.max(axis=1)
    q['four_high_dB']=B.max(axis=1)-A.min(axis=1)
    q['four_eligible']=q.half_eligible&q.fit_eligible&~q.fit_opposite
    q['four_stable']=q.four_eligible&a.four_stable.astype(bool)&b.four_stable.astype(bool)
    q['four_cross']=q.four_eligible&q.half_robust&((q.four_low_dB>.5)|(q.four_high_dB<-.5))
    q['three_eligible']=q.half_eligible&q.taper_eligible&q.cylinder_eligible
    q['three_robust']=q.half_robust&q.taper_robust&q.cylinder_robust
    q['three_cross']=q.four_cross&q.taper_robust&q.cylinder_robust
    q['ends_agree']=q.taper_F871_change_dB*q.cylinder_F871_change_dB>0
    q['ends_wrong']=q.ends_agree&q.taper_opposite
    q['three_agree']=q.three_eligible&q.ends_agree
    q['three_agree_robust']=q.three_robust&q.ends_agree
    q['three_agree_fit']=q.three_agree&q.four_eligible
    q['three_agree_stable']=q.three_agree&q.four_stable
    q['ends_eligible']=q.taper_eligible&q.cylinder_eligible&q.ends_agree
    q['both_grids_wrong']=q.ends_wrong&(q.taper_S24_change_dB*q.half_S24_change_dB<0)&(
        q.cylinder_S24_change_dB*q.half_S24_change_dB<0)
    assert not (q.three_eligible&q.ends_wrong&~q.both_grids_wrong).any()
    for h in ['taper','cylinder','half']:
        assert not (q[h+'_robust']&~q[h+'_eligible']).any()
    prior=pd.read_csv(R15/'R3/paired.csv.gz')
    pd.testing.assert_frame_equal(prior[KEY],q[KEY])
    for h in ['taper','cylinder']:
        for k in ['eligible','robust']:np.testing.assert_array_equal(q[h+'_'+k],prior[h+'_'+k])
        for g in GRIDS:
            col=h+'_'+g+'_change_dB'
            np.testing.assert_allclose(prior[col],q[col],atol=1.e-9,rtol=0)
    q['three_wider']=q.three_cross&prior.wider
    q['taper_eight_low_dB']=prior.taper_eight_low_dB
    q['taper_eight_high_dB']=prior.taper_eight_high_dB
    return q

def groups(d,keys):
    out=[]
    cols=['region']+keys
    for idx,r in d.groupby(cols,sort=False):
        for name in ['all','half_eligible','fit_eligible','half_robust','four_eligible','four_stable',
                     'four_cross','three_eligible','three_robust','three_cross','three_wider',
                     'ends_eligible','three_agree','three_agree_fit','three_agree_stable','three_agree_robust']:
            q=r if name=='all' else r[r[name]]
            t=dict(zip(cols,idx if isinstance(idx,tuple) else (idx,)))
            t.update(selection=name,n=len(q),distinct=(q.az_deg<90).sum(),ends_agree=q.ends_agree.sum(),
                     ends_wrong=q.ends_wrong.sum(),both_grids_wrong=q.both_grids_wrong.sum())
            for h in METHODS:
                x=q[h+'_F871_departure_dB'].abs();y=q[h+'_S24_departure_dB'].abs()
                z=q[h+'_span_dB'].abs()
                t[h+'_opposite']=q[h+'_opposite'].sum()
                t[h+'_over3']=(x>3).sum()
                t[h+'_S24_over3']=(y>3).sum()
                t[h+'_max_dB']=x.max()
                t[h+'_span_over3']=(z>3).sum()
                t[h+'_span_max_dB']=z.max()
            out.append(t)
    return pd.DataFrame(out)
