"""Apply the same prediction rules to all three 10 GHz comparisons."""
import numpy as np
import pandas as pd

KEY=['az_deg','el_deg','pol']
METHODS=['po','option','T','F']
REF=['F871','S24']

def compare(z,r13,r14):
    records=[]
    for hull,d in [('ogive_taper',pd.read_csv(r13/'R8/change.csv')),
                   ('cone_taper',pd.read_csv(r14/'R4/change.csv')),
                   ('ogive_cylinder',z)]:
        for key in KEY+['region','GHz']:
            np.testing.assert_array_equal(d[key],z[key])
        t=d[KEY+['region','GHz','eligible']].copy()
        t['hull']=hull
        for m in REF+METHODS:
            for case in ['A','B']:
                k=m+'_'+case+'_dBsm'
                t[k]=d[k]
            t[m+'_change_dB']=d[m+'_change_dB']
            np.testing.assert_allclose(t[m+'_change_dB'],t[m+'_B_dBsm']-t[m+'_A_dBsm'],rtol=0,atol=1.e-10)
        for case in ['A','B']:
            k='F871_'+case+'_dBsm'
            t[case+'_depth_dB']=t.groupby(['pol','el_deg'])[k].transform('max')-t[k]
            t[case+'_span_dB']=abs(t['S24_'+case+'_dBsm']-t[k])
        sign=(t.F871_change_dB*t.S24_change_dB>0)
        floor=(t.F871_change_dB.abs()>.5)&(t.S24_change_dB.abs()>.5)
        np.testing.assert_array_equal(t.eligible,sign&floor&(t.A_span_dB<=.5)&(t.B_span_dB<=.5))
        for m in METHODS:
            change=t[m+'_change_dB']
            t[m+'_error_dB']=change-t.F871_change_dB
            t[m+'_right']=change*t.F871_change_dB>0
            np.testing.assert_array_equal(t[m+'_right'],d[m+'_right'])
        t['agree']=t.T_change_dB*t.F_change_dB>0
        np.testing.assert_array_equal(t.agree,d.same_direction)
        t['large']=t.agree&(t.T_change_dB.abs()>.5)&(t.F_change_dB.abs()>.5)
        t['close']=t.agree&((t.T_change_dB-t.F_change_dB).abs()<=.5)
        t['close_large']=t.close&t.large
        # Frozen from the cone failures before seeing the new A–B changes.
        t['VV_large']=t.large&(t.pol=='VV')
        t['levels_large']=t.large.copy()
        for case in ['A','B']:
            t['levels_large']&=(t['T_'+case+'_dBsm']-t['F_'+case+'_dBsm']).abs()<=.5
        t['wrong_both']=t.agree&~t.T_right&(t.T_change_dB*t.S24_change_dB<0)
        records.append(t)

    ogive,cone,current=records
    def failure(t):return (t.el_deg!=0)&t.eligible&t.wrong_both
    prior=failure(cone)
    assert not failure(ogive).any() and prior.sum()==12
    assert set(map(tuple,cone.loc[prior&(cone.az_deg<90),KEY].values))=={
        (35,60,'HH'),(75,-60,'HH'),(85,-60,'HH')}
    common=ogive.eligible&cone.eligible&current.eligible
    for t in records:
        t['common']=common
        t['prior_failure']=prior
        t['new_hull_failure']=failure(current)
        t['aft_pair']=z.matched
        t['aft_reversal']=z.rank_reversed
    data=pd.concat(records,ignore_index=True)
    rows=[]
    for (hull,region),t in data.groupby(['hull','region'],sort=False):
        for selection in ['all','eligible','common','aft_pair','aft_reversal']:
            base=t if selection=='all' else t[t[selection]]
            for rule in ['agree','large','close','close_large','VV_large','levels_large']:
                s=base[base[rule]]
                assert len(s)==4*(s.az_deg<90).sum()
                row=dict(hull=hull,region=region,selection=selection,rule=rule,n=len(base),
                         accepted=len(s),wrong=(~s.T_right).sum(),wrong_both=s.wrong_both.sum(),
                         VV_wrong=(~s.T_right&(s.pol=='VV')).sum(),HH_wrong=(~s.T_right&(s.pol=='HH')).sum())
                for m in METHODS:
                    row[m+'_right']=s[m+'_right'].sum()
                    row[m+'_off3']=(s[m+'_error_dB'].abs()>3).sum()
                rows.append(row)
    watch=(data.prior_failure|data.new_hull_failure)&(data.az_deg<90)
    return data,pd.DataFrame(rows),data[watch].sort_values(KEY,kind='stable').reset_index(drop=True)

def tracking(exchange):
    """Did the same predictor get both comparisons right across the aft change?"""
    prev,now=[exchange[exchange.hull==h].reset_index(drop=True) for h in ('ogive_taper','ogive_cylinder')]
    pd.testing.assert_frame_equal(prev[KEY],now[KEY])
    t=now[KEY+['GHz','region','aft_pair','aft_reversal','A_depth_dB','B_depth_dB']].copy()
    t['depth_bin']=10*(t.B_depth_dB//10)
    t['eligible']=t.aft_pair
    t['preserved']=t.aft_pair&~t.aft_reversal
    for k in REF+METHODS:
        c=k+'_change_dB'
        t[k+'_taper_dB']=prev[c]
        t[k+'_cylinder_dB']=now[c]
        t[c]=now[c]-prev[c]
        if k in METHODS:
            t[k+'_error_dB']=t[c]-t.F871_change_dB
            t[k+'_error_S24_dB']=t[c]-t.S24_change_dB
            t[k+'_switch']=now[c]*prev[c]<0
            t[k+'_both_right']=prev[k+'_right']&now[k+'_right']
            t[k+'_both_wrong']=~prev[k+'_right']&~now[k+'_right']
    t['span_dB']=abs(t.S24_change_dB-t.F871_change_dB)
    t['both_agree']=now.agree&prev.agree
    t['both_large']=now.large&prev.large
    t['both_VV_large']=now.VV_large&prev.VV_large
    return t

def tracking_counts(t,columns):
    rows=[]
    for ids,cut in t.groupby(columns):
        fixed=dict(zip(columns,ids if isinstance(ids,tuple) else [ids]))
        for tag in ['aft_pair','aft_reversal','preserved']:
            q=cut[cut[tag]]
            row=dict(**fixed,selection=tag,n=len(q),distinct=(q.az_deg<90).sum(),
                     max_span_dB=q.span_dB.max())
            assert row['n']==4*row['distinct']
            for m in METHODS:
                for f in ['switch','both_right','both_wrong']:
                    row[m+'_'+f]=q[m+'_'+f].sum()
                errs=q[m+'_error_dB'].abs()
                row[m+'_off3']=(errs>3).sum()
                row[m+'_off3_both']=((errs>3)&(q[m+'_error_S24_dB'].abs()>3)).sum()
                row[m+'_max']=errs.max()
            for rule in ['both_agree','both_large','both_VV_large']:
                row[rule]=q[rule].sum()
                row[rule+'_right']=(q[rule]&q.T_both_right).sum()
            rows.append(row)
    return pd.DataFrame(rows)
