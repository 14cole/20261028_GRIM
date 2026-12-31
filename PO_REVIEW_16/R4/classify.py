"""B minus A at all looks. The decision rules use tab fields only."""
import numpy as np
import pandas as pd
from candidate import ROOT
KEY=['az_deg','el_deg','pol']
TAB=['po','option']
PLAIN=['F871','S24']
FIT=['fit16','fit24']
REF=PLAIN+FIT
ENDPOINTS={'taper':ROOT/'PO_REVIEW_13/R8','cylinder':ROOT/'PO_REVIEW_15/R4'}
RULES=['same_direction','large','close_change','close_levels','six_signs']
SELECT=['all','eligible','both_joint','both_complex','cross','fit_eligible','four_eligible',
        'four_stable','four_cross','matched','rank_reversed','all_hulls']

def endpoint(name,z):
    q=pd.read_csv(ENDPOINTS[name]/'change.csv')
    for k in KEY:np.testing.assert_array_equal(q[k],z[k])
    return q

def sign_rules(z):
    # Apply the same rules at every look without access to numerical controls.
    z['same_direction']=z.po_change_dB*z.option_change_dB>0
    z['large']=z.same_direction&(z.po_change_dB.abs()>.5)&(z.option_change_dB.abs()>.5)
    z['close_change']=z.large&((z.po_change_dB-z.option_change_dB).abs()<=.5)
    z['close_levels']=z.large&((z.po_A_dBsm-z.option_A_dBsm).abs()<=.5)&((z.po_B_dBsm-z.option_B_dBsm).abs()<=.5)
    z['same_wrong']=z.same_direction&~z.po_right

def changes(d):
    x,y=[d[d.case==c].reset_index(drop=True) for c in ('A','B')]
    pd.testing.assert_frame_equal(x[KEY],y[KEY])
    z=y[KEY+['GHz','region','depth_bin','depth_dB']].copy()
    z['all']=True
    z['A_depth_dB']=x.depth_dB
    z['A_span_dB']=x.range_dB
    z['B_span_dB']=y.range_dB
    for k in REF+TAB:
        for case,t in zip(['A','B'],[x,y]):
            z[k+'_'+case+'_dBsm']=t[k+'_dBsm']
        z[k+'_change_dB']=y[k+'_dBsm']-x[k+'_dBsm']
    def bounds(controls):
        levels=[k+'_dBsm' for k in controls]
        return y[levels].min(axis=1)-x[levels].max(axis=1),y[levels].max(axis=1)-x[levels].min(axis=1)
    def paired(controls):
        q=z[[k+'_change_dB' for k in controls]]
        low,high=q.min(axis=1),q.max(axis=1)
        return (low>.5)|(high<-.5),high-low
    clear,r=paired(PLAIN)
    z['paired_range_dB']=r
    z['eligible']=x.stable&y.stable&clear
    z['both_joint']=z.eligible&x.joint&y.joint
    z['both_complex']=z.both_joint&x.both&y.both
    z['low_dB'],z['high_dB']=bounds(PLAIN)
    z['cross']=z.both_complex&((z.low_dB>.5)|(z.high_dB<-.5))
    clear,r=paired(FIT)
    z['fit_range_dB']=r
    z['fit_eligible']=x.fit_stable&y.fit_stable&clear
    z['fit_low_dB'],z['fit_high_dB']=bounds(FIT)
    clear,r=paired(REF)
    z['four_range_dB']=r
    z['four_eligible']=z.eligible&z.fit_eligible&clear
    z['four_stable']=z.four_eligible&x.four_stable&y.four_stable
    z['four_low_dB'],z['four_high_dB']=bounds(REF)
    z['four_cross']=z.four_eligible&z.cross&((z.four_low_dB>.5)|(z.four_high_dB<-.5))
    for k in TAB:
        for ref in REF:
            prefix='' if ref=='F871' else '_'+ref
            z[k+'_error'+prefix+'_dB']=z[k+'_change_dB']-z[ref+'_change_dB']
            z[k+'_right'+prefix]=z[k+'_change_dB']*z[ref+'_change_dB']>0
        assert ((z[k+'_right']==z[k+'_right_S24'])|~z.eligible).all()
        assert ((z[k+'_right']==z[k+'_right_fit16'])|~z.four_eligible).all()
        assert ((z[k+'_right']==z[k+'_right_fit24'])|~z.four_eligible).all()
        z[k+'_levels_pass']=(abs(z[k+'_A_dBsm']-z.F871_A_dBsm)<=3)&(abs(z[k+'_B_dBsm']-z.F871_B_dBsm)<=3)
    sign_rules(z)
    six=[z.po_change_dB,z.option_change_dB]
    for h in ENDPOINTS:
        old=endpoint(h,z)
        for k in ['eligible','F871_change_dB','S24_change_dB','po_change_dB','option_change_dB']:
            z[h+'_'+k]=old[k]
        six.extend([old.po_change_dB,old.option_change_dB])
    z['six_signs']=(np.min(np.stack(six),axis=0)>.5)|(np.max(np.stack(six),axis=0)<-.5)
    z['matched']=z.eligible&z.taper_eligible
    z['rank_reversed']=z.matched&(z.F871_change_dB*z.taper_F871_change_dB<0)
    z['all_hulls']=z.matched&z.cylinder_eligible
    return z

def aggregate(group,key):
    return dict(zip(group,key if isinstance(key,tuple) else (key,)))

def ranking(z,group):
    rows=[]
    for key,v in z.groupby(group,sort=False):
        for flag in SELECT:
            g=v[v[flag]]
            r=aggregate(group,key)
            r.update(selection=flag,n=len(g),distinct=len(g[g.az_deg<90]))
            assert len(g)==4*r['distinct']
            for k in TAB:
                off=[g[k+'_error'+s+'_dB'].abs()>3 for s in ['','_S24','_fit16','_fit24']]
                wrong=~g[k+'_right']
                r[k+'_right']=(~wrong).sum()
                r[k+'_right_fit16']=g[k+'_right_fit16'].sum()
                r[k+'_off3']=off[0].sum()
                r[k+'_off3_S24']=off[1].sum()
                r[k+'_off3_fit16']=off[2].sum()
                r[k+'_off3_fit24']=off[3].sum()
                r[k+'_off3_both']=(off[0]&off[1]).sum()
                r[k+'_off3_four']=np.logical_and.reduce(off).sum()
                r[k+'_sensitive']=np.logical_or.reduce(off).sum()-r[k+'_off3_four']
                r[k+'_max_dB']=abs(g[k+'_error_dB']).max()
                r[k+'_levels_pass']=g[k+'_levels_pass'].sum()
                r[k+'_pass_wrong']=(wrong&g[k+'_levels_pass']).sum()
            r.update(same=g.same_direction.sum(),same_wrong=g.same_wrong.sum(),
                     option_gains=(~g.po_right&g.option_right).sum(),
                     option_losses=(g.po_right&~g.option_right).sum())
            assert r['po_right']+r['option_gains']-r['option_losses']==r['option_right']
            rows.append(r)
    return pd.DataFrame(rows)

def selection(z,group,flags=('all','eligible','cross','four_eligible','four_cross'),rules=RULES):
    rows=[]
    for key,v in z.groupby(group,sort=False):
        for flag in flags:
            base=v[v[flag]]
            for rule in rules:
                q=base[base[rule]]
                r=aggregate(group,key)
                n=len(q)
                np.testing.assert_array_equal(q.po_right,q.option_right)
                miss=q.po_error_dB.abs()>3
                miss2=q.option_error_dB.abs()>3
                r.update(selection=flag,rule=rule,total=len(base),used=n,declined=len(base)-n,
                         distinct=q.assign(az_deg=q.az_deg%90).drop_duplicates(KEY).shape[0],
                         right=q.po_right.sum(),wrong=(~q.po_right).sum(),
                         change_po_miss=miss.sum(),change_option_miss=miss2.sum(),either_miss=(miss|miss2).sum(),
                         pass_both_and_right=(~miss&~miss2&q.po_right).sum())
                rows.append(r)
    return pd.DataFrame(rows)

def transfer(z):
    blocks=[]
    for h in ENDPOINTS:
        old=endpoint(h,z)
        q=z[KEY+['GHz','region','depth_bin','depth_dB','all','four_eligible','four_cross']].copy()
        q['endpoint']=h
        q['matched']=z.eligible&old.eligible
        q['reversed']=q.matched&(z.F871_change_dB*old.F871_change_dB<0)
        q['preserved']=q.matched&~q.reversed
        q['matched_four']=z.four_eligible&old.eligible
        for k in PLAIN+TAB:
            q[k+'_end_dB']=old[k+'_change_dB']
            q[k+'_middle_dB']=z[k+'_change_dB']
            q[k+'_shift_dB']=q[k+'_middle_dB']-q[k+'_end_dB']
            if k in TAB:
                q[k+'_end_right']=old[k+'_right']
                q[k+'_middle_right']=z[k+'_right']
                q[k+'_both_right']=q[k+'_end_right']&q[k+'_middle_right']
                q[k+'_flip']=q[k+'_end_dB']*q[k+'_middle_dB']<0
                q[k+'_error_dB']=q[k+'_shift_dB']-q.F871_shift_dB
        blocks.append(q)
    return pd.concat(blocks,ignore_index=True)

def transfer_count(q,group):
    rows=[]
    for key,v in q.groupby(['endpoint']+group,sort=False):
        for flag in ['all','matched','reversed','preserved','matched_four']:
            g=v[v[flag]]
            r=aggregate(['endpoint']+group,key)
            r.update(selection=flag,n=len(g),max_shift_dB=g.F871_shift_dB.abs().max())
            for k in TAB:
                r[k+'_end_right']=g[k+'_end_right'].sum()
                r[k+'_middle_right']=g[k+'_middle_right'].sum()
                r[k+'_both_right']=g[k+'_both_right'].sum()
                r[k+'_flip']=g[k+'_flip'].sum()
                r[k+'_over3']=(g[k+'_error_dB'].abs()>3).sum()
            rows.append(r)
    return pd.DataFrame(rows)


def previous(z):
    # No radius-dependent threshold. Apply the local tab tests unchanged.
    history={h:endpoint(h,z) for h in ENDPOINTS}
    history['cone']=pd.read_csv(ROOT/'PO_REVIEW_14/R4/change.csv')
    history['half']=z
    common=np.logical_and.reduce([g.eligible for g in history.values()])
    rows=[]
    for hull,g in history.items():
        cols=KEY+['GHz','region','depth_dB','depth_bin','eligible']
        for k in TAB+PLAIN:
            cols.extend([k+'_A_dBsm',k+'_B_dBsm',k+'_change_dB'])
            if k in TAB:cols.extend([k+'_right',k+'_error_dB'])
        q=g[cols].copy()
        for k in KEY+['GHz','region']:np.testing.assert_array_equal(q[k],z[k])
        q['common']=common
        q['hull']=hull
        for k in TAB+PLAIN:
            change=q[k+'_B_dBsm']-q[k+'_A_dBsm']
            np.testing.assert_allclose(change,q[k+'_change_dB'],atol=1.e-10,rtol=0)
            if k in TAB:
                np.testing.assert_array_equal(q[k+'_right'],change*q.F871_change_dB>0)
                np.testing.assert_allclose(q[k+'_error_dB'],change-q.F871_change_dB,atol=1.e-10,rtol=0)
        for c in 'AB':
            db=q['F871_'+c+'_dBsm']
            q[c+'_depth_dB']=db.groupby([q.el_deg,q.pol]).transform('max')-db
            q[c+'_span_dB']=abs(q['S24_'+c+'_dBsm']-db)
        x,y=q.F871_change_dB,q.S24_change_dB
        np.testing.assert_array_equal(q.eligible,(q.A_span_dB<=.5)&(q.B_span_dB<=.5)&
                                      (((x>.5)&(y>.5))|((x<-.5)&(y<-.5))))
        sign_rules(q)
        rows.append(q)
    return pd.concat(rows,ignore_index=True)
